"""11/12/2026: diagnóstico das caminhadas da Fig. 7 (rev9). Para cada trecho WALK de rua.csv (geometria de detailed_itineraries do r5r na
rede_p3s_com_exec): comprimento, tempo, desvio sobre a reta, parcela a até 5 m de arestas caminháveis do R5 (sem e com regras de acesso),
etiquetas OSM percorridas, distância do ponto (parada, doca, casa, prédio) ao início/fim da geometria (ligação à rede) e reversões de rumo."""
from pathlib import Path
import json, zipfile
import numpy as np, pandas as pd, geopandas as gpd
from shapely import wkt as swkt
from shapely.geometry import Point
from shapely.ops import unary_union

D = Path(__file__).resolve().parent; CONS = D.parents[1]; P3 = CONS / "roteamento_p3"; RIO = CONS.parent
CRS = 31983
z = zipfile.ZipFile(P3 / "rede_p3s_com_exec/rio_integrado_novembro_2026_conectores.zip")
st = pd.read_csv(z.open("stops.txt"), dtype=str).set_index("stop_id")
pts = {}
def add(df, idc, lon, lat):
    g = gpd.GeoSeries(gpd.points_from_xy(df[lon].astype(float), df[lat].astype(float)), index=df[idc] if idc else df.index, crs=4326).to_crs(CRS)
    for k, v in g.items():
        pts.setdefault(str(k), v)
add(st, None, "stop_lon", "stop_lat")
add(pd.read_csv(RIO / "piloto_800x8/docas_20261112_1640.csv").drop_duplicates("id"), "id", "lon", "lat")
add(pd.read_csv(RIO / "banco_analitico/universo_v2/pontos_roteamento.csv"), "id", "lon", "lat")
add(pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv"), "id", "lon", "lat")
nome = {**{k: f"parada {v}" for k, v in st.stop_name.items()}}

rua = pd.read_csv(D / "rua.csv")
rua["g"] = gpd.GeoSeries([swkt.loads(w) for w in rua.wkt], crs=4326).to_crs(CRS).values
E = {k: gpd.read_file(D / "diag_arestas_r5.gpkg", layer=k) for k in ("rede_p3s_com_exec", "rede_p3s_ac_com_exec")}
W = {k: v[v.walk.astype(bool)] for k, v in E.items()}
import os, pyogrio; os.environ["OSM_MAX_TMPFILE_SIZE"] = "4000"  # a camada osm_lines do .gpkg veio truncada (GDAL parou a leitura); relê o pbf inteiro
osm = pyogrio.read_dataframe(P3 / "rede_p3s_com_exec/rio.osm.pbf", layer="lines", columns=["osm_id", "highway", "other_tags"])
osm = osm[osm.highway.notna()].to_crs(CRS); osm = osm.iloc[osm.sindex.query(unary_union(rua.g.values).buffer(50), predicate="intersects")]

def parcela(g, edges, tol=5):
    cand = edges.iloc[edges.sindex.query(g.buffer(tol), predicate="intersects")]
    if not len(cand):
        return 0.0
    u = unary_union(cand.geometry.values).buffer(tol)
    return g.intersection(u).length / g.length if g.length else 1.0

def reversoes(g):
    c = np.asarray(g.coords); d = np.diff(c, axis=0); L = np.hypot(*d.T); d = d[L > 2]
    if len(d) < 2:
        return 0
    a = np.arctan2(d[:, 1], d[:, 0]); da = np.abs((np.diff(a) + np.pi) % (2 * np.pi) - np.pi)
    return int((da > np.deg2rad(150)).sum())

def etiquetas(g):
    cand = osm.iloc[osm.sindex.query(g.buffer(3), predicate="intersects")]
    out = {}
    for _, r in cand.iterrows():
        l = g.intersection(r.geometry.buffer(3)).length
        if l > 5:
            k = r.highway + ("" if pd.isna(r.get("other_tags")) else ("/plataforma" if "platform" in str(r.other_tags) else "") +
                             ("/calçada" if '"sidewalk"' in str(r.other_tags) else "") + ("/travessia" if '"crossing"' in str(r.other_tags) else "") + ("/ponte" if '"bridge"' in str(r.other_tags) else "") + ("/túnel" if '"tunnel"' in str(r.other_tags) else "") +
                             ("/acesso=" + str(r.other_tags).split('"access"=>"')[1].split('"')[0] if '"access"=>' in str(r.other_tags) else ""))
            out[k] = out.get(k, 0) + l
    return {k: round(v) for k, v in sorted(out.items(), key=lambda x: -x[1])}

res = []
for _, r in rua[rua.modo == "WALK"].iterrows():
    g = r.g; pa, pb = pts.get(str(r.a)), pts.get(str(r.b))
    ini, fim = Point(g.coords[0]), Point(g.coords[-1])
    reta = pa.distance(pb) if pa is not None and pb is not None else np.nan
    res.append(dict(caso=r.ex_id, c=r.c, ordem=r.ordem, de=str(r.a), para=str(r.b), min_r5=r.duracao_min, reta_flag=r.reta,
                    comp_m=round(g.length), reta_m=round(reta) if reta == reta else None, desvio=round(g.length / reta, 2) if reta and reta > 0 else None,
                    min_a_4_8kmh=round(g.length / 80, 1), lig_ini_m=round(pa.distance(ini)) if pa is not None else None,
                    lig_fim_m=round(pb.distance(fim)) if pb is not None else None,
                    pct_rede_r5=round(100 * parcela(g, W["rede_p3s_com_exec"])), pct_rede_acesso=round(100 * parcela(g, W["rede_p3s_ac_com_exec"])),
                    reversoes=reversoes(g), osm=etiquetas(g)))
df = pd.DataFrame(res)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 120)
print(df.drop(columns="osm").to_string())
for _, r in df.iterrows():
    print(r.caso, r.c, r.ordem, r.de, "->", r.para, r.osm)
df.to_csv(D / "diag_caminhadas_fig7.csv", index=False)
