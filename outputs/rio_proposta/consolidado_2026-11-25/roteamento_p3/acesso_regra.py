"""04/12 (victor aprovou): regra geral de acesso a pé e de bicicleta, aplicada sobre a rede com o Jardim Botânico fechado
(rede_p3s_jb_com_exec/rio.osm.pbf). Só usa atributos do OSM, para ser replicável:

R1. Vias com access=no|private|permit|military (primeiro valor) ficam fechadas a pé quando foot não libera (yes|designated|
    permissive|official) e fechadas à bicicleta quando bicycle não libera. foot/bicycle = no|private|permit também fecham o modo.
R2. Áreas fechadas por natureza (landuse=military/military=*, amenity=hospital|prison|grave_yard|university|college|school,
    landuse=cemetery; universidades só com access restrito: campi abertos de dia, como PUC e UFRJ) e parques/jardins/áreas protegidas com access restrito, fee=yes ou horário (opening_hours) que não cobre
    as viagens modeladas (06:00–08:00 e 16:40–19:00): os caminhos internos (que não são ruas públicas) ficam fechados aos dois modos.
Exceções (as mesmas para R1 e R2): a via ou a área a até 150 m de uma residência da amostra ou de um prédio de destino continua
aberta, porque ali ela serve de acesso no começo ou no fim da viagem (como o R5 já trata access=private).
Ruas públicas (residential, unclassified, tertiary, secondary, primary, trunk, motorway, living_street e ligações) sem tag de acesso
continuam abertas dentro das áreas (ex.: a Rua Marquês de Sapucaí no Sambódromo).
Saídas: acesso_foot_no.txt, acesso_bike_no.txt (um osm_id por linha), acesso_regra_vias.csv, acesso_regra_areas.csv,
acesso_regra_resumo.json.
04/12 (victor: horário oficial como fonte complementar quando o OSM não tem): parque municipal (IPP:TUTELA1=MUNICIPAL) cercado
(barrier=fence ou portão a até 10 m do contorno) e sem opening_hours recebe o horário dos parques municipais, 06:00–17:00
(Resolução Smac, Prefeitura do Rio, 08/01/2021). O horário é avaliado por sentido: P3_SENTIDO=ida usa a janela 06:00–08:00 e
P3_SENTIDO=volta a janela 16:40–19:00 (uma rede para cada sentido); as saídas recebem o sufixo _ida / _volta."""
import json, os, re
from pathlib import Path
import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio

os.environ["OSM_MAX_TMPFILE_SIZE"] = "2000"
P3 = Path(__file__).resolve().parent
CONS = P3.parent
ROOT = CONS.parents[2]
PBF = P3 / "rede_p3s_jb_com_exec" / "rio.osm.pbf"
SENT = os.environ.get("P3_SENTIDO", "ida"); assert SENT in ("ida", "volta")
JAN = (360, 480) if SENT == "ida" else (1000, 1140)
SX = "_" + SENT
CRS = 31983

def tag(s, k):
    return s.fillna("").str.extract(r'"' + k + r'"=>"([^"]*)"')[0].fillna("")

LIBERA = {"yes", "designated", "permissive", "official"}
RESTRITO = {"no", "private", "permit", "military"}
PUBLICAS = {"residential", "unclassified", "tertiary", "secondary", "primary", "trunk", "motorway", "living_street",
            "tertiary_link", "secondary_link", "primary_link", "trunk_link", "motorway_link"}

# pontos que precisam continuar acessíveis
amo = pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv")
dest = pd.read_csv(ROOT / "outputs/rio_proposta/banco_analitico/universo_v2/pontos_roteamento.csv", encoding="utf-8")
pts = pd.concat([amo[["id", "lat", "lon"]], dest[["id", "lat", "lon"]]])
pts = gpd.GeoDataFrame(pts, geometry=gpd.points_from_xy(pts.lon, pts.lat), crs=4326).to_crs(CRS)
perto = pts.buffer(150).union_all()

ln = pyogrio.read_dataframe(PBF, layer="lines", columns=["osm_id", "name", "highway", "other_tags"])
ln = ln[ln.highway.notna()].to_crs(CRS).reset_index(drop=True)
tg = ln.other_tags
acc = tag(tg, "access").str.split(";").str[0]
foot = tag(tg, "foot").str.split(";").str[0]
bic = tag(tg, "bicycle").str.split(";").str[0]
excecao = ln.intersects(perto)

