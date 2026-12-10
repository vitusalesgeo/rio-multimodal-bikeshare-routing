"""Figuras do artigo JTG (01/12/2026), em inglês, para impressão: PNG 300 dpi + PDF vetorial em figuras/.
Fig. 1 área de estudo; Fig. 2 regra A/B/C; Fig. 3 distribuição do ganho confirmado; Fig. 4 linhas do tempo dos casos
(mecanismos); Fig. 5 robustez; Fig. 6 cobertura de docas e ganho por residência; Fig. 7 comprometimento de renda.
Paleta: instância de referência da skill dataviz (modo claro): categóricas na ordem fixa, sequencial azul."""
from pathlib import Path
import json
import sqlite3
import zipfile

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import matplotlib.collections
from matplotlib.patches import FancyBboxPatch, Patch
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd
from shapely.geometry import LineString
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mapa_osm import draw_base

D = Path(__file__).resolve().parent; OUT = D / "figuras"; OUT.mkdir(exist_ok=True)
CONS = D.parent; P3 = CONS / "roteamento_p3"; ROOT = CONS.parent
BLUE, ORANGE, AQUA, VIOLET = "#2a78d6", "#eb6834", "#1baf7a", "#6250d6"
SEQ = ["#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b"]
INK, INK2, MUTED, GRID, BASE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"], "font.size": 9,
                     "axes.edgecolor": BASE, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": "white", "axes.facecolor": "white",
                     "axes.unicode_minus": True})
