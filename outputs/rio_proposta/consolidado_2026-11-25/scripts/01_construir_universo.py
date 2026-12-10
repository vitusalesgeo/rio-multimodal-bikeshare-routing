"""Banco consolidado do Rio — passo 1: universo H3 r10 com atributos territoriais.

Monta `rio_consolidado.sqlite` (e a camada QGIS `rio_consolidado.gpkg`) a partir dos insumos
existentes, sem recalcular redes nem roteamentos e sem alterar nenhum arquivo de origem.

Universo: as 36.161 células H3 r10 habitadas (grade IBGE 2022 repartida nos endereços CNEFE).
Atributos:
  - população, área, densidade (h3_r10_populacao_rio.csv);
  - I01 ônibus/BRT (i01_h3_rio.csv) — versão legada, só SPPO/BRT;
  - distância caminhável à doca pela rede (rio_multimodal.sqlite / universo_rede_v2);
  - renda do responsável (Censo 2022, V06004) e faixas etárias 15–19 e 20–24 (V01034, V01035),
    levadas do setor à H3 pela partilha igual de cada setor entre seus endereços residenciais
    CNEFE (o mesmo conjunto de endereços que distribuiu a população da grade);
  - bairro IBGE predominante (por número de endereços).
Cor ou raça: pendente (tabela Agregados_por_setores_cor_ou_raca não disponível localmente).

Uso (na raiz do projeto):  python outputs/rio_proposta/consolidado_2026-11-25/scripts/01_construir_universo.py
"""
from pathlib import Path
import datetime as dt
import hashlib
import json
import sqlite3

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
from shapely import wkt as swkt

HOME = Path.home()
ROOT = HOME / "Documents/Codex/2026-09-07/files-mentioned-by-the-user-rdt2026"
OUT = ROOT / "outputs/rio_proposta/consolidado_2026-11-25"
BANK = ROOT / "outputs/rio_proposta/banco_analitico"
POP = HOME / "Documents/quanta_codex/rio_gtfs_bikeitau/dados/tratados/populacao"
DL = HOME / "Downloads"
SRC = {
    "h3_populacao": POP / "h3_r10_populacao_rio.csv",
    "i01_onibus_brt": POP / "i01_h3_rio.csv",
    "enderecos_pop": POP / "pop_enderecos_rio.csv",
    "setores_rj_2022": DL / "RJ_setores_CD2022/RJ_setores_CD2022.shp",
    "renda_responsavel_2022": DL / "Agregados_por_setores_renda_responsavel_BR_20260508_csv/Agregados_por_setores_renda_responsavel_BR.csv",
    "demografia_2022": DL / "Agregados_por_setores_demografia_BR/Agregados_por_setores_demografia_BR.csv",
    "banco_multimodal": BANK / "rio_multimodal.sqlite",
    "universo_v2": BANK / "universo_v2/rio_universo_v2.sqlite",
    "roteamento_v2": BANK / "universo_v2/rio_roteamento_1200x10.sqlite",
    "expansao_800x8": BANK / "expansao_800x8/rio_multimodal_expansao_800x8.sqlite",
}
MUN = "3304557"


def sha(p, n=1 << 20):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(n):
            h.update(b)
    return h.hexdigest()


def ro(p):
    return sqlite3.connect("file:" + Path(p).as_posix() + "?mode=ro&immutable=1", uri=True)


def num(s):
    return pd.to_numeric(s.astype(str).str.replace(",", ".", regex=False).replace({"X": np.nan, ".": np.nan, "-": np.nan}), errors="coerce")


# 1. Setores do município e tabelas do Censo
setores = gpd.read_file(SRC["setores_rj_2022"], columns=["CD_SETOR", "CD_MUN", "SITUACAO", "CD_BAIRRO", "NM_BAIRRO", "AREA_KM2"])
setores = setores[setores.CD_MUN.astype(str) == MUN].drop(columns="CD_MUN").reset_index(drop=True)
assert len(setores) > 10000, f"setores do município: {len(setores)}"
setores = setores.set_crs(4674, allow_override=True).to_crs(4326)
setores["CD_SETOR"] = setores.CD_SETOR.astype(str)
renda = pd.read_csv(SRC["renda_responsavel_2022"], sep=";", dtype=str)
renda = renda[renda.CD_SETOR.str.startswith(MUN)]
renda = pd.DataFrame({"CD_SETOR": renda.CD_SETOR, "responsaveis": num(renda.V06001),
                      "moradores_dpp": num(renda.V06002), "renda_media_resp": num(renda.V06004)})