# R1
r1_foot = (acc.isin(RESTRITO) & ~foot.isin(LIBERA)) | foot.isin({"no", "private", "permit"})
r1_bike = (acc.isin(RESTRITO) & ~bic.isin(LIBERA)) | bic.isin({"no", "private", "permit"})
# vias já fechadas por foot=no/bicycle=no não mudam nada no R5; marca só para o resumo
ja_foot = foot.eq("no") | (acc.eq("no") & ~foot.isin(LIBERA))
ja_bike = bic.eq("no") | (acc.eq("no") & ~bic.isin(LIBERA))
# exceção de R1 por conectividade: uma residência dentro de um condomínio precisa de todo o trecho privado até o portão.
# Mantém o componente inteiro de vias restritas (ligadas entre si) que toca o raio de 150 m de um ponto da amostra.
from shapely.strtree import STRtree
idx_r1 = np.flatnonzero(((r1_foot | r1_bike) & acc.isin(RESTRITO)).values)  # só vias de acesso restrito (não as expressas com foot=no)
geo_r1 = ln.geometry.values[idx_r1]
pai = np.arange(len(idx_r1))
def _raiz(i):
    while pai[i] != i:
        pai[i] = pai[pai[i]]; i = pai[i]
    return i
a_, b_ = STRtree(geo_r1).query(geo_r1, predicate="intersects")
for i, k in zip(a_, b_):
    ri, rk = _raiz(i), _raiz(k)
    if ri != rk:
        pai[ri] = rk
comp = np.array([_raiz(i) for i in range(len(idx_r1))])
toca = excecao.values[idx_r1]
comp_ok = set(comp[toca])
exc_r1 = pd.Series(False, index=ln.index)
exc_r1.iloc[idx_r1[np.isin(comp, list(comp_ok))]] = True
excecao = excecao | exc_r1

# R2: áreas
mp = pyogrio.read_dataframe(PBF, layer="multipolygons",
                            columns=["osm_id", "osm_way_id", "name", "amenity", "landuse", "leisure", "boundary", "military", "barrier", "other_tags"])
mp = mp.to_crs(CRS)
mtg = mp.other_tags
m_acc = tag(mtg, "access").str.split(";").str[0]
m_fee = tag(mtg, "fee")
m_oh = tag(mtg, "opening_hours")


def cobre(oh):
    """True se o horário cobre a janela do sentido; None se não há horário; False se não cobre ou não dá para ler."""
    s = oh.strip()
    if not s:
        return None
    if "24/7" in s:
        return True
    rr = [(int(a) * 60 + int(b), int(c) * 60 + int(d)) for a, b, c, d in re.findall(r"(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})", s)]
    if not rr:
        return False
    return any(a <= JAN[0] and b >= JAN[1] for a, b in rr)


tipo = pd.Series("", index=mp.index)
tipo[mp.landuse.eq("military") | mp.military.notna()] = "militar"
tipo[(tipo == "") & (mp.amenity.isin(["hospital"]) | tag(mtg, "healthcare").eq("hospital"))] = "hospital"
tipo[(tipo == "") & mp.amenity.isin(["prison"])] = "prisao"
tipo[(tipo == "") & (mp.amenity.eq("grave_yard") | mp.landuse.eq("cemetery"))] = "cemiterio"
tipo[(tipo == "") & (mp.amenity.isin(["college", "school"]) | (mp.amenity.eq("university") & m_acc.isin(RESTRITO | {"customers"})))] = "ensino"  # campi universitários são abertos de dia (victor, 04/12), salvo acesso restrito
parque = (tipo == "") & (mp.leisure.isin(["park", "garden", "nature_reserve"]) | mp.boundary.eq("protected_area"))
# horário oficial dos parques municipais cercados sem horário no OSM
_pt = pd.read_csv(P3 / "auditoria_acesso" / "osm_acesso_portoes.csv"); _pt = _pt[_pt.barrier.eq("gate")]
_pt = gpd.GeoDataFrame(_pt, geometry=gpd.points_from_xy(_pt.lon, _pt.lat), crs=4326).to_crs(CRS)
_bd = gpd.GeoDataFrame(geometry=mp[parque].boundary.buffer(10), crs=CRS)
_ng = gpd.sjoin(_bd, _pt[["geometry"]], predicate="intersects").groupby(level=0).size()
# cercado = a área tem barrier=fence|wall ou ao menos metade do contorno coincide (5 m) com cercas/muros mapeados, e tem portão
_br = pyogrio.read_dataframe(PBF, layer="lines", columns=["barrier"]); _br = _br[_br.barrier.isin(["fence", "wall"])].to_crs(CRS)
_brU = _br.buffer(5).union_all()
_cont = mp[parque].boundary
_frac = _cont.intersection(_brU).length / _cont.length
cercado = parque & (mp.barrier.isin(["fence", "wall"]) | mp.index.isin(_frac[_frac >= 0.5].index)) & mp.index.isin(_ng.index)
municipal_sem_h = cercado & tag(mtg, "IPP:TUTELA1").eq("MUNICIPAL") & m_oh.eq("")
m_oh = m_oh.mask(municipal_sem_h, "06:00-17:00")
HOR_OFICIAL = sorted(set(mp.name[municipal_sem_h].dropna()))
cob = m_oh.map(cobre)
park_fechado = parque & (m_acc.isin(RESTRITO | {"customers"}) | m_fee.eq("yes") | cob.eq(False))
tipo[park_fechado] = "parque_restrito"
ar = mp[tipo != ""].assign(tipo=tipo[tipo != ""], access=m_acc[tipo != ""], fee=m_fee[tipo != ""], opening_hours=m_oh[tipo != ""])
ar = ar[ar.area > 2000].copy()
ar["perto_ponto"] = ar.intersects(pts.buffer(30).union_all())  # área que contém residência ou prédio da amostra fica aberta
ar_ok = ar[~ar.perto_ponto].copy()
ar_ok["geometry"] = ar_ok.buffer(-15)
ar_ok = ar_ok[~ar_ok.is_empty]

