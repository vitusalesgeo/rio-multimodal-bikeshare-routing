"""Banco consolidado — passo 4: seleção estratificada das origens residenciais (amostra 2026-11-25).

Desenho aprovado em 25/11/2026:
  estratos explícitos (27) = renda (tercis) × caminhada à estação de média/alta capacidade
                             (≤10, 10–20, >20 min) × distância à doca pela rede (≤600, 600–1.500, >1.500 m)
  estratificação implícita = % de pretos e pardos (quartis dentro do estrato, alocação proporcional)
  dispersão espacial       = ponto mais distante das origens já escolhidas (UTM 23S), empate pelo H3
  tamanho                  = N_POR_ESTRATO células por estrato; estratos menores entram inteiros

Elegibilidade: célula com renda, raça e caminhada à alta capacidade definidas, faixa de doca finita
(as 202 células sem caminho no grafo ficam de fora, como diagnóstico) e pop_estimada ≥ POP_MIN.
Tercis de renda calculados entre as células elegíveis. Determinístico (sem semente aleatória).
Grava as tabelas `amostra_origens` e `amostra_estratos`, a vista `pares_planejados_amostra` e a camada
`amostra_origens` no GeoPackage. Não altera tabelas existentes; recusa reexecutar se a amostra já existir.

Uso (raiz do projeto): python outputs/rio_proposta/consolidado_2026-11-25/scripts/04_amostra_estratificada.py
"""
from pathlib import Path
import datetime as dt
import json
import sqlite3

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
from shapely.geometry import Polygon

OUT = Path.home() / "Documents/Codex/2026-09-07/files-mentioned-by-the-user-rdt2026/outputs/rio_proposta/consolidado_2026-11-25"
N_POR_ESTRATO = 40
POP_MIN = 20.0
FAIXAS_AC = [-1, 10, 20, np.inf]

db = sqlite3.connect(OUT / "rio_consolidado.sqlite")
if db.execute("select count(*) from sqlite_master where name='amostra_origens'").fetchone()[0]:
    raise SystemExit("amostra_origens já existe; crie nova versão em vez de sobrescrever")
u = pd.read_sql("select * from universo", db)

ok = (u.renda_media_resp.notna() & u.pct_preta_parda.notna() & u.caminhada_altacap_min.notna()
      & u.faixa_doca_rede.isin(["ate_600", "600_1500", "acima_1500"]) & (u.pop_estimada >= POP_MIN))
exclusao = {
    "universo": len(u),
    "sem_renda": int(u.renda_media_resp.isna().sum()),
    "sem_raca": int(u.pct_preta_parda.isna().sum()),
    "sem_estacao_alta_cap_120min": int(u.caminhada_altacap_min.isna().sum()),
    "sem_caminho_doca": int((u.faixa_doca_rede == "sem_caminho_no_grafo").sum()),
    "pop_abaixo_minimo": int((u.pop_estimada < POP_MIN).sum()),
    "elegiveis": int(ok.sum()),
}
e = u[ok].copy()
e["faixa_renda"] = pd.qcut(e.renda_media_resp, 3, labels=["R1", "R2", "R3"]).astype(str)
cortes_renda = e.renda_media_resp.quantile([1 / 3, 2 / 3]).round(2).tolist()
e["faixa_tp"] = pd.cut(e.caminhada_altacap_min, FAIXAS_AC, labels=["AC_ate10", "AC_10a20", "AC_acima20"]).astype(str)
e["faixa_doca"] = e.faixa_doca_rede.map({"ate_600": "D_ate600", "600_1500": "D_600a1500", "acima_1500": "D_acima1500"})
e["estrato"] = e.faixa_renda + "|" + e.faixa_tp + "|" + e.faixa_doca
xy = gpd.GeoSeries(gpd.points_from_xy(e.lon, e.lat), crs=4326).to_crs(31983)
e["x"], e["y"] = xy.x.to_numpy(), xy.y.to_numpy()
e = e.sort_values("h3_index").reset_index(drop=True)

# alocação: n por estrato e, dentro dele, proporcional aos quartis de % pretos e pardos (maiores restos)
aloc = []
for s, g in e.groupby("estrato"):
    n = min(N_POR_ESTRATO, len(g))
    q = pd.qcut(g.pct_preta_parda.rank(method="first"), min(4, len(g)), labels=False)
    e.loc[g.index, "sub_raca"] = q.to_numpy()
    cnt = q.value_counts().sort_index()
    quota = cnt / cnt.sum() * n
    base = np.floor(quota).astype(int)
    resto = (quota - base).sort_values(ascending=False)
    base[resto.index[: n - base.sum()]] += 1
    for k, v in base.items():
        aloc.append((s, int(k), int(v)))
aloc = pd.DataFrame(aloc, columns=["estrato", "sub_raca", "n"])

