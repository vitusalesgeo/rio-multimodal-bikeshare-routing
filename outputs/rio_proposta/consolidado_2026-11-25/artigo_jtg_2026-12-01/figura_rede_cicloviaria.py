"""Figura do artigo: exposição dos trechos de bicicleta à infraestrutura cicloviária (09/12/2026).
Painéis (a) e (b) de roteamento_p3/rede_cicloviaria_2026-12-09/scripts/05_figura.py (o mapa, painel c, fica fora por espaço),
na largura do artigo e com rótulos em inglês, como as demais figuras. Lê só viagens_bike_infra.csv; não altera a pasta da análise.
Saída: figuras/fig8_rede_cicloviaria_rev1.pdf/.png."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

D = Path(__file__).resolve().parent
SRC = D.parent / "roteamento_p3" / "rede_cicloviaria_2026-12-09"
OUT = D / "figuras"
for f in ("fig8_rede_cicloviaria_rev1.pdf", "fig8_rede_cicloviaria_rev1.png"):
    assert not (OUT / f).exists(), f"já existe: {f}"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"], "font.size": 7,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#888", "axes.labelcolor": "#333",
                     "xtick.color": "#555", "ytick.color": "#333"})
V = pd.read_csv(SRC / "viagens_bike_infra.csv")
V["m_seg"] = V.m_ciclovia + V.m_passeio_compartilhado
CL = [("m_seg", "Cycle track / shared path", "#1b7837", None), ("m_ciclofaixa", "Painted lane", "#5aae61", None),
      ("m_ciclorrota", "Shared lane / bike route", "#a6dba0", None), ("m_sem", "No infrastructure", "#d4d4d4", None),
      ("m_empurrando_via_rapida", "Bike pushed (expressway)", "#f0f0f0", "////")]


def comp(g):
    return [g[k].sum() / g.comp_m.sum() * 100 for k, *_ in CL]


grupos = [("C2, all feasible", V[V.cenario_bike == "C2"]), ("C2, confirmed gain", V[(V.cenario_bike == "C2") & V.ganho]),
          ("C3, all feasible", V[V.cenario_bike == "C3"]), ("C3, gain", V[(V.cenario_bike == "C3") & V.ganho])]
g2 = V[(V.cenario_bike == "C2") & V.ganho]
grupos2 = ([(a, g2[g2.AP == a]) for a in ["AP1", "AP2", "AP3", "AP4", "AP5"]] + [(f"Income {r}", g2[g2.faixa_renda == r]) for r in ["R1", "R2", "R3"]]
           + [(e.split("_")[0], g2[g2.cenario == e]) for e in ["E1_first_mile", "E2_transicao", "E3_last_mile"]])
fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.1), gridspec_kw=dict(width_ratios=[1, 1.05], wspace=0.78))


def barras(ax, gs, titulo):
    y = np.arange(len(gs))[::-1]
    for j, (nm, g) in enumerate(gs):
        left = 0; c_ = comp(g)
        for (k, lab, col, h), v in zip(CL, c_):
            ax.barh(y[j], v, left=left, color=col, hatch=h, edgecolor="white" if h is None else "#9a9a9a", linewidth=0.6 if h is None else 0.3, height=0.68)
            left += v
        inf = sum(c_[:3]); ax.text(inf + 1.2, y[j], f"{inf:.0f}%", va="center", fontsize=6.2, color="#222")
    ax.set_yticks(y); ax.set_yticklabels([f"{nm}  (n={len(g):,})" for nm, g in gs], fontsize=6.4); ax.set_xlim(0, 100)
    ax.set_xlabel("% of distance ridden", fontsize=6.6); ax.tick_params(axis="x", labelsize=6.2)
    ax.set_title(titulo, loc="left", fontsize=7.4, fontweight="bold")


barras(axs[0], grupos, "(a) Bike-share legs by alternative")
barras(axs[1], grupos2, "(b) C2 with confirmed gain, by group")
fig.legend(handles=[Patch(facecolor=c, hatch=h, edgecolor="#9a9a9a" if h else c, label=l) for _, l, c, h in CL], loc="upper center",
           bbox_to_anchor=(0.5, 1.02), ncol=5, frameon=False, fontsize=6.2, handlelength=1.4, columnspacing=1.0)
fig.subplots_adjust(top=0.84, left=0.21, right=0.98, bottom=0.14)
for ext in ("pdf", "png"):
    fig.savefig(OUT / f"fig8_rede_cicloviaria_rev1.{ext}", dpi=300)
print("ok", [(n, len(g), round(sum(comp(g)[:3]), 1)) for n, g in grupos])
