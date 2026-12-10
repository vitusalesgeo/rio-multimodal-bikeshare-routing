"""Mapa de visualização da amostra 2026-11-25: três painéis (renda, caminhada à alta capacidade, doca).

Uso (raiz do projeto): python outputs/rio_proposta/consolidado_2026-11-25/scripts/05_mapa_amostra.py
"""
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

OUT = Path.home() / "Documents/Codex/2026-09-07/files-mentioned-by-the-user-rdt2026/outputs/rio_proposta/consolidado_2026-11-25"
GPKG = OUT / "rio_consolidado.gpkg"
(OUT / "mapas").mkdir(exist_ok=True)

bairros = gpd.read_file(Path.home() / "Downloads/RJ_bairros_CD2022.gpkg")
col_mun = next(c for c in bairros.columns if c.upper() == "CD_MUN")
bairros = bairros[bairros[col_mun].astype(str) == "3304557"].to_crs(31983)
mun = bairros.dissolve()
a = gpd.read_file(GPKG, layer="amostra_origens")
a["geometry"] = a.geometry.centroid
docas = gpd.read_file(GPKG, layer="estacoes_bss")
dest = gpd.read_file(GPKG, layer="destinos")

paineis = [
    ("faixa_renda", "Renda do responsável (tercis)",
     {"R1": ("#c0392b", "R1 · até R$ 2.123"), "R2": ("#e6a23c", "R2 · R$ 2.123–3.431"), "R3": ("#2e6da4", "R3 · acima de R$ 3.431")}),
    ("faixa_tp", "Caminhada até BRT, metrô, trem ou VLT",
     {"AC_ate10": ("#1b7f5f", "até 10 min"), "AC_10a20": ("#8fbf4d", "10 a 20 min"), "AC_acima20": ("#b5651d", "acima de 20 min")}),
    ("faixa_doca", "Distância à doca pela rede",
     {"D_ate600": ("#6a3d9a", "até 600 m"), "D_600a1500": ("#b294c7", "600 a 1.500 m"), "D_acima1500": ("#9e9e9e", "acima de 1.500 m")}),
]
fig, axs = plt.subplots(3, 1, figsize=(12, 19), dpi=150)
for ax, (col, titulo, cores) in zip(axs, paineis):
    bairros.boundary.plot(ax=ax, color="#d9d9d9", linewidth=0.3, zorder=1)
    mun.boundary.plot(ax=ax, color="#555555", linewidth=0.8, zorder=2)
    docas.plot(ax=ax, color="#222222", markersize=1.2, alpha=0.5, zorder=3)
    for k, (c, _) in cores.items():
        a[a[col] == k].plot(ax=ax, color=c, markersize=9, edgecolor="white", linewidth=0.2, zorder=4)
    dest.plot(ax=ax, color="black", marker="*", markersize=150, edgecolor="white", linewidth=0.6, zorder=5)
    for _, d in dest.iterrows():
        ax.annotate(d["id"], (d.geometry.x, d.geometry.y), xytext=(4, 4), textcoords="offset points", fontsize=7, zorder=6)
    h = [Line2D([], [], marker="o", ls="", color=c, markersize=6, label=f"{lab} ({(a[col] == k).sum()})") for k, (c, lab) in cores.items()]
    h += [Line2D([], [], marker=".", ls="", color="#222222", label="doca Bike Itaú (402)"),
          Line2D([], [], marker="*", ls="", color="black", markersize=10, label="prédio de destino (10)")]
    ax.legend(handles=h, loc="lower left", fontsize=8, frameon=True)
    ax.set_title(titulo, fontsize=12, loc="left")
    ax.set_axis_off()
fig.suptitle(f"Amostra de origens 2026-11-25 · {len(a)} células H3 r10 · 27 estratos", fontsize=14, x=0.02, ha="left")
fig.text(0.02, 0.005, "Fontes: Censo 2022 (IBGE), CNEFE 2022, GTFS integrado nov/2026, GBFS Bike Itaú. EPSG:31983.", fontsize=7, color="#666666")
fig.tight_layout(rect=(0, 0.01, 1, 0.98))
dst = OUT / "mapas/amostra_origens_2026-11-25.png"
fig.savefig(dst, facecolor="white")
print(dst)