db = sqlite3.connect(f"file:{(CONS / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
CRS = 31983


def save(fig, name):
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("ok", name)


def mapa_base(ax, bounds):
    x0, y0, x1, y1 = bounds
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
    ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.plot([x1 - 11000, x1 - 1000], [y0 + 1500] * 2, color=INK, lw=1.5)
    ax.text(x1 - 6000, y0 + 2300, "10 km", ha="center", fontsize=7, color=INK)


# ---------------- dados comuns
z = zipfile.ZipFile(P3 / "rede_p3s_com_exec/rio_integrado_novembro_2026_conectores.zip")
routes = pd.read_csv(z.open("routes.txt"), dtype=str).set_index("route_id")
trips = pd.read_csv(z.open("trips.txt"), dtype=str, usecols=["route_id", "shape_id"])
rt = routes[routes.route_type.isin(["0", "1", "2", "702"])].reset_index()[["route_id", "route_type"]]
sh_ids = trips.merge(rt, on="route_id").drop_duplicates("shape_id")
shp = pd.read_csv(z.open("shapes.txt"), dtype={"shape_id": str})
shp = shp[shp.shape_id.isin(sh_ids.shape_id)].sort_values(["shape_id", "shape_pt_sequence"])
geo = shp.groupby("shape_id").apply(lambda g: LineString(zip(g.shape_pt_lon, g.shape_pt_lat))).rename("geometry").reset_index()
lines = gpd.GeoDataFrame(sh_ids.merge(geo, on="shape_id"), geometry="geometry", crs=4326).to_crs(CRS)
lines["modo"] = lines.route_type.map({"0": "Light rail", "1": "Metro", "2": "Commuter rail", "702": "BRT"})
# 03/12 (rev. 12): estações de média e alta capacidade (paradas das viagens dessas linhas no GTFS; plataformas agrupadas na estação-mãe)
_tr = pd.read_csv(z.open("trips.txt"), dtype=str, usecols=["route_id", "trip_id"]).merge(rt, on="route_id")
_st = pd.concat([c[c.trip_id.isin(_tr.trip_id)] for c in pd.read_csv(z.open("stop_times.txt"), dtype=str, usecols=["trip_id", "stop_id"], chunksize=2_000_000)])
_sp = pd.read_csv(z.open("stops.txt"), dtype=str)
_sp["stop_lat"] = _sp.stop_lat.astype(float); _sp["stop_lon"] = _sp.stop_lon.astype(float)
_par = _sp.set_index("stop_id").get("parent_station", pd.Series(dtype=str)).fillna("")
_es = _st.drop_duplicates(["trip_id", "stop_id"]).merge(_tr[["trip_id", "route_type"]], on="trip_id")[["stop_id", "route_type"]].drop_duplicates()
_es["est"] = _es.stop_id.map(lambda s: _par.get(s) or s)
_es = _es.drop_duplicates(["est", "route_type"]).merge(_sp[["stop_id", "stop_lat", "stop_lon"]], left_on="est", right_on="stop_id", suffixes=("_x", ""))
ESTACOES = gpd.GeoDataFrame(_es, geometry=gpd.points_from_xy(_es.stop_lon, _es.stop_lat), crs=4326).to_crs(CRS)
ESTACOES["modo"] = ESTACOES.route_type.map({"0": "Light rail", "1": "Metro", "2": "Commuter rail", "702": "BRT"})
print("estacoes", ESTACOES.modo.value_counts().to_dict())
docas = pd.read_csv(ROOT / "piloto_800x8/docas_20261112_1640.csv"); docas = docas[docas.is_installed == True]
docas = gpd.GeoDataFrame(docas, geometry=gpd.points_from_xy(docas.lon, docas.lat), crs=4326).to_crs(CRS)
pr = pd.read_csv(ROOT / "banco_analitico/universo_v2/pontos_roteamento.csv", encoding="utf-8")
pr = pr[pr.id.isin(["P01", "P03", "P05", "P06", "P07", "P09", "P10", "P11", "P12", "P13"])]
pr = gpd.GeoDataFrame(pr, geometry=gpd.points_from_xy(pr.lon, pr.lat), crs=4326).to_crs(CRS)
DEST_ID = {p_: f"D{i_}" for i_, p_ in enumerate(["P01", "P03", "P05", "P06", "P07", "P09", "P10", "P11", "P12", "P13"], 1)}  # = Tabela 1
u = pd.read_sql("select h3_index, lat, lon, renda_media_resp, faixa_doca_rede, pop_estimada from universo", db)
u = u[u.renda_media_resp.notna() & (u.pop_estimada >= 20)]
u["renda"] = pd.qcut(u.renda_media_resp, 3, labels=["R1", "R2", "R3"]).astype(str)
u = gpd.GeoDataFrame(u, geometry=gpd.points_from_xy(u.lon, u.lat), crs=4326).to_crs(CRS)
B = u.total_bounds; BOUNDS = (B[0] - 1500, B[1] - 2500, B[2] + 1500, B[3] + 1500)
TREM_RM = lines[lines.modo == "Commuter rail"].copy()  # rev. 27 (09/12): trem inteiro, sem recorte, para o painel a
lines = lines.clip(gpd.GeoSeries.from_xy([BOUNDS[0], BOUNDS[2]], [BOUNDS[1], BOUNDS[3]], crs=CRS).total_bounds)
import h3
from pyproj import Transformer
from matplotlib.patches import Polygon as MPoly
_TR = Transformer.from_crs(4326, CRS, always_xy=True)
H3RES = 8


def hex_poly(cell):
    b = h3.cell_to_boundary(cell)  # (lat, lon)
    xs, ys = _TR.transform([p[1] for p in b], [p[0] for p in b])
    return MPoly(list(zip(xs, ys)), closed=True)


def agrega_h3(u, res=H3RES):
    g = pd.DataFrame({"cell": [h3.cell_to_parent(c, res) for c in u.h3_index], "pop": u.pop_estimada.values,
                      "renda": u.renda_media_resp.values, "cob": (u.faixa_doca_rede == "ate_600").astype(float).values})
    a = g.groupby("cell").apply(lambda d_: pd.Series({"pop": d_["pop"].sum(), "renda": np.average(d_.renda, weights=d_["pop"]),
                                                     "cob": np.average(d_.cob, weights=d_["pop"])})).reset_index()
    return a


H3 = agrega_h3(u)
_ut = pd.read_sql("select renda_media_resp, pct_preta_parda, faixa_doca_rede, pop_estimada, caminhada_altacap_min from universo", db)
_ut = _ut[_ut.renda_media_resp.notna() & _ut.pct_preta_parda.notna() & _ut.caminhada_altacap_min.notna() & _ut.faixa_doca_rede.isin(["ate_600", "600_1500", "acima_1500"]) & (_ut.pop_estimada >= 20)]
_q1, _q2 = _ut.renda_media_resp.quantile([1 / 3, 2 / 3])  # cortes do texto: R$ 2.122,53 e 3.431,20
H3["faixa"] = np.where(H3.renda <= _q1, "R1", np.where(H3.renda <= _q2, "R2", "R3"))
LCOL = {"Commuter rail": INK, "Metro": VIOLET, "BRT": AQUA, "Light rail": "#e87ba4"}

# ---------------- Fig. 1 — área de estudo (mapa-base OSM local; renda agregada em grade de 1 km)
def grade_renda(u, lado=1000):
    g = u.copy(); g["gx"] = (g.geometry.x // lado).astype(int); g["gy"] = (g.geometry.y // lado).astype(int)
    r = g.groupby(["gx", "gy"]).agg(renda=("renda", lambda s: s.value_counts().index[0]), pop=("pop_estimada", "sum")).reset_index()
    r["x"] = r.gx * lado; r["y"] = r.gy * lado
    return r


# Fig. 1 refeita em 03/12/2026 (rev. 2), com o padrão dos mapas de referência do usuário (base cinza, coordenadas UTM nas
# quatro bordas, rosa dos ventos discreta, escala linear com marcas, legenda agrupada sob títulos, fontes no espaço livre do mapa).
# Renda em H3 res. 9, tercis do texto, paleta sequencial ColorBrewer YlGnBu de 3 classes (Harrower & Brewer, 2003);
# zonas de cenário como contornos dissolvidos; ônibus finos em cinza; transporte rápido em cores quentes e saturadas.
from shapely.geometry import Polygon as SPoly
from shapely.ops import unary_union as _uu
import matplotlib.patches as mpatches
import matplotlib.patheffects
import mapa_osm as _mo
RCOL = {"R1": "#edf8b1", "R2": "#7fcdbb", "R3": "#2c7fb8"}
LCOL1 = {"Commuter rail": "#262626", "Metro": "#d62728", "BRT": "#f28e2b", "Light rail": "#9b59b6"}
BUSCOL, ZCOL = "#7d7d7d", "#333333"
# hierarquia de capacidade: espessura e ordem de desenho crescem com a capacidade (ônibus < VLT < BRT < trem/metrô)
ESTCOL = {"Metro": "#891919", "BRT": "#a85a12", "Light rail": "#5e2f73", "Commuter rail": "#a6a6a6"}
LW1 = {"Light rail": 1.2, "BRT": 1.9, "Commuter rail": 2.6, "Metro": 2.6}
Z1 = {"Light rail": 4.0, "BRT": 4.2, "Commuter rail": 4.4, "Metro": 4.6}
H3RES1 = 9


def hex_shp(cell):
    b = h3.cell_to_boundary(cell); xs, ys = _TR.transform([p[1] for p in b], [p[0] for p in b])
    return SPoly(zip(xs, ys))


H39 = agrega_h3(u, H3RES1)
H39["faixa"] = np.where(H39.renda <= _q1, "R1", np.where(H39.renda <= _q2, "R2", "R3"))
g9 = pd.DataFrame({"cell": [h3.cell_to_parent(c, H3RES1) for c in u.h3_index], "pop": u.pop_estimada.values, "fx": u.faixa_doca_rede.values})
g9 = g9[g9.fx.isin(["ate_600", "600_1500", "acima_1500"])]
fx9 = g9.groupby(["cell", "fx"])["pop"].sum().reset_index().sort_values("pop").drop_duplicates("cell", keep="last").set_index("cell").fx
zona = {k: _uu([hex_shp(c).buffer(2) for c in fx9[fx9 == k].index]).buffer(-2) for k in ["ate_600", "600_1500"]}
_rb = routes[routes.route_type.isin(["700", "3"])].reset_index()[["route_id"]]
_sb = trips.merge(_rb, on="route_id").drop_duplicates("route_id")
_shb = pd.read_csv(z.open("shapes.txt"), dtype={"shape_id": str})
_shb = _shb[_shb.shape_id.isin(_sb.shape_id)].sort_values(["shape_id", "shape_pt_sequence"])
bus = gpd.GeoSeries([LineString(zip(g_.shape_pt_lon, g_.shape_pt_lat)) for _, g_ in _shb.groupby("shape_id")], crs=4326).to_crs(CRS)

# base cinza (só para esta figura)
# rev. 5: painel (b) ampliado de Centro, Zona Sul e Tijuca, onde as docas se sobrepõem na escala da cidade; legenda ao lado do painel (b)
_old = {k: getattr(_mo, k) for k in ["LAND", "SEA", "WATER", "GREEN", "CASE"]}
_mo.LAND, _mo.SEA, _mo.WATER, _mo.GREEN, _mo.CASE = "#f1f1ef", "#c9dbe6", "#c9dbe6", "#e2e5e0", "#dadada"
# rev. 6: recorte aproximado às 702 origens e ao município (Paquetá, sem origens amostradas, fica fora)
BOUNDS1 = (630000, 7446500, 690800, 7480300)
x0_, y0_, x1_, y1_ = BOUNDS1
from shapely.geometry import box as _box
MUNI = gpd.read_file((__import__("os").environ.get("RIO_ROOT") or str(__import__("pathlib").Path(__file__).resolve().parents[4])) + "/outputs/rio_proposta/consolidado_2026-11-25/dados_brutos/ibge/RJ_Municipios_2022.shp").to_crs(CRS)  # IBGE, malha municipal 2022
MUNI = MUNI[MUNI.intersects(_box(x0_ - 5000, y0_ - 5000, x1_ + 5000, y1_ + 5000))].copy()
_terra_old = _mo._cache.get("terra"); _mo._cache["terra"] = _uu(list(MUNI.geometry))
_viz = MUNI[MUNI.NM_MUN != "Rio de Janeiro"]
_div = _uu(list(MUNI.boundary)).difference(_uu(list(MUNI.geometry)).boundary.buffer(40))
# rev. 20 (03/12/2026): Áreas de Planejamento AP1–AP5 (Centro, Zona Sul, Zona Norte, Barra/Jacarepaguá, Zona Oeste),
# agregadas dos 33 subdistritos IBGE 2022 (= Regiões Administrativas) pelo agrupamento RA→AP da Prefeitura; só limites internos
# rev. 21: zonas da cidade (Centro, Sul, Norte, Sudoeste de 2025, Oeste) em vez das APs; agregadas das 33 RAs (zonas_rio.gpkg)
APS = gpd.read_file(OUT.parent / "basemap" / "areas_planejamento_rio.gpkg").to_crs(CRS)  # rev. 29 (09/12): volta às Áreas de Planejamento AP1–AP5 (decisão do autor: APs em todo o artigo)
_rio_g = MUNI[MUNI.NM_MUN == "Rio de Janeiro"].geometry.union_all()
_apl = _uu(list(APS.boundary)).difference(_rio_g.boundary.buffer(60))
from shapely.ops import linemerge as _lm
_apl = _lm(_apl).simplify(150)  # rev. 28 (09/12): limite das zonas generalizado (150 m) e emendado, para o tracejado correr contínuo nas curvas
STARCOL = "#ffc400"  # rev. 26 (09/12): estrelas dos prédios em amarelo-ouro com contorno escuro (antes pretas)
APCOL = "#5b3a29"  # rev. 28: marrom-escuro, tracejado contínuo (o verde pontilhado não funcionou)
_APCOL_OLD = "#1b7a46"  # rev. 26: limite das zonas em verde-escuro pontilhado (antes ocre tracejado);   # ocre escuro: não se confunde com ônibus (cinza), BRT (laranja), VLT (roxo) nem com as células
AP_NOME = {"AP1": "AP1 Centre", "AP2": "AP2 South Zone & Tijuca", "AP3": "AP3 North Zone", "AP4": "AP4 Barra & Jacarepaguá", "AP5": "AP5 West Zone"}  # rev. 23: curtos, uma linha
AP_POS = {}  # em áreas vazias (relevo, porto)
# barcas (Barcas Rio) do OSM, extraídas do rio.osm.pbf do projeto em 03/12/2026; não estão no GTFS do roteamento
BARCAS = gpd.read_file(OUT.parent / "basemap" / "barcas_osm_2026-12-03.gpkg")
# rev. 10: todas as travessias do OSM (Barcas Rio, barcos das lagoas da Barra, Praia da Bica, Ilha Fiscal etc.)
FERRYCOL = "#0d2c45"
ORIGCOL = "#c2187a"
# rev. 25 (08/12/2026): origens por GDD, mesmo losango, sequência de magentas (E1 escuro, E2 médio, E3 claro)
GDDCOL = {"E1_first_mile": "#6e0b47", "E2_transicao": "#c2187a", "E3_last_mile": "#f08cc3"}
GDDLAB = {"E1_first_mile": "E1", "E2_transicao": "E2", "E3_last_mile": "E3"}
_ao = pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv")
ORIG = gpd.GeoDataFrame(_ao, geometry=gpd.points_from_xy(_ao.lon, _ao.lat), crs=4326).to_crs(CRS)
# extensão do detalhe: docas a leste de 677 km (Centro, Zona Sul, Tijuca), com folga
_dd = docas[docas.geometry.x > 677000]
DX = (_dd.geometry.x.min() - 900, _dd.geometry.y.min() - 900, _dd.geometry.x.max() + 900, _dd.geometry.y.max() + 900)
# rev. 9 (03/12/2026): relevo sombreado do FABDEM v1-2 (Hawker et al., 2022), o mesmo MDT do roteamento, reprojetado para a
# grade do mapa (30 m); só sombras e luzes relativas ao plano (o plano fica transparente), para não escurecer a cidade baixa
import rasterio as _rio_
from rasterio.warp import reproject as _reproj, Resampling as _Rs
from matplotlib.colors import LightSource as _LS
with _rio_.open(OUT.parent.parent / "dados_brutos" / "mde" / "mdt_rio_fabdem_4326.tif") as _src:
    _gx0, _gy0, _gx1, _gy1 = x0_ - 2000, y0_ - 2000, x1_ + 2000, y1_ + 2000; _res = 30.0
    _nx, _ny = int((_gx1 - _gx0) / _res), int((_gy1 - _gy0) / _res)
    _dem = np.full((_ny, _nx), np.nan, dtype="float32")
    _reproj(_src.read(1), _dem, src_transform=_src.transform, src_crs=_src.crs, src_nodata=_src.nodata,
            dst_transform=_rio_.transform.from_origin(_gx0, _gy1, _res, _res), dst_crs=CRS, dst_nodata=np.nan, resampling=_Rs.bilinear)
_hs = _LS(azdeg=315, altdeg=45).hillshade(np.nan_to_num(_dem, nan=0.0), vert_exag=1.3, dx=_res, dy=_res)
_flat = np.sin(np.radians(45)); _dd_ = _hs - _flat
HILL = np.zeros(_dem.shape + (4,), dtype="float32")
_sh = _dd_ < 0
HILL[..., :3] = np.where(_sh[..., None], np.array([0.16, 0.18, 0.17]), np.array([1.0, 1.0, 1.0]))
HILL[..., 3] = np.where(_sh, np.clip(-_dd_ * 0.75, 0, 0.30), 0.0)  # rev. 10: só sombreamento, mais suave
HILL[~np.isfinite(_dem) | (_dem <= 1.0), 3] = 0.0  # mar e sem dado ficam transparentes
HEXT = (_gx0, _gx1, _gy0, _gy1)


def _camadas(ax, bb, k=1.0, nomes=True):
    draw_base(ax, bb, "cidade", escala=0.75 * k)
    _mo._patches(ax, list(_viz.geometry), "#e3e4e1", 0.6, rasterized=False)
    for p_ in (_div.geoms if hasattr(_div, "geoms") else [_div]):
        if p_.geom_type == "LineString":
            ax.plot(*p_.xy, color="#3f4447", lw=0.95, ls=(0, (4, 1.5, 1, 1.5)), zorder=3.85)  # rev. 19: limite municipal mais forte
    for p_ in ((_apl.geoms if hasattr(_apl, "geoms") else [_apl]) if nomes else []):  # rev. 22: zonas só no mapa b
        if p_.geom_type == "LineString":
            ax.plot(*p_.xy, color="white", lw=1.15 * k + 1.0, alpha=0.8, zorder=3.835, solid_capstyle="round")
            ax.plot(*p_.xy, color=APCOL, lw=1.0 * k, ls=(0, (4.0, 2.2)), dash_capstyle="butt", zorder=3.84)
    if nomes:
        for _, r_ in APS.iterrows():
            pt = AP_POS.get(r_.AP) or (r_.geometry.representative_point().x, r_.geometry.representative_point().y)
            ax.text(*pt, AP_NOME[r_.AP], fontsize=4.8, fontweight="bold", color=APCOL, ha="center", va="center", zorder=9.5, linespacing=1.0,
                    path_effects=[matplotlib.patheffects.withStroke(linewidth=1.6, foreground=("#c9dbe6" if r_.AP in AP_SETA else "white"))])
            if r_.AP in AP_SETA:
                ax.annotate("", xy=AP_SETA[r_.AP][1], xytext=AP_SETA[r_.AP][0], zorder=9.5,
                            arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.18", color="#3f4447", lw=0.5, shrinkA=0, shrinkB=0))
    ax.imshow(HILL, extent=HEXT, origin="upper", interpolation="bilinear", zorder=2.9, rasterized=True)
    if nomes:
        bx = _box(*bb)
        for _, r_ in _viz.iterrows():
            gc = r_.geometry.intersection(bx)
            if gc.area > 30e6:
                pt = gc.representative_point()
                ax.text(pt.x, pt.y, r_.NM_MUN, fontsize=5.6, style="italic", color="#5d6366", ha="center", va="center", zorder=7,
                        path_effects=[matplotlib.patheffects.withStroke(linewidth=1.8, foreground="white")])
    # lagoas, rios e baías do OSM por cima das células, com contorno fino, para separar água de terra
    _ag = _mo._camada("agua", bb)
    if len(_ag):
        _mo._patches(ax, _ag.geometry, "#c9dbe6", 3.15, ec="#8fadbf", lw=0.3)
    for f_, c in RCOL.items():
        s = H39[H39.faixa == f_]
        ax.add_collection(matplotlib.collections.PatchCollection([hex_poly(c_) for c_ in s.cell], facecolor=c, edgecolor="none", alpha=0.82, zorder=3, rasterized=True))
    for g_ in bus:
        ax.plot(*g_.xy, color="#555555", lw=0.5 * k, alpha=0.85, zorder=3.5, solid_capstyle="round")
    for z_, ls, lw in [("600_1500", (0, (2.4, 1.4)), 0.7), ("ate_600", "-", 0.95)]:
        for p_ in (zona[z_].geoms if hasattr(zona[z_], "geoms") else [zona[z_]]):
            for ring in [p_.exterior] + list(p_.interiors):
                ax.plot(*ring.xy, color=ZCOL, lw=lw, ls=ls, zorder=3.8)
    for m in ["Light rail", "BRT", "Commuter rail", "Metro"]:
        # rev. 14: linhas 25% mais finas no mapa b (k = 1); estações = círculo cheio em tom mais escuro da linha (trem: cinza claro)
        _lw = LW1[m] * (0.75 if k == 1.0 else 0.85)
        lines[lines.modo == m].plot(ax=ax, color="white", linewidth=_lw + 1.2, zorder=Z1[m])
        lines[lines.modo == m].plot(ax=ax, color=LCOL1[m], linewidth=_lw, zorder=Z1[m] + 0.05)
        _e = ESTACOES[ESTACOES.modo == m]
        ax.scatter(_e.geometry.x, _e.geometry.y, s=(_lw * 1.25 + 0.6) ** 2, marker="o", c=[ESTCOL[m]], edgecolors="white", linewidths=0.3, zorder=Z1[m] + 0.06)
    for g_ in BARCAS.geometry:
        for p_ in (g_.geoms if hasattr(g_, "geoms") else [g_]):
            # rev. 11: pontilhado simples, sem halo; píeres marcados por um ponto (as travessias da Gigóia têm 50–130 m e somem só com a linha)
            ax.plot(*p_.xy, color=FERRYCOL, lw=0.75, ls=(0, (0.1, 2.6)), dash_capstyle="round", zorder=3.97)
            ax.plot([p_.coords[0][0], p_.coords[-1][0]], [p_.coords[0][1], p_.coords[-1][1]], ls="", marker="s", ms=2.0, mfc=FERRYCOL, mec="white", mew=0.35, zorder=3.98)
    ax.scatter(docas.geometry.x, docas.geometry.y, s=2.6 * k ** 2, c="white", edgecolors="#1a1a1a", linewidths=0.3 * k, alpha=0.8, zorder=3.9)  # rev. 15: docas menores, abaixo das linhas
    # rev. 18 (03/12): residências da amostra (origens), losango magenta com contorno branco, acima das docas e abaixo das linhas
    # rev. 19: losangos 10% menores e abaixo das docas
    for _gi, (_gk, _gc) in enumerate(reversed(list(GDDCOL.items()))):  # E3 por baixo, E1 por cima
        _og = ORIG[ORIG.cenario == _gk]
        ax.scatter(_og.geometry.x, _og.geometry.y, s=(4.05 if k == 1.0 else 4.5), marker="D", c=_gc, edgecolors="white", linewidths=0.2, zorder=3.88 + 0.001 * _gi)
    ax.scatter(pr.geometry.x, pr.geometry.y, s=95, marker="*", c=STARCOL, edgecolors=INK, linewidths=0.7, zorder=8)
    # rev. 25 (08/12/2026): destinos identificados D1–D10, na ordem da Tabela 1
    for _did, _pt in zip(pr.id, pr.geometry):
        ax.annotate(DEST_ID[_did], (_pt.x, _pt.y), xytext=(3.2, 2.2), textcoords="offset points", fontsize=(5.0 if k == 1.0 else 5.6), fontweight="bold", color=INK,
                    ha="left", va="bottom", zorder=8.1, annotation_clip=True, path_effects=[matplotlib.patheffects.withStroke(linewidth=1.5, foreground="white")])
    ax.set_xlim(bb[0], bb[2]); ax.set_ylim(bb[1], bb[3]); ax.set_aspect("equal")
    for s_ in ax.spines.values():
        s_.set_color("#85928f"); s_.set_linewidth(0.6)


def _escala(ax, sx, sy, km, tk, marcas):
    ax.plot([sx, sx + km * 1000], [sy, sy], color="#3a3f42", lw=0.8, zorder=10)
    for v in marcas:
        ax.plot([sx + v * 1000] * 2, [sy, sy + (tk if v in (0, km / 2, km) else tk * 0.6)], color="#3a3f42", lw=0.8, zorder=10)
        if v in (0, km / 2, km):
            ax.text(sx + v * 1000, sy + tk * 1.45, f"{v:g}", ha="center", va="bottom", fontsize=6, color="#2b3033", zorder=10)
    ax.text(sx + km * 1000 + tk * 1.5, sy, "km", ha="left", va="center", fontsize=6, color="#2b3033", zorder=10)


W_ = 7.2; AXW = 0.87 * W_; MH = AXW * (y1_ - y0_) / (x1_ - x0_)
HB = 2.75  # faixa inferior: painel (b) + legenda
DH = HB - 0.3; DW = DH * (DX[2] - DX[0]) / (DX[3] - DX[1])
FH = MH + 0.3 + HB
fig = plt.figure(figsize=(W_, FH))
ax = fig.add_axes([0.065, (HB + 0.12) / FH, 0.87, MH / FH])
# rev. 24 (04/12): nomes das zonas em duas linhas, cada um no ponto da zona em que a caixa do texto cobre menos informação
# (células de renda, linhas, ônibus, docas, origens, prédios, barcas, moldura do detalhe c); desempate pelo centro da zona
AP_NOME = {k: v.replace(" ", "\n", 1) if " " in v else v for k, v in AP_NOME.items()}
from shapely.strtree import STRtree as _STR
from shapely.ops import polylabel as _plab
_m_pt = (x1_ - x0_) / (AXW * 72)  # metros por ponto tipográfico no mapa b
_obs = ([hex_shp(c_) for c_ in H39.cell] + list(lines.geometry.buffer(120)) + list(bus.buffer(40)) + list(docas.geometry.buffer(60))
        + list(ORIG.geometry.buffer(60)) + list(pr.geometry.buffer(250)) + list(BARCAS.geometry.buffer(60))
        + [_box(*DX).boundary.buffer(80)])
_obsU = _uu(_obs)  # união: a cobertura não conta duas vezes o que se sobrepõe
from shapely.prepared import prep as _prep2
_obsP = _prep2(_obsU)
_terraR = _uu(list(MUNI.geometry))
_outras = {a_: g_ for a_, g_ in zip(APS.AP, APS.geometry)}
_quadro = _box(x0_ + 500, y0_ + 500, x1_ - 500, y1_ - 500)
# rev. 24b (04/12): nomes no mar, com seta fina na cor do limite municipal até a zona
from shapely.geometry import LineString as _LS
from shapely.ops import nearest_points as _np2
_W, _H = x1_ - x0_, y1_ - y0_
_fixos = [_box(687600 - 2300, 7472200 - 900, 687600 + 2300, 7472200 + 900),      # Guanabara Bay
          _box(655000 - 5000, 7448600 - 700, 655000 + 5000, 7448600 + 700),      # Atlantic Ocean
          _box(x1_ - 18200, y0_, x1_, y0_ + 4200),                                # escala e norte
          _box(x0_, y0_, x0_ + 0.46 * _W, y0_ + 0.06 * _H),                      # título do painel b
          _box(x0_, y1_ - 0.36 * _H, x0_ + 0.22 * _W, y1_),                      # painel a
          _box(*DX).boundary.buffer(150)]
_mar = _quadro.difference(_terraR.buffer(250))
AP_POS, AP_SETA = {}, {}
_usados = []
for _, r_ in APS.iterrows():
    nl = AP_NOME[r_.AP].split("\n")
    hw = max(len(s) for s in nl) * 0.62 * 4.8 * _m_pt / 2; hh = len(nl) * 1.1 * 4.8 * _m_pt / 2
    viz = _uu([g_ for a_, g_ in _outras.items() if a_ != r_.AP])
    if r_.AP in ("AP2", "AP3", "AP4", "AP5"):  # nome dentro da zona, sem seta; rev. 25: Zona Sul também (pedido de 08/12)
        gz = max(r_.geometry.geoms, key=lambda a: a.area) if r_.geometry.geom_type == "MultiPolygon" else r_.geometry
        ctr = _plab(gz, 50)
        dentro = r_.geometry.buffer(-300).intersection(_quadro).difference(_uu(_fixos))
        if r_.AP == "AP3":
            dentro = dentro.difference(_box(*DX).buffer(300))
        dentroP = _prep2(dentro); melhor = None
        zx0, zy0, zx1, zy1 = dentro.bounds
        for cx in np.arange(zx0 + hw, zx1 - hw, 250):
            for cy in np.arange(zy0 + hh, zy1 - hh, 250):
                bx = _box(cx - hw, cy - hh, cx + hw, cy + hh)
                if not dentroP.contains(bx):
                    continue
                cob = _obsU.intersection(bx).area / bx.area if _obsP.intersects(bx) else 0.0
                sc = cob + 1.0 * ((cx - ctr.x) ** 2 + (cy - ctr.y) ** 2) ** 0.5 / 10000
                if melhor is None or sc < melhor[0]:
                    melhor = (sc, cx, cy)
        if melhor:
            AP_POS[r_.AP] = (melhor[1], melhor[2])
            _usados.append(_box(melhor[1] - hw, melhor[2] - hh, melhor[1] + hw, melhor[2] + hh).buffer(600))
        print("rotulo zona (centro)", r_.AP, ctr.x, ctr.y, melhor)
        continue
    alvo = r_.geometry.buffer(-700)  # a ponta da seta fica bem dentro da zona
    proib = _uu(_fixos + _usados + ([] if r_.AP == "AP1" else list(BARCAS.geometry.buffer(120))))  # Centro: o leque das barcas ocupa a baía; o halo cobre o pontilhado
    proibP = _prep2(proib)
    area_ok = _mar.intersection(r_.geometry.buffer(9000))
    area_okP = _prep2(area_ok)
    melhor = None
    zx0, zy0, zx1, zy1 = area_ok.bounds
    for cx in np.arange(zx0 + hw, zx1 - hw, 300):
        for cy in np.arange(zy0 + hh, zy1 - hh, 300):
            bx = _box(cx - hw, cy - hh, cx + hw, cy + hh)
            if not area_okP.contains(bx) or proibP.intersects(bx):
                continue
            a_, b_ = _np2(bx, alvo)  # a_: borda da caixa; b_: ponta na zona
            L = a_.distance(b_)
            if L < 1500:  # seta visível na escala do mapa
                continue
            seta = _LS([a_, b_])
            if seta.intersects(viz.buffer(-50)) or (r_.AP != "AP1" and seta.crosses(_box(*DX).boundary)) or seta.intersects(proib.difference(_box(*DX).boundary.buffer(150))):
                continue
            sc = L
            if melhor is None or sc < melhor[0]:
                melhor = (sc, cx, cy, a_, b_)
    if melhor:
        AP_POS[r_.AP] = (melhor[1], melhor[2])
        a_, b_ = melhor[3], melhor[4]; d_ = a_.distance(b_)
        AP_SETA[r_.AP] = ((a_.x + (b_.x - a_.x) * 150 / d_, a_.y + (b_.y - a_.y) * 150 / d_), (b_.x, b_.y))
        _usados.append(_box(melhor[1] - hw, melhor[2] - hh, melhor[1] + hw, melhor[2] + hh).buffer(600))
    print("rotulo zona", r_.AP, None if not melhor else [round(melhor[0]), round(melhor[1]), round(melhor[2])])
pass  # rev. 26: nome dentro da zona (pedido de 09/12)
_camadas(ax, BOUNDS1)
# coordenadas UTM nas quatro bordas e grade leve
xt = np.arange(np.ceil((x0_ + 1500) / 10000) * 10000, x1_ - 1500, 10000); yt = np.arange(np.ceil((y0_ + 1500) / 10000) * 10000, y1_ - 1500, 10000)  # sem marcas coladas aos cantos
ax.set_xticks(xt); ax.set_yticks(yt)
ax.set_xticklabels([f"{v:.0f}" for v in xt]); ax.set_yticklabels([f"{v:.0f}" for v in yt], rotation=90, va="center")
ax.tick_params(axis="both", labelsize=5.8, color="#8b9190", length=2.5, top=True, right=True, labeltop=True, labelright=True, pad=2)
ax.grid(color="#727875", alpha=0.16, lw=0.45, zorder=1)
# rosa dos ventos discreta: círculo, seta fina e N
rn = 1150; cxn, cyn = x1_ - 16600, y0_ + 2300  # junto à escala gráfica; em metros, para o círculo ficar redondo
ax.add_patch(mpatches.Circle((cxn, cyn), rn, fill=False, ec="#4a4f52", lw=0.8, zorder=10))
ax.add_patch(mpatches.Polygon([(cxn, cyn + rn * 0.85), (cxn - rn * 0.32, cyn - rn * 0.5), (cxn, cyn - rn * 0.2), (cxn + rn * 0.32, cyn - rn * 0.5)],
                              closed=True, fc="#4a4f52", ec="none", zorder=10))
ax.text(cxn, cyn + rn * 1.2, "N", ha="center", va="bottom", fontsize=6.5, color="#4a4f52", zorder=10)
_escala(ax, x1_ - 13500, y0_ + 1500, 10, 450, (0, 2.5, 5, 10))
# (a) mapa de localização, no mesmo estilo dos outros painéis: América do Sul e Central ao fundo (Natural Earth 1:50m),
# Brasil continental (sem as ilhas oceânicas, que encolheriam o recorte), estado do RJ e o município; caixa pequena no canto
# superior esquerdo, onde o mapa principal só tem municípios vizinhos (rev. 7, 03/12/2026)
# rev. 9 (03/12/2026): o painel a localiza o município na Região Metropolitana do Rio de Janeiro (22 municípios,
# Lei Complementar estadual 184/2018), em vez do Brasil; caixa mais larga, com a proporção da RMRJ
RMRJ = ["Rio de Janeiro", "Belford Roxo", "Cachoeiras de Macacu", "Duque de Caxias", "Guapimirim", "Itaboraí", "Itaguaí", "Japeri",
        "Magé", "Maricá", "Mesquita", "Nilópolis", "Niterói", "Nova Iguaçu", "Paracambi", "Petrópolis", "Queimados", "Rio Bonito",
        "São Gonçalo", "São João de Meriti", "Seropédica", "Tanguá"]
_rj = gpd.read_file((__import__("os").environ.get("RIO_ROOT") or str(__import__("pathlib").Path(__file__).resolve().parents[4])) + "/outputs/rio_proposta/consolidado_2026-11-25/dados_brutos/ibge/RJ_Municipios_2024.shp").to_crs(CRS)  # IBGE, malha 2024 (a cópia de 2022 do projeto não tem Maricá)
_uf = gpd.read_file("zip://" + (__import__("os").environ.get("RIO_ROOT") or str(__import__("pathlib").Path(__file__).resolve().parents[4])) + "/outputs/rio_proposta/consolidado_2026-11-25/dados_brutos/ibge/BR_UF_2022.zip").to_crs(CRS)  # IBGE 2022
import unicodedata as _ud; _rj["NM_MUN"] = [_ud.normalize("NFC", s) for s in _rj.NM_MUN]; RMRJ = [_ud.normalize("NFC", s) for s in RMRJ]
_rm = _rj[_rj.NM_MUN.isin(RMRJ)]; assert len(_rm) == 22, sorted(set(RMRJ) - set(_rm.NM_MUN))
_lb = _rm.total_bounds.copy(); _pad = 0.06 * (_lb[2] - _lb[0]); _lb = _lb + np.array([-_pad, -_pad * 1.6, _pad, _pad * 0.6])  # folga extra no sul para o título
_lw = 0.20; _lh = _lw * AXW * (_lb[3] - _lb[1]) / (_lb[2] - _lb[0]) / MH
axl = ax.inset_axes([0.006, 0.993 - _lh, _lw, _lh]); axl.set_zorder(20); axl.set_facecolor("#c9dbe6")
_uf.plot(ax=axl, color="#e3e4e1", edgecolor="#b3b8ba", linewidth=0.3)
_rj[~_rj.NM_MUN.isin(RMRJ)].plot(ax=axl, color="#e3e4e1", edgecolor="#c7cacb", linewidth=0.2)
_rm.plot(ax=axl, color="#f1f1ef", edgecolor="#c7cacb", linewidth=0.25)
_rm.dissolve().boundary.plot(ax=axl, color="#6b7174", linewidth=0.5)
_rj[_rj.NM_MUN == "Rio de Janeiro"].plot(ax=axl, color="#9aa3a8", edgecolor="#4a4f52", linewidth=0.35)
TREM_RM.plot(ax=axl, color=LCOL1["Commuter rail"], linewidth=0.4, alpha=0.75, zorder=5)  # rev. 27: trem discreto, extensão total na RMRJ
axl.add_patch(mpatches.Rectangle((x0_, y0_), x1_ - x0_, y1_ - y0_, fill=False, ec="#d62728", lw=0.7, zorder=6))
axl.set_xlim(_lb[0], _lb[2]); axl.set_ylim(_lb[1], _lb[3]); axl.set_aspect("auto")
axl.set_xticks([]); axl.set_yticks([])
for s_ in axl.spines.values():
    s_.set_color("#85928f"); s_.set_linewidth(0.6)
# sem rótulo de estado: cruzaria limites municipais na caixa pequena
# axl.text(0.5, 0.80, "RIO DE JANEIRO STATE", transform=axl.transAxes, fontsize=4.2, color="#6b7174", ha="center", va="center")
_tit = [matplotlib.patheffects.withStroke(linewidth=1.8, foreground="white")]
axl.text(0.035, 0.035, "a", transform=axl.transAxes, ha="left", va="bottom", fontsize=8, fontweight="bold", color="#1f2427", path_effects=_tit)
_ta = axl.text(0.115, 0.045, "Rio de Janeiro Metropolitan Region", transform=axl.transAxes, ha="left", va="bottom", fontsize=4.5, color="#1f2427", path_effects=_tit)
# rótulos geográficos do mapa b (em áreas sem dados)
_halo = [matplotlib.patheffects.withStroke(linewidth=2.2, foreground="white")]
0 and ax.text(652500, 7459800, "Rio de Janeiro", ha="center", va="center", fontsize=5.6, style="italic", color="#5d6366", zorder=9, path_effects=[matplotlib.patheffects.withStroke(linewidth=1.8, foreground="white")])
ax.text(655000, 7448600, "Atlantic Ocean", ha="center", va="center", fontsize=7.5, style="italic", color="#4f7790", zorder=9)
# rev. 10: rótulo da baía na primeira posição em que não cruza travessias nem terra (testada na caixa renderizada do texto)
_bt = ax.text(0, 0, "Guanabara\nBay", ha="center", va="center", fontsize=5.3, style="italic", color="#4f7790", zorder=9, linespacing=1.1)
_agb = _mo._camada("agua", BOUNDS1); _aguab = _uu(list(_agb.geometry)); from shapely.geometry import Point as _Pt
print("agua", len(_agb), _agb.crs, round(_aguab.area / 1e6, 1), _aguab.contains(_Pt(687000, 7470000)), _aguab.bounds)
# rev. 19: rótulo no centro do espaço livre entre as travessias: posição que maximiza a folga mínima até barcas, terra,
# células, linhas e a moldura do detalhe c
_fer = _uu(list(BARCAS.geometry))
_outros = _uu([hex_shp(c_) for c_ in H39.cell] + list(lines.geometry) + [_uu(list(MUNI.geometry)),
              _box(DX[0], DX[1], DX[2], DX[3]).boundary, _box(*BOUNDS1).boundary])
fig.canvas.draw(); _rr = fig.canvas.get_renderer(); _inv = ax.transData.inverted()
_best = None
_bt.set_position((684000, 7470000)); _e = _bt.get_window_extent(_rr); (_a0, _b0), (_a1, _b1) = _inv.transform([(_e.x0, _e.y0), (_e.x1, _e.y1)])
_hw, _hh = (_a1 - _a0) / 2, (_b1 - _b0) / 2
print("rotulo baia caixa", round(_hw), round(_hh), _fer.geom_type, round(_box(687000, 7473000, 687001, 7473001).distance(_fer)), round(_box(687000, 7473000, 687001, 7473001).distance(_outros)))
from shapely.prepared import prep as _prep
from shapely import affinity as _aff
_terrap = _prep(_uu(list(MUNI.geometry)))
# o leque é mais estreito que o rótulo (3,4 km): o centro do texto vai ao ponto mais distante das travessias, sem tocar
# terra, células e linhas; um halo da cor do mar apaga o pontilhado sob as letras
from shapely.geometry import Point as _Pt2
for _cx in range(684000, 690400, 100):  # leque das travessias a nordeste da Praça XV
    for _cy in range(7469000, 7478000, 100):
        _bx = _box(_cx - _hw, _cy - _hh, _cx + _hw, _cy + _hh)
        if _terrap.intersects(_bx) or _bx.distance(_outros) < 150 or _cx + _hw > x1_ - 300:
            continue
        _f = _Pt2(_cx, _cy).distance(_fer)
        if _best is None or _f > _best[0]:
            _best = (_f, _cx, _cy)
_bt.set_position(_best[1:]); _bt.set_path_effects([matplotlib.patheffects.withStroke(linewidth=2.0, foreground="#c9dbe6")])
print("rotulo baia em", _best)
# moldura do detalhe no mapa principal
ax.add_patch(mpatches.Rectangle((DX[0], DX[1]), DX[2] - DX[0], DX[3] - DX[1], fill=False, ec="#1f2427", lw=0.9, zorder=11))
ax.text(DX[0] - 300, DX[3] - 300, "c", ha="right", va="top", fontsize=8, fontweight="bold", color="#1f2427", zorder=11,
        path_effects=[matplotlib.patheffects.withStroke(linewidth=2, foreground="white")])
ax.text(0.008, 0.012, "b", transform=ax.transAxes, ha="left", va="bottom", fontsize=8, fontweight="bold", color="#1f2427", zorder=11, path_effects=_tit)
ax.text(0.032, 0.015, "Study area: municipality of Rio de Janeiro", transform=ax.transAxes, ha="left", va="bottom", fontsize=6.6, color="#1f2427", zorder=11, path_effects=_tit)
# painel (b)
axd = fig.add_axes([0.065, 0.02 / FH, DW / W_, DH / FH])
_camadas(axd, DX, k=1.55, nomes=False)
axd.set_xticks([]); axd.set_yticks([])
axd.text(0.0, 1.015, "c", transform=axd.transAxes, ha="left", va="bottom", fontsize=8, fontweight="bold", color="#1f2427", zorder=11)
axd.text(0.06, 1.018, "Detail: Centro, Zona Sul and Tijuca", transform=axd.transAxes, ha="left", va="bottom", fontsize=6.6, color="#1f2427", zorder=11,
         path_effects=[matplotlib.patheffects.withStroke(linewidth=1.8, foreground="white")])
_escala(axd, DX[2] - 3400, DX[1] + 600, 2, 160, (0, 0.5, 1, 2))
for k in _old:
    setattr(_mo, k, _old[k])
if _terra_old is None:
    _mo._cache.pop("terra", None)
else:
    _mo._cache["terra"] = _terra_old
# legenda à direita do painel (b), em duas colunas
lx = 0.065 + DW / W_ + 0.35 / W_
la = fig.add_axes([lx, 0.02 / FH, 0.98 - lx, (DH + 0.15) / FH]); la.axis("off")
def _leg(handles, title, x, y, ncol=1):
    lg = la.legend(handles=handles, title=title, loc="upper left", bbox_to_anchor=(x, y), frameon=False, fontsize=6.6, title_fontsize=6.9,
                   alignment="left", handlelength=1.9, labelspacing=0.5, ncol=ncol, columnspacing=1.4, borderaxespad=0)
    if title:
        lg.get_title().set_fontweight("bold")
    la.add_artist(lg)
# rev. 16: contagens na legenda [n] — hexágonos desenhados, linhas (route_id) e estações no município, travessias no recorte de (b)
_rio = MUNI[MUNI.NM_MUN == "Rio de Janeiro"].geometry.union_all()
_nh = H39.faixa.value_counts()
_nl = lines.groupby("modo").route_id.nunique()
_ne = ESTACOES[ESTACOES.within(_rio)].groupby("modo").size()
_nf = int(BARCAS.intersects(_box(*BOUNDS1)).sum())
_ndb = len(docas); _npr = len(pr); _nbus = int(_rb.route_id.nunique()); _nviz = len(_viz)
print("contagens", _nh.to_dict(), _nl.to_dict(), _ne.to_dict(), _nf, _ndb, _npr, _nbus, _nviz)
_leg([Patch(fc=RCOL["R1"], label=f"R1, low (≤ R$ {_q1:,.0f}) [{_nh.get('R1', 0):,}]"), Patch(fc=RCOL["R2"], label=f"R2, middle [{_nh.get('R2', 0):,}]"),
      Patch(fc=RCOL["R3"], label=f"R3, high (> R$ {_q2:,.0f}) [{_nh.get('R3', 0):,}]")], "Mean income of household head\n(terciles; H3 cells)", 0.0, 1.0)
_leg([Line2D([], [], color=ZCOL, lw=0.95, label="E1: station within 600 m walk"), Line2D([], [], color=ZCOL, lw=0.7, ls=(0, (2.4, 1.4)), label="E2: 600–1,500 m (E3: beyond)"),
      Line2D([], [], marker="o", ls="", ms=3, mfc="white", mec="#1a1a1a", mew=0.5, label=f"Bike Rio station [{_ndb}]")], "Bike-share scenarios", 0.0, 0.66)
_leg([Line2D([], [], color="#3f4447", lw=0.95, ls=(0, (4, 1.5, 1, 1.5)), label="Municipal boundary (IBGE 2022)"), Line2D([], [], color=APCOL, lw=1.0, ls=(0, (4.0, 2.2)), dash_capstyle="butt", label=f"Planning area (AP) [{len(APS)}]"),
      Patch(fc="#e3e4e1", ec="none", label=f"Neighbouring municipality [{_nviz}]")], "Boundaries", 0.0, 0.38)
_leg([Line2D([], [], color=LCOL1[m], lw=LW1[m], marker="o", ms=LW1[m] * 1.25 + 0.6, mfc=ESTCOL[m], mec="white", mew=0.3, label=f"{m} [{_nl.get(m, 0)} lines, {_ne.get(m, 0)} stations]") for m in ["Commuter rail", "Metro", "BRT", "Light rail"]] +
     [Line2D([], [], color="#555555", lw=0.9, label=f"Municipal bus [{_nbus:,} lines]"), Line2D([], [], color=FERRYCOL, lw=0.75, ls=(0, (0.1, 2.6)), dash_capstyle="round", marker="s", ms=1.6, mfc=FERRYCOL, mec="none", label=f"Ferry [{_nf} OSM segments]")], "Public transport (by capacity)", 0.53, 1.0)
# rev. 25: amostra em bloco próprio, separada do transporte público
_leg([Line2D([], [], marker="*", ls="", ms=8, mfc=STARCOL, mec=INK, label=f"University building (D1–D{_npr}) [{_npr}]")] +
     [Line2D([], [], marker="D", ls="", ms=3.2, mfc=_gc, mec="white", mew=0.3, label=f"Residence, {GDDLAB[_gk]} [{int((ORIG.cenario == _gk).sum())}]") for _gk, _gc in GDDCOL.items()],
     "Sample: destinations and origins", 0.53, 0.58)
# informações técnicas no canto inferior direito da folha
la.text(1.0, 0.0, "SIRGAS 2000 / UTM zone 23S (EPSG:31983)\nBasemap: OpenStreetMap contributors, Nov 2026\nIncome: IBGE Census 2022, H3 res. 9,\npopulation-weighted\n"
        "Boundaries: IBGE 2022 (a: 2024); planning areas (AP): Rio City Hall; RMRJ: RJ Law 184/2018\nRelief: FABDEM v1-2 hillshade (30 m)\nTransit: integrated GTFS, 12 Nov 2026\nStations: Tembici, 12 Nov 2026",
        transform=la.transAxes, fontsize=5.3, color="#46525a", va="bottom", ha="right", linespacing=1.35)
for ext in ("png", "pdf"):
    fig.savefig(OUT / f"fig1_study_area_rev30.{ext}", dpi=300, bbox_inches="tight", pad_inches=0.03)
_ib = (x0_ + 0.006 * (x1_ - x0_), y0_ + (0.993 - _lh) * (y1_ - y0_), x0_ + (0.006 + _lw) * (x1_ - x0_), y1_)
_hc = [hex_shp(c_).centroid for c_ in H39.cell]
print("hex sob a caixa a:", sum(_ib[0] <= p.x <= _ib[2] and _ib[1] <= p.y <= _ib[3] for p in _hc), "docas:", int(((docas.geometry.x.between(_ib[0], _ib[2])) & (docas.geometry.y.between(_ib[1], _ib[3]))).sum()))
fig.canvas.draw(); _r = fig.canvas.get_renderer(); print("titulo a cabe:", _ta.get_window_extent(_r).x1 < axl.get_window_extent(_r).x1 - 2)
plt.close(fig); print("ok fig1_study_area", [round(v) for v in DX])
# ---------------- Fig. 2 — três cenários (C2 e C3 avaliados, cada um, contra C1); rev4 em 03/12/2026
fig, ax = plt.subplots(figsize=(7.2, 4.15)); ax.set_xlim(0, 100); ax.set_ylim(0, 67); ax.axis("off")
X0 = 40


def box(x, y, w, t, c):
    ax.add_patch(FancyBboxPatch((x, y), w, 5.0, boxstyle="round,pad=0.3,rounding_size=1.0", fc=c, ec="none"))
    ax.text(x + w / 2, y + 2.5, t, ha="center", va="center", fontsize=8, color="white")


def chain(y, items):
    x = X0
    for i, (t, c, w) in enumerate(items):
        box(x, y, w, t, c)
        if i < len(items) - 1:
            ax.annotate("", xy=(x + w + 3.3, y + 2.5), xytext=(x + w + 0.7, y + 2.5), arrowprops=dict(arrowstyle="-|>", color=INK2, lw=1))
        x += w + 4


Wc = MUTED
rows = [("C1   Walk + PT + walk", "Reference", "", 57, [("Walk", Wc, 11), ("Public transport", BLUE, 22), ("Walk", Wc, 11)]),
        ("C2   Bike-share + PT", "Compared with C1", "first mile (pattern 10)", 44, [("Bike", ORANGE, 11), ("Public transport", BLUE, 22), ("Walk", Wc, 11)]),
        ("", "", "last mile (pattern 01)", 37, [("Walk", Wc, 11), ("Public transport", BLUE, 22), ("Bike", ORANGE, 11)]),
        ("", "", "both ends (pattern 11)", 30, [("Bike", ORANGE, 11), ("Public transport", BLUE, 22), ("Bike", ORANGE, 11)]),
        ("C3   Walk + bike-share + walk", "Compared with C1", "", 16, [("Walk", Wc, 11), ("Bike-share ≤ 30 min", ORANGE, 22), ("Walk", Wc, 11)])]
for lab, sub, pat, y, items in rows:
    if lab:
        ax.text(0, y + 3.6, lab, fontsize=8.5, fontweight="bold", color=INK, va="center")
        ax.text(0, y + 0.9, sub, fontsize=7.5, color=INK2, va="center")
    if pat:
        ax.text(X0 - 1.5, y + 2.5, pat, fontsize=7, color=MUTED, va="center", ha="right")
    chain(y, items)
for y in (25.5, 53.5):
    ax.plot([0, 100], [y, y], color=GRID, lw=0.8, ls="--")
ax.text(0, 9.4, "C2 and C3: bike legs of 5–15 min (C2) or up to 30 min (C3); walk ≤ 10 min to the pick-up dock and ≤ 15 min from the drop-off dock; 30 s to pick up and to drop off.",
        fontsize=6.8, color=INK2)
ax.text(0, 5.4, "C2 and C3 each count as a gain when they beat C1 by more than 60 s.", fontsize=6.8, color=INK2)
ax.text(0, 1.4, "For comparison with accessibility studies, the three are also combined: C2 if faster than C1; C3 if faster than C1 and C2.",
        fontsize=6.8, color=INK2)
save(fig, "fig2_selection_rule_rev4")
# ---------------- Fig. 3 — distribuição do ganho confirmado
r = pd.read_sql("select cenario, sentido, ganho_janela_s from rot_p3_resumo where ganho_confirmado = 1", db)
r["g"] = r.ganho_janela_s / 60
# rev. 2 (03/12): C3 (a pé + bike compartilhada + a pé) também, contra o mesmo C1 de referência (porta_c1_melhor), como em c3_cenario_proprio.py
r3 = pd.read_sql("select cenario, sentido, porta_c1_melhor, porta_s_c, c_vence_a from rot_p3_opcao_c where c_vence_a = 1", db)
r3["g"] = (r3.porta_c1_melhor - r3.porta_s_c) / 60
lab = {"E1_first_mile": "E1 first mile", "E2_transicao": "E2 transition", "E3_last_mile": "E3 last mile"}
grp = [("C2", c, s) for c in lab for s in ["ida", "volta"]] + [("C3", c, s) for c in lab for s in ["ida", "volta"] if len(r3[(r3.cenario == c) & (r3.sentido == s)])]
fig, ax = plt.subplots(figsize=(7.2, 4.6))
data = [(r if a == "C2" else r3).query("cenario == @c and sentido == @s").g.values for a, c, s in grp]
bp = ax.boxplot(data, vert=False, widths=0.55, patch_artist=True, showfliers=False, medianprops=dict(color=INK, lw=1.4),
                whiskerprops=dict(color=INK2, lw=0.8), capprops=dict(color=INK2, lw=0.8))
for i, (b, (a, c, s)) in enumerate(zip(bp["boxes"], grp)):
    b.set(facecolor=BLUE if s == "ida" else ORANGE, edgecolor="white", hatch="////" if a == "C3" else None)
    ax.text(28.5, i + 1, f"n = {len(data[i]):,}  ·  median {np.median(data[i]):.1f} min", va="center", fontsize=7, color=INK2)
ax.set_yticks(range(1, len(grp) + 1)); ax.set_yticklabels([f"{a} · {lab[c]} · {'morning' if s == 'ida' else 'return'}" for a, c, s in grp], fontsize=7.5)
ax.set_xlim(0, 38); ax.set_xticks(range(0, 30, 5)); ax.set_xlabel("Confirmed door-to-door gain over C1 (min); whiskers at 1.5 IQR")
ax.grid(axis="x", color=GRID, lw=0.6); ax.set_axisbelow(True)
n2 = sum(a == "C2" for a, _, _ in grp); ax.axhline(n2 + 0.5, color=INK2, lw=0.7)
med = np.median(r.g); ax.plot([med, med], [0.5, n2 + 0.5], color=MUTED, lw=0.8, ls="--")
ax.text(med + 0.3, 0.45, f"all C2 gains: median {round(med + 1e-9, 1):.1f} min", fontsize=7, color=INK2)
med3 = np.median(r3.g); ax.plot([med3, med3], [n2 + 0.5, len(grp) + 0.55], color=MUTED, lw=0.8, ls="--")
ax.text(med3 + 0.3, len(grp) + 0.62, f"all C3 gains: median {round(med3 + 1e-9, 1):.1f} min", fontsize=7, color=INK2, va="top")
ax.set_ylim(len(grp) + 1.05, 0.0)
fig.legend(handles=[Patch(color=BLUE, label="Morning trip (arrive by 08:00)"), Patch(color=ORANGE, label="Return trip (leave at 16:40)"),
                    Patch(facecolor="white", edgecolor=INK2, hatch="////", label="C3: walk + bike-share + walk (no gains in E3)")],
           loc="lower center", ncol=3, frameon=False, fontsize=7.2, bbox_to_anchor=(0.5, -0.06))
save(fig, "fig3_gain_distribution_rev3")

# ---------------- Fig. 4 — linhas do tempo dos casos (mecanismos)
MCOL = {"walk": MUTED, "wait": "#fbe6e9", "bike": ORANGE, "bus": BLUE, "rail": VIOLET, "brt": AQUA, "op": "#7a2a0a"}


def nome_linha(rid):
    r_ = routes.loc[rid]; t = r_.route_type; s = str(r_.route_short_name)
    if t == "2":
        return "rail", "Train " + s.replace("T_", "").replace("_", " ").title()
    if t == "1":
        return "rail", "Metro"
    if t == "702":
        return "brt", "BRT " + s
    return "bus", ("Exec. " if rid.startswith("E") else "Bus ") + s.replace("LECD", "")


def timeline(pasta, ex, c, pattern, partida):
    tp = pd.read_csv(P3 / pasta / f"tp_{ex}_{c}.csv", dtype={"route_id": str})
    rua = pd.read_csv(P3 / pasta / "rua.csv"); rua = rua[(rua.ex_id == ex) & (rua.c == c)].sort_values("ordem")
    t0 = int(tp.departure_sec.iloc[0]); segs = []
    bike_rows = rua[rua.modo == "BICYCLE"]
    pre = c == "C2" and pattern[0] == "1"; pos = c == "C2" and pattern[1] == "1"
    if pre:
        b = bike_rows.iloc[0]; w = rua[rua.ordem < b.ordem]
        dur = [("walk", "", float(x) * 60) for x in w.duracao_min] + [("op", "", 30), ("bike", "Bike", b.duracao_min * 60), ("op", "", 30)]
        # o prefixo do modelo (matriz em minutos inteiros) vai da saída até o início do TP: os trechos da rua são reescalados nesse intervalo
        f = (t0 - partida) / sum(d for _, _, d in dur) if t0 > partida else 1.0
        dur = [(k, l, d * f) for k, l, d in dur]
        t = t0 - sum(d for _, _, d in dur)
        for k, l, d in dur:
            segs.append((t, d, k, l)); t += d
    t = t0
    segs.append((t, tp.access_sec.iloc[0], "walk", "")); t += tp.access_sec.iloc[0]
    n = len(tp); tr = tp.transfer_sec.iloc[0] / max(n - 1, 1)
    for i, row in tp.reset_index().iterrows():
        segs.append((t, row.wait_sec, "wait", "")); t += row.wait_sec
        k, l = nome_linha(row.route_id); segs.append((t, row.ride_sec, k, l)); t += row.ride_sec
        if i < n - 1 and tr > 0:
            segs.append((t, tr, "walk", "")); t += tr
    segs.append((t, tp.egress_sec.iloc[0], "walk", "")); t += tp.egress_sec.iloc[0]
    if pos:
        b = bike_rows.iloc[-1]; w = rua[rua.ordem > b.ordem]
        for k, l, d in [("op", "", 30), ("bike", "Bike", b.duracao_min * 60), ("op", "", 30)] + [("walk", "", float(x) * 60) for x in w.duracao_min]:
            segs.append((t, d, k, l)); t += d
    return segs


casos = [("exemplos_kml_p3", "exemplos.csv", "F4A_TRILHO", "(a) Access to a better line (rail) · PUC-Rio → Jacarepaguá (return)"),
         ("exemplos_kml_p3", "exemplos.csv", "F4B_ESPERA", "(b) Shorter wait and shorter access to the same line · PUC-Rio → Maracanã (return)"),
         ("exemplos_kml_p3", "exemplos.csv", "F4C_ACESSO", "(c) Shorter access to the same lines · PUC-Rio → Sepetiba (return)"),
         ("exemplos_kml_p3", "exemplos_B.csv", "B7_EXECUTIVO", "(d) Replacing a feeder bus · Campo Grande → PUC-Rio (morning)")]
fig, axs = plt.subplots(4, 1, figsize=(7.2, 7.4))
for ax, (pasta, csv, ex, tit) in zip(axs, casos):
    e = pd.read_csv(P3 / pasta / csv, dtype={"pattern_c2": str}).set_index("ex_id").loc[ex]
    allt = []; rotulos = []
    for yy, c in [(1, "C1"), (0, "C2")]:
        segs = timeline(pasta, ex, c, str(e.pattern_c2).zfill(2), int(e.partida_urbana_s))
        for (t, d, k, l) in segs:
            if d <= 0:
                continue
            ax.barh(yy, d / 60, left=t / 60, height=0.55, color=MCOL[k], edgecolor="white", linewidth=0.6)
            if k == "wait":  # hachura rosada fina sobre fundo rosa claro, sem contorno escuro (03/12)
                ax.barh(yy, d / 60, left=t / 60, height=0.55, facecolor="none", edgecolor="#e59aa8", linewidth=0, hatch="////")
            if l:
                rotulos.append((yy, (t + d / 2) / 60, d / 60, l))
        tot = float(e.min_c1 if c == "C1" else e.min_c2); allt += [segs[0][0], segs[-1][0] + segs[-1][1]]  # rótulo = porta a porta oficial
        ax.text((segs[-1][0] + segs[-1][1]) / 60 + 0.6, yy, f"{tot:.1f} min", va="center", fontsize=7, color=INK)
    ax.set_yticks([1, 0]); ax.set_yticklabels(["C1", "C2"]); ax.set_ylim(-0.6, 2.0)
    lo, hi = min(allt) / 60, max(allt) / 60
    ax.set_xlim(lo - 1, hi + (hi - lo) * 0.12)
    # rótulos: dentro da barra (branco) só se couberem; senão, acima da barra em tinta escura (02/12)
    ipm = 6.2 / ((hi - lo) * 1.12 + 1)  # polegadas por minuto (eixo ≈ 6,2 pol)
    alt = 0
    for yy, xc, dm, l in rotulos:
        larg = len(l) * 6.3 * 0.55 / 72 + 0.05
        if dm * ipm >= larg:
            ax.text(xc, yy, l, ha="center", va="center", fontsize=6.3, color="white", fontweight="bold")
        elif dm >= 1.5:
            ax.text(xc, yy + 0.33 + 0.16 * (alt % 2), l, ha="center", va="bottom", fontsize=6, color=INK)
            alt += 1
    ticks = np.arange(np.ceil(lo / 10) * 10, hi + 1, 10 if hi - lo < 80 else 20)
    ax.set_xticks(ticks); ax.set_xticklabels([f"{int(m // 60):02d}:{int(m % 60):02d}" for m in ticks])
    ax.set_title(tit, fontsize=8, loc="left", color=INK); ax.grid(axis="x", color=GRID, lw=0.5); ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
fig.legend(handles=[Patch(color=MUTED, label="Walk"), Patch(facecolor=MCOL["wait"], hatch="////", edgecolor="#e59aa8", linewidth=0, label="Wait"),
                    Patch(color=BLUE, label="Bus"), Patch(color=VIOLET, label="Train / metro"), Patch(color=AQUA, label="BRT"),
                    Patch(color=ORANGE, label="Bike-share"), Patch(color=MCOL["op"], label="Dock pick-up / drop-off")],
           loc="lower center", ncol=7, frameon=False, fontsize=6.8, bbox_to_anchor=(0.5, -0.01), handlelength=1.2, columnspacing=1.0)
fig.tight_layout(rect=(0, 0.03, 1, 1))
save(fig, "fig4_mechanisms")

# ---------------- Fig. 4 (mapas) — mosaico espacial dos mesmos quatro casos
from shapely import wkt as swkt
from shapely.ops import unary_union
from matplotlib.patches import Rectangle
amo_all = pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv").set_index("id")
GCOL = "#52514e"


def geo(w):
    return gpd.GeoSeries([swkt.loads(x) for x in w], crs=4326).to_crs(CRS)


def plotg(ax, g, color=None, linewidth=1.0, linestyle="-", solid_capstyle="butt", zorder=2):
    for part in (g.geoms if hasattr(g, "geoms") else [g]):
        xs, ys = part.xy
        ax.plot(xs, ys, color=color, lw=linewidth, ls=linestyle, solid_capstyle=solid_capstyle, zorder=zorder)


def desenha(ax, d, lw_scale=1.0, zoom=False):
    # C1 largo e cinza por baixo; C2 por cima: TP em azul, caminhada pontilhada, bike em laranja com contorno branco
    for g in d["tp1"]:
        plotg(ax, g, color="#b9b8b0", linewidth=3.4 * lw_scale, solid_capstyle="round", zorder=5)
    for g in d["tp2"]:
        plotg(ax, g, color=BLUE, linewidth=1.6 * lw_scale, solid_capstyle="round", zorder=6)
    for g in d["walk1"]:
        plotg(ax, g, color="#b9b8b0", linewidth=1.2 * lw_scale, linestyle=":", zorder=5)
    for g in d["walk2"]:
        plotg(ax, g, color=INK2, linewidth=1.0 * lw_scale, linestyle=":", zorder=7)
    for g in d["bike"]:
        plotg(ax, g, color="white", linewidth=4.6 * lw_scale, solid_capstyle="round", zorder=8)
        plotg(ax, g, color=ORANGE, linewidth=3.0 * lw_scale, solid_capstyle="round", zorder=9)
    for g in d["docks"]:
        ax.scatter(g.x, g.y, s=(26 if zoom else 14), marker="s", c=ORANGE, edgecolors="white", linewidths=0.7, zorder=11)


def casos_mapa(pasta, csv, ex):
    e = pd.read_csv(P3 / pasta / csv, dtype={"pattern_c2": str}).set_index("ex_id").loc[ex]
    rua = pd.read_csv(P3 / pasta / "rua.csv"); rua = rua[rua.ex_id == ex]
    d = {"tp1": [], "tp2": [], "walk1": [], "walk2": [], "bike": [], "docks": []}
    for c, k in [("C1", "tp1"), ("C2", "tp2")]:
        sh = pd.read_csv(P3 / pasta / f"shapes_{ex}_{c}.csv").drop_duplicates("ride_index")
        d[k] = list(geo(sh.geometry_wkt))
    for _, l in rua.iterrows():
        g = geo([l.wkt])[0]
        if l.modo == "BICYCLE":
            d["bike"].append(g)
        else:
            d["walk1" if l.c == "C1" else "walk2"].append(g)
    docas_i = docas.set_index("id")
    for col in ["ret1_c2", "dev1_c2", "ret2_c2", "dev2_c2"]:
        v = e.get(col)
        if isinstance(v, str) and v in docas_i.index:
            d["docks"].append(docas_i.loc[v].geometry)
    o = amo_all.loc[e.origem_res]; p = pr.set_index("id").loc[e.campus]
    pto = gpd.GeoSeries([Point(o.lon, o.lat)], crs=4326).to_crs(CRS)[0]
    d["res"], d["pred"] = pto, p.geometry
    d["e"] = e
    return d


from shapely.geometry import Point, box as sbox
mapas = [("exemplos_kml_p3", "exemplos.csv", "F4A_TRILHO", "(a) Access to a better line", "PUC-Rio ↔ Jacarepaguá"),
         ("exemplos_kml_p3", "exemplos.csv", "F4B_ESPERA", "(b) Shorter wait, shorter access", "PUC-Rio ↔ Maracanã"),
         ("exemplos_kml_p3", "exemplos.csv", "F4C_ACESSO", "(c) Shorter access to the same lines", "PUC-Rio ↔ Sepetiba"),
         ("exemplos_kml_p3", "exemplos_B.csv", "B7_EXECUTIVO", "(d) Replacing a feeder bus", "Campo Grande ↔ PUC-Rio")]
fig = plt.figure(figsize=(7.2, 7.2))
gs = fig.add_gridspec(3, 2, left=0.015, right=0.985, top=0.95, bottom=0.07, wspace=0.62, hspace=0.5, width_ratios=[1.7, 0.62], height_ratios=[0.62, 0.30, 0.42])
specs_ = [gs[0, 0], gs[:, 1], gs[1, 0], gs[2, 0]]
for k_, (pasta, csv, ex, tit, sub_) in enumerate(mapas):
    ax = fig.add_subplot(specs_[k_])
    d = casos_mapa(pasta, csv, ex)
    todas = unary_union([g for k in ["tp1", "tp2", "walk1", "walk2", "bike"] for g in d[k]])
    bikes = sorted(d["bike"], key=lambda g: -g.length)[:2]
    zb = []
    for b in bikes:
        bx0, by0, bx1, by1 = b.bounds
        hz_ = max(bx1 - bx0, by1 - by0, 700) / 2 + 450
        zb.append(sbox((bx0 + bx1) / 2 - hz_, (by0 + by1) / 2 - hz_, (bx0 + bx1) / 2 + hz_, (by0 + by1) / 2 + hz_))
    x0, y0, x1, y1 = unary_union([todas] + zb).bounds
    mx, my = (x1 - x0) * 0.05, (y1 - y0) * 0.05
    x0, x1, y0, y1 = x0 - mx, x1 + mx, y0 - my, y1 + my
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    half = (x1 - x0) / 2
    draw_base(ax, (x0, y0, x1, y1), "cidade" if (x1 - x0) > 14000 else "bairro", escala=0.8)
    desenha(ax, d, lw_scale=1.2)
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
    ax.set_aspect("equal", adjustable="box", anchor="NW"); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color(BASE); s.set_linewidth(0.6)
    ax.scatter(d["res"].x, d["res"].y, s=44, marker="o", c="white", edgecolors=INK, linewidths=1.3, zorder=12)
    ax.scatter(d["pred"].x, d["pred"].y, s=75, marker="*", c=INK, edgecolors="white", linewidths=0.6, zorder=12)
    ax.set_title(f"{tit}\n{sub_}", fontsize=7.8, loc="left", color=INK)
    # escala
    km = 5 if half > 9000 else (2 if half > 4000 else 1)
    L = km * 1000
    sx, sy = x1 - L - half * 0.05, y0 + (y1 - y0) * 0.04
    ax.plot([sx, sx + L], [sy, sy], color=INK, lw=1.4, zorder=10); ax.text(sx + L / 2, sy + (y1 - y0) * 0.02, f"{km} km", ha="center", fontsize=6.3, color=INK)
    # zoom nos trechos de bike (até 2), em cantos opostos
    fig.canvas.draw()
    bb = ax.get_position(); asp = bb.height * 7.2 / (bb.width * 7.2)
    if len(bikes) == 1:
        wi = 1.5 / (bb.width * 7.2); hi = 1.5 / (bb.height * 7.2)
    else:
        wi = 0.46; hi = wi / asp
    pos = [(1.04, 0.5), (1.04, 0.0)] if len(bikes) == 2 else [(1.04, (1 - hi) / 2)]
    for n_, ((ix, iy), b) in enumerate(zip(pos, bikes), 1):
        bx0, by0, bx1, by1 = b.bounds
        hz = max(bx1 - bx0, by1 - by0, 700) / 2 + 450
        bcx, bcy = (bx0 + bx1) / 2, (by0 + by1) / 2
        ins = ax.inset_axes([ix, iy, wi, hi])
        draw_base(ins, (bcx - hz, bcy - hz, bcx + hz, bcy + hz), "rua", escala=0.75)
        desenha(ins, d, lw_scale=1.3, zoom=True)
        ins.scatter(d["res"].x, d["res"].y, s=30, marker="o", c="white", edgecolors=INK, linewidths=1.1, zorder=12)
        ins.scatter(d["pred"].x, d["pred"].y, s=55, marker="*", c=INK, edgecolors="white", linewidths=0.5, zorder=12)
        ins.set_xlim(bcx - hz, bcx + hz); ins.set_ylim(bcy - hz, bcy + hz); ins.set_aspect("equal")
        ins.set_xticks([]); ins.set_yticks([])
        for s in ins.spines.values():
            s.set_color(ORANGE); s.set_linewidth(1.1)
        ax.add_patch(Rectangle((bcx - hz, bcy - hz), 2 * hz, 2 * hz, fill=False, ec=ORANGE, lw=0.9, zorder=7))
        ax.text(bcx + hz, bcy + hz, str(n_), fontsize=7, fontweight="bold", color=ORANGE, ha="left", va="bottom", zorder=13)
        ins.text(0.04, 0.95, str(n_), transform=ins.transAxes, fontsize=7, fontweight="bold", color=ORANGE, ha="left", va="top", zorder=11)
fig.legend(handles=[Line2D([], [], color="#b9b8b0", lw=3.4, label="C1 public transport"), Line2D([], [], color=BLUE, lw=1.6, label="C2 public transport"),
                    Line2D([], [], color=INK2, lw=1, ls=":", label="Walk"), Line2D([], [], color=ORANGE, lw=3, label="Bike-share leg (zoomed in orange frame)"),
                    Line2D([], [], marker="s", ls="", ms=5, mfc=ORANGE, mec="white", label="Dock"),
                    Line2D([], [], marker="o", ls="", ms=5, mfc="white", mec=INK, label="Residence"), Line2D([], [], marker="*", ls="", ms=8, mfc=INK, mec="white", label="Building")],
           loc="lower center", ncol=4, frameon=False, fontsize=6.8, bbox_to_anchor=(0.5, -0.02), columnspacing=1.2)
save(fig, "fig4b_mechanisms_maps")

# ---------------- Fig. 5 — robustez
# rev. 4 (07/12): números do banco final (redes ac/acv, rodadas de 07/12)
REF5 = 1710
rob =[("Reference", REF5), ("Full early-arrival discount (μ = 1)", 1724), ("Network without executive buses", 1627),
       ("Without fragile return gains", 1593), ("1 min at each dock (BSS_60_60)", 1342), ("No early-arrival discount (μ = 0)", 1264),
       ("2 min to find a bike (BSS_120_30)", 1224), ("LTS 3 cycling*", 542)]
# rev. 2 (03/12): painel de C3 (a pé + bike + a pé) com os mesmos testes: C3 contra o C1 de cada teste (μ, rede sem executivos) ou com
# mais tempo nas docas (+60 s; +90 s); "n/a": frágeis da volta (C3 não depende do horário) e LTS 3 (matriz de pedal não refeita)
REF3 = 194
rob3 = [REF3, 196, 197, None, 131, 154, 111, None]
# rev. 3 (03/12): painel (c) com a curva de ganhos mantidos × tempo extra por trecho de bicicleta (somado ao C2/C3 já roteados; confere
# com as rodadas completas BSS_60_60 = +60 s por trecho e BSS_120_30 = +90 s por trecho)
fig = plt.figure(figsize=(7.2, 5.9))
gs5 = fig.add_gridspec(2, 2, width_ratios=[2.2, 1], height_ratios=[3.1, 2.1], wspace=0.08, hspace=0.62)
axs = [fig.add_subplot(gs5[0, 0])]; axs.append(fig.add_subplot(gs5[0, 1], sharey=axs[0])); plt.setp(axs[1].get_yticklabels(), visible=False)
y = np.arange(len(rob))
for ax, vals, ref_, col, xmax, dx, tit in [(axs[0], [v for _, v in rob], REF5, BLUE, 2350, 25, "(a) C2: bike-share + public transport"),
                                           (axs[1], rob3, REF3, AQUA, 300, 4, "(b) C3: walk + bike-share + walk")]:
    for i, v in enumerate(vals):
        if v is None:
            ax.text(3 * dx, i, "n/a", va="center", fontsize=7, color=MUTED, style="italic")
            continue
        ax.barh(i, v, color=INK2 if i == 0 else col, height=0.6)
        d = (v - ref_) / ref_
        ax.text(v + dx, i, f"{v:,}" + ("" if i == 0 else f" ({'+' if d > 0 else '−'}{abs(d):.0%})"), va="center", fontsize=7, color=INK)
    ax.set_xlim(0, xmax); ax.grid(axis="x", color=GRID, lw=0.6); ax.set_axisbelow(True)
    ax.set_title(tit, fontsize=7.8, loc="left", color=INK)
axs[0].set_yticks(y); axs[0].set_yticklabels([n for n, _ in rob]); axs[0].invert_yaxis()
axs[0].set_xlabel("Confirmed gains (pairs)"); axs[1].set_xlabel("Gains over C1 (pairs)"); axs[1].set_xticks([0, 100, 200])
axc = fig.add_subplot(gs5[1, :])
_g2 = pd.read_sql("select pattern_c2, ganho_janela_s from rot_p3_resumo where ganho_confirmado = 1", db)
_n2 = _g2.pattern_c2.astype(str).str.zfill(2).map({"10": 1, "01": 1, "11": 2}).fillna(1)
_o3 = pd.read_sql("select porta_c1_melhor, porta_s_c1, porta_s_c from rot_p3_opcao_c where porta_s_c is not null", db)
_A3 = _o3.porta_c1_melhor.fillna(_o3.porta_s_c1)
xs = np.arange(0, 601, 5)
k2 = np.array([((_g2.ganho_janela_s - x_ * _n2) > 60).sum() for x_ in xs]) / len(_g2) * 100
k3 = np.array([(_A3.isna() | ((_A3 - (_o3.porta_s_c + x_)) > 60)).sum() for x_ in xs]) / REF3 * 100
axc.plot(xs / 60, k2, color=BLUE, lw=1.6, drawstyle="steps-post", label=f"C2 (reference {REF5:,})")
axc.plot(xs / 60, k3, color=AQUA, lw=1.6, drawstyle="steps-post", label=f"C3 (reference {REF3})")
axc.scatter([1, 1.5], [1342 / REF5 * 100, 1224 / REF5 * 100], s=22, c="white", edgecolors=INK, linewidths=0.8, zorder=5, label="Full re-routing (BSS_60_60, BSS_120_30)")
for xm, lab_ in [(1, "1 min at\neach dock"), (1.5, "2 min to\nfind a bike")]:
    axc.axvline(xm, color=GRID, lw=0.7, zorder=0)
for xm in [2, 5]:
    v2 = np.interp(xm * 60, xs, k2); axc.annotate(f"{v2:.0f}%", (xm, v2), xytext=(4, 4), textcoords="offset points", fontsize=6.8, color=BLUE)
axc.set_xlim(0, 10); axc.set_ylim(0, 105); axc.set_xticks(range(0, 11))
axc.set_xlabel("Extra time per bike-share leg beyond the reference 30 s + 30 s (min): finding a bike, docking, queuing"); axc.set_ylabel("Gains kept (%)")
axc.grid(color=GRID, lw=0.6); axc.set_axisbelow(True)
axc.set_title("(c) Gains kept as the time spent at the docks grows", fontsize=7.8, loc="left", color=INK)
axc.legend(fontsize=6.8, frameon=False, loc="upper right")
fig.text(0.01, -0.03, "* C2: compared with the same base runs without the W10/W15 walking frontier (1,637 confirmed gains), a −67% change.\n"
         "n/a: C3 does not use the timetable, so the return-departure test does not apply; LTS 3 was not run for C3.\n"
         "(c) Extra time added to the routed C2 and C3 trips; the circles are the two full re-routings, which match the curve.", fontsize=6.8, color=INK2)
save(fig, "fig5_robustness_rev4")

# ---------------- Fig. 6 — cobertura de docas e ganho por residência
# rev. 4 (07/12): layout da Fig. 1 (pedido de victor): mapa da cidade em largura total (a), detalhe de Centro, Zona Sul e Tijuca
# embaixo à esquerda (b), onde as residências e os anéis de C3 se sobrepõem, e gráfico por tercil (c) no espaço da legenda;
# base cinza e relevo da Fig. 1; residências menores; legenda agrupada sob títulos com contagens [n]
dres = pd.read_csv(P3 / "disparidades_residencias.csv")
dres = gpd.GeoDataFrame(dres, geometry=gpd.points_from_xy(dres.lon, dres.lat), crs=4326).to_crs(CRS)
d3 = pd.read_csv(P3 / "c3_disparidades_residencias.csv"); d3 = d3[d3.algum3.astype(bool)]
d3 = gpd.GeoDataFrame(d3, geometry=gpd.points_from_xy(d3.lon, d3.lat), crs=4326).to_crs(CRS)
bins = [-0.01, 0, 0.1, 0.25, 1]; RES_COL = ["white", "#8ec1ff", "#2a78d6", "#0d366b"]
dres["cl"] = pd.cut(dres.frac_pares_ganho, bins, labels=False)
COBCOL = "#eb6834"
_old6 = {k: getattr(_mo, k) for k in ["LAND", "SEA", "WATER", "GREEN", "CASE"]}
_mo.LAND, _mo.SEA, _mo.WATER, _mo.GREEN, _mo.CASE = "#f1f1ef", "#c9dbe6", "#c9dbe6", "#e2e5e0", "#dadada"
_t6 = _mo._cache.get("terra"); _mo._cache["terra"] = _uu(list(MUNI.geometry))


def _camadas6(ax, bb, k=1.0):
    draw_base(ax, bb, "cidade", escala=0.75 * k)
    _mo._patches(ax, list(_viz.geometry), "#e3e4e1", 0.6, rasterized=False)
    for p_ in (_div.geoms if hasattr(_div, "geoms") else [_div]):
        if p_.geom_type == "LineString":
            ax.plot(*p_.xy, color="#3f4447", lw=0.8, ls=(0, (4, 1.5, 1, 1.5)), zorder=3.85)
    ax.imshow(HILL, extent=HEXT, origin="upper", interpolation="bilinear", zorder=2.9, rasterized=True)
    _ag = _mo._camada("agua", bb)
    if len(_ag):
        _mo._patches(ax, _ag.geometry, "#c9dbe6", 3.15, ec="#8fadbf", lw=0.3)
    sem = H3[H3.cob == 0]; com = H3[H3.cob > 0]
    ax.add_collection(matplotlib.collections.PatchCollection([hex_poly(c_) for c_ in sem.cell], facecolor="#c9c6bc", edgecolor="white",
                                                             linewidth=0.2, alpha=0.55, zorder=3, rasterized=True))
    for c_, v_ in zip(com.cell, com.cob):  # opacidade pela parcela coberta da célula
        p_ = hex_poly(c_); p_.set(facecolor=COBCOL, edgecolor="white", linewidth=0.2, alpha=0.25 + 0.6 * v_, zorder=3.06); ax.add_patch(p_)
    for m in ["Commuter rail", "Metro"]:
        lines[lines.modo == m].plot(ax=ax, color="white", linewidth=LW1[m] * 0.6 + 1.0, zorder=Z1[m])
        lines[lines.modo == m].plot(ax=ax, color=LCOL1[m], linewidth=LW1[m] * 0.6, zorder=Z1[m] + 0.05)
    sz = [5, 7, 9, 11] if k == 1.0 else [11, 15, 19, 23]
    for kk, c in enumerate(RES_COL):
        g = dres[dres.cl == kk]
        ax.scatter(g.geometry.x, g.geometry.y, s=sz[kk], c=c, edgecolors=INK, linewidths=0.35 if k == 1.0 else 0.45, zorder=7 + kk * 0.01)
    ax.scatter(d3.geometry.x, d3.geometry.y, s=(20 if k == 1.0 else 48), facecolors="none", edgecolors=AQUA, linewidths=0.7 if k == 1.0 else 0.9, zorder=7.5)
    ax.scatter(pr.geometry.x, pr.geometry.y, s=(55 if k == 1.0 else 95), marker="*", c=INK, edgecolors="white", linewidths=0.6, zorder=8)
    ax.set_xlim(bb[0], bb[2]); ax.set_ylim(bb[1], bb[3]); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    for s_ in ax.spines.values():
        s_.set_visible(True); s_.set_color("#85928f"); s_.set_linewidth(0.6)


W6 = 7.2; AXW6 = 0.87 * W6; MH6 = AXW6 * (y1_ - y0_) / (x1_ - x0_)
HB6 = 2.75; DH6 = HB6 - 0.3; DW6 = DH6 * (DX[2] - DX[0]) / (DX[3] - DX[1])
FH6 = MH6 + 0.3 + HB6
fig = plt.figure(figsize=(W6, FH6))
ax = fig.add_axes([0.065, (HB6 + 0.12) / FH6, 0.87, MH6 / FH6])
_camadas6(ax, BOUNDS1)
_tit6 = [matplotlib.patheffects.withStroke(linewidth=1.8, foreground="white")]
ax.add_patch(mpatches.Rectangle((DX[0], DX[1]), DX[2] - DX[0], DX[3] - DX[1], fill=False, ec="#1f2427", lw=0.9, zorder=11))
ax.text(DX[0] - 300, DX[3] - 300, "b", ha="right", va="top", fontsize=8, fontweight="bold", color="#1f2427", zorder=11, path_effects=_tit6)
ax.text(0.008, 0.012, "a", transform=ax.transAxes, ha="left", va="bottom", fontsize=8, fontweight="bold", color="#1f2427", zorder=11, path_effects=_tit6)
ax.text(0.032, 0.015, "Dock coverage and each residence's share of trips with a C2 gain", transform=ax.transAxes, ha="left", va="bottom",
        fontsize=6.6, color="#1f2427", zorder=11, path_effects=_tit6)
_escala(ax, x1_ - 13500, y0_ + 1500, 10, 450, (0, 2.5, 5, 10))
ax.text(655000, 7448600, "Atlantic Ocean", ha="center", va="center", fontsize=7, style="italic", color="#4f7790", zorder=9)
axd = fig.add_axes([0.065, 0.02 / FH6, DW6 / W6, DH6 / FH6])
_camadas6(axd, DX, k=1.55)
axd.text(0.0, 1.015, "b", transform=axd.transAxes, ha="left", va="bottom", fontsize=8, fontweight="bold", color="#1f2427")
axd.text(0.06, 1.018, "Detail: Centro, Zona Sul and Tijuca", transform=axd.transAxes, ha="left", va="bottom", fontsize=6.6, color="#1f2427")
_escala(axd, DX[2] - 3400, DX[1] + 600, 2, 160, (0, 0.5, 1, 2))
for k_ in _old6:
    setattr(_mo, k_, _old6[k_])
if _t6 is None:
    _mo._cache.pop("terra", None)
else:
    _mo._cache["terra"] = _t6
# legenda (coluna estreita) e gráfico (c) no espaço da legenda da Fig. 1
lx6 = 0.065 + DW6 / W6 + 0.28 / W6
LW6 = 1.95 / W6
la = fig.add_axes([lx6, 0.02 / FH6, LW6, (DH6 + 0.15) / FH6]); la.axis("off")
def _leg6(handles, title, y):
    lg = la.legend(handles=handles, title=title, loc="upper left", bbox_to_anchor=(0.0, y), frameon=False, fontsize=6.3, title_fontsize=6.6,
                   alignment="left", handlelength=1.6, labelspacing=0.45, borderaxespad=0)
    lg.get_title().set_fontweight("bold"); la.add_artist(lg)
_ncl = dres.cl.value_counts()
_leg6([Patch(fc=COBCOL, alpha=0.75, ec="white", label="Residents ≤ 600 m from a station\n(darker: larger share)"),
       Patch(fc="#c9c6bc", alpha=0.7, ec="white", label="No resident ≤ 600 m")], "Dock coverage (H3 res. 8)", 1.0)
_leg6([Line2D([], [], marker="o", ls="", ms=2.6 + 0.5 * kk, mfc=c, mec=INK, mew=0.4, label=f"{l} [{_ncl.get(kk, 0)}]")
       for kk, (c, l) in enumerate(zip(RES_COL, ["No C2 gain", "C2 gain in ≤ 10% of trips", "10–25% of trips", "> 25% of trips"]))] +
      [Line2D([], [], marker="o", ls="", ms=5, mfc="none", mec=AQUA, mew=0.8, label=f"With a C3 gain [{len(d3)}]")], "Sampled residences", 0.75)
_leg6([Line2D([], [], color=LCOL1["Commuter rail"], lw=1.6, label="Commuter rail"), Line2D([], [], color=LCOL1["Metro"], lw=1.6, label="Metro"),
       Line2D([], [], marker="*", ls="", ms=7, mfc=INK, mec="white", label=f"University building [{len(pr)}]")], "Reference", 0.33)
# (c) gráfico por tercil
cx0 = lx6 + LW6 + 0.42 / W6
axc6 = fig.add_axes([cx0, 0.32 / FH6, 0.985 - cx0, (DH6 - 0.45) / FH6])
J = json.loads((P3 / "disparidades_p3.json").read_text(encoding="utf-8"))
v = J["pop_com_doca_600m_pct_por_renda"]; g6 = J["amostra_E1_doca_perto"]["frac_pares_com_ganho_por_renda_pct"]
J3 = json.loads((P3 / "c3_cenario_proprio.json").read_text(encoding="utf-8")); g63 = J3["disp_E1"]["frac_pares_c3_por_renda_pct"]
x = np.arange(3); w = 0.26
for dx, vals, col, labl in [(-w, v, COBCOL, "Residents ≤ 600 m\nfrom a station"), (0, g6, BLUE, "Trips with a C2 gain\n(dock near home, E1)"),
                            (w, g63, AQUA, "Trips with a C3 gain\n(dock near home, E1)")]:
    axc6.bar(x + dx, [vals[k] for k in ["R1", "R2", "R3"]], w, color=col, label=labl)
    for i, k in enumerate(["R1", "R2", "R3"]):
        axc6.text(i + dx, vals[k] + 0.7, f"{vals[k]:.1f}", ha="center", fontsize=5.6, color=INK)
axc6.set_xticks(x); axc6.set_xticklabels(["R1 low", "R2 middle", "R3 high"], fontsize=6.3)
axc6.tick_params(axis="y", labelsize=6); axc6.set_ylabel("%", fontsize=6.5); axc6.set_ylim(0, 42)
axc6.grid(axis="y", color=GRID, lw=0.5); axc6.set_axisbelow(True)
axc6.legend(fontsize=5.7, frameon=False, loc="upper left", handlelength=1.1, labelspacing=0.55, borderaxespad=0.1)
axc6.text(0.0, 1.03, "c", transform=axc6.transAxes, ha="left", va="bottom", fontsize=8, fontweight="bold", color="#1f2427")
axc6.text(0.09, 1.035, "By income tercile", transform=axc6.transAxes, ha="left", va="bottom", fontsize=6.6, color="#1f2427")
fig.text(0.985, -0.035, "Coverage: population-weighted, census cells (IBGE 2022). Basemap: OpenStreetMap contributors, Nov 2026. Stations: Tembici, 12 Nov 2026.",
         fontsize=4.8, color="#46525a", ha="right", va="bottom")
for ext in ("png", "pdf"):
    fig.savefig(OUT / f"fig6_disparities_rev4.{ext}", dpi=300, bbox_inches="tight", pad_inches=0.03)
plt.close(fig); print("ok fig6_disparities_rev4")

# ---------------- Fig. 7 — comprometimento de renda
T = json.loads((P3 / "auditoria_tarifas_p3.json").read_text(encoding="utf-8"))
# rev. 2 (03/12): C3 com plano mensal (R$ 43,90/mês, sem tarifa de TP), pares com C3 nos dois sentidos; igual nos três regimes de TP
_c3 = pd.read_sql("select origem_res, campus, sentido, porta_s_c from rot_p3_opcao_c where porta_s_c is not null", db)
_c3 = _c3.groupby(["origem_res", "campus"]).sentido.nunique().reset_index().query("sentido == 2")
_am = pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv").set_index("id")
_c3["compr"] = 43.90 / _c3.origem_res.map(_am.renda_media_resp) * 100; _c3["fx"] = _c3.origem_res.map(_am.faixa_renda)
c3m = _c3.groupby("fx").compr.median().to_dict(); c3n = _c3.groupby("fx").size().to_dict()
print("fig7 C3", {k: round(v, 1) for k, v in c3m.items()}, c3n)
x = np.arange(3); w = 0.27
fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.8), sharey=True)
for ax, (reg, nome) in zip(axs, [("BU", "Bilhete Único (reference)"), ("INTEG", "Integration removing paid boardings"), ("SEM_BU", "No integration")]):
    a = [T["comprometimento_mediano_c1"][f"{reg}|{k}"] * 100 for k in ["R1", "R2", "R3"]]
    b = [T["comprometimento_mediano_c2_mensal"][f"{reg}|{k}"] * 100 for k in ["R1", "R2", "R3"]]
    c = [c3m[k] for k in ["R1", "R2", "R3"]]
    for dx, vals, col in [(-w, a, BLUE), (0, b, ORANGE), (w, c, AQUA)]:
        ax.bar(x + dx, vals, w, color=col)
        for i in range(3):
            ax.text(i + dx, vals[i] + 0.5, f"{vals[i]:.1f}", ha="center", fontsize=5.8, color=INK)
    ax.set_xticks(x); ax.set_xticklabels(["R1", "R2", "R3"]); ax.set_title(nome, fontsize=7.5, loc="left", color=INK)
    ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True)
axs[0].set_ylabel("Median share of income (%)"); axs[0].set_ylim(0, 30)
fig.legend(handles=[Patch(color=BLUE, label="C1 (public transport)"), Patch(color=ORANGE, label="C2 with monthly bike plan"),
                    Patch(color=AQUA, label=f"C3 with monthly bike plan only [{sum(c3n.values())} pairs]")],
           loc="lower center", ncol=3, frameon=False, fontsize=7.2, bbox_to_anchor=(0.5, -0.06))
fig.tight_layout(rect=(0, 0.04, 1, 1))
save(fig, "fig7_income_commitment_rev4")  # rev4 (07/12): tarifa social do trem
