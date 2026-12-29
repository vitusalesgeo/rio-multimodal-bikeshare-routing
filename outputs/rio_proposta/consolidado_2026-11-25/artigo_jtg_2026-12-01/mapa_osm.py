"""Mapa-base local (OSM do projeto) em tons suaves, para os mapas do artigo. Requer basemap/basemap_osm.gpkg (basemap_osm.py).
draw_base(ax, (x0,y0,x1,y1), nivel): nivel 'cidade' (so vias principais), 'bairro' (vias + verde + agua) ou 'rua' (com edificios)."""
from pathlib import Path
import geopandas as gpd
import numpy as np
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MPath
from shapely.geometry import box, Polygon, MultiPolygon
from shapely.ops import unary_union, polygonize

GPKG = Path(__file__).resolve().parent / "basemap" / "basemap_osm.gpkg"
LAND, SEA, WATER, GREEN, BLD = "#f4f0e8", "#cfe2ee", "#cfe2ee", "#dbe9d0", "#e6e0d6"
ROAD_MAIN, ROAD_MID, ROAD_MIN, CASE = "#ffffff", "#ffffff", "#ffffff", "#d8d2c6"
MAIN = {"motorway", "trunk", "motorway_link", "trunk_link", "primary", "primary_link"}
MID = {"secondary", "secondary_link", "tertiary", "tertiary_link"}
_cache = {}


def _camada(nome, bbox):
    return gpd.read_file(GPKG, layer=nome, bbox=bbox)


def _patches(ax, geoms, fc, zorder, ec="none", lw=0, alpha=1.0, rasterized=True):
    paths = []
    for g in geoms:
        for p in (g.geoms if hasattr(g, "geoms") else [g]):
            if p.is_empty or p.geom_type != "Polygon":
                continue
            v = list(p.exterior.coords); codes = [MPath.MOVETO] + [MPath.LINETO] * (len(v) - 1)
            for r in p.interiors:
                w = list(r.coords); v += w; codes += [MPath.MOVETO] + [MPath.LINETO] * (len(w) - 1)
            paths.append(PathPatch(MPath(v, codes)))
    if paths:
        pc = PatchCollection(paths, facecolor=fc, edgecolor=ec, linewidth=lw, alpha=alpha, zorder=zorder, rasterized=rasterized)
        ax.add_collection(pc)


def _lines(ax, gdf, color, lw, zorder, rasterized=True):
    segs = []
    for g in gdf.geometry:
        for p in (g.geoms if hasattr(g, "geoms") else [g]):
            if not p.is_empty:
                segs.append(np.asarray(p.coords)[:, :2])
    if segs:
        ax.add_collection(LineCollection(segs, colors=color, linewidths=lw, zorder=zorder, capstyle="round", rasterized=rasterized))


def draw_base(ax, bounds, nivel="bairro", escala=1.0):
    x0, y0, x1, y1 = bounds
    bb = (x0, y0, x1, y1)
    ax.set_facecolor(SEA if nivel == "cidade" else LAND)
    if nivel == "cidade":
        # terra = tudo que nao e mar: usamos o fundo de terra desenhado como poligono da malha viaria (envoltoria suave)
        if "terra" not in _cache:
            pk = GPKG.parent / "terra_cidade.wkb"
            if pk.exists():
                from shapely import wkb
                _cache["terra"] = wkb.loads(pk.read_bytes())
            else:
                v = _camada("vias", None)
                _cache["terra"] = unary_union([g.buffer(900) for g in v.geometry.simplify(200)]).buffer(-300).simplify(60)
                pk.write_bytes(_cache["terra"].wkb)
        _patches(ax, [_cache["terra"].intersection(box(*bb))], LAND, 0.5, rasterized=False)
    # 11/12/2026: mar e baías (Enseada de Botafogo, Baía de Guanabara) a partir da linha de costa do OSM (basemap/mar_osm.py);
    # antes, no nível 'cidade' a terra era um envoltório das vias que cobria a enseada, e nos demais níveis o mar ficava com a cor da terra
    if "mar" not in _cache:
        pm = GPKG.parent / "mar_osm.wkb"
        from shapely import wkb as _wkb
        _cache["mar"] = _wkb.loads(pm.read_bytes()) if pm.exists() else None
    if _cache["mar"] is not None:
        _patches(ax, [_cache["mar"].intersection(box(*bb))], SEA, 0.9, rasterized=False)
    ag = _camada("agua", bb)
    if len(ag):
        _patches(ax, ag.geometry, WATER, 1)
    vd = _camada("verde", bb)
    if len(vd):
        _patches(ax, vd.geometry, GREEN, 1.1)
    if nivel == "rua":
        ed = _camada("edificios", bb)
        if len(ed):
            _patches(ax, ed.geometry, BLD, 1.3)
    v = _camada("vias", bb)
    main = v[v.highway.isin(MAIN)]; mid = v[v.highway.isin(MID)]; minr = v[~v.highway.isin(MAIN | MID)]
    if nivel == "cidade":
        _lines(ax, main, CASE, 1.7 * escala, 2); _lines(ax, main, ROAD_MAIN, 1.0 * escala, 2.1)
        _lines(ax, mid, CASE, 0.9 * escala, 2); _lines(ax, mid, ROAD_MID, 0.5 * escala, 2.1)
    else:
        w = 1.0 if nivel == "rua" else 0.7
        _lines(ax, minr, CASE, 1.5 * w * escala, 2); _lines(ax, minr, ROAD_MIN, 0.9 * w * escala, 2.1)
        _lines(ax, mid, CASE, 2.4 * w * escala, 2.2); _lines(ax, mid, ROAD_MID, 1.5 * w * escala, 2.3)
        _lines(ax, main, CASE, 3.4 * w * escala, 2.4); _lines(ax, main, ROAD_MAIN, 2.2 * w * escala, 2.5)
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
