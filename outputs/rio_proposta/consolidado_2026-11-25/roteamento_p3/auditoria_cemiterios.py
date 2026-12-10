"""Auditoria (30/11): vias da rede (OSM da rede_p3s_com_exec) dentro de cemitérios e outras áreas de acesso restrito, e quantas rotas
de bike dos C2 (rotas_bike_c2_basico.gpkg) e trechos de rua dos exemplos passam por elas. Saída: auditoria_cemiterios.json/.gpkg."""
from pathlib import Path
import json

import geopandas as gpd
import pandas as pd
import pyogrio

P3 = Path(__file__).resolve().parent
pbf = P3 / "rede_p3s_com_exec/rio.osm.pbf"
mp = pyogrio.read_dataframe(pbf, layer="multipolygons", columns=["osm_id", "osm_way_id", "name", "landuse", "amenity", "other_tags"])
cem = mp[(mp.landuse == "cemetery") | (mp.amenity == "grave_yard")].to_crs(31983)
cem = cem[cem.area > 5000]
ln = pyogrio.read_dataframe(pbf, layer="lines", columns=["osm_id", "name", "highway", "other_tags"])
ln = ln[ln.highway.notna()].to_crs(31983)
ln["access"] = ln.other_tags.fillna("").str.extract(r'"access"=>"([^"]+)"')[0]
dentro = gpd.sjoin(ln, cem[["name", "geometry"]].rename(columns={"name": "cemiterio"}), predicate="within", how="inner")
res = {"cemiterios": int(len(cem)), "vias_dentro": int(len(dentro)), "km_vias_dentro": round(float(dentro.length.sum() / 1000), 1),
       "por_highway": dentro.highway.value_counts().to_dict(), "por_access": dentro.access.fillna("(sem tag)").value_counts().to_dict(),
       "cemiterios_com_mais_vias": dentro.cemiterio.fillna("(sem nome)").value_counts().head(10).to_dict()}
rt = gpd.read_file(P3 / "rotas_bike_c2_basico.gpkg").to_crs(31983)
interior = cem.buffer(-15)  # interior (afasta as calçadas do contorno)
cruza = gpd.sjoin(rt, gpd.GeoDataFrame(geometry=interior, crs=31983), predicate="intersects", how="inner")
pares = pd.read_csv(P3 / "bike_pares_basico.csv").rename(columns={"ret": "from_id", "dev": "to_id"})
cz = cruza.drop_duplicates(["from_id", "to_id"]).merge(pares, on=["from_id", "to_id"])
res["rotas_bike_c2_pelo_interior"] = int(len(cz)); res["usos_dessas_rotas_nos_c2"] = int(cz.n_usos.sum()); res["usos_total"] = int(pares.n_usos.sum())
res["pares_docas"] = cz[["from_id", "to_id", "n_usos"]].sort_values("n_usos", ascending=False).head(15).values.tolist()
(P3 / "auditoria_cemiterios.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
cem.to_file(P3 / "auditoria_cemiterios.gpkg", layer="cemiterios", driver="GPKG"); dentro.to_file(P3 / "auditoria_cemiterios.gpkg", layer="vias_dentro", driver="GPKG")
print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
