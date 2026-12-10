"""Suavização gaussiana do MDT FABDEM para remover o resíduo de edificações em áreas planas densas (Copacabana/Ipanema/Leblon
ficaram +13% no pedal contra a rede plana), preservando as encostas (escala de centenas de metros a km).
Gera versões com sigma de 3 e 6 pixels (~90 e ~180 m). Saídas: dados_brutos/mde/mdt_rio_fabdem_suav{3,6}_4326.tif"""
from pathlib import Path
import numpy as np
import rasterio
from scipy import ndimage

D = Path.home() / "Documents/Codex/2026-09-07/files-mentioned-by-the-user-rdt2026/outputs/rio_proposta/consolidado_2026-11-25/dados_brutos/mde"
with rasterio.open(D / "mdt_rio_fabdem_4326.tif") as r:
    a = r.read(1).astype("float32"); prof = r.profile; nod = r.nodata
valid = a != nod
fill = np.where(valid, a, 0.0)
for sg in (3, 6):
    num = ndimage.gaussian_filter(fill, sg); den = ndimage.gaussian_filter(valid.astype("float32"), sg)
    s = np.where(valid, num / np.maximum(den, 1e-6), nod).astype("float32")
    prof.update(dtype="float32")
    with rasterio.open(D / f"mdt_rio_fabdem_suav{sg}_4326.tif", "w", **prof) as w:
        w.write(s, 1)
    print("ok sigma", sg)
