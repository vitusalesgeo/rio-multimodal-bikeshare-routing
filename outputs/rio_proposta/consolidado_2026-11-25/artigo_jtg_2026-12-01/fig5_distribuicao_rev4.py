"""Fig. 5 (distribuição do ganho confirmado), rev. 4 (10/12/2026): rótulos por ponta em vez de primeira/última milha
(E1 dock near home, E2, E3 campus end only) e nota de que ida e volta seguem regras de partida diferentes. Resto igual a figuras_artigo.py."""
from pathlib import Path
import sqlite3
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
import pandas as pd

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

r = pd.read_sql("select cenario, sentido, ganho_janela_s from rot_p3_resumo where ganho_confirmado = 1", db)
r["g"] = r.ganho_janela_s / 60
# rev. 2 (03/12): C3 (a pé + bike compartilhada + a pé) também, contra o mesmo C1 de referência (porta_c1_melhor), como em c3_cenario_proprio.py
r3 = pd.read_sql("select cenario, sentido, porta_c1_melhor, porta_s_c, c_vence_a from rot_p3_opcao_c where c_vence_a = 1", db)
r3["g"] = (r3.porta_c1_melhor - r3.porta_s_c) / 60
lab = {"E1_first_mile": "E1 dock near home", "E2_transicao": "E2 dock 0.6–1.5 km", "E3_last_mile": "E3 campus end only"}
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
fig.text(0.5, -0.11, "E1: dock within 600 m of home (bike at the home end, the campus end or both); E3: no dock within 1.5 km (bike only at the campus end). Morning and return follow different departure rules: compare within each direction.", ha="center", fontsize=6.8, color=INK2)
save(fig, "fig3_gain_distribution_rev4")
