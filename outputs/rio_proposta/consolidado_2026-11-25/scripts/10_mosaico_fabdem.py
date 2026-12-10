"""MDT FABDEM V1-2 (Copernicus 30 m sem prédios e florestas): mosaico dos blocos do Rio, recorte para o bbox da rede
(+ ~2 km) em EPSG:4326 e checagem nas docas da orla (terreno real de 0 a ~10 m). Substitui o MDS ALOS/SRTM na P3.
Saídas: dados_brutos/mde/mdt_rio_fabdem_4326.tif e mdt_fabdem_metadados.json (com a checagem)."""
from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd
import rasterio
from rasterio.merge import merge

BASE = Path.home() / "Documents/Codex/2026-09-07/files-mentioned-by-the-user-rdt2026/outputs/rio_proposta"
D = BASE / "consolidado_2026-11-25/dados_brutos/mde"
BBOX = (-43.866, -23.148, -43.030, -22.681)
tiles = sorted((D / "fabdem").glob("*.tif"))
src = [rasterio.open(t) for t in tiles]
info = [{"arquivo": t.name, "crs": str(s.crs), "res": s.res, "bounds": [round(v, 4) for v in s.bounds], "nodata": s.nodata} for t, s in zip(tiles, src)]
mos, tr = merge(src, bounds=BBOX)
nod = src[0].nodata if src[0].nodata is not None else -9999
prof = src[0].profile; [s.close() for s in src]
prof.update(height=mos.shape[1], width=mos.shape[2], transform=tr, compress="deflate", tiled=True)
out = D / "mdt_rio_fabdem_4326.tif"
with rasterio.open(out, "w", **prof) as d:
    d.write(mos)
docas = pd.read_csv(BASE / "piloto_800x8/docas_20261112_1640.csv")
with rasterio.open(out) as r:
    docas["z_fabdem"] = [v[0] for v in r.sample(zip(docas.lon, docas.lat))]
with rasterio.open(D / "mde_rio_alos_rtc_4326.tif") as r:
    docas["z_alos"] = [v[0] for v in r.sample(zip(docas.lon, docas.lat))]
orla = docas[docas.nome_estacao.str.contains("Posto|Jardim de Alah|Arpoador|Antero|Cine Leblon|Siqueira|Planetário|Sibélius|Shopping Leblon", regex=True)]
v = mos[0][mos[0] != nod]
meta = {"blocos": info, "bbox": BBOX, "saida": str(out), "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
        "altitude_min_max": [float(v.min()), float(v.max())],
        "checagem_orla": orla[["id", "nome_estacao", "z_fabdem", "z_alos"]].round(1).to_dict(orient="records"),
        "orla_fabdem_max": float(orla.z_fabdem.max()), "orla_alos_max": float(orla.z_alos.max())}
(D / "mdt_fabdem_metadados.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: meta[k] for k in ["blocos", "altitude_min_max", "orla_fabdem_max", "orla_alos_max"]}, indent=1))
print(orla[["nome_estacao", "z_fabdem", "z_alos"]].sort_values("z_alos").round(1).to_string(index=False))
