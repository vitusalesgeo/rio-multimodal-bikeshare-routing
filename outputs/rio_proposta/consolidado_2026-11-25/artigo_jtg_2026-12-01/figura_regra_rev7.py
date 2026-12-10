"""Fig. "três alternativas" (fig2_selection_rule), rev7 (09/12/2026).
Mesmo conteúdo da rev4 (figuras_artigo.py), mas as cadeias de caixas passam a ocupar a largura toda (x de 40 a 100),
para a figura não ficar com o desenho deslocado à esquerda e um vazio à direita (pedido do autor: centralizar).
Grava em arquivo novo; não sobrescreve a rev4."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = Path(__file__).resolve().parent / "figuras"
NAME = "fig2_selection_rule_rev7"
for ext in ("png", "pdf"):
    assert not (OUT / f"{NAME}.{ext}").exists(), f"{NAME}.{ext} já existe"
BLUE, ORANGE = "#2a78d6", "#eb6834"
INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#898781", "#e1e0d9"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"], "font.size": 9})

fig, ax = plt.subplots(figsize=(7.2, 4.15)); ax.set_xlim(0, 100); ax.set_ylim(0, 67); ax.axis("off")
X0 = 40
WS, WL = 12, 25  # rev6: 12 + 4 + 25 + 4 + 12 = 57 -> a cadeia termina em x = 97 (a rev5, até 100, cortava a borda das caixas da direita)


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
rows = [("C1   Walk + PT + walk", "Reference", "", 57, [("Walk", Wc, WS), ("Public transport", BLUE, WL), ("Walk", Wc, WS)]),
        ("C2   Bike-share + PT", "Compared with C1", "first mile (pattern 10)", 44, [("Bike", ORANGE, WS), ("Public transport", BLUE, WL), ("Walk", Wc, WS)]),
        ("", "", "last mile (pattern 01)", 37, [("Walk", Wc, WS), ("Public transport", BLUE, WL), ("Bike", ORANGE, WS)]),
        ("", "", "both ends (pattern 11)", 30, [("Bike", ORANGE, WS), ("Public transport", BLUE, WL), ("Bike", ORANGE, WS)]),
        ("C3   Walk + bike-share + walk", "Compared with C1", "", 16, [("Walk", Wc, WS), ("Bike-share ≤ 30 min", ORANGE, WL), ("Walk", Wc, WS)])]
for lab, sub, pat, y, items in rows:
    if lab:
        ax.text(0, y + 3.6, lab, fontsize=8.5, fontweight="bold", color=INK, va="center")
        ax.text(0, y + 0.9, sub, fontsize=7.5, color=INK2, va="center")
    if pat:
        ax.text(X0 - 1.5, y + 2.5, pat, fontsize=7, color=MUTED, va="center", ha="right")
    chain(y, items)
for y in (25.5, 53.5):
    ax.plot([0, 97.3], [y, y], color=GRID, lw=0.8, ls="--")
ax.text(0, 11.0, "C2 and C3: bike legs of 5–15 min (C2) or up to 30 min (C3); walk ≤ 10 min to the pick-up dock and ≤ 15 min from the drop-off dock;",
        fontsize=6.8, color=INK2)
ax.text(0, 7.6, "30 s to pick up and to drop off.", fontsize=6.8, color=INK2)  # rev7: nota quebrada em duas linhas, para não passar da largura do desenho
ax.text(0, 4.2, "C2 and C3 each count as a gain when they beat C1 by more than 60 s.", fontsize=6.8, color=INK2)
ax.text(0, 0.8, "For comparison with accessibility studies, the three are also combined: C2 if faster than C1; C3 if faster than C1 and C2.",
        fontsize=6.8, color=INK2)
for ext in ("png", "pdf"):
    fig.savefig(OUT / f"{NAME}.{ext}", dpi=300, bbox_inches="tight", pad_inches=0.04)
plt.close(fig); print("ok", NAME)
