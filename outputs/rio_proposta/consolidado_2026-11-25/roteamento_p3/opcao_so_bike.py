"""Opção C — só bike compartilhada + caminhada, porta a porta (01/12, victor): a pé até a doca (≤ 10 min), 30 s de retirada, pedal
com relevo e sem vias rápidas (≤ 30 min; matriz bike_docas_30min_fabdem + Δ de bike_delta_vias_rapidas), 30 s de devolução, a pé
até o destino (≤ 15 min) e o tempo interno do prédio. Independe de horário. Compara com A = C1 (o melhor C1 do ganho confirmado:
escolhido, mais rápido da fronteira ou da janela) e B = C2 oficial, como na regra "B se mais rápido que A; C se mais rápido que A e B".
Saídas: opcao_so_bike_pares.csv, opcao_so_bike_resumo.json e tabela rot_p3_opcao_c."""
from pathlib import Path
import json
import sqlite3
import numpy as np
import pandas as pd

P3 = Path(__file__).resolve().parent; CONS = P3.parent; R = P3 / "rede_p3s_jb_com_exec"; R0 = P3 / "rede_p3s_com_exec"
bk = pd.read_csv(R0 / "bike_docas_30min_fabdem.csv")
bk = bk[bk.from_id != bk.to_id]
d = pd.read_csv(R0 / "bike_delta_vias_rapidas.csv")[["from_id", "to_id", "delta"]]
bk = bk.merge(d, on=["from_id", "to_id"], how="left")
bk["pedal"] = bk.travel_time_p50 + bk.delta.fillna(0)
bk = bk[bk.pedal <= 30][["from_id", "to_id", "pedal"]].rename(columns={"from_id": "ret", "to_id": "dev"})
pre = pd.read_csv(R / "caminhada_pre.csv").rename(columns={"from_id": "o", "to_id": "ret", "travel_time_p50": "pe1"})
pos = pd.read_csv(R / "caminhada_pos.csv").rename(columns={"from_id": "dev", "to_id": "d", "travel_time_p50": "pe2"})
# 03/12: O0069 (Ilha da Gigóia) a partir do píer do continente + acesso fixo na ilha (gigoia_acesso.json), como em pos_processar.py
_gf = P3 / "gigoia_acesso.json"; GIG = None
if _gf.exists():
    GIG = json.loads(_gf.read_text(encoding="utf-8")); RG = P3 / "rede_p3s_gigoia_com_exec"; _oid = GIG["residencia"]
    pre = pd.concat([pre[pre.o != _oid], pd.read_csv(RG / "caminhada_pre.csv").rename(columns={"from_id": "o", "to_id": "ret", "travel_time_p50": "pe1"}).query("o == @_oid")])
    pos = pd.concat([pos[pos.d != _oid], pd.read_csv(RG / "caminhada_pos.csv").rename(columns={"from_id": "dev", "to_id": "d", "travel_time_p50": "pe2"}).query("d == @_oid")])
db = sqlite3.connect(CONS / "rio_consolidado.sqlite")
r = pd.read_sql("select origem_res, campus, sentido, cenario, porta_s_c1, porta_c1_melhor, porta_s_c2, ganho_confirmado from rot_p3_resumo", db)
r["o"] = np.where(r.sentido == "ida", r.origem_res, r.campus); r["d"] = np.where(r.sentido == "ida", r.campus, r.origem_res)
interno = pd.read_csv(CONS.parent / "banco_analitico/universo_v2/pontos_roteamento.csv", encoding="utf-8").set_index("id").tempo_interno_s
m = pre[pre.o.isin(r.o)].merge(bk, on="ret").merge(pos[pos.d.isin(r.d)], on="dev")
m["min_c"] = m.pe1 + m.pedal + m.pe2 + 1.0  # +1 min de operação (30 s + 30 s)
m = m.merge(r[["o", "d"]].drop_duplicates(), on=["o", "d"])
best = m.sort_values("min_c").drop_duplicates(["o", "d"])[["o", "d", "ret", "dev", "pe1", "pedal", "pe2", "min_c"]]
p = r.merge(best, on=["o", "d"], how="left")
p["porta_s_c"] = p.min_c * 60 + p.campus.map(interno).fillna(0)
if GIG is not None:
    p.loc[p.origem_res == _oid, "porta_s_c"] += 60 * GIG["acesso_total_min"]
A = p.porta_c1_melhor.fillna(p.porta_s_c1); B = p.porta_s_c2
p["c_vence_a"] = p.porta_s_c.notna() & (A.isna() | (A - p.porta_s_c > 60))
p["c_vence_a_e_b"] = p.c_vence_a & (B.isna() | (B - p.porta_s_c > 60))
p["escolha"] = np.select([p.c_vence_a_e_b, p.ganho_confirmado.fillna(0).astype(bool)], ["C_so_bike", "B_bike_tp"], "A_tp")
a = pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv").set_index("id")
p["faixa_renda"] = p.origem_res.map(a.faixa_renda)
p.to_csv(P3 / "opcao_so_bike_pares.csv", index=False)
res = {"pares": int(len(p)), "com_opcao_c": int(p.porta_s_c.notna().sum()),
       "escolha": p.escolha.value_counts().to_dict(),
       "c_vence_a": int(p.c_vence_a.sum()), "c_vence_a_e_b": int(p.c_vence_a_e_b.sum()),
       "c_vence_a_e_b_por_sentido": p[p.c_vence_a_e_b].sentido.value_counts().to_dict(),
       "c_vence_a_e_b_por_cenario": p[p.c_vence_a_e_b].cenario.value_counts().to_dict(),
       "c_vence_a_e_b_por_renda": p[p.c_vence_a_e_b].faixa_renda.value_counts().to_dict(),
       "pedal_mediano_quando_c_vence": round(float(p[p.c_vence_a_e_b].pedal.median()), 1),
       "porta_c_mediana_quando_vence_min": round(float(p[p.c_vence_a_e_b].porta_s_c.median() / 60), 1),
       "ganho_c_sobre_melhor_ab_mediano_min": round(float((np.fmin(A, B.fillna(np.inf)) - p.porta_s_c)[p.c_vence_a_e_b].median() / 60), 1),
       "c_vence_entre_ganhos_confirmados": int((p.c_vence_a_e_b & p.ganho_confirmado.fillna(0).astype(bool)).sum()),
       "pedal_acima_15_quando_c_vence": int((p.c_vence_a_e_b & (p.pedal > 15)).sum())}
(P3 / "opcao_so_bike_resumo.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
db.execute("drop table if exists rot_p3_opcao_c"); p.drop(columns=["o", "d"]).to_sql("rot_p3_opcao_c", db, index=False); db.commit(); db.close()
print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
