"""Polígono de mar (11/12/2026) a partir da linha de costa do OSM (camada 'costa' de basemap_osm.gpkg, natural=coastline).
O OSM só traz como polígono a água interior (lagoas, rios); o mar e as baías (p. ex. a Enseada de Botafogo) dependem da linha de costa.
Faces do recorte (costa + borda do retângulo) classificadas pela convenção do OSM: a terra fica à esquerda do sentido da costa.
Saída: basemap/mar_osm.wkb (EPSG:31983)."""
from pathlib import Path
import geopandas as gpd
import numpy as np
from shapely.geometry import box, Point
from shapely.ops import linemerge, unary_union, polygonize

D = Path(__file__).resolve().parent
c = gpd.read_file(D / "basemap_osm.gpkg", layer="costa")
x0, y0, x1, y1 = c.total_bounds
B = box(x0 + 1500, y0 + 1500, 699000, 7486000)  # leste/norte: a costa de Niterói termina dentro do recorte do pbf
ml = linemerge(list(c.geometry))
linhas = [l for l in (ml.geoms if hasattr(ml, "geoms") else [ml])]
corte = unary_union([l.intersection(B) for l in linhas] + [B.exterior])
faces = list(polygonize(corte))
segs = []
for l in linhas:
    cs = np.asarray(l.coords)
    for a, b in zip(cs[:-1], cs[1:]):
        if np.hypot(*(b - a)) > 2:
            segs.append((a, b))
mar = []
for f in faces:
    votos = 0
    fb = f.boundary.buffer(0.5)
    for a, b in segs:
        m = (a + b) / 2
        if not fb.contains(Point(m)):
            continue
        dx, dy = (b - a) / np.hypot(*(b - a))
        esq = Point(m[0] - dy * 1.0, m[1] + dx * 1.0)  # 1 m à esquerda = terra
        votos += 1 if f.contains(esq) else -1
    if votos < 0:
        mar.append(f)
M = unary_union(mar)
(D / "mar_osm.wkb").write_bytes(M.wkb)
print("faces", len(faces), "mar", len(mar), "área km2", round(M.area / 1e6, 1), "bounds", [round(v) for v in M.bounds])
