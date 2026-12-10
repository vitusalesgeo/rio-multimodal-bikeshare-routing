"""Figura dos destinos sobre a ortofoto 2024 do IPP (07/12/2026, pedidos do victor).

Fonte da imagem: Mosaico de true-ortofotos 2024, Instituto Pereira Passos (IPP/PCRJ), 15 cm, licença CC BY 4.0,
serviço https://pgeo3.rio.rj.gov.br/arcgis/rest/services/Imagens/Mosaico_2024/ImageServer.
rev3 (07/12): só os pontos de destino (a entrada usada no roteamento), numerados de 1 a 10, e as docas do Bike Rio;
sem prédio, sem caminhada interna e sem caminhos (victor: deslocamentos internos não entram na representação).
Recortes de 400 x 400 m centrados no destino, a 0,5 m/pixel, em figuras/ortofotos_ipp2024/ (baixados uma vez).
"""
import time, urllib.parse, urllib.request
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd
from PIL import Image
from pyproj import Transformer

D = Path(__file__).resolve().parent
F = D / "figuras"
OUT = F / "ortofotos_ipp2024"; OUT.mkdir(parents=True, exist_ok=True)
SERV = "https://pgeo3.rio.rj.gov.br/arcgis/rest/services/Imagens/Mosaico_2024/ImageServer/exportImage"
MEIO = 200.0; PX = 800
tr = Transformer.from_crs(4326, 31983, always_xy=True)
NUM = {"P01": 1, "P03": 2, "P05": 3, "P06": 4, "P07": 5, "P09": 6, "P10": 7, "P11": 8, "P12": 9, "P13": 10}
NOMES = {"P01": "UFRJ, Cidade Universitária", "P03": "UFRJ, Praia Vermelha", "P05": "UERJ, Maracanã",
         "P06": "UERJ, Campo Grande", "P07": "PUC-Rio, Gávea", "P09": "UFRJ, Centro",
         "P10": "CEFET/RJ, Maria da Graça", "P11": "IFRJ, Realengo", "P12": "UNISUAM, Bonsucesso", "P13": "UVA, Barra"}
LAR = "#E8572A"

ent = pd.read_csv(F / "predios_entradas.csv").set_index("id")
doc = pd.read_csv(F / "estacoes_bss.csv")
dp = pd.read_csv(F / "predios_docas.csv").set_index("id")
mins = {"P03": 3, "P05": 3, "P07": 1, "P09": 0, "P13": 5}  # Tabela 1, coluna Doca (min)
doc["x"], doc["y"] = tr.transform(doc.lon.values, doc.lat.values)


def baixar(pid, cx, cy):
    f = OUT / f"{pid}_ipp2024.jpg"
    if f.exists():
        return f
    q = urllib.parse.urlencode({"bbox": f"{cx - MEIO},{cy - MEIO},{cx + MEIO},{cy + MEIO}", "bboxSR": 31983, "imageSR": 31983,
                                "size": f"{PX},{PX}", "format": "jpg", "compressionQuality": 85, "f": "image"})
    req = urllib.request.Request(f"{SERV}?{q}", headers={"User-Agent": "AcademicFigureScript/1.0"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        b = resp.read()
    if not b.startswith(b"\xff\xd8"):
        raise RuntimeError(f"{pid}: resposta não é JPEG: {b[:200]!r}")
    f.write_bytes(b); time.sleep(2)
    return f


fig, axs = plt.subplots(2, 5, figsize=(7.2, 3.35))
for ax, pid in zip(axs.ravel(), NUM):
    x, y = tr.transform(ent.loc[pid, "lon"], ent.loc[pid, "lat"])
    ext = (x - MEIO, x + MEIO, y - MEIO, y + MEIO)
    ax.imshow(np.asarray(Image.open(baixar(pid, x, y))), extent=ext)
    m = 0.9 * MEIO
    vis = doc[doc.x.between(x - m, x + m) & doc.y.between(y - m, y + m)]
    ax.scatter(vis.x, vis.y, s=14, facecolor=LAR, edgecolor="white", linewidth=0.6, zorder=3)
    dsel = dp.loc[pid, "doca_saida"]
    if isinstance(dsel, str):
        d = doc.set_index("doca").loc[dsel]
        if max(abs(d.x - x), abs(d.y - y)) > m:  # doca fora do recorte: seta na direção dela
            ang = np.arctan2(d.y - y, d.x - x)
            ax.annotate("", xy=(x + 0.9 * MEIO * np.cos(ang), y + 0.9 * MEIO * np.sin(ang)), xytext=(x, y),
                        arrowprops=dict(arrowstyle="->", color=LAR, lw=1.2), zorder=4)
        else:
            ax.scatter([d.x], [d.y], s=46, facecolor=LAR, edgecolor="white", linewidth=1.2, zorder=4)
        rot = f"dock: {mins[pid]} min walk"
    else:
        rot = "no dock nearby"
    ax.scatter([x], [y], s=60, facecolor="white", edgecolor="black", linewidth=1.0, zorder=6)
    ax.text(x, y, str(NUM[pid]), fontsize=4.6, ha="center", va="center", zorder=7, fontweight="bold")
    ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3]); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_linewidth(0.4)
    ax.set_title(f"{NUM[pid]}  {NOMES[pid]}", fontsize=5.6, loc="left", pad=2)
    ax.text(0.03, 0.04, rot, transform=ax.transAxes, fontsize=5.2, color="white",
            bbox=dict(boxstyle="round,pad=0.2", facecolor="black", alpha=0.55, linewidth=0))
a0 = axs[0, 0]; x0 = a0.get_xlim()[1] - 130; y0 = a0.get_ylim()[1] - 35
a0.plot([x0, x0 + 100], [y0, y0], color="white", lw=1.5); a0.text(x0 + 50, y0 + 12, "100 m", color="white", fontsize=5, ha="center")
fig.legend(handles=[Line2D([], [], marker="o", ls="", mfc="white", mec="black", ms=7, label="Destination"),
                    Line2D([], [], marker="o", ls="", mfc=LAR, mec="white", ms=7, label="Nearest dock"),
                    Line2D([], [], marker="o", ls="", mfc=LAR, mec="white", ms=4, label="Other Bike Rio docks"),
                    Line2D([], [], color=LAR, lw=1.2, marker=">", ms=3, label="Direction of nearest dock (outside frame)")],
           loc="lower center", ncol=4, frameon=False, fontsize=5.8, bbox_to_anchor=(0.5, 0.0))
fig.tight_layout(rect=(0, 0.04, 1, 1), w_pad=0.3, h_pad=0.6)
for e in ("pdf", "png"):
    fig.savefig(F / f"fig_predios_ortofoto_rev3.{e}", dpi=300)
print("ok")