demo = pd.read_csv(SRC["demografia_2022"], sep=";", dtype=str, usecols=["CD_setor", "V01006", "V01034", "V01035"])
demo = demo[demo.CD_setor.str.startswith(MUN)]
demo = pd.DataFrame({"CD_SETOR": demo.CD_setor, "moradores": num(demo.V01006),
                     "pop_15_19": num(demo.V01034), "pop_20_24": num(demo.V01035)})
st = setores.drop(columns="geometry").merge(renda, on="CD_SETOR", how="left").merge(demo, on="CD_SETOR", how="left")

# 2. Endereços → setor e H3
end = pd.read_csv(SRC["enderecos_pop"], usecols=["lat", "lon", "pop"])
end["h3_index"] = [h3.latlng_to_cell(a, b, 10) for a, b in zip(end.lat.to_numpy(), end.lon.to_numpy())]
pts = gpd.GeoDataFrame(end, geometry=gpd.points_from_xy(end.lon, end.lat), crs=4326)
j = gpd.sjoin(pts, setores[["CD_SETOR", "geometry"]], how="left", predicate="within")
j = j[~j.index.duplicated(keep="first")]
end["CD_SETOR"] = j.CD_SETOR.to_numpy()
sem_setor = int(end.CD_SETOR.isna().sum())
n_end = end.groupby("CD_SETOR").size().rename("n_enderecos")
end = end.merge(n_end, left_on="CD_SETOR", right_index=True, how="left")
end = end.merge(st[["CD_SETOR", "responsaveis", "renda_media_resp", "moradores", "pop_15_19", "pop_20_24", "CD_BAIRRO", "NM_BAIRRO"]],
                on="CD_SETOR", how="left")
f = 1.0 / end.n_enderecos
for c in ["responsaveis", "moradores", "pop_15_19", "pop_20_24"]:
    end[c + "_alocado"] = end[c] * f
end["renda_x_resp"] = end.renda_media_resp * end.responsaveis_alocado
end["resp_com_renda"] = np.where(end.renda_media_resp.notna(), end.responsaveis_alocado, 0.0)
agg = end.groupby("h3_index").agg(
    n_enderecos=("pop", "size"), setores_distintos=("CD_SETOR", "nunique"),
    responsaveis=("responsaveis_alocado", "sum"), resp_com_renda=("resp_com_renda", "sum"),
    renda_x_resp=("renda_x_resp", "sum"), moradores_censo=("moradores_alocado", "sum"),
    pop_15_19=("pop_15_19_alocado", "sum"), pop_20_24=("pop_20_24_alocado", "sum"))
agg["renda_media_resp"] = agg.renda_x_resp / agg.resp_com_renda.replace(0, np.nan)
agg = agg.drop(columns=["renda_x_resp", "resp_com_renda"])
bairro = (end.dropna(subset=["CD_BAIRRO"]).groupby(["h3_index", "CD_BAIRRO", "NM_BAIRRO"]).size()
          .rename("n").reset_index().sort_values(["h3_index", "n"], ascending=[True, False])
          .drop_duplicates("h3_index").drop(columns="n"))

# 3. Universo H3 e atributos já existentes
hpop = pd.read_csv(SRC["h3_populacao"])
i01 = pd.read_csv(SRC["i01_onibus_brt"])[["h3_index", "n_linhas", "i01_dia_util_norm"]].rename(
    columns={"n_linhas": "i01_onibus_n_linhas", "i01_dia_util_norm": "i01_onibus_norm"})
with ro(SRC["banco_multimodal"]) as c:
    rede = pd.read_sql("select h3_index, dist_bss_rede_m, conector_origem_m, estado_rede from universo_rede_v2", c)
with ro(SRC["universo_v2"]) as c:
    orig_v2 = pd.read_sql("select h3_index, id as id_v2, painel as painel_v2 from origens", c)
u = (hpop.merge(i01, on="h3_index", how="left").merge(rede, on="h3_index", how="left")
     .merge(agg.reset_index(), on="h3_index", how="left").merge(bairro, on="h3_index", how="left")
     .merge(orig_v2, on="h3_index", how="left"))
u["faixa_doca_rede"] = pd.cut(u.dist_bss_rede_m, [-1, 600, 1500, np.inf], labels=["ate_600", "600_1500", "acima_1500"]).astype(str)
u.loc[u.dist_bss_rede_m.isna(), "faixa_doca_rede"] = "sem_caminho_no_grafo"
u = u.rename(columns={"center_lat": "lat", "center_lon": "lon"})

