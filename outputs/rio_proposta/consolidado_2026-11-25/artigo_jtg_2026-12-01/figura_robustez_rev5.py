"""Fig. 8 do artigo (robustez), rev5 (10/12/2026), a partir do bloco Fig. 5 de figuras_artigo.py (rev4, preservada).
Mudanças pedidas pelo autor: rótulos sem os códigos internos (BSS_60_60, BSS_120_30) e coerentes com o eixo de (c);
um só percentual na nota do LTS 3; 78%, 49% e 17% anotados em (c); títulos dos painéis maiores que os rótulos; menos espaço
vazio entre (a)/(b) e (c); eixo de (c) encurtado."""
from pathlib import Path
import sqlite3

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent; OUT = D / "figuras"; CONS = D.parent
BLUE, AQUA = "#2a78d6", "#1baf7a"
INK, INK2, MUTED, GRID, BASE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"], "font.size": 8,
                     "axes.edgecolor": BASE, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": "white", "axes.facecolor": "white",
                     "axes.unicode_minus": True})
db = sqlite3.connect(f"file:{(CONS / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)

REF5 = 1710
rob = [("Reference", REF5), ("Full early-arrival discount (μ = 1)", 1724), ("Network without executive buses", 1627),
       ("Without fragile return gains", 1593), ("+1 min per bike leg (60 s + 60 s at docks)", 1342), ("No early-arrival discount (μ = 0)", 1264),
       ("+1.5 min per bike leg (120 s + 30 s at docks)", 1224), ("Cycling limited to LTS 3*", 542)]
REF3 = 194
rob3 = [REF3, 196, 197, None, 131, 154, 111, None]

fig = plt.figure(figsize=(7.2, 5.1))
gs5 = fig.add_gridspec(2, 2, width_ratios=[2.2, 1], height_ratios=[3.0, 2.0], wspace=0.08, hspace=0.42)
axs = [fig.add_subplot(gs5[0, 0])]; axs.append(fig.add_subplot(gs5[0, 1], sharey=axs[0])); plt.setp(axs[1].get_yticklabels(), visible=False)
y = np.arange(len(rob))
for ax, vals, ref_, col, xmax, dx, tit in [(axs[0], [v for _, v in rob], REF5, BLUE, 2350, 25, "(a) C2: bike-share + public transport"),
                                           (axs[1], rob3, REF3, AQUA, 300, 4, "(b) C3: walk + bike-share + walk")]:
    for i, v in enumerate(vals):
        if v is None:
            ax.text(3 * dx, i, "n/a", va="center", fontsize=6.8, color=MUTED, style="italic")
            continue
        ax.barh(i, v, color=INK2 if i == 0 else col, height=0.6)
        d = (v - ref_) / ref_
        if ax is axs[0] and i == 7:  # LTS 3: só a comparação justa, com a mesma base sem a fronteira W10/W15
            d = (v - 1637) / 1637
        ax.text(v + dx, i, f"{v:,}" + ("" if i == 0 else f" ({'+' if d > 0 else '−'}{abs(d):.0%})"), va="center", fontsize=6.8, color=INK)
    ax.set_xlim(0, xmax); ax.grid(axis="x", color=GRID, lw=0.6); ax.set_axisbelow(True)
    ax.set_title(tit, fontsize=8.6, fontweight="bold", loc="left", color=INK)
    ax.tick_params(labelsize=7)
axs[0].set_yticks(y); axs[0].set_yticklabels([n for n, _ in rob], fontsize=7.2); axs[0].invert_yaxis()
axs[0].set_xlabel("Confirmed gains (pairs)", fontsize=7.4); axs[1].set_xlabel("Gains over C1 (pairs)", fontsize=7.4); axs[1].set_xticks([0, 100, 200])
axc = fig.add_subplot(gs5[1, :])
_g2 = pd.read_sql("select pattern_c2, ganho_janela_s from rot_p3_resumo where ganho_confirmado = 1", db)
_n2 = _g2.pattern_c2.astype(str).str.zfill(2).map({"10": 1, "01": 1, "11": 2}).fillna(1)
_o3 = pd.read_sql("select porta_c1_melhor, porta_s_c1, porta_s_c from rot_p3_opcao_c where porta_s_c is not null", db)
_A3 = _o3.porta_c1_melhor.fillna(_o3.porta_s_c1)
xs = np.arange(0, 601, 5)
k2 = np.array([((_g2.ganho_janela_s - x_ * _n2) > 60).sum() for x_ in xs]) / len(_g2) * 100
k3 = np.array([(_A3.isna() | ((_A3 - (_o3.porta_s_c + x_)) > 60)).sum() for x_ in xs]) / REF3 * 100
assert len(_g2) == REF5, len(_g2)
axc.plot(xs / 60, k2, color=BLUE, lw=1.6, drawstyle="steps-post", label=f"C2 (reference {REF5:,})")
axc.plot(xs / 60, k3, color=AQUA, lw=1.6, drawstyle="steps-post", label=f"C3 (reference {REF3})")
axc.scatter([1, 1.5], [1342 / REF5 * 100, 1224 / REF5 * 100], s=22, c="white", edgecolors=INK, linewidths=0.8, zorder=5,
            label="C2, full re-routing (+1 and +1.5 min)")
for xm in (1, 1.5):
    axc.axvline(xm, color=GRID, lw=0.7, zorder=0)
for xm, off in [(1, (6, 4)), (2, (4, 4)), (5, (4, 4))]:
    v2 = np.interp(xm * 60, xs, k2)
    axc.annotate(f"{v2:.0f}%", (xm, v2), xytext=off, textcoords="offset points", fontsize=6.8, color=BLUE, fontweight="bold")
    print("mantidos C2", xm, round(v2, 1))
axc.set_xlim(0, 10); axc.set_ylim(0, 105); axc.set_xticks(range(0, 11))
axc.set_xlabel("Extra time per bike-share leg (min)", fontsize=7.4); axc.set_ylabel("Gains kept (%)", fontsize=7.4)
axc.tick_params(labelsize=7)
axc.grid(color=GRID, lw=0.6); axc.set_axisbelow(True)
axc.set_title("(c) Gains kept as the time spent at the docks grows", fontsize=8.6, fontweight="bold", loc="left", color=INK)
axc.legend(fontsize=6.6, frameon=False, loc="upper right")
fig.text(0.01, -0.035, "* Compared with base runs without the W10/W15 walking frontier (1,637 confirmed gains): −67%.\n"
         "n/a: C3 does not use the timetable, so the return-departure test does not apply; LTS 3 was not run for C3.\n"
         "(c) Time added to each bike leg of the routed trips, beyond the reference 30 s to pick up and 30 s to drop off (finding a bike, docking,\n"
         "queuing); the circles are the two full re-routings, which match the curve.", fontsize=6.3, color=INK2)
for ext in ("png", "pdf"):
    out = OUT / f"fig5_robustness_rev5.{ext}"
    assert not out.exists(), out
    fig.savefig(out, dpi=300, bbox_inches="tight")
print("ok fig5_robustness_rev5")
