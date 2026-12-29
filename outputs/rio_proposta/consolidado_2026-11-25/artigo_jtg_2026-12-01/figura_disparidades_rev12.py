"""rev12 (11/12/2026, pedido do victor): hierarquia de claridade monotônica com as cores escolhidas por ele (≥ 2/3 #635469, 1/3–2/3 #D6A7C8,
< 1/3 #F6C7AD, nenhum residente #787B78 bem translúcido = cinza claro); legenda reescrita, do mais coberto ao nenhum. Cópia da rev11 (preservada).
rev11 (11/12/2026, hex do victor): < 1/3 #635469, 1/3–2/3 #D6A7C8, ≥ 2/3 #F6C7AD, sem residente #787B78. Cópia da rev10 (preservada).
rev10 (11/12/2026, paleta do victor em imagem, mais roxo = mais perto da doca): ≥ 2/3 #522D60, 1/3–2/3 #80426E, < 1/3 #F2A67B,
sem residente a ≤ 600 m #FFD38B (hex amostrados do print); C3 com contorno laranja mais escuro (#C2410C), para não se confundir com o pêssego.
Cópia de figura_disparidades_rev9.py (preservado).
rev9 (11/12/2026, pedido do victor): classe ≥ 2/3 em #736d8a; legenda de C3 só com o contorno, sem preenchimento e sem nomear a cor.
Cópia de figura_disparidades_rev8.py (preservado).
rev8 (11/12/2026, pedido do victor): cobertura de docas em roxos translúcidos (as rosas destoavam do artigo); células sem residente
a até 600 m num cinza um pouco mais escuro que o fundo; ganho de C3 só pela borda, laranja (cor da bicicleta no artigo) e mais fina;
painel c alinhado aos limites dos mapas (base do mapa b, borda direita do mapa a). Cópia de figura_disparidades_rev7.py (preservado).
rev7 (11/12/2026, pedido do victor com paletas em imagem; hex estimados): cobertura de docas em 3 rosas (#FFE6EE, #FF9DBE, #F86A93);
residências em amarelo claro (sem ganho) e 3 verdes (#AEEBD7, #5BADA5, #2F7D74), contorno cinza fino; ganho de C3 com contorno #F2A900
mais grosso; painel c nas mesmas cores. Cópia de figura_disparidades_rev6.py (preservado); saída fig6_disparities_rev7.
rev6 da figura de disparidades (10/12/2026, a partir da rev5): cópia do preâmbulo e do bloco Fig. 1 (só para as camadas, sem gravar) e do bloco Fig. 6 de figuras_artigo.py.
Figuras do artigo JTG (01/12/2026), em inglês, para impressão: PNG 300 dpi + PDF vetorial em figuras/.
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
    pass  # Fig. 1 não é gravada aqui
_ib = (x0_ + 0.006 * (x1_ - x0_), y0_ + (0.993 - _lh) * (y1_ - y0_), x0_ + (0.006 + _lw) * (x1_ - x0_), y1_)
_hc = [hex_shp(c_).centroid for c_ in H39.cell]
print("hex sob a caixa a:", sum(_ib[0] <= p.x <= _ib[2] and _ib[1] <= p.y <= _ib[3] for p in _hc), "docas:", int(((docas.geometry.x.between(_ib[0], _ib[2])) & (docas.geometry.y.between(_ib[1], _ib[3]))).sum()))
fig.canvas.draw(); _r = fig.canvas.get_renderer(); print("titulo a cabe:", _ta.get_window_extent(_r).x1 < axl.get_window_extent(_r).x1 - 2)
plt.close(fig); print("ok fig1_study_area", [round(v) for v in DX])
for _e in ("png", "pdf"):
    pass
# ---------------- Fig. 10 (fig6_disparities) rev6 (10/12/2026), pedidos de victor:
# 1) estilo da Fig. 1 rev30: limites das AP (marrom, tracejado contínuo), estrelas amarelas com D1–D10, rosa dos ventos;
# 2) cobertura em 3 classes discretas e opacas (antes: opacidade contínua 0,25 + 0,6·parcela, que gerava tons fora da legenda);
# 3) ganho de C3 só pela borda do ponto, mais grossa (antes: anel verde);
# 4) classes de ganho de C2 com contraste maior (rampa azul ColorBrewer Blues espaçada);
# 5) painel (c) refeito: cobertura (residentes) e ganhos (pares) em eixos separados; ganhos divididos pela ponta usada.
dres = pd.read_csv(P3 / "disparidades_residencias.csv")
dres = gpd.GeoDataFrame(dres, geometry=gpd.points_from_xy(dres.lon, dres.lat), crs=4326).to_crs(CRS)
_d3 = pd.read_csv(P3 / "c3_disparidades_residencias.csv")
dres["c3"] = dres.id.map(_d3.set_index("id").algum3.astype(bool)).fillna(False).astype(bool)
bins = [-0.01, 0, 0.1, 0.25, 1]; RES_COL = ["#FFF3AE", "#AEEBD7", "#5BADA5", "#2F7D74"]  # rev7
dres["cl"] = pd.cut(dres.frac_pares_ganho, bins, labels=False)
COBK = [0, 1 / 3, 2 / 3, 1.0001]; COBCOLS = ["#F6C7AD", "#D6A7C8", "#635469"]; SEMCOL = "#787B78"; SEMALPHA = 0.32; COBALPHA = 0.78  # rev8: roxos translúcidos
H3["cobk"] = pd.cut(H3.cob, COBK, labels=False, right=False)
print("cobertura: celulas por classe", H3[H3.cob > 0].cobk.value_counts().sort_index().to_dict(), "sem", int((H3.cob == 0).sum()))
EDGE = "#6b6f73"; C3COL = "#C2410C"  # rev8: C3 = borda laranja (cor da bicicleta no artigo)
_old6 = {k: getattr(_mo, k) for k in ["LAND", "SEA", "WATER", "GREEN", "CASE"]}
_mo.LAND, _mo.SEA, _mo.WATER, _mo.GREEN, _mo.CASE = "#f1f1ef", "#c9dbe6", "#c9dbe6", "#e2e5e0", "#dadada"
_t6 = _mo._cache.get("terra"); _mo._cache["terra"] = _uu(list(MUNI.geometry))


def _camadas6(ax, bb, k=1.0, nomes=True):
    draw_base(ax, bb, "cidade", escala=0.75 * k)
    _mo._patches(ax, list(_viz.geometry), "#e3e4e1", 0.6, rasterized=False)
    for p_ in (_div.geoms if hasattr(_div, "geoms") else [_div]):
        if p_.geom_type == "LineString":
            ax.plot(*p_.xy, color="#3f4447", lw=0.8, ls=(0, (4, 1.5, 1, 1.5)), zorder=3.85)
    for p_ in (_apl.geoms if hasattr(_apl, "geoms") else [_apl]):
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
    _ag = _mo._camada("agua", bb)
    if len(_ag):
        _mo._patches(ax, _ag.geometry, "#c9dbe6", 3.15, ec="#8fadbf", lw=0.3)
    sem = H3[H3.cob == 0]
    ax.add_collection(matplotlib.collections.PatchCollection([hex_poly(c_) for c_ in sem.cell], facecolor=SEMCOL, edgecolor="white",
                                                             linewidth=0.2, alpha=SEMALPHA, zorder=3, rasterized=True))
    for kk, c in enumerate(COBCOLS):  # classes discretas e opacas: só as cores da legenda
        s = H3[(H3.cob > 0) & (H3.cobk == kk)]
        ax.add_collection(matplotlib.collections.PatchCollection([hex_poly(c_) for c_ in s.cell], facecolor=c, edgecolor="white",
                                                                 linewidth=0.2, alpha=COBALPHA, zorder=3.06, rasterized=True))
    for m in ["Commuter rail", "Metro"]:
        lines[lines.modo == m].plot(ax=ax, color="white", linewidth=LW1[m] * 0.5 + 0.9, zorder=Z1[m])
        lines[lines.modo == m].plot(ax=ax, color=LCOL1[m], linewidth=LW1[m] * 0.5, alpha=(0.75 if m == "Commuter rail" else 1.0), zorder=Z1[m] + 0.05)
    sz = [5, 7, 9, 11] if k == 1.0 else [11, 15, 19, 23]
    for kk, c in enumerate(RES_COL):
        for c3 in (False, True):
            g = dres[(dres.cl == kk) & (dres.c3 == c3)]
            ax.scatter(g.geometry.x, g.geometry.y, s=sz[kk], c=c, edgecolors=(C3COL if c3 else EDGE),
                       linewidths=((0.6 if k == 1.0 else 0.75) if c3 else (0.3 if k == 1.0 else 0.4)), zorder=7 + kk * 0.01 + (0.005 if c3 else 0))
    ax.scatter(pr.geometry.x, pr.geometry.y, s=(80 if k == 1.0 else 120), marker="*", c=STARCOL, edgecolors=INK, linewidths=0.7, zorder=8)
    for _did, _pt in zip(pr.id, pr.geometry):
        ax.annotate(DEST_ID[_did], (_pt.x, _pt.y), xytext=(3.2, 2.2), textcoords="offset points", fontsize=(5.0 if k == 1.0 else 5.6), fontweight="bold", color=INK,
                    ha="left", va="bottom", zorder=8.1, annotation_clip=True, path_effects=[matplotlib.patheffects.withStroke(linewidth=1.5, foreground="white")])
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
rn = 1150; cxn, cyn = x1_ - 16600, y0_ + 2300
ax.add_patch(mpatches.Circle((cxn, cyn), rn, fill=False, ec="#4a4f52", lw=0.8, zorder=10))
ax.add_patch(mpatches.Polygon([(cxn, cyn + rn * 0.85), (cxn - rn * 0.32, cyn - rn * 0.5), (cxn, cyn - rn * 0.2), (cxn + rn * 0.32, cyn - rn * 0.5)],
                              closed=True, fc="#4a4f52", ec="none", zorder=10))
ax.text(cxn, cyn + rn * 1.2, "N", ha="center", va="bottom", fontsize=6.5, color="#4a4f52", zorder=10)
_escala(ax, x1_ - 13500, y0_ + 1500, 10, 450, (0, 2.5, 5, 10))
ax.text(655000, 7448600, "Atlantic Ocean", ha="center", va="center", fontsize=7, style="italic", color="#4f7790", zorder=9)
axd = fig.add_axes([0.065, 0.02 / FH6, DW6 / W6, DH6 / FH6])
_camadas6(axd, DX, k=1.55, nomes=False)
axd.text(0.0, 1.015, "b", transform=axd.transAxes, ha="left", va="bottom", fontsize=8, fontweight="bold", color="#1f2427")
axd.text(0.06, 1.018, "Detail: Centro, Zona Sul and Tijuca", transform=axd.transAxes, ha="left", va="bottom", fontsize=6.6, color="#1f2427")
_escala(axd, DX[2] - 3400, DX[1] + 600, 2, 160, (0, 0.5, 1, 2))
for k_ in _old6:
    setattr(_mo, k_, _old6[k_])
if _t6 is None:
    _mo._cache.pop("terra", None)
else:
    _mo._cache["terra"] = _t6
lx6 = 0.065 + DW6 / W6 + 0.28 / W6
LW6 = 1.75 / W6
la = fig.add_axes([lx6, 0.02 / FH6, LW6, (DH6 + 0.15) / FH6]); la.axis("off")
def _leg6(handles, title, y):
    lg = la.legend(handles=handles, title=title, loc="upper left", bbox_to_anchor=(0.0, y), frameon=False, fontsize=6.0, title_fontsize=6.4,
                   alignment="left", handlelength=1.6, labelspacing=0.42, borderaxespad=0)
    lg.get_title().set_fontweight("bold"); la.add_artist(lg)
_ncl = dres.cl.value_counts(); _nk = H3[H3.cob > 0].cobk.value_counts()
_leg6([Patch(fc=COBCOLS[kk], alpha=COBALPHA, ec="white", label=l + f" [{_nk.get(kk, 0)}]") for kk, l in ((2, "Most (≥ 2/3)"), (1, "Some (1/3–2/3)"), (0, "Few (< 1/3)"))] +
      [Patch(fc=SEMCOL, alpha=SEMALPHA, ec="white", label=f"None [{int((H3.cob == 0).sum())}]")], "Residents within 600 m of a dock\n(share per H3 cell; [number of cells])", 1.0)
_leg6([Line2D([], [], marker="o", ls="", ms=2.6 + 0.5 * kk, mfc=c, mec=EDGE, mew=0.35, label=f"{l} [{_ncl.get(kk, 0)}]")
       for kk, (c, l) in enumerate(zip(RES_COL, ["No C2 gain", "C2 gain in ≤ 10% of trips", "10–25% of trips", "> 25% of trips"]))] +
      [Line2D([], [], marker="o", ls="", ms=4.2, mfc="none", mec=C3COL, mew=0.8, label=f"Also a C3 gain [{int(dres.c3.sum())}]")], "Sampled residences", 0.70)
_leg6([Line2D([], [], color=LCOL1["Commuter rail"], lw=1.3, alpha=0.75, label="Commuter rail"), Line2D([], [], color=LCOL1["Metro"], lw=1.3, label="Metro"),
       Line2D([], [], color=APCOL, lw=1.0, ls=(0, (4.0, 2.2)), dash_capstyle="butt", label="Planning area (AP)"),
       Line2D([], [], marker="*", ls="", ms=7.5, mfc=STARCOL, mec=INK, label=f"University building (D1–D10)")], "Reference", 0.30)
# (c) duas medidas, dois eixos: cobertura (parcela de residentes) e ganhos de C2 (parcela de pares), por tercil
J = json.loads((P3 / "disparidades_p3.json").read_text(encoding="utf-8"))
v = J["pop_com_doca_600m_pct_por_renda"]
JP = json.loads((P3 / "ponta_usada_2026-12-10" / "disparidades_pontas_2026-12-10.json").read_text(encoding="utf-8"))["todos"]
cx0 = lx6 + LW6 + 0.40 / W6
cw = (0.065 + 0.87) - cx0; cy = 0.02 / FH6; ch = (DH6 - 0.42) / FH6  # rev8: alinhado aos mapas
axc1 = fig.add_axes([cx0, cy, cw * 0.33, ch]); axc2 = fig.add_axes([cx0 + cw * 0.45, cy, cw * 0.55, ch])
RR = ["R1", "R2", "R3"]; x = np.arange(3)
axc1.bar(x, [v[r] for r in RR], 0.62, color=COBCOLS[2], alpha=COBALPHA)
for i, r in enumerate(RR):
    axc1.text(i, v[r] + 0.8, f"{v[r]:.1f}", ha="center", fontsize=5.4, color=INK)
axc1.set_ylim(0, 42); axc1.set_title("Residents ≤ 600 m\nfrom a station (%)", fontsize=5.9, color="#1f2427", loc="left", pad=3)
HOMEC, DESTC = "#2F7D74", "#AEEBD7"  # rev7: mesma família verde dos pontos
w = 0.36
for dx, key, lab in [(-0.2, "todas", "All"), (0.2, "E1", "E1")]:
    hc = [JP[key]["pct_pares_ganho_usando_casa_por_renda"][r] for r in RR]; dc = [JP[key]["pct_pares_ganho_so_destino_por_renda"][r] for r in RR]
    tot = [JP[key]["pct_pares_ganho_por_renda"][r] for r in RR]
    axc2.bar(x + dx, hc, w, color=HOMEC, edgecolor="white", linewidth=0.3)
    axc2.bar(x + dx, dc, w, bottom=hc, color=DESTC, edgecolor="white", linewidth=0.3)
    for i in range(3):
        axc2.text(i + dx, max(tot[i], hc[i] + dc[i]) + 0.5, f"{tot[i]:.1f}", ha="center", fontsize=5.0, color=INK)
        axc2.text(i + dx, -0.6, lab, ha="center", va="top", fontsize=4.9, color=INK2)
axc2.set_ylim(0, 29); axc2.set_title("Pairs with a C2 gain (%)", fontsize=5.9, color="#1f2427", loc="left", pad=3)
for a_ in (axc1, axc2):
    a_.set_xticks(x); a_.set_xticklabels(["R1\nlow", "R2\nmid.", "R3\nhigh"] if a_ is axc1 else ["R1\nlow", "R2\nmiddle", "R3\nhigh"], fontsize=5.6)
    a_.tick_params(axis="x", length=0, pad=(9 if a_ is axc2 else 2)); a_.tick_params(axis="y", labelsize=5.4)
    a_.grid(axis="y", color=GRID, lw=0.5); a_.set_axisbelow(True)
axc2.legend(handles=[Patch(fc=HOMEC, label="Uses dock near home"), Patch(fc=DESTC, label="Destination end only")], fontsize=5.2, frameon=False,
            loc="upper left", bbox_to_anchor=(0.0, 1.0), handlelength=1.0, labelspacing=0.35, borderaxespad=0.1)
fig.text(cx0 - 0.30 / W6, (0.02 + DH6 * 1.015) / FH6, "c", ha="left", va="bottom", fontsize=8, fontweight="bold", color="#1f2427")
fig.text(cx0 - 0.30 / W6 + 0.06 * DW6 / W6, (0.02 + DH6 * 1.018) / FH6, "By income tercile", ha="left", va="bottom", fontsize=6.6, color="#1f2427")
fig.text(cx0, -0.42 / FH6, "All: all 702 residences; E1: dock ≤ 600 m from home.\nPair shares population-weighted.", fontsize=4.8, color="#46525a", ha="left", va="bottom")
fig.text(0.065 + 0.87, -0.62 / FH6, "Coverage: population-weighted, census cells (IBGE 2022). Basemap: OpenStreetMap contributors, Nov 2026. Stations: Tembici, 12 Nov 2026.",
         fontsize=4.8, color="#46525a", ha="right", va="bottom")
for ext in ("png", "pdf"):
    fig.savefig(OUT / f"fig6_disparities_rev12.{ext}", dpi=300, bbox_inches="tight", pad_inches=0.03)
plt.close(fig); print("ok fig6_disparities_rev12")