# 4. Destinos, docas e acessos (cópia canônica da v2)
with ro(SRC["roteamento_v2"]) as c:
    destinos = pd.read_sql("select * from destinos", c)
    acessos = pd.read_sql("select * from pontos_roteamento", c)
with ro(SRC["expansao_800x8"]) as c:
    docas = pd.read_sql("select * from estacoes_bss", c)

# 5. Gravação
db = OUT / "rio_consolidado.sqlite"
if db.exists():
    raise SystemExit(f"{db} já existe; use nova pasta/versão em vez de sobrescrever")
with sqlite3.connect(db) as c:
    u.drop(columns=["wkt"]).to_sql("universo_h3", c, index=False)
    destinos.to_sql("destinos", c, index=False)
    acessos.to_sql("destinos_acesso", c, index=False)
    docas.to_sql("estacoes_bss", c, index=False)
    st.to_sql("setores_censo_2022", c, index=False)
    c.execute("create unique index ix_universo on universo_h3(h3_index)")
    meta = {
        "criado_em": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "script": "scripts/01_construir_universo.py",
        "universo": "H3 r10 habitadas do município (grade IBGE 2022 repartida nos endereços CNEFE 2022)",
        "alocacao_censo": "cada setor repartido igualmente entre seus endereços residenciais CNEFE; renda = média de V06004 ponderada pelos responsáveis alocados",
        "renda": "V06004 rendimento nominal médio mensal dos responsáveis com rendimento (Censo 2022, versão 2026-05-08)",
        "idade": "V01034 (15–19) e V01035 (20–24), Censo 2022 Demografia",
        "i01_onibus_norm": "legado: só SPPO/BRT, sem metrô/trem/VLT; recalcular com rede integrada",
        "doca_rede": "distância caminhável pela rede R5 à doca mais próxima (cadastro de 402 docas), herdada de universo_rede_v2",
        "cor_raca": "PENDENTE — tabela Agregados_por_setores_cor_ou_raca não disponível localmente",
        "enderecos_sem_setor": sem_setor,
        "resultados_roteamento": "não incorporados; ver catalogo_fontes (v2 1200x10 = referência vigente)",
    }
    pd.DataFrame({"chave": list(meta), "valor": [json.dumps(v, ensure_ascii=False) for v in meta.values()]}).to_sql("metadados", c, index=False)
    cat = []
    for k, p in SRC.items():
        cat.append({"fonte": k, "caminho": str(p), "bytes": p.stat().st_size, "sha256": sha(p),
                    "modificado": dt.datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds")})
    pd.DataFrame(cat).to_sql("catalogo_fontes", c, index=False)

g = gpd.GeoDataFrame(u.drop(columns=["wkt"]), geometry=u.wkt.map(swkt.loads), crs=4326).to_crs(31983)
gpkg = OUT / "rio_consolidado.gpkg"
g.to_file(gpkg, layer="universo_h3", driver="GPKG")
gpd.GeoDataFrame(destinos, geometry=gpd.points_from_xy(destinos.lon, destinos.lat), crs=4326).to_crs(31983).to_file(gpkg, layer="destinos", driver="GPKG")
gpd.GeoDataFrame(docas, geometry=gpd.points_from_xy(docas.lon, docas.lat), crs=4326).to_crs(31983).to_file(gpkg, layer="estacoes_bss", driver="GPKG")

# 6. Auditoria
aud = {
    "h3": len(u), "pop_estimada": round(u.pop_estimada.sum()), "moradores_censo_alocados": round(u.moradores_censo.sum()),
    "moradores_censo_municipio": round(st.moradores.sum()), "setores": len(st),
    "setores_sem_renda": int(st.renda_media_resp.isna().sum()), "enderecos": len(end), "enderecos_sem_setor": sem_setor,
    "h3_sem_renda": int(u.renda_media_resp.isna().sum()), "h3_sem_i01": int(u.i01_onibus_norm.isna().sum()),
    "h3_por_faixa_doca": u.faixa_doca_rede.value_counts().to_dict(), "h3_no_painel_v2": int(u.id_v2.notna().sum()),
    "destinos": len(destinos), "docas": len(docas),
}
(OUT / "auditoria_universo.json").write_text(json.dumps(aud, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(aud, ensure_ascii=False, indent=1))
