"""Sensibilidade à hora de saída na volta (30/11): para os 1.061 pares com ganho confirmado na volta (saída 16:40), compara o C1 mais
rápido (TEC, teto de 30 min a pé) com o C2 elegível saindo −10, −5, 0, +5 e +10 min (lotes_volta_sens_TEC, rede jb).
Ganho na saída t = porta C1 − porta C2 > 60 s. Ganho médio = média nas 5 saídas (0 quando não há ganho).
Saídas: volta_sens_pares.csv, volta_sens_resumo.json e tabela rot_p3_volta_sens no banco."""
from pathlib import Path
import json
import sqlite3
import pandas as pd

P3 = Path(__file__).resolve().parent
# 30/11 (v2): C1 e C2 = os mais rápidos entre as 6 rodadas da fronteira (TEC, R1–R3, W10, W15). Na v1 (só TEC), 75 pares ficavam
# sem C1, porque o caminho TEC passava do teto de 30 min a pé e o C1 válido só existe nas rodadas W/R.
R = P3 / "rede_p3s_jb_com_exec"
if (P3 / "rede_p3s_acv_com_exec/lotes_volta_sens_TEC").exists():  # 04/12: refeita na rede acv (regras gerais de acesso)
    R = P3 / "rede_p3s_acv_com_exec"
k = ["origem_res", "campus", "sentido"]
x = pd.concat([pd.read_csv(f, usecols=k + ["deslocamento_min", "porta_s_c1", "porta_s_c1_sem_teto", "porta_s_c2_elegivel", "routes_c1", "routes_c2_elegivel", "pattern_c2_elegivel"],
                           dtype={"routes_c1": str, "routes_c2_elegivel": str}).assign(rodada=d.name.replace("lotes_volta_sens_", ""))
               for d in sorted(R.glob("lotes_volta_sens_*")) for f in sorted(d.glob("resultado_*.csv"))], ignore_index=True)
# 03/12: O0069 (Ilha da Gigóia) refeita a partir do píer (rede_p3s_gigoia_com_exec/lotes_volta_sens_gigoia_<k>); o acesso na ilha
# soma o mesmo tempo ao C1 e ao C2 e não muda o ganho
RG = P3 / "rede_p3s_gigoia_com_exec"
_GP = "lotes_volta_sens_g2_" if (RG / "lotes_volta_sens_g2_TEC").exists() else "lotes_volta_sens_gigoia_"  # 04/12: lista nova
if (RG / (_GP + "TEC")).exists():
    _g = pd.concat([pd.read_csv(f, usecols=k + ["deslocamento_min", "porta_s_c1", "porta_s_c1_sem_teto", "porta_s_c2_elegivel", "routes_c1", "routes_c2_elegivel", "pattern_c2_elegivel"],
                                dtype={"routes_c1": str, "routes_c2_elegivel": str}).assign(rodada=d.name.replace(_GP, ""))
                    for d in sorted(RG.glob(_GP + "*")) for f in sorted(d.glob("resultado_*.csv"))], ignore_index=True)
    x = pd.concat([x[~x.origem_res.isin(_g.origem_res.unique())], _g], ignore_index=True)
# 02/12: sem teto sobre a soma da caminhada do C1 (vale o limite por trecho): o C1 sem teto também concorre
import numpy as np
x["porta_s_c1"] = np.fmin(x.porta_s_c1, x.porta_s_c1_sem_teto)
print("rodadas:", sorted(x.rodada.unique()))
kd = k + ["deslocamento_min"]
c1 = x.sort_values("porta_s_c1").drop_duplicates(kd)[kd + ["porta_s_c1", "routes_c1"]]
c2 = x.sort_values("porta_s_c2_elegivel").drop_duplicates(kd)[kd + ["porta_s_c2_elegivel", "routes_c2_elegivel", "pattern_c2_elegivel"]]
x = c1.merge(c2, on=kd, how="outer")
# só pares que seguem com ganho confirmado na volta (exclui, p. ex., os pares a até 20 min a pé removidos em 30/11)
_db = sqlite3.connect(f"file:{(P3.parent / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
_ok = pd.read_sql("select origem_res, campus, sentido from rot_p3_resumo where sentido = 'volta' and ganho_confirmado = 1", _db); _db.close()
x = x.merge(_ok, on=k)
x["ganho_s"] = x.porta_s_c1 - x.porta_s_c2_elegivel
x["tem_ganho"] = x.ganho_s > 60
x["ganho_pos_min"] = x.ganho_s.where(x.tem_ganho, 0).fillna(0) / 60
p = x.groupby(k).agg(saidas=("deslocamento_min", "nunique"), n_ganho=("tem_ganho", "sum"), ganho_medio_min=("ganho_pos_min", "mean"),
                     ganho_min_min=("ganho_pos_min", "min")).reset_index()
g0 = x[x.deslocamento_min == 0].set_index(k)
p = p.merge(g0[["ganho_pos_min", "tem_ganho", "routes_c1", "routes_c2_elegivel"]].rename(columns={"ganho_pos_min": "ganho_0_min", "tem_ganho": "ganho_0"}).reset_index(), on=k, how="left")
p["mesmas_linhas"] = p.routes_c1.notna() & (p.routes_c1 == p.routes_c2_elegivel)
p["c2_133_p07"] = (p.campus == "P07") & p.routes_c2_elegivel.fillna("").str.startswith("O0475AAA0A")
p["classe"] = pd.cut(p.n_ganho, [-1, 0, 2, 4, 5], labels=["nenhuma", "1–2 de 5", "3–4 de 5", "todas as 5"])
p.to_csv(P3 / "volta_sens_pares.csv", index=False)


def resumo(s):
    return {"pares": int(len(s)), "ganho_na_saida_0": int(s.ganho_0.fillna(False).sum()),
            "por_numero_de_saidas_com_ganho": {str(c): int(n) for c, n in s.classe.value_counts().sort_index().items()},
            "ganho_medio_mediano_min": round(float(s.ganho_medio_min.median()), 1), "ganho_0_mediano_min": round(float(s.ganho_0_min.median()), 1)}


res = {"todos": resumo(p), "mesmas_linhas_C1_C2": resumo(p[p.mesmas_linhas]), "linhas_diferentes": resumo(p[~p.mesmas_linhas]),
       "C2_pelo_133_a_partir_do_P07": resumo(p[p.c2_133_p07]),
       "por_deslocamento_pares_com_ganho": x.groupby("deslocamento_min").tem_ganho.sum().astype(int).to_dict(),
       "por_deslocamento_ganho_mediano_min_quando_ha": x[x.tem_ganho].groupby("deslocamento_min").ganho_s.median().div(60).round(1).to_dict()}
(P3 / "volta_sens_resumo.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
db = sqlite3.connect(P3.parent / "rio_consolidado.sqlite")
p.assign(classe=p.classe.astype(str)).to_sql("rot_p3_volta_sens", db, if_exists="replace", index=False); db.close()
print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
