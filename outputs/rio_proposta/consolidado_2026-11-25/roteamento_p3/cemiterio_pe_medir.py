"""Quantas caminhadas de acesso/saída dos C1 escolhidos atravessam o interior de cemitérios (30/11)."""
from pathlib import Path
import json
import geopandas as gpd
import pandas as pd

P3 = Path(__file__).resolve().parent
cem = gpd.read_file(P3 / "auditoria_cemiterios.gpkg", layer="cemiterios").to_crs(31983)
cem["geometry"] = cem.buffer(-15)
cem = cem[~cem.is_empty]
rt = gpd.read_file(P3 / "cemiterio_pe_rotas.gpkg").to_crs(31983)
ped = pd.read_csv(P3 / "cemiterio_pe_pedidos.csv", dtype=str).astype({"n": int}).rename(columns={"a": "from_id", "b": "to_id"})
rt = rt.merge(ped, on=["from_id", "to_id"], how="left")
j = gpd.sjoin(rt, cem[["name", "geometry"]], predicate="intersects")
j["dentro_m"] = [g.intersection(cem.loc[i, "geometry"]).length for g, i in zip(j.geometry, j.index_right)]
j = j[j.dentro_m > 30]
res = {"caminhadas_roteadas": int(len(rt)), "usos_total": int(ped.n.sum()), "caminhadas_pelo_cemiterio": int(j.drop_duplicates(["from_id", "to_id"]).shape[0]),
       "usos_afetados": int(j.drop_duplicates(["from_id", "to_id"]).n.sum()),
       "por_cemiterio": j.groupby(j.name.fillna("(sem nome)")).n.sum().sort_values(ascending=False).to_dict()}
(P3 / "auditoria_cemiterios_pe.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1))
