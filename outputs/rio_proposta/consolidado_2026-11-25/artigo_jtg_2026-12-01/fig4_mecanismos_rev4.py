"""Fig. 4 rev4 (10/12/2026): cópia de fig4_mecanismos_rev3.py com os 4 casos em destinos distintos (pasta v9)."""
"""Fig. 4 rev3 (10/12/2026): cópia de fig4_mecanismos_rev2.py com o caso (c) trocado por O0395 (Lapa) -> P07, volta (pasta v8)."""
"""Fig. 4 rev2 (10/12/2026): bloco da Fig. 4 de figuras_artigo.py (preservado, linhas 597–685) com o caso (a) trocado por
O0464 (Barros Filho) -> P07, volta, lido de roteamento_p3/exemplos_kml_p3_v9_2026-12-10_destinos. Saída: figuras/fig4_mechanisms_rev2.pdf/.png."""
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



z = zipfile.ZipFile(P3 / "rede_p3s_com_exec/rio_integrado_novembro_2026_conectores.zip")
routes = pd.read_csv(z.open("routes.txt"), dtype=str).set_index("route_id")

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


casos = [("exemplos_kml_p3_v9_2026-12-10_destinos", "exemplos.csv", "F9A_TRILHO", "(a) Access to a better line (rail) · D6 UFRJ Centro → São Cristóvão (return)"),
         ("exemplos_kml_p3_v9_2026-12-10_destinos", "exemplos.csv", "F9B_ESPERA", "(b) Shorter wait and shorter access to the same line · D5 PUC-Rio → Maracanã (return)"),
         ("exemplos_kml_p3_v9_2026-12-10_destinos", "exemplos.csv", "F9C_MESMAS", "(c) Shorter access to the same lines · D8 IFRJ Realengo → Gávea (return)"),
         ("exemplos_kml_p3_v9_2026-12-10_destinos", "exemplos.csv", "F9D_ALIMENTADOR", "(d) Replacing a feeder bus · D2 UFRJ Praia Vermelha → Barra da Tijuca (return)")]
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
save(fig, "fig4_mechanisms_rev4")
