"""Banco consolidado — passo 8: reposiciona cada origem da amostra num domicílio do CNEFE 2022.

Problema: o centro geométrico do hexágono H3 pode cair fora de área residencial (praia, praça, encosta, via).
Regra: dentro da célula, usa o endereço residencial CNEFE (espécies 1 e 2, os mesmos que repartiram a população)
que minimiza a soma das distâncias aos demais endereços ponderada pela população alocada (medoide ponderado).
O ponto escolhido é sempre um endereço real e fica no núcleo residencial da célula. Empates: menor coordenada.
Saídas: tabela amostra_cenarios_pontos (centro H3, ponto CNEFE, deslocamento, endereços) e o CSV
amostra_cenarios_cnefe_2026-11-25.csv (amostra_cenarios com lat/lon no domicílio e lat_h3/lon_h3 preservados).
"""
from pathlib import Path
import json
import sqlite3

import geopandas as gpd
import h3
import numpy as np
import pandas as pd

CONS = Path.home() / "Documents/Codex/2026-09-07/files-mentioned-by-the-user-rdt2026/outputs/rio_proposta/consolidado_2026-11-25"
END = Path.home() / "Documents/quanta_codex/rio_gtfs_bikeitau/dados/tratados/populacao/pop_enderecos_rio.csv"
db = sqlite3.connect(CONS / "rio_consolidado.sqlite")
if db.execute("select count(*) from sqlite_master where name='amostra_cenarios_pontos'").fetchone()[0]:
    raise SystemExit("amostra_cenarios_pontos já existe")
a = pd.read_csv(CONS / "amostra_cenarios_2026-11-25.csv")
e = pd.read_csv(END, usecols=["lat", "lon", "pop"])
e["h3_index"] = [h3.latlng_to_cell(y, x, 10) for y, x in zip(e.lat.to_numpy(), e.lon.to_numpy())]
e = e[e.h3_index.isin(a.h3_index)]
g = e.groupby(["h3_index", "lat", "lon"], as_index=False).agg(pop=("pop", "sum"), enderecos=("pop", "size"))
xy = gpd.GeoSeries(gpd.points_from_xy(g.lon, g.lat), crs=4326).to_crs(31983)
g["x"], g["y"] = xy.x.to_numpy(), xy.y.to_numpy()
rows = []
for r in a.itertuples():
    c = g[g.h3_index == r.h3_index].sort_values(["lat", "lon"])
    P, w = c[["x", "y"]].to_numpy(), c["pop"].to_numpy()
    custo = (np.hypot(P[:, None, 0] - P[None, :, 0], P[:, None, 1] - P[None, :, 1]) * w[None, :]).sum(axis=1)
    m = c.iloc[int(np.argmin(custo))]
    cx, cy = gpd.GeoSeries(gpd.points_from_xy([r.lon], [r.lat]), crs=4326).to_crs(31983).iloc[0].coords[0]
    rows.append((r.id, r.h3_index, r.lat, r.lon, m.lat, m.lon, float(np.hypot(m.x - cx, m.y - cy)), int(c.enderecos.sum()), len(c), float(m["pop"])))
p = pd.DataFrame(rows, columns=["id", "h3_index", "lat_h3", "lon_h3", "lat", "lon", "deslocamento_m", "enderecos_celula", "coordenadas_distintas", "pop_no_ponto"])
p["metodo"] = "medoide ponderado pela população dos endereços residenciais CNEFE 2022 da célula"
p.to_sql("amostra_cenarios_pontos", db, index=False)
db.commit()
out = a.rename(columns={"lat": "lat_h3", "lon": "lon_h3"}).merge(p[["id", "lat", "lon", "deslocamento_m"]], on="id")
out.to_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv", index=False, encoding="utf-8")
gpd.GeoDataFrame(p, geometry=gpd.points_from_xy(p.lon, p.lat), crs=4326).to_crs(31983).to_file(CONS / "rio_consolidado.gpkg", layer="amostra_origens_cnefe", driver="GPKG")
aud = {"origens": len(p), "deslocamento_m": p.deslocamento_m.describe(percentiles=[.5, .9, .99]).round(1).to_dict(),
       "acima_50m": int((p.deslocamento_m > 50).sum()), "O0622": p[p.id == "O0622"].round(6).to_dict(orient="records")}
(CONS / "auditoria_origens_cnefe.json").write_text(json.dumps(aud, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(aud, ensure_ascii=False, indent=1))
