"""Banco consolidado — passo 3: acrescenta cor ou raça (Censo 2022) e o I01 integrado.

Aditivo: cria as tabelas `raca_setor`, `raca_h3` e `i01_h3_integrado` e a vista `universo` (universo_h3 + raça + I01),
sem alterar `universo_h3`. Raça usa a mesma partilha setor → endereços CNEFE do passo 1.

Uso (raiz do projeto): python outputs/rio_proposta/consolidado_2026-11-25/scripts/03_raca_e_i01.py [--sem-i01]
"""
from pathlib import Path
import datetime as dt
import hashlib
import json
import sqlite3
import sys
import zipfile

import geopandas as gpd
import h3
import numpy as np
import pandas as pd

HOME = Path.home()
OUT = HOME / "Documents/Codex/2026-09-07/files-mentioned-by-the-user-rdt2026/outputs/rio_proposta/consolidado_2026-11-25"
RACA_ZIP = OUT / "dados_brutos/ibge/Agregados_por_setores_cor_ou_raca_BR.zip"
I01 = OUT / "i01_integrado/i01_h3_integrado.csv"
ENDERECOS = HOME / "Documents/quanta_codex/rio_gtfs_bikeitau/dados/tratados/populacao/pop_enderecos_rio.csv"
MUN = "3304557"
COLS = {"V01317": "branca", "V01318": "preta", "V01319": "amarela", "V01320": "parda", "V01321": "indigena"}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


db = sqlite3.connect(OUT / "rio_consolidado.sqlite")
tabelas = {r[0] for r in db.execute("select name from sqlite_master")}
aud = {}

if "raca_h3" not in tabelas:
    with zipfile.ZipFile(RACA_ZIP) as z:
        with z.open(z.namelist()[0]) as f:
            r = pd.read_csv(f, sep=";", dtype=str, usecols=["CD_SETOR", *COLS])
    r = r[r.CD_SETOR.str.startswith(MUN)].rename(columns=COLS)
    for c in COLS.values():  # "X" = sigilo
        r[c] = pd.to_numeric(r[c], errors="coerce")
    r.to_sql("raca_setor", db, index=False)

    setores = gpd.read_file(next((HOME / "Downloads/RJ_setores_CD2022").glob("RJ_setores_CD2022.shp")), columns=["CD_SETOR", "CD_MUN"])
    setores = setores[setores.CD_MUN.astype(str) == MUN].set_crs(4674, allow_override=True).to_crs(4326)
    end = pd.read_csv(ENDERECOS, usecols=["lat", "lon"])
    end["h3_index"] = [h3.latlng_to_cell(a, b, 10) for a, b in zip(end.lat.to_numpy(), end.lon.to_numpy())]
    j = gpd.sjoin(gpd.GeoDataFrame(end, geometry=gpd.points_from_xy(end.lon, end.lat), crs=4326),
                  setores[["CD_SETOR", "geometry"]], how="left", predicate="within")
    end["CD_SETOR"] = j[~j.index.duplicated()].CD_SETOR.to_numpy()
    end = end.merge(end.groupby("CD_SETOR").size().rename("n"), left_on="CD_SETOR", right_index=True).merge(r, on="CD_SETOR", how="left")
    for c in COLS.values():
        end[c] = end[c] / end.n
    g = end.groupby("h3_index")[list(COLS.values())].sum(min_count=1)
    tot = g.sum(axis=1, min_count=1)
    g["pessoas_cor_declarada"] = tot
    g["pct_preta_parda"] = (g.preta.fillna(0) + g.parda.fillna(0)) / tot.replace(0, np.nan)
    g["pct_branca"] = g.branca / tot.replace(0, np.nan)
    g.reset_index().to_sql("raca_h3", db, index=False)
    db.execute("create unique index ix_raca_h3 on raca_h3(h3_index)")
    aud["raca"] = {"setores": len(r), "setores_com_sigilo": int(r[list(COLS.values())].isna().any(axis=1).sum()),
                   "pessoas_setores": int(r[list(COLS.values())].sum().sum()), "pessoas_alocadas_h3": round(float(tot.sum())),
                   "h3_com_raca": int(g.pct_preta_parda.notna().sum()),
                   "pct_preta_parda_municipio": round(float((r.preta.sum() + r.parda.sum()) / r[list(COLS.values())].sum().sum()), 4)}

if "--sem-i01" not in sys.argv and "i01_h3_integrado" not in tabelas and I01.exists():
    i = pd.read_csv(I01)
    i.to_sql("i01_h3_integrado", db, index=False)
    db.execute("create unique index ix_i01_int on i01_h3_integrado(h3_index)")
    aud["i01"] = {"h3": len(i), "sem_linha": int((i.n_linhas == 0).sum()), "sem_altacap": int((i.n_linhas_altacap == 0).sum()),
                  "caminhada_altacap_mediana_min": float(i.caminhada_altacap_min.median())}

tabelas = {r[0] for r in db.execute("select name from sqlite_master")}
db.execute("drop view if exists universo")
i01_sel = ", i.i01_integrado_norm, i.i01_altacap_norm, i.n_linhas as i01_integrado_n_linhas, i.n_linhas_altacap, i.caminhada_altacap_min" if "i01_h3_integrado" in tabelas else ""
i01_join = " left join i01_h3_integrado i using(h3_index)" if "i01_h3_integrado" in tabelas else ""
db.execute(f"""create view universo as select u.*, r.pessoas_cor_declarada, r.pct_preta_parda, r.pct_branca{i01_sel}
               from universo_h3 u left join raca_h3 r using(h3_index){i01_join}""")

novos = [("cor_ou_raca_2022", RACA_ZIP)] + ([("i01_integrado", I01)] if I01.exists() else [])
existentes = {r[0] for r in db.execute("select fonte from catalogo_fontes")}
for k, p in novos:
    if k not in existentes:
        db.execute("insert into catalogo_fontes values (?,?,?,?,?)", (k, str(p), p.stat().st_size, sha(p),
                   dt.datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds")))
db.commit()
db.close()
f = OUT / "auditoria_universo.json"
a = json.loads(f.read_text(encoding="utf-8"))
a.update(aud)
f.write_text(json.dumps(a, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(aud, ensure_ascii=False, indent=1))
