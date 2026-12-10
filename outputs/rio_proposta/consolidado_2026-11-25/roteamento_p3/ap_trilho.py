"""07/12 (victor aprovou em 04/12): ganhos confirmados em que a bike troca ônibus por trilho, por Área de Planejamento (AP) da residência,
na mesma régua de Bender et al. (2027, TRD 163, 105774): transporte elétrico (ET) = trem, metrô e VLT; dependente de combustível fóssil
(FFT) = ônibus, ônibus executivo e BRT (cenário atual, BRT a diesel). Para cada ganho confirmado (C1 a pé + TP contra C2 bike + TP):
  - c2_entra_trilho: o C2 usa trilho e o C1 não;
  - c2_so_eletrico: o C2 não usa nenhum ônibus ("persistente" na régua deles) e o C1 usa;
  - onibus_a_menos: embarques em ônibus do C1 menos os do C2.
Base de comparação por AP: residências da amostra e pares O-D com C1. Saídas: ap_trilho_pares.csv e ap_trilho.json."""
from pathlib import Path
import json
import sqlite3
import zipfile
import geopandas as gpd
import pandas as pd

P3 = Path(__file__).resolve().parent; CONS = P3.parent
db = sqlite3.connect(f"file:{(CONS / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
r = pd.read_sql("select origem_res, campus, sentido, cenario, routes_c1, routes_c2, porta_s_c1, ganho_confirmado, ganho_janela_s "
                "from rot_p3_resumo where porta_s_c1 is not null", db)
z = zipfile.ZipFile(P3 / "rede_p3s_ac_com_exec/rio_integrado_novembro_2026_conectores.zip")
rt = pd.read_csv(z.open("routes.txt"), dtype=str).set_index("route_id").route_type.astype(int)
TRILHO = {0, 1, 2}  # VLT, metrô, trem
def modos(s):
    if not isinstance(s, str) or not s: return [], []
    t = [rt.get(x, -1) for x in s.split("|")]
    return [x for x in t if x in TRILHO], [x for x in t if x not in TRILHO]
for c in ("c1", "c2"):
    mm = r[f"routes_{c}"].map(modos)
    r[f"trilho_{c}"] = mm.map(lambda x: len(x[0])); r[f"onibus_{c}"] = mm.map(lambda x: len(x[1]))
a = pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv")
ap = gpd.read_file(CONS / "artigo_jtg_2026-12-01/basemap/areas_planejamento_rio.gpkg").to_crs(4326)
pt = gpd.GeoDataFrame(a[["id"]], geometry=gpd.points_from_xy(a.lon, a.lat), crs=4326)
a["AP"] = gpd.sjoin(pt, ap, how="left", predicate="within").drop_duplicates("id").set_index("id").AP.reindex(a.id).values
r["AP"] = r.origem_res.map(a.set_index("id").AP)
g = r[r.ganho_confirmado == 1].copy()
g["c2_entra_trilho"] = (g.trilho_c2 > 0) & (g.trilho_c1 == 0)
g["c2_so_eletrico"] = (g.onibus_c2 == 0) & (g.trilho_c2 > 0) & (g.onibus_c1 > 0)
g["onibus_a_menos"] = g.onibus_c1 - g.onibus_c2
g["c2_menos_onibus"] = g.onibus_a_menos > 0
def bloco(x, base):
    n = len(x)
    pc = lambda v: round(100 * v / n, 1) if n else None
    return {"pares_com_c1": int(len(base)), "ganhos_confirmados": n, "pct_ganhos_sobre_pares": round(100 * n / len(base), 1) if len(base) else None,
            "c2_entra_trilho": int(x.c2_entra_trilho.sum()), "c2_entra_trilho_pct": pc(x.c2_entra_trilho.sum()),
            "c2_menos_onibus": int(x.c2_menos_onibus.sum()), "c2_menos_onibus_pct": pc(x.c2_menos_onibus.sum()),
            "c2_so_eletrico": int(x.c2_so_eletrico.sum()), "c2_so_eletrico_pct": pc(x.c2_so_eletrico.sum()),
            "c1_sem_onibus_pct_dos_pares": round(100 * float((base.onibus_c1 == 0).mean()), 1) if len(base) else None,
            "c1_usa_trilho_pct_dos_pares": round(100 * float((base.trilho_c1 > 0).mean()), 1) if len(base) else None,
            "ganho_mediano_min_quando_entra_trilho": round(float(x[x.c2_entra_trilho].ganho_janela_s.median() / 60), 1) if x.c2_entra_trilho.any() else None}
res = {"todos": bloco(g, r), "por_AP": {k_: bloco(g[g.AP == k_], r[r.AP == k_]) for k_ in sorted(r.AP.dropna().unique())},
       "residencias_por_AP": a.AP.value_counts().sort_index().to_dict(), "sem_AP": int(r.AP.isna().sum())}
g.to_csv(P3 / "ap_trilho_pares.csv", index=False)
(P3 / "ap_trilho.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1))
