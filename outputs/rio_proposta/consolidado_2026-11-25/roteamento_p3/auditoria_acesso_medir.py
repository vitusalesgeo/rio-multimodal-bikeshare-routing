"""04/12: quantas caminhadas de acesso/saída dos C1 escolhidos (cemiterio_pe_rotas.gpkg, 4.849 trechos) e quantas rotas de
bicicleta dos C2 (rotas_bike_c2.gpkg) atravessam áreas fechadas candidatas a acesso restrito ou vias com tag de acesso
restrito no OSM (auditoria_acesso/osm_acesso_*.csv, gerados por java_osm/ListarAcesso.java)."""
from pathlib import Path
import json
import geopandas as gpd
import pandas as pd
from shapely.geometry import LineString, Polygon


def _geo(s):
    # o ListarAcesso.java separa todos os números por espaço; reagrupa em pares lon lat
    tipo = s.split("(")[0]; v = [float(x) for x in s[s.rfind("(") + 1:s.find(")")].split()]
    xy = list(zip(v[0::2], v[1::2]))
    if tipo.startswith("POLYGON"):
        return Polygon(xy) if len(xy) >= 4 else None
    return LineString(xy) if len(xy) >= 2 else None

P3 = Path(__file__).resolve().parent; A = P3 / "auditoria_acesso"
ar = pd.read_csv(A / "osm_acesso_areas.csv")
ar = gpd.GeoDataFrame(ar, geometry=ar.wkt.map(_geo), crs=4326).to_crs(31983).drop(columns="wkt")
ar["geometry"] = ar.buffer(0).buffer(-15)  # 15 m para dentro: ignora caminhos que só tangenciam o muro
ar = ar[~ar.is_empty & (ar.area > 2000)]
vi = pd.read_csv(A / "osm_acesso_vias.csv")
rest = vi.access.fillna("").str.split("|").str[0].isin(["private", "no", "customers", "destination", "delivery", "residents", "military", "permit"])
vi = vi[rest | vi.opening_hours.notna()]
vi = gpd.GeoDataFrame(vi, geometry=vi.wkt.map(_geo), crs=4326).to_crs(31983).drop(columns="wkt")
print("areas por tipo:", ar.tipo.value_counts().to_dict(), "| vias restritas/horario:", len(vi), vi.access.fillna("(horario)").value_counts().head(8).to_dict())

ped = pd.read_csv(P3 / "cemiterio_pe_pedidos.csv", dtype=str).astype({"n": int}).rename(columns={"a": "from_id", "b": "to_id"})
pe = gpd.read_file(P3 / "cemiterio_pe_rotas.gpkg").to_crs(31983).merge(ped, on=["from_id", "to_id"], how="left")
bk = gpd.read_file(P3 / "rotas_bike_c2.gpkg").to_crs(31983)
print("bike cols:", list(bk.columns)[:12], len(bk))
out = {"caminhadas_C1": int(len(pe)), "usos_caminhada_C1": int(pe.n.sum()), "rotas_bike_C2": int(len(bk))}


def cruzar(rt, nome, peso=None):
    j = gpd.sjoin(rt.reset_index(names="rid"), ar[["tipo", "name", "geometry"]], predicate="intersects")
    j["dentro_m"] = [g.intersection(ar.loc[i, "geometry"]).length for g, i in zip(j.geometry, j.index_right)]
    j = j[j.dentro_m > 50]
    j.drop(columns="geometry").to_csv(A / f"cruzamento_areas_{nome}.csv", index=False)
    r = {"trechos_afetados": int(j.rid.nunique())}
    if peso:
        r["usos_afetados"] = int(j.drop_duplicates("rid")[peso].sum())
    r["por_tipo"] = j.drop_duplicates(["rid", "tipo"]).groupby("tipo").size().sort_values(ascending=False).to_dict()
    r["top_areas"] = j.groupby(j.name.fillna("(sem nome)") + " [" + j.tipo + "]").size().sort_values(ascending=False).head(15).to_dict()
    vb = vi.copy(); vb["geometry"] = vb.buffer(3)
    k = gpd.sjoin(rt.reset_index(names="rid"), vb[["way_id", "highway", "access", "opening_hours", "name", "geometry"]], predicate="intersects")
    k["dentro_m"] = [g.intersection(vb.loc[i, "geometry"]).length for g, i in zip(k.geometry, k.index_right)]
    k = k[k.dentro_m > 30]
    k.drop(columns="geometry").to_csv(A / f"cruzamento_vias_{nome}.csv", index=False)
    r["trechos_em_via_restrita"] = int(k.rid.nunique())
    r["vias_restritas_por_access"] = k.drop_duplicates(["rid", "way_id"]).access.fillna("(horario)").value_counts().to_dict()
    return r


out["caminhada_C1"] = cruzar(pe, "pe_c1", "n")
out["bike_C2"] = cruzar(bk, "bike_c2")
(A / "auditoria_acesso.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=1))
