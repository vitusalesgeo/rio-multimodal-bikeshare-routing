"""Fig. 0 (08/12/2026, pedido do victor): fluxograma da arquitetura do trabalho, no início de Métodos.
Mesma paleta e fonte de figuras_artigo.py; rótulos em inglês, como as demais figuras. Números de seção fixos:
conferir se a numeração do main_pt.tex mudar. Saída: figuras/fig0_workflow.(png|pdf)"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

D = Path(__file__).resolve().parent; OUT = D / "figuras"; OUT.mkdir(exist_ok=True)
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
SEQ = ["#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b"]
INK, INK2, MUTED, GRID, BASE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"], "font.size": 8})

fig, ax = plt.subplots(figsize=(7.2, 6.0)); ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")


def box(x, y, w, h, title, sub="", fc="white", ec=BASE, tc=INK, sc=INK2, sec="", tfs=7.6):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=1.2", fc=fc, ec=ec, lw=0.8))
    if sub:
        ax.text(x + w / 2, y + h - 1.2, title, ha="center", va="top", fontsize=tfs, fontweight="bold", color=tc)
        ax.text(x + w / 2, y + h - 4.6 - 2.7 * title.count("\n"), sub, ha="center", va="top", fontsize=6.6, color=sc, linespacing=1.2)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=7.6, fontweight="bold", color=tc)
    if sec:
        ax.text(x + w - 0.6, y + 0.9, sec, ha="right", va="bottom", fontsize=6.2, color=sc, style="italic")


def arrow(x0, y0, x1, y1):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", color=INK2, lw=0.9, shrinkA=0, shrinkB=0))


def stage(y, label):
    ax.text(-0.5, y, label, ha="left", va="center", fontsize=6.8, color=MUTED, rotation=90)


# 1. dados
stage(91, "Data")
ins = [("Homes", "702 origins (CNEFE)\n27 groups (3×3×3:\nincome, station, dock)", "§3.1"),
       ("Destinations", "10 university\ncampus entrances", "§3.1"),
       ("Timetable", "Integrated GTFS\nThu 12 Nov 2026\n+ GPS variants", "§3.2"),
       ("Streets", "OpenStreetMap\n+ terrain (FABDEM)", "§3.2"),
       ("Bike-share", "402 Bike Rio\ndocks", "§3.2")]
w, gap, x = 17.2, 1.8, 4
for t, s, sec in ins:
    box(x, 82.5, w, 15, t, s, fc="#f4f3ef", sec=sec)
    arrow(x + w / 2, 84, x + w / 2 if False else 52, 78.6) if False else None
    x += w + gap
arrow(52, 82.1, 52, 79.2)
# 2. rede
stage(74.5, "Network")
box(4, 70, 94, 8.6, "Network preparation", "Fast roads closed to bikes · restricted areas closed · walking connectors in integrated terminals",
    fc=SEQ[0], ec=SEQ[1], sec="§4.3")
arrow(52, 69.6, 52, 67.6)
# 3. alternativas
stage(57, "Routing")
alts = [("C1\nWALK + PT + WALK", "reference", GRID, INK, INK2),
        ("C2\nBIKE-SHARE + PT", "bike at home end,\ndestination end, or both", ORANGE, "white", "white"),
        ("C3\nWALK + BIKE-SHARE + WALK", "direct ride up to 30 min", AQUA, "white", "white")]
x = 4
for t, s, fc, tc, sc in alts:
    box(x, 55.6, 30, 11.4, t, s, fc=fc, ec=fc, tc=tc, sc=sc, tfs=6.7)
    x += 32
ax.text(51, 52.9, "Door to door on the timetable (R5 / RAPTOR): arrive by 08:00, leave at 16:40\nsix runs per pair recover the trade-off between time, boardings and walking  ·  §4.1, §4.4",
        ha="center", va="center", fontsize=6.5, color=INK2)
arrow(52, 50.4, 52, 47.8)
# 4. escolha
stage(43.5, "Choice")
box(4, 39.2, 94, 8.6, "Path choice and plausibility", "Lowest generalized cost (time, boardings, walking, fare) · rules vs short boardings, detours",
    fc=SEQ[0], ec=SEQ[1], sec="§4.2, §4.4")
arrow(52, 38.8, 52, 34.8)
# 5. ganho confirmado
stage(30.5, "Gain")
box(4, 26.2, 94, 8.6, "Confirmed gain", "C2 (or C3) beats the strictest C1 (chosen, fastest, best in a 45-min departure window) by more than 60 s",
    fc=SEQ[4], ec=SEQ[4], tc="white", sc="white", sec="§4.2")
# 6. análises
stage(12, "Analyses")
outs = [("How often and why", "share of pairs, size,\nmechanisms", "§5.1–5.2"),
        ("Fares, full day", "fare regimes, bike plans,\nshare of income", "§4.5, §5.3"),
        ("Robustness", "parameters, dock time,\nLTS 3, bus GPS", "§4.8, §5.4"),
        ("Who gains", "dock coverage,\nweighted gains", "§5.5–5.8")]
w, x = 22.4, 4
for t, s, sec in outs:
    box(x, 5, w, 13.5, t, s, fc="white", ec=SEQ[2], sec=sec)
    arrow(x + w / 2, 25.8, x + w / 2, 18.9)
    x += w + 1.47
for ext in ("png", "pdf"):
    fig.savefig(OUT / f"fig0_workflow.{ext}", dpi=300, bbox_inches="tight")
print("ok fig0_workflow")


