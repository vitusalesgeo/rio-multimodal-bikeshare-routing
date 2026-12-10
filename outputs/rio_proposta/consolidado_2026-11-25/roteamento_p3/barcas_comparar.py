"""Compara a rodada TEC na rede com travessias (rede_p3s_barcas_com_exec/lotes_TEC) com a TEC de referência
(rede_p3s_com_exec/lotes_TEC), mesmos pares, partidas e parâmetros (03/12/2026). Só lê; grava barcas_comparacao.csv/json.
Caso de barca = C1, C2 ou algum caminho do Pareto (até +10 min/20%) usa rota BARCA_* ou BOTE_*."""
from pathlib import Path
import json

import pandas as pd

P3 = Path(__file__).resolve().parent
K = ["origem_res", "campus", "sentido", "deslocamento_min", "perfil"]
C = K + ["cenario", "partida", "porta_s_c1", "rides_c1", "routes_c1", "caminhada_s_c1", "porta_s_c2_elegivel", "routes_c2_elegivel", "status"]


def ler(rede, pad="resultado_*.csv"):
    fs = sorted((P3 / rede / "lotes_TEC").glob(pad))
    return pd.concat([pd.read_csv(f, usecols=lambda c: c in C, dtype={"routes_c1": str, "routes_c2_elegivel": str}) for f in fs], ignore_index=True), fs


a, fa = ler("rede_p3s_com_exec"); b, fb = ler("rede_p3s_barcas_com_exec")
m = a.merge(b, on=K, suffixes=("_ref", "_bar"))
eh = lambda s: s.fillna("").str.contains(r"BARCA_|BOTE_")
m["c1_barca"] = eh(m.routes_c1_bar); m["c2_barca"] = eh(m.routes_c2_elegivel_bar)
m["d_c1_s"] = m.porta_s_c1_ref - m.porta_s_c1_bar; m["d_c2_s"] = m.porta_s_c2_elegivel_ref - m.porta_s_c2_elegivel_bar
par = []
for f in sorted((P3 / "rede_p3s_barcas_com_exec" / "lotes_TEC").glob("pareto_*.csv")):
    p = pd.read_csv(f, dtype={"routes": str}); p = p[eh(p.routes)]
    if len(p):
        par.append(p[["origem_res", "campus", "sentido", "alt", "porta_s", "rides", "routes"]])
par = pd.concat(par, ignore_index=True) if par else pd.DataFrame(columns=["origem_res", "campus", "sentido", "alt", "porta_s", "rides", "routes"])
casos = m[m.c1_barca | m.c2_barca | (m.d_c1_s.abs() > 0) | (m.d_c2_s.abs() > 0)]
casos.to_csv(P3 / "barcas_comparacao.csv", index=False); par.to_csv(P3 / "barcas_pareto.csv", index=False)
res = {"lotes_ref": len(fa), "lotes_barcas": len(fb), "pares_comparados": int(len(m)),
       "c1_usa_travessia": int(m.c1_barca.sum()), "c2_usa_travessia": int(m.c2_barca.sum()),
       "pareto_com_travessia_pares": int(par[["origem_res", "campus", "sentido"]].drop_duplicates().shape[0]),
       "c1_muda_tempo": int((m.d_c1_s.abs() > 0).sum()), "c2_muda_tempo": int((m.d_c2_s.abs() > 0).sum()),
       "rotas_travessia_c1": m.loc[m.c1_barca, "routes_c1_bar"].value_counts().head(20).to_dict(),
       "rotas_travessia_c2": m.loc[m.c2_barca, "routes_c2_elegivel_bar"].value_counts().head(20).to_dict()}
(P3 / "barcas_comparacao.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1))
print(casos[["origem_res", "campus", "sentido", "partida_ref", "porta_s_c1_ref", "porta_s_c1_bar", "routes_c1_ref", "routes_c1_bar", "porta_s_c2_elegivel_ref", "porta_s_c2_elegivel_bar", "routes_c2_elegivel_bar"]].to_string())
