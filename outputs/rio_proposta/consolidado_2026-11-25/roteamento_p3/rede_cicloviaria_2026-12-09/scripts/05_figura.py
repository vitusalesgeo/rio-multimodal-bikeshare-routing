import sys, numpy as np, pandas as pd, geopandas as gpd, matplotlib.pyplot as plt
from matplotlib.patches import Patch
BASE, DIR, OUT = sys.argv[1:4]
V = pd.read_csv(f"{OUT}/viagens_bike_infra.csv")
plt.rcParams.update({"font.size": 8.5, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#888", "axes.labelcolor": "#333", "xtick.color": "#555", "ytick.color": "#333"})
CL = [("m_seg", "Ciclovia / passeio compartilhado", "#1b7837", None), ("m_ciclofaixa", "Ciclofaixa", "#5aae61", None), ("m_ciclorrota", "Ciclorrota / faixa compartilhada", "#a6dba0", None),
      ("m_sem", "Sem infraestrutura", "#d4d4d4", None), ("m_empurrando_via_rapida", "Bike empurrada (via expressa)", "#f0f0f0", "////")]
V["m_seg"] = V.m_ciclovia + V.m_passeio_compartilhado
def comp(g): return [g[k].sum() / g.comp_m.sum() * 100 for k, *_ in CL]
grupos = [("C2 – todas válidas", V[V.cenario_bike == "C2"]), ("C2 – ganho confirmado", V[(V.cenario_bike == "C2") & V.ganho]),
          ("C3 – todas", V[V.cenario_bike == "C3"]), ("C3 – ganho", V[(V.cenario_bike == "C3") & V.ganho])]
g2 = V[(V.cenario_bike == "C2") & V.ganho]
grupos2 = [(f"{a}", g2[g2.AP == a]) for a in ["AP1", "AP2", "AP3", "AP4", "AP5"]] + [(f"Renda {r}", g2[g2.faixa_renda == r]) for r in ["R1", "R2", "R3"]] + \
          [(e.split("_")[0], g2[g2.cenario == e]) for e in ["E1_first_mile", "E2_transicao", "E3_last_mile"]]
fig = plt.figure(figsize=(12, 10), dpi=200); gs_ = fig.add_gridspec(2, 2, height_ratios=[1, 1.15], wspace=0.55, hspace=0.25)
axs = [fig.add_subplot(gs_[0, 0]), fig.add_subplot(gs_[0, 1]), fig.add_subplot(gs_[1, :])]
def barras(ax, gs, titulo):
    y = np.arange(len(gs))[::-1]
    for j, (nm, g) in enumerate(gs):
        left = 0
        for (k, lab, col, h), v in zip(CL, comp(g)):
            ax.barh(y[j], v, left=left, color=col, hatch=h, edgecolor="white" if h is None else "#9a9a9a", linewidth=0.8 if h is None else 0.3, height=0.68)
            left += v
        inf = sum(comp(g)[:3]); ax.text(inf + 1, y[j], f"{inf:.0f}%", va="center", fontsize=7.5, color="#222")
    ax.set_yticks(y); ax.set_yticklabels([f"{nm}  (n={len(g)})" for nm, g in gs]); ax.set_xlim(0, 100); ax.set_xlabel("% da distância pedalada")
    ax.set_title(titulo, loc="left", fontsize=9.5)
barras(axs[0], grupos, "(a) Trechos de bicicleta por cenário")
barras(axs[1], grupos2, "(b) C2 com ganho confirmado, por estrato")
axs[0].legend(handles=[Patch(facecolor=c, hatch=h, edgecolor="#9a9a9a" if h else c, label=l) for _, l, c, h in CL], loc="lower left", bbox_to_anchor=(0, 1.08), ncol=5, frameon=False, fontsize=8)
# (c) mapa
ax = axs[2]
e = pd.read_pickle(f"{DIR}/arcos.pkl"); inf = e[e.infra.isin(["ciclovia", "passeio_compartilhado", "ciclofaixa", "ciclorrota"])]
from shapely.geometry import LineString
gi = gpd.GeoDataFrame(inf[["infra"]], geometry=[LineString([(a, b), (c, d)]) for a, b, c, d in zip(inf.x1, inf.y1, inf.x2, inf.y2)], crs=31983)
ap = gpd.read_file(f"{BASE}/artigo_jtg_2026-12-01/basemap/areas_planejamento_rio.gpkg").to_crs(31983)
ap.plot(ax=ax, facecolor="#fafafa", edgecolor="#b5b5b5", linewidth=0.5)
gi.plot(ax=ax, color="#5aae61", linewidth=0.5)
tr = gpd.read_file(f"{DIR}/trechos_pen1.0.gpkg")
used = pd.concat([g2[["ret1_c2", "dev1_c2"]].set_axis(["ret", "dev"], axis=1), g2[["ret2_c2", "dev2_c2"]].set_axis(["ret", "dev"], axis=1)]).dropna().value_counts().rename("n").reset_index()
tu = tr.merge(used, on=["ret", "dev"])
tu.plot(ax=ax, color="#2b2b2b", linewidth=0.4 + 1.6 * np.sqrt(tu.n / tu.n.max()), alpha=0.85)
for _, r in ap.iterrows():
    p = r.geometry.representative_point(); ax.text(p.x, p.y, r.AP, fontsize=7, color="#777", ha="center", clip_on=True)
xmin, ymin, xmax, ymax = tu.total_bounds; ax.set_xlim(xmin - 1500, xmax + 1500); ax.set_ylim(ymin - 1500, ymax + 1500); ax.set_axis_off()
ax.set_title("(c) Trechos de bike dos C2 com ganho confirmado (preto; espessura = nº de viagens) × infraestrutura cicloviária OSM (verde)", loc="left", fontsize=9.5)
fig.text(0.01, 0.06, "Fonte: rotas doca→doca recalculadas na rede OSM do modelo (12 km/h, relevo FABDEM, sem vias expressas); infraestrutura cicloviária pelas tags OSM "
         "(highway=cycleway; cycleway=track/lane/shared_lane; bicycle=designated). OpenStreetMap contributors (ODbL).", fontsize=7, color="#555")
fig.savefig(f"{OUT}/fig_rede_cicloviaria_trechos_bike.png", bbox_inches="tight")