# seleção por dispersão: percorre as cotas em rodadas, sempre escolhendo a célula da cota mais distante
# de todas as já escolhidas (primeira escolha de cada cota: mais distante do centróide das já escolhidas)
X = e[["x", "y"]].to_numpy()
dmin = np.full(len(e), np.inf)
sel = np.zeros(len(e), bool)
falta = {(r.estrato, r.sub_raca): r.n for r in aloc.itertuples()}
grupos = {k: np.flatnonzero((e.estrato == k[0]).to_numpy() & (e.sub_raca == k[1]).to_numpy()) for k in falta}
ordem = []
while any(v > 0 for v in falta.values()):
    for k in sorted(falta):
        if falta[k] == 0:
            continue
        idx = grupos[k][~sel[grupos[k]]]
        if not sel.any():
            score = -np.hypot(X[idx, 0] - X[:, 0].mean(), X[idx, 1] - X[:, 1].mean())  # 1ª: mais central
        else:
            score = dmin[idx]
        i = idx[np.argmax(score)]  # argmax devolve o primeiro em empate = menor H3 (ordem do DataFrame)
        sel[i] = True
        ordem.append(i)
        dmin = np.minimum(dmin, np.hypot(X[:, 0] - X[i, 0], X[:, 1] - X[i, 1]))
        falta[k] -= 1

a = e.iloc[ordem].copy()
a.insert(0, "ordem_selecao", np.arange(1, len(a) + 1))
a.insert(0, "id", [f"O{i:04d}" for i in range(1, len(a) + 1)])
N_estr = e.groupby("estrato").size().rename("celulas_elegiveis")
P_estr = e.groupby("estrato").pop_estimada.sum().rename("pop_elegivel")
n_estr = a.groupby("estrato").size().rename("selecionadas")
est = pd.concat([N_estr, P_estr, n_estr], axis=1).reset_index()
est["peso_celula"] = est.celulas_elegiveis / est.selecionadas
est["censo_estrato"] = est.selecionadas == est.celulas_elegiveis
a = a.merge(est[["estrato", "peso_celula"]], on="estrato")
dviz = np.array([np.sort(np.hypot(*(a[["x", "y"]].to_numpy() - p).T))[1] for p in a[["x", "y"]].to_numpy()])
a["dist_vizinha_amostra_m"] = dviz.round(1)
cols = ["id", "ordem_selecao", "h3_index", "lat", "lon", "estrato", "faixa_renda", "faixa_tp", "faixa_doca", "sub_raca",
        "peso_celula", "pop_estimada", "dens_pop_km2", "renda_media_resp", "pct_preta_parda", "pct_branca",
        "pop_15_19", "pop_20_24", "caminhada_altacap_min", "i01_integrado_norm", "i01_altacap_norm",
        "dist_bss_rede_m", "conector_origem_m", "CD_BAIRRO", "NM_BAIRRO", "id_v2", "painel_v2", "dist_vizinha_amostra_m"]
a = a[cols].sort_values("id")

a.to_sql("amostra_origens", db, index=False)
est.to_sql("amostra_estratos", db, index=False)
db.execute("create unique index ix_amostra on amostra_origens(id)")
db.execute("""create view pares_planejados_amostra as
  select o.id as origem, d.id as destino, s.sentido from amostra_origens o cross join destinos d
  cross join (select 'ida' as sentido union all select 'volta') s""")
meta = {"amostra_2026_11_25": {
    "criado_em": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "script": "scripts/04_amostra_estratificada.py",
    "n_por_estrato": N_POR_ESTRATO, "pop_min": POP_MIN, "cortes_renda_tercis": cortes_renda,
    "faixas_caminhada_altacap_min": [10, 20], "faixas_doca_m": [600, 1500],
    "implicita": "quartis de % pretos e pardos no estrato, alocação proporcional por maiores restos",
    "dispersao": "máxima distância mínima às já escolhidas (EPSG:31983), rodadas entre cotas, empate pelo H3",
    "exclusao": exclusao}}
db.execute("insert into metadados values (?,?)", ("amostra_2026_11_25", json.dumps(meta["amostra_2026_11_25"], ensure_ascii=False)))
db.commit()
n_pares = db.execute("select count(*) from pares_planejados_amostra").fetchone()[0]
db.close()

poly = [Polygon([(lng, lat) for lat, lng in h3.cell_to_boundary(c)]) for c in a.h3_index]
gpd.GeoDataFrame(a, geometry=poly, crs=4326).to_crs(31983).to_file(OUT / "rio_consolidado.gpkg", layer="amostra_origens", driver="GPKG")
a.to_csv(OUT / "amostra_origens_2026-11-25.csv", index=False, encoding="utf-8")

aud = {"exclusao": exclusao, "cortes_renda": cortes_renda, "origens": len(a), "estratos": len(est),
       "estratos_censo": int(est.censo_estrato.sum()), "pares_direcionais": n_pares,
       "por_faixa": {c: a[c].value_counts().sort_index().to_dict() for c in ["faixa_renda", "faixa_tp", "faixa_doca"]},
       "pct_preta_parda_mediana_amostra": round(float(a.pct_preta_parda.median()), 3),
       "pct_preta_parda_mediana_elegiveis": round(float(e.pct_preta_parda.median()), 3),
       "dist_vizinha_m_min_mediana": [float(a.dist_vizinha_amostra_m.min()), float(a.dist_vizinha_amostra_m.median())],
       "sobreposicao_painel_v2": int(a.id_v2.notna().sum()),
       "bairros": int(a.NM_BAIRRO.nunique())}
(OUT / "auditoria_amostra_2026-11-25.json").write_text(json.dumps(aud, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(aud, ensure_ascii=False, indent=1))
print(est.to_string())
