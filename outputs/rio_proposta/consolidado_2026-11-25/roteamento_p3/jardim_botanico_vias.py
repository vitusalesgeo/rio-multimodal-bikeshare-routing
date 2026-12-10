"""Jardim Botânico fechado (30/11, victor): o parque (OSM 14919209, pago, 08h–17h) não serve de passagem nas viagens modeladas
(idas de madrugada/manhã cedo, voltas após 16h40). Lista as vias do OSM que entram no interior do parque (contorno recuado 15 m, para
não pegar as ruas e calçadas do entorno) → jardim_botanico_vias.csv, usado por RemoverVias.java para gerar a rede rede_p3s_jb_com_exec.
Também lista as residências da amostra a até 1,5 km do parque (jardim_botanico_origens.csv)."""
import os
from pathlib import Path
import geopandas as gpd
import pandas as pd
import pyogrio

os.environ["OSM_MAX_TMPFILE_SIZE"] = "2000"
P3 = Path(__file__).resolve().parent
pbf = P3 / "rede_p3s_com_exec/rio.osm.pbf"
mp = pyogrio.read_dataframe(pbf, layer="multipolygons", columns=["osm_id", "name"])
park = mp[mp.osm_id == "14919209"].to_crs(31983).geometry.iloc[0]
ln = pyogrio.read_dataframe(pbf, layer="lines", columns=["osm_id", "name", "highway", "other_tags"]).to_crs(31983)
ln = ln[ln.highway.notna() & ln.intersects(park.buffer(-15))]
ln["m_dentro"] = ln.intersection(park).length.round()
ln["m_total"] = ln.length.round()
ln[["osm_id", "name", "highway", "m_dentro", "m_total"]].to_csv(P3 / "jardim_botanico_vias.csv", index=False)
print(len(ln), ln.highway.value_counts().to_dict())
print(ln[ln.m_total - ln.m_dentro > 30][["osm_id", "name", "highway", "m_dentro", "m_total"]].to_string())
amo = pd.read_csv(P3.parent / "amostra_cenarios_cnefe_2026-11-25.csv")
a = gpd.GeoDataFrame(amo, geometry=gpd.points_from_xy(amo.lon, amo.lat), crs=4326).to_crs(31983)
a["dist_m"] = a.distance(park).round()
a[a.dist_m <= 1500][["id", "NM_BAIRRO", "faixa_renda", "cenario", "dist_m"]].sort_values("dist_m").to_csv(P3 / "jardim_botanico_origens.csv", index=False)
print("origens ≤ 1,5 km:", int((a.dist_m <= 1500).sum()))
