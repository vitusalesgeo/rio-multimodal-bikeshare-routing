"""Análise do teste minuto a minuto (16:30–16:50) dos ganhos da volta com as mesmas linhas no C1 e no C2 (02/12).
C1 = mais rápido entre as 6 rodadas e o C1 sem teto de caminhada total; C2 = elegível mais rápido. Ganho esperado = média das 21 saídas
(0 sem ganho). Saídas: veiculo_anterior_pares.csv e veiculo_anterior_resumo.json."""
from pathlib import Path
import json
import sqlite3
import numpy as np
import pandas as pd

P3 = Path(__file__).resolve().parent
# 04/12: rodadas refeitas na rede acv (regras gerais de acesso; O0069 a partir do píer, lotes_veic_ant_g2_<k>)
RR = [P3 / "rede_p3s_acv_com_exec", P3 / "rede_p3s_gigoia_com_exec"]
if not (RR[0] / "lotes_veic_ant_TEC").exists():
    RR = [P3 / "rede_p3s_jb_com_exec"]
k = ["origem_res", "campus", "sentido"]; kd = k + ["deslocamento_min"]
x = pd.concat([pd.read_csv(f, usecols=kd + ["porta_s_c1", "porta_s_c1_sem_teto", "porta_s_c2_elegivel"])
               for R in RR for d in sorted(R.glob("lotes_veic_ant_*")) for f in d.glob("resultado_*.csv")], ignore_index=True)
x["c1"] = np.fmin(x.porta_s_c1, x.porta_s_c1_sem_teto)
g = x.groupby(kd).agg(c1=("c1", "min"), c2=("porta_s_c2_elegivel", "min")).reset_index()
g["ganho_min"] = ((g.c1 - g.c2) / 60).where(lambda s: s > 1, 0).fillna(0)
db = sqlite3.connect(f"file:{(P3.parent / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
ok = pd.read_sql("select origem_res, campus, sentido, ganho_janela_s from rot_p3_resumo where ganho_confirmado = 1", db)
p = g.groupby(k).agg(saidas=("deslocamento_min", "nunique"), n_ganho=("ganho_min", lambda s: int((s > 0).sum())),
                     ganho_esperado_min=("ganho_min", "mean")).reset_index().merge(ok, on=k)
p["ganho_oficial_min"] = p.ganho_janela_s / 60
p.to_csv(P3 / "veiculo_anterior_pares.csv", index=False)
res = {"pares_ainda_confirmados": int(len(p)),
       "saidas_com_ganho_de_21": {"0": int((p.n_ganho == 0).sum()), "1-5": int(p.n_ganho.between(1, 5).sum()), "6-10": int(p.n_ganho.between(6, 10).sum()),
                                   "11-15": int(p.n_ganho.between(11, 15).sum()), "16-21": int((p.n_ganho >= 16).sum())},
       "ganho_esperado_mediano_min": round(float(p.ganho_esperado_min.median()), 1),
       "ganho_oficial_mediano_min": round(float(p.ganho_oficial_min.median()), 1),
       "pares_com_ganho_esperado_ge_1min": int((p.ganho_esperado_min >= 1).sum()),
       "pares_com_ganho_esperado_ge_3min": int((p.ganho_esperado_min >= 3).sum())}
caso = p[(p.origem_res == "O0597") & (p.campus == "P07")]
res["caso_vila_isabel_133"] = caso[["n_ganho", "ganho_esperado_min", "ganho_oficial_min"]].round(1).to_dict("records")
(P3 / "veiculo_anterior_resumo.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1))