cand = ln[~ln.highway.isin(PUBLICAS) | acc.isin(RESTRITO)]
j = gpd.sjoin(cand[["geometry"]].reset_index(names="li"), ar_ok[["tipo", "name", "geometry"]].reset_index(names="ai"), predicate="intersects")
j["dentro"] = [ln.geometry[l].intersection(ar_ok.geometry[a]).length for l, a in zip(j.li, j.ai)]
j["total"] = ln.length.values[j.li]
j = j[(j.dentro >= 30) & ((j.dentro / j.total >= 0.5) | (j.dentro >= 150))]
r2 = pd.Series(False, index=ln.index); r2[j.li.unique()] = True

fecha_foot = (r1_foot & ~excecao) | r2
fecha_bike = (r1_bike & ~excecao) | r2
(P3 / f"acesso_foot_no{SX}.txt").write_text("\n".join(ln.osm_id[fecha_foot].astype(str)) + "\n", encoding="utf-8")
(P3 / f"acesso_bike_no{SX}.txt").write_text("\n".join(ln.osm_id[fecha_bike].astype(str)) + "\n", encoding="utf-8")
vv = ln.assign(access=acc, foot=foot, bicycle=bic, r1_foot=r1_foot, r1_bike=r1_bike, r2=r2, excecao=excecao,
               fecha_foot=fecha_foot, fecha_bike=fecha_bike, ja_foot=ja_foot, ja_bike=ja_bike, km=ln.length / 1000)
vv = vv[vv.r1_foot | vv.r1_bike | vv.r2]
vv.drop(columns=["geometry", "other_tags"]).to_csv(P3 / f"acesso_regra_vias{SX}.csv", index=False)
area_vias = j.groupby("ai").li.nunique()
ar.assign(vias_fechadas=ar.index.map(area_vias).fillna(0).astype(int)).drop(columns=["geometry", "other_tags"]).to_csv(P3 / f"acesso_regra_areas{SX}.csv", index=False)

res = {"sentido": SENT, "parques_municipais_com_horario_oficial": HOR_OFICIAL,
    "vias_fechadas_a_pe": int(fecha_foot.sum()), "km_a_pe": round(float(ln.length[fecha_foot].sum() / 1000), 1),
    "vias_fechadas_bike": int(fecha_bike.sum()), "km_bike": round(float(ln.length[fecha_bike].sum() / 1000), 1),
    "novas_a_pe (não eram foot=no/access=no)": int((fecha_foot & ~ja_foot).sum()),
    "novas_bike": int((fecha_bike & ~ja_bike).sum()),
    "r1_a_pe": int((r1_foot & ~excecao).sum()), "r1_bike": int((r1_bike & ~excecao).sum()), "r2_vias": int((r2 & ~excecao).sum()),
    "excecao_perto_de_pontos (vias de R1/R2 mantidas)": int(((r1_foot | r1_bike | r2) & excecao).sum()),
    "areas_candidatas": ar.tipo.value_counts().to_dict(),
    "areas_mantidas_por_ponto": ar[ar.perto_ponto].tipo.value_counts().to_dict(),
    "areas_com_vias_fechadas": ar_ok.loc[area_vias.index].tipo.value_counts().to_dict(),
    "parques_horario_ilegivel_ou_fora": sorted(set(ar[(ar.tipo == "parque_restrito")].name.dropna()))[:60],
    "top_areas": ar_ok.loc[area_vias.index].assign(n=area_vias.values).sort_values("n", ascending=False).head(25)
                     .apply(lambda r: f"{r['name']} [{r.tipo}] {r.n}", axis=1).tolist(),
}
(P3 / f"acesso_regra_resumo{SX}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1))
