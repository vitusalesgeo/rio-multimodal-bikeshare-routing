"""04/12 (victor): parques cercados sem horário no OSM recebem o horário oficial (prefeitura/órgão gestor) como fonte complementar.
Lista os parques/jardins do município do Rio com cerca (barrier=fence na área) ou portão (barrier=gate a até 10 m do contorno),
sem opening_hours, e quantas rotas de bicicleta do C2 e caminhadas do C1 atuais os atravessam (≥ 50 m dentro).
Saída: parques_cercados.csv (a coluna de horário oficial é preenchida em parques_horario_oficial.csv, com a fonte)."""
import os
from pathlib import Path
import geopandas as gpd
import pandas as pd
import pyogrio

os.environ["OSM_MAX_TMPFILE_SIZE"] = "2000"
P3 = Path(__file__).resolve().parent; CONS = P3.parent
PBF = P3 / "rede_p3s_jb_com_exec" / "rio.osm.pbf"
mp = pyogrio.read_dataframe(PBF, layer="multipolygons", columns=["osm_id", "osm_way_id", "name", "leisure", "barrier", "other_tags"]).to_crs(31983)
tg = mp.other_tags.fillna("")
mp = mp[mp.leisure.isin(["park", "garden"]) & ~tg.str.contains('"opening_hours"=>') & (mp.area > 2000)].copy()
rio = gpd.read_file(CONS / "artigo_jtg_2026-12-01" / "basemap" / "zonas_rio.gpkg").to_crs(31983).union_all()
mp = mp[mp.intersects(rio)]
pt = pd.read_csv(P3 / "auditoria_acesso" / "osm_acesso_portoes.csv")
pt = pt[pt.barrier.eq("gate")]
pt = gpd.GeoDataFrame(pt, geometry=gpd.points_from_xy(pt.lon, pt.lat), crs=4326).to_crs(31983)
bd = mp.copy(); bd["geometry"] = mp.boundary.buffer(10)
ng = gpd.sjoin(bd[["geometry"]], pt[["geometry"]], predicate="intersects").groupby(level=0).size()
mp["portoes"] = mp.index.map(ng).fillna(0).astype(int)
mp["cerca"] = mp.barrier.eq("fence")
mp = mp[mp.cerca | (mp.portoes > 0)].copy()
dentro = mp.copy(); dentro["geometry"] = mp.buffer(-15)
dentro = dentro[~dentro.is_empty]


def cruz(rt):
    j = gpd.sjoin(rt.reset_index(names="rid"), dentro[["geometry"]], predicate="intersects")
    j["m"] = [g.intersection(dentro.geometry.loc[i]).length for g, i in zip(j.geometry, j.index_right)]
    return j[j.m > 50].groupby("index_right").rid.nunique()


bk = gpd.read_file(P3 / "rotas_bike_c2.gpkg").to_crs(31983)
pe = gpd.read_file(P3 / "cemiterio_pe_rotas.gpkg").to_crs(31983)
mp["rotas_bike_c2"] = mp.index.map(cruz(bk)).fillna(0).astype(int)
mp["caminhadas_c1"] = mp.index.map(cruz(pe)).fillna(0).astype(int)
mp["id_osm"] = mp.osm_id.fillna(mp.osm_way_id)
mp["tipo_osm"] = mp.osm_id.notna().map({True: "relation", False: "way"})
mp["area_ha"] = (mp.area / 1e4).round(1)
out = mp[["id_osm", "tipo_osm", "name", "leisure", "cerca", "portoes", "area_ha", "rotas_bike_c2", "caminhadas_c1"]].sort_values(["rotas_bike_c2", "caminhadas_c1", "area_ha"], ascending=False)
out.to_csv(P3 / "parques_cercados.csv", index=False)
print(len(out), "parques cercados sem horário;", int(((out.rotas_bike_c2 + out.caminhadas_c1) > 0).sum()), "atravessados por rotas")
print(out.head(30).to_string())
