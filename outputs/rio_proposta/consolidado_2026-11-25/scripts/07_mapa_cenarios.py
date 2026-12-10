"""Mapa da amostra por cenário (E1/E2/E3), com destaque das origens que dependem das docas-ilha de Madureira."""
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

OUT = Path.home() / "Documents/Codex/2026-09-07/files-mentioned-by-the-user-rdt2026/outputs/rio_proposta/consolidado_2026-11-25"
GPKG = OUT / "rio_consolidado.gpkg"
b = gpd.read_file(Path.home() / "Downloads/RJ_bairros_CD2022.gpkg")
b = b[b[next(c for c in b.columns if c.upper() == "CD_MUN")].astype(str) == "3304557"].to_crs(31983)
a = gpd.read_file(GPKG, layer="amostra_cenarios")
docas = gpd.read_file(GPKG, layer="estacoes_bss")
dest = gpd.read_file(GPKG, layer="destinos")
e3 = {"P03", "P05", "P07", "P09", "P13"}
cores = {"E1_first_mile": ("#6a3d9a", "E1 · doca até 600 m · 10 prédios"),
         "E2_transicao": ("#e6a23c", "E2 · doca 600–1.500 m · 10 prédios"),
         "E3_last_mile": ("#2e6da4", "E3 · doca acima de 1.500 m · 5 prédios com doca")}
fig, ax = plt.subplots(figsize=(13, 8), dpi=150)
b.boundary.plot(ax=ax, color="#dddddd", linewidth=0.3)
b.dissolve().boundary.plot(ax=ax, color="#555555", linewidth=0.8)
docas.plot(ax=ax, color="#222222", markersize=2, alpha=0.6, zorder=3)
for k, (c, _) in cores.items():
    a[a.cenario == k].plot(ax=ax, color=c, markersize=14, edgecolor="white", linewidth=0.3, zorder=4)
a[a.doca_ilha == 1].plot(ax=ax, facecolor="none", edgecolor="red", markersize=40, linewidth=0.8, zorder=5)
for _, d in dest.iterrows():
    ax.scatter(d.geometry.x, d.geometry.y, marker="*", s=180, color="black" if d["id"] in e3 else "white",
               edgecolors="black", linewidths=0.8, zorder=6)
    ax.annotate(d["id"], (d.geometry.x, d.geometry.y), xytext=(5, 5), textcoords="offset points", fontsize=8, zorder=7)
h = [Line2D([], [], marker="o", ls="", color=c, markersize=7, label=f"{lab} ({(a.cenario == k).sum()})") for k, (c, lab) in cores.items()]
h += [Line2D([], [], marker="o", ls="", mfc="none", mec="red", markersize=8, label=f"depende das docas do Parque Madureira ({int(a.doca_ilha.sum())})"),
      Line2D([], [], marker=".", ls="", color="#222222", label="doca Bike Itaú (402)"),
      Line2D([], [], marker="*", ls="", color="black", markersize=11, label="prédio com doca a pé (E1–E3)"),
      Line2D([], [], marker="*", ls="", mfc="white", mec="black", markersize=11, label="prédio sem doca a pé (E1–E2)")]
ax.legend(handles=h, loc="lower left", fontsize=8)
ax.set_title(f"Amostra por cenário · {len(a)} origens · 12.240 pares C1 · 11.190 pares C2", loc="left", fontsize=13)
ax.set_axis_off()
fig.tight_layout()
dst = OUT / "mapas/amostra_cenarios_2026-11-25.png"
fig.savefig(dst, facecolor="white")
print(dst)
