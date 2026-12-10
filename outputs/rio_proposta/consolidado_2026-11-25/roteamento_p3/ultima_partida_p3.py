"""P3 — última partida de ida (27/11): C1 = referência P3 (ref_p3.csv: última partida pontual do C1 pelas regras da P3);
C2 = maior partida (resolução de 1 min) em que o C2 bruto (TEC) chega à portaria até 08h, nas rodadas base, ref_final, grade de 5 min
(−20 … +10 min) e refino de 1 min. Ganho de partida = última C2 − última C1 (min). Grava rot_p3_ultima_partida_ida.
Limitações: a grade só vai até +10 min (ganhos maiores ficam censurados em ≥ 10); o C2 bruto não passa pela troca de pontes.
"""
from pathlib import Path
import json
import sqlite3

import pandas as pd

P3 = Path(__file__).resolve().parent; R = P3 / "rede_p3s_com_exec"; CONS = P3.parent
cols = ["origem_res", "campus", "sentido", "cenario", "partida_s", "chegada_s_c1", "chegada_s_c2_bruto", "ret1_c2_bruto", "dev1_c2_bruto", "ret2_c2_bruto", "dev2_c2_bruto"]
x = pd.concat([pd.read_csv(f, usecols=cols) for d in ["lotes_TEC", "lotes_ref_final_TEC", "lotes_ida_grade_TEC", "lotes_ida_refino_TEC"]
               for f in (R / d).glob("resultado_*.csv")], ignore_index=True)
x = x[x.sentido == "ida"].drop_duplicates(["origem_res", "campus", "partida_s"])
# 30/11: pares a até 20 min a pé ficam fora (pares_excluidos_proximos.csv)
if (P3 / "pares_excluidos_proximos.csv").exists():
    _ex = pd.read_csv(P3 / "pares_excluidos_proximos.csv")[["origem_res", "campus"]].assign(_ex=1)
    x = x.merge(_ex, on=["origem_res", "campus"], how="left"); x = x[x._ex.isna()].drop(columns="_ex")
# 30/11: vias rápidas (≥ 70 km/h, inclui o Pasmado) — aproximação: soma o Δ do pedal (bike_pares_vias_rapidas.csv) à chegada do C2 bruto
# de cada minuto; se o pedal passar de 15 min, o minuto fica sem C2.
if (P3 / "bike_pares_vias_rapidas.csv").exists():
    import numpy as np
    bp = pd.read_csv(P3 / "bike_pares_vias_rapidas.csv")
    dl = dict(zip(zip(bp.from_id.astype(str), bp.to_id.astype(str)), bp.delta))
    base = pd.read_csv(R / "bike_docas.csv").set_index(["from_id", "to_id"]).travel_time_p50.to_dict()
    cols4 = [x[k].astype(str) for k in ["ret1_c2_bruto", "dev1_c2_bruto", "ret2_c2_bruto", "dev2_c2_bruto"]]
    d1 = np.array([dl.get((a, b), 0) for a, b in zip(cols4[0], cols4[1])]); d2 = np.array([dl.get((a, b), 0) for a, b in zip(cols4[2], cols4[3])])
    lon = np.array([(base.get((a, b), 0) + p > 15) or (base.get((c, e), 0) + q > 15) for a, b, c, e, p, q in zip(*cols4, d1, d2)])
    x["chegada_s_c2_bruto"] = x.chegada_s_c2_bruto + 60 * (d1 + d2)
    x.loc[lon, "chegada_s_c2_bruto"] = float("nan")
ref = pd.read_csv(P3 / "ref_p3.csv")
c2 = x[x.chegada_s_c2_bruto <= 28800].groupby(["origem_res", "campus"]).partida_s.max().rename("ultima_c2_s").reset_index()
max_grade = x.groupby(["origem_res", "campus"]).partida_s.max().rename("max_testado_s").reset_index()
out = ref.merge(c2, on=["origem_res", "campus"], how="left").merge(max_grade, on=["origem_res", "campus"], how="left")
out = out.merge(x[["origem_res", "campus", "cenario"]].drop_duplicates(["origem_res", "campus"]), on=["origem_res", "campus"], how="left")
amo = pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv").set_index("id")
out["faixa_renda"] = out.origem_res.map(amo.faixa_renda)
out["ref_p3_valida"] = out.ref_p3_s.notna() & ~(out.tardio & out.desloc_ref_p3.isna())
out["ganho_partida_min"] = (out.ultima_c2_s - out.ref_p3_s) / 60
out["censurado_10min"] = out.ultima_c2_s >= out.max_testado_s
out["classe"] = pd.cut(out.ganho_partida_min, [-999, -0.5, 0.5, 4.5, 9.5, 999], labels=["C2_SAI_ANTES", "MESMA_PARTIDA", "GANHO_1_4", "GANHO_5_9", "GANHO_10_MAIS"])
out.loc[out.ultima_c2_s.isna(), "classe"] = None
db = sqlite3.connect(CONS / "rio_consolidado.sqlite")
db.execute("drop table if exists rot_p3_ultima_partida_ida"); out.to_sql("rot_p3_ultima_partida_ida", db, index=False); db.commit(); db.close()
v = out[out.ref_p3_valida & out.ultima_c2_s.notna()]
resumo = {"pares_ida": len(out), "ref_p3_valida": int(out.ref_p3_valida.sum()), "com_c2_pontual": int(out.ultima_c2_s.notna().sum()),
          "classes": v.classe.value_counts().to_dict(), "ganho_partida_mediano_min_entre_positivos": float(v[v.ganho_partida_min > 0.5].ganho_partida_min.median()),
          "censurados_10min": int(v.censurado_10min.sum()),
          "ganho_ge1_por_cenario": v[v.ganho_partida_min >= 1].groupby("cenario").size().to_dict(),
          "ganho_ge1_por_renda": v[v.ganho_partida_min >= 1].groupby("faixa_renda").size().to_dict()}
(P3 / "auditoria_ultima_partida_p3.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
print(json.dumps(resumo, ensure_ascii=False, indent=1, default=str))
