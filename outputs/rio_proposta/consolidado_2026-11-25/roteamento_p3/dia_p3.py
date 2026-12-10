"""P3 — análise por dia de deslocamento (victor, 27/11): ida + volta do mesmo par combinadas.

Para cada par (residência, prédio) e cada sentido, usa o C1 e o C2 escolhidos em rot_p3_resumo (tempo, λ = 5, pontes concorrentes).
Estratégias do dia: C1+C1, C2+C1 (bike só na ida), C1+C2 (só na volta), C2+C2. Para cada cenário de TP (SEM_BU, BU, INTEG;
tarifas_2026-11.csv, adotada) e plano de bike, o gasto mensal (22 dias úteis) é:
  TP: 22 × (tarifa da ida + tarifa da volta)
  bike: AVULSO = R$ 7,90 × trechos de bike no dia × 22; MENSAL = R$ 43,90 fixo; ANUAL = R$ 23,49 fixo (por mês), se usar bike;
  sem bike: R$ 0.
Custo generalizado do dia = Σ (porta + 2 min × embarques) + (gasto mensal / 22) / valor do tempo (renda/176 h × 0,5; sens. 1,0).
Escolhe a estratégia de menor custo. O custo do plano passa a depender dos trechos reais do dia (antes: amortização simétrica).
Grava rot_p3_dia e auditoria_dia_p3.json.
"""
from pathlib import Path
import json
import sqlite3

import numpy as np
import pandas as pd

import tarifas as T

P3 = Path(__file__).resolve().parent; CONS = P3.parent
db = sqlite3.connect(CONS / "rio_consolidado.sqlite")
r = pd.read_sql("select origem_res, campus, sentido, cenario, porta_s_c1, rides_c1, routes_c1, porta_s_c2, rides_c2, routes_c2, pattern_c2 from rot_p3_resumo", db)
amo = pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv").set_index("id")
r["renda"] = r.origem_res.map(amo.renda_media_resp); r["faixa_renda"] = r.origem_res.map(amo.faixa_renda)
r["bike_trechos"] = r.pattern_c2.map({"10": 1, "01": 1, "11": 2, 10: 1, 1: 1, 11: 2}).fillna(0)
for a in ("c1", "c2"):
    f = pd.DataFrame([T.tarifa(x, y) for x, y in zip(r[f"routes_{a}"], r.renda)])
    for c in T.CEN_TP:
        r[f"tar_{c}_{a}"] = f[c].values
ida = r[r.sentido == "ida"].set_index(["origem_res", "campus"]); vol = r[r.sentido == "volta"].set_index(["origem_res", "campus"])
d = ida.join(vol, lsuffix="_i", rsuffix="_v", how="inner")
EST = {"C1+C1": ("c1", "c1"), "C2+C1": ("c2", "c1"), "C1+C2": ("c1", "c2"), "C2+C2": ("c2", "c2")}
linhas = []
for cen in T.CEN_TP:
    for plano in ["AVULSO", "MENSAL", "ANUAL"]:
        for fator in (0.5, 1.0):
            vot_s = d.renda_i / 176 / 3600 * fator
            cg = {}; info = {}
            for e, (ai, av) in EST.items():
                porta = d[f"porta_s_{ai}_i"] + d[f"porta_s_{av}_v"]
                emb = d[f"rides_{ai}_i"] + d[f"rides_{av}_v"]
                trechos = (d.bike_trechos_i if ai == "c2" else 0) + (d.bike_trechos_v if av == "c2" else 0)
                tp = 22 * (d[f"tar_{cen}_{ai}_i"] + d[f"tar_{cen}_{av}_v"])
                bike = np.where(trechos > 0, T.BIKE[plano] * trechos * 22 if plano == "AVULSO" else T.BIKE[plano], 0.0)
                mensal = tp + bike
                cg[e] = porta + 120 * emb + (mensal / 22) / vot_s
                info[e] = pd.DataFrame({"porta_dia_s": porta, "embarques_dia": emb, "bike_trechos_dia": trechos, "gasto_tp_mes": tp, "gasto_bike_mes": bike, "gasto_mes": mensal})
            cgdf = pd.DataFrame(cg)
            cgdf = cgdf[cgdf.notna().any(axis=1)]  # pares sem nenhuma estratégia completa (sem C1 e sem C2 em algum sentido) ficam de fora
            best = cgdf.idxmin(axis=1, skipna=True)
            out = pd.concat([info[e].loc[best.index[best == e]] for e in EST], axis=0).loc[best.index]
            out["estrategia"] = best; out["cg_dia_s"] = cgdf.min(axis=1)
            out["cg_c1c1_s"] = cgdf["C1+C1"]; out["porta_c1c1_s"] = info["C1+C1"].porta_dia_s; out["gasto_c1c1_mes"] = info["C1+C1"].gasto_mes
            out["cen_tp"], out["plano_bike"], out["fator_vot"] = cen, plano, fator
            out["renda"], out["faixa_renda"], out["cenario"] = d.renda_i, d.faixa_renda_i, d.cenario_i
            out["compr_renda"] = out.gasto_mes / out.renda; out["compr_renda_c1c1"] = out.gasto_c1c1_mes / out.renda
            linhas.append(out.reset_index())
dia = pd.concat(linhas, ignore_index=True)
dia = dia[dia.estrategia.notna()]
db.execute("drop table if exists rot_p3_dia"); dia.to_sql("rot_p3_dia", db, index=False); db.commit(); db.close()
ref = dia[(dia.fator_vot == 0.5)]
res = {
    "pares_com_ida_e_volta": int(d.shape[0]),
    "estrategias_por_cenario_plano": {f"{a}|{b}": v.estrategia.value_counts().to_dict() for (a, b), v in ref.groupby(["cen_tp", "plano_bike"])},
    "usa_bike_por_renda_BU": {p: ref[(ref.cen_tp == "BU") & (ref.plano_bike == p)].assign(b=lambda x: x.estrategia != "C1+C1").groupby("faixa_renda").b.mean().round(3).to_dict() for p in ["AVULSO", "MENSAL", "ANUAL"]},
    "compr_mediano_BU": {p: ref[(ref.cen_tp == "BU") & (ref.plano_bike == p)].groupby("faixa_renda").compr_renda.median().round(4).to_dict() for p in ["AVULSO", "MENSAL", "ANUAL"]},
    "compr_mediano_so_C1_BU": ref[(ref.cen_tp == "BU") & (ref.plano_bike == "MENSAL")].groupby("faixa_renda").compr_renda_c1c1.median().round(4).to_dict(),
    "tempo_poupado_mediano_min_dia_quem_usa_bike_BU_MENSAL": float(((ref.porta_c1c1_s - ref.porta_dia_s) / 60)[(ref.cen_tp == "BU") & (ref.plano_bike == "MENSAL") & (ref.estrategia != "C1+C1")].median()),
}
(P3 / "auditoria_dia_p3.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
