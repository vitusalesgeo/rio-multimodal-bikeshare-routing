"""MDE para a rede com relevo: extrai o .dem.tif das cenas ALOS PALSAR RTC (ASF), faz o mosaico, recorta para o bbox do
rio.osm.pbf (+ margem) e reprojeta para EPSG:4326, formato aceito pelo R5. Não altera os arquivos baixados.

Cenas: AP_26956_FBS_F6720_RT1 (leste, já existente) e AP_27204_FBS_F6720_RT1 (oeste, baixada em 25/11/2026).
Observação: segundo a ASF, o .dem.tif dos produtos RTC é o MDE usado na correção do terreno (SRTM reamostrado para
12,5 m); a resolução efetiva é ~30 m. Saída: dados_brutos/mde/mde_rio_alos_rtc_4326.tif + mde_metadados.json.
"""
from pathlib import Path
import hashlib
import json
import zipfile

import numpy as np
import rasterio
from rasterio.merge import merge
from rasterio.warp import calculate_default_transform, reproject, Resampling, transform_bounds

DL = Path.home() / "Downloads"
OUT = Path.home() / "Documents/Codex/2026-09-07/files-mentioned-by-the-user-rdt2026/outputs/rio_proposta/consolidado_2026-11-25/dados_brutos/mde"
OUT.mkdir(parents=True, exist_ok=True)
BBOX = (-43.846 - 0.02, -23.128 - 0.02, -43.050 + 0.02, -22.701 + 0.02)  # bbox do recorte OSM + ~2 km


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


cenas = []
oeste = OUT / "AP_27204_FBS_F6720_RT1.dem.tif"
if not oeste.exists():
    with zipfile.ZipFile(DL / "AP_27204_FBS_F6720_RT1.zip") as z:
        nome = next(n for n in z.namelist() if n.endswith(".dem.tif"))
        oeste.write_bytes(z.read(nome))
cenas.append(oeste)
cenas.append(DL / "AP_26956_FBS_F6720_RT1/AP_26956_FBS_F6720_RT1/AP_26956_FBS_F6720_RT1.dem.tif")
info = []
src = [rasterio.open(p) for p in cenas]
for p, s in zip(cenas, src):
    info.append({"arquivo": str(p), "sha256": sha(p), "crs": str(s.crs), "res": s.res, "nodata": s.nodata,
                 "bbox_4326": [round(v, 4) for v in transform_bounds(s.crs, "EPSG:4326", *s.bounds)]})
assert len({str(s.crs) for s in src}) == 1, "cenas em CRS diferentes"
crs = src[0].crs
bb = transform_bounds("EPSG:4326", crs, *BBOX)
mos, tr = merge(src, bounds=bb, nodata=-9999, method="first")  # sobreposição: cena oeste prevalece (mesma fonte SRTM)
for s in src:
    s.close()
prof = {"driver": "GTiff", "height": mos.shape[1], "width": mos.shape[2], "count": 1, "dtype": "float32", "crs": crs, "transform": tr, "nodata": -9999}
t4326, w, h = calculate_default_transform(crs, "EPSG:4326", prof["width"], prof["height"], *rasterio.transform.array_bounds(prof["height"], prof["width"], tr))
dst = np.full((h, w), -9999, dtype="float32")
reproject(mos[0].astype("float32"), dst, src_transform=tr, src_crs=crs, src_nodata=-9999, dst_transform=t4326, dst_crs="EPSG:4326",
          dst_nodata=-9999, resampling=Resampling.bilinear)
saida = OUT / "mde_rio_alos_rtc_4326.tif"
with rasterio.open(saida, "w", driver="GTiff", height=h, width=w, count=1, dtype="float32", crs="EPSG:4326", transform=t4326,
                   nodata=-9999, compress="deflate", tiled=True) as d:
    d.write(dst, 1)
v = dst[dst != -9999]
meta = {"cenas": info, "bbox_recorte_4326": BBOX, "saida": str(saida), "sha256_saida": sha(saida), "pixels": int(dst.size),
        "pixels_sem_dado_pct": round(100 * float((dst == -9999).mean()), 2), "altitude_min_max_mediana": [float(v.min()), float(v.max()), float(np.median(v))],
        "obs": "ALOS PALSAR RTC (ASF): .dem.tif = MDE da correção (SRTM reamostrado a 12,5 m); resolução efetiva ~30 m."}
(OUT / "mde_metadados.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(meta, ensure_ascii=False, indent=1))
