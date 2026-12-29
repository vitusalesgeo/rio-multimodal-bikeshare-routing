"""rev3 (11/12/2026): mar e baías com cor de água no mapa-base. Cópia de fig_docas_rev2.py (preservado)."""
# Fig. "Por onde passam os ganhos": (a) mapa das docas e trechos de bicicleta dos ganhos confirmados de C2 na Zona Sul;
# (b) pares de docas mais usados. Usa docas_utilidade.csv (docas_utilidade.py) e rot_p3_resumo. 08/12/2026.
import json, sqlite3, zipfile
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.patheffects as pe
from matplotlib.lines import Line2D
from shapely.geometry import LineString
import sys
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D))
import mapa_osm as _mo
from mapa_osm import draw_base

CONS = D.parent; P3 = CONS / "roteamento_p3"; OUT = D / "figuras"; CRS = 31983
INK, INK2 = "#0b0b0b", "#52514e"
BIKE, NEAR, FAR = "#1baf7a", "#2a78d6", "#9a9a94"
METRO, TREM = "#d62728", "#262626"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"], "font.size": 7})
_mo.LAND, _mo.SEA, _mo.WATER, _mo.GREEN = "#f1f1ef", "#c9dbe6", "#c9dbe6", "#e2e5e0"

db = sqlite3.connect(f"file:{(CONS / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
r = pd.read_sql("select campus, ret1_c2, dev1_c2, ret2_c2, dev2_c2 from rot_p3_resumo where ganho_confirmado = 1", db)
a = pd.concat([r[["campus", "ret1_c2", "dev1_c2"]].set_axis(["campus", "ret", "dev"], axis=1),
               r[["campus", "ret2_c2", "dev2_c2"]].set_axis(["campus", "ret", "dev"], axis=1)]).dropna()
a["k"] = ["|".join(sorted([x, y])) for x, y in zip(a.ret, a.dev)]
NT = len(a)
pares = a.groupby("k").agg(n=("campus", "size"), campus=("campus", lambda s: s.mode().iat[0])).sort_values("n", ascending=False).reset_index()

doc = pd.read_csv(D / "docas_utilidade.csv")
doc = gpd.GeoDataFrame(doc, geometry=gpd.points_from_xy(doc.lon, doc.lat), crs=4326).to_crs(CRS)
P = doc.set_index("id").geometry
NOME = doc.set_index("id").nome_estacao.str.replace(r"^\d+ - ", "", regex=True)
DEST_ID = {p_: f"D{i_}" for i_, p_ in enumerate(["P01", "P03", "P05", "P06", "P07", "P09", "P10", "P11", "P12", "P13"], 1)}
pr = pd.read_csv(CONS.parent / "banco_analitico/universo_v2/pontos_roteamento.csv", encoding="utf-8")
pr = pr[pr.id.isin(DEST_ID)]; pr = gpd.GeoDataFrame(pr, geometry=gpd.points_from_xy(pr.lon, pr.lat), crs=4326).to_crs(CRS)

# linhas de metrô e trem (GTFS da rede de referência)
z = zipfile.ZipFile(P3 / "rede_p3s_com_exec/rio_integrado_novembro_2026_conectores.zip")
rt = pd.read_csv(z.open("routes.txt"), dtype=str); rt = rt[rt.route_type.isin(["1", "2"])][["route_id", "route_type"]]
tr = pd.read_csv(z.open("trips.txt"), dtype=str, usecols=["route_id", "shape_id"]).merge(rt, on="route_id").drop_duplicates("shape_id")
sh = pd.read_csv(z.open("shapes.txt"), dtype={"shape_id": str}); sh = sh[sh.shape_id.isin(tr.shape_id)].sort_values(["shape_id", "shape_pt_sequence"])
geo = sh.groupby("shape_id").apply(lambda g: LineString(zip(g.shape_pt_lon, g.shape_pt_lat))).rename("geometry").reset_index()
LIN = gpd.GeoDataFrame(tr.merge(geo, on="shape_id"), geometry="geometry", crs=4326).to_crs(CRS)

# extensão: docas dos 8 pares mais usados, com folga, proporção fixa
top_ids = sorted({i for k in pares.k.head(8) for i in k.split("|")})
xs = [P[i].x for i in top_ids]; ys = [P[i].y for i in top_ids]
cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
hw = (max(xs) - min(xs)) / 2 + 900; hh = max((max(ys) - min(ys)) / 2 + 700, hw * 0.55)
BB = (cx - hw, cy - hh, cx + hw, cy + hh)
dentro = pares.k.map(lambda k: all(BB[0] <= P[i].x <= BB[2] and BB[1] <= P[i].y <= BB[3] for i in k.split("|")))
print("trechos no recorte:", int(pares.n[dentro].sum()), "de", NT, f"({100 * pares.n[dentro].sum() / NT:.1f}%)")

W = 7.2; AW = 4.2; AH = AW * (BB[3] - BB[1]) / (BB[2] - BB[0])
fig = plt.figure(figsize=(W, AH + 0.35))
ax = fig.add_axes([0.0, 0.0, AW / W, AH / (AH + 0.35)])
draw_base(ax, BB, "bairro", escala=0.55)
for t_, c_, lw_ in (("2", TREM, 1.8), ("1", METRO, 1.8)):
    g_ = LIN[LIN.route_type == t_]
    g_.plot(ax=ax, color="white", linewidth=lw_ + 1.0, zorder=4); g_.plot(ax=ax, color=c_, linewidth=lw_, zorder=4.05)
# trechos de bicicleta: retas entre docas, espessura pelo número de trechos
NMIN = 3  # pares com menos trechos ficam de fora do mapa, para não poluir
for _, p_ in pares[pares.n >= NMIN].iterrows():
    i, j = p_.k.split("|")
    ax.plot([P[i].x, P[j].x], [P[i].y, P[j].y], color=BIKE, lw=0.4 + 5.5 * (p_.n / pares.n.max()) ** 0.7, alpha=0.85, solid_capstyle="round", zorder=5)
# docas: todas em cinza; as usadas, com área pelo número de ganhos e cor pela distância a uma estação de metrô/trem/BRT/VLT
doc_b = doc[doc.geometry.x.between(BB[0], BB[2]) & doc.geometry.y.between(BB[1], BB[3])]
nu = doc_b[doc_b.ganhos == 0]
ax.scatter(nu.geometry.x, nu.geometry.y, s=5, c="white", edgecolors=FAR, linewidths=0.5, zorder=6)
us = doc_b[doc_b.ganhos > 0].sort_values("ganhos", ascending=False)
ax.scatter(us.geometry.x, us.geometry.y, s=8 + 0.55 * us.ganhos, c=np.where(us.dist_est_m <= 300, NEAR, "white"),
           edgecolors=np.where(us.dist_est_m <= 300, "white", NEAR), linewidths=0.8, zorder=7)
halo = [pe.withStroke(linewidth=1.8, foreground="white")]
OFF = {"S146": (0, 13, "center"), "S82": (9, -4, "left"), "S131": (-13, -1, "right"), "S25": (2, 14, "center"), "S47": (8, 6, "left"),
       "S373": (2, -17, "center"), "S83": (-6, -9, "right"), "S58": (8, -7, "left")}
for i in us.id.head(7):
    dx, dy, ha = OFF.get(i, (6, 4, "left"))
    ax.annotate(NOME[i], (P[i].x, P[i].y), xytext=(dx, dy), textcoords="offset points", ha=ha, va="center",
                fontsize=5.8, color=INK, zorder=9, path_effects=halo)
prb = pr[pr.geometry.x.between(BB[0], BB[2]) & pr.geometry.y.between(BB[1], BB[3])]
ax.scatter(prb.geometry.x, prb.geometry.y, s=110, marker="*", c=INK, edgecolors="white", linewidths=0.7, zorder=8)
for did, pt in zip(prb.id, prb.geometry):
    ax.annotate(DEST_ID[did], (pt.x, pt.y), xytext={"P07": (-7, -7), "P03": (5, 5)}.get(did, (-5, 4)), textcoords="offset points", ha="left" if did == "P03" else "right", fontsize=6.2, fontweight="bold", color=INK, zorder=9, path_effects=halo)
ax.set_xlim(BB[0], BB[2]); ax.set_ylim(BB[1], BB[3]); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
for s_ in ax.spines.values():
    s_.set_color("#85928f"); s_.set_linewidth(0.6)
sx, sy = BB[2] - 1300, BB[1] + 250
ax.plot([sx, sx + 1000], [sy, sy], color="#3a3f42", lw=0.9, zorder=10); ax.text(sx + 500, sy + 90, "1 km", ha="center", va="bottom", fontsize=6, zorder=10, path_effects=halo)
ax.text(0.0, 1.01, "a", transform=ax.transAxes, fontsize=8, fontweight="bold", va="bottom")
ax.text(0.04, 1.012, "Bike legs of confirmed C2 gains: Centre, South Zone and Tijuca", transform=ax.transAxes, fontsize=6.8, va="bottom")
bx_leg = fig.add_axes([AW / W + 0.03, 0.0, 1 - AW / W - 0.03, 0.30]); bx_leg.axis("off")
bx_leg.legend(handles=[Line2D([], [], color=BIKE, lw=3, label=f"Bike leg between docks (width: number;\n pairs with ≥ {NMIN} legs)"),
                   Line2D([], [], marker="o", ls="", ms=6, mfc=NEAR, mec="white", label="Dock ≤ 300 m from a rail/metro/BRT/LRT station"),
                   Line2D([], [], marker="o", ls="", ms=6, mfc="white", mec=NEAR, mew=0.8, label="Other dock used (size: gains)"),
                   Line2D([], [], marker="o", ls="", ms=3, mfc="white", mec=FAR, label="Dock not used by any gain"),
                   Line2D([], [], color=METRO, lw=1.8, label="Metro"), Line2D([], [], color=TREM, lw=1.8, label="Commuter rail"), Line2D([], [], marker="*", ls="", ms=7, mfc=INK, mec="white", label="Destination (Table 1)")],
          loc="upper left", fontsize=5.8, frameon=False, borderaxespad=0, handlelength=1.8)

# (b) pares de docas mais usados
bx = fig.add_axes([AW / W + 0.235, 0.40, 1 - AW / W - 0.25, AH / (AH + 0.35) - 0.45])
T = pares.head(8).iloc[::-1]
lab = [f"{NOME[k.split('|')[0]]} – {NOME[k.split('|')[1]]}" for k in T.k]
pct = 100 * T.n / NT
bx.barh(range(len(T)), pct, color=BIKE, height=0.65)
for y_, (v_, n_, c_) in enumerate(zip(pct, T.n, T.campus)):
    bx.text(v_ + 0.6, y_, f"{v_:.1f}% ({n_}) → {DEST_ID[c_]}", va="center", fontsize=5.6, color=INK2)
bx.set_yticks(range(len(T))); bx.set_yticklabels(lab, fontsize=5.6)
bx.set_xlim(0, pct.max() * 1.55); bx.set_xlabel("Share of bike legs in confirmed gains (%)", fontsize=6)
bx.tick_params(axis="x", labelsize=5.8)
for s_ in ("top", "right"):
    bx.spines[s_].set_visible(False)
bx.text(-0.02, 1.03, "b", transform=bx.transAxes, fontsize=8, fontweight="bold", va="bottom", ha="right")
bx.text(0.0, 1.03, f"Most used dock pairs (top 3: {100 * pares.n.head(3).sum() / NT:.1f}%; top 10: {100 * pares.n.head(10).sum() / NT:.1f}% of {NT:,} legs)", transform=bx.transAxes, fontsize=6.8, va="bottom")
for ext in ("png", "pdf"):
    fig.savefig(OUT / f"fig8_docks_rev3.{ext}", dpi=300, bbox_inches="tight", pad_inches=0.03)
print("pares top8", pares.head(8).assign(pct=lambda d: (100 * d.n / NT).round(1)).to_dict(orient="records"))
