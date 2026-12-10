"""Extrai do OSM local (banco_analitico/oferta_novembro_2026/rede_integrada/rio.osm.pbf) as camadas do mapa-base dos mapas do artigo.

Saida: basemap/basemap_osm.gpkg (EPSG:31983), camadas: vias, agua, verde, edificios, ferrovia, costa.
Nao baixa nada: tudo vem do extrato OSM ja usado no roteamento. Uso: python basemap_osm.py
"""
import os, sys, time
import geopandas as gpd
import pyogrio

RAIZ = (__import__("os").environ.get("RIO_ROOT") or str(__import__("pathlib").Path(__file__).resolve().parents[4])) + "/"
PBF = RAIZ + "outputs/rio_proposta/banco_analitico/oferta_novembro_2026/rede_integrada/rio.osm.pbf"  # 04/12: mesmo arquivo (hash igual) do work/rio_piloto
SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "basemap")
os.makedirs(SAIDA, exist_ok=True)
GPKG = os.path.join(SAIDA, "basemap_osm.gpkg")
CRS = "EPSG:31983"
t0 = time.time()


def grava(gdf, nome):
    gdf = gdf.to_crs(CRS)
    gdf.to_file(GPKG, layer=nome, driver="GPKG")
    print(f"{nome}: {len(gdf)} feicoes ({time.time() - t0:.0f}s)", flush=True)


if os.path.exists(GPKG):
    os.remove(GPKG)

# linhas: vias, ferrovia, costa, rios
L = gpd.read_file(PBF, layer="lines", engine="pyogrio", use_arrow=False)
print("lines lidas:", len(L), list(L.columns)[:20], flush=True)
vias = L[L["highway"].notna() & ~L["highway"].isin(["footway", "steps", "path", "cycleway", "pedestrian", "corridor", "bridleway", "proposed", "construction", "elevator", "platform"])][["highway", "name", "geometry"]]
grava(vias, "vias")
cic = L[L["highway"].isin(["cycleway"])][["highway", "geometry"]]
grava(cic, "ciclovias")
oh = L["other_tags"].fillna("") if "other_tags" in L.columns else None
fer = L[(oh.str.contains('"railway"=>"(rail|subway|light_rail)"')) | (L.get("railway", None).isin(["rail", "subway", "light_rail"]) if "railway" in L.columns else False)] if oh is not None else L.iloc[0:0]
grava(fer[["geometry"]], "ferrovia")
costa = L[oh.str.contains('"natural"=>"coastline"')]
grava(costa[["geometry"]], "costa")
del L

# poligonos: agua, verde, edificios
M = gpd.read_file(PBF, layer="multipolygons", engine="pyogrio", use_arrow=False)
print("multipolygons lidos:", len(M), list(M.columns), flush=True)
oh = M["other_tags"].fillna("")
agua = M[(M["natural"] == "water") | oh.str.contains('"water"=>') | oh.str.contains('"waterway"=>"riverbank"') | (oh.str.contains('"natural"=>"bay"'))]
grava(agua[["geometry"]], "agua")
verde = M[M["landuse"].isin(["forest", "grass", "meadow", "recreation_ground", "village_green", "cemetery"]) | M["natural"].isin(["wood", "scrub", "grassland", "wetland"]) | oh.str.contains('"leisure"=>"(park|garden|nature_reserve|pitch)"') | oh.str.contains('"boundary"=>"national_park"')]
grava(verde[["geometry"]], "verde")
ed = M[M["building"].notna()][["geometry"]]
grava(ed, "edificios")
print("pronto", GPKG)
