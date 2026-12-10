"""2ª leva de exemplos atípicos (01/12, victor: "gere mais exemplos"): mesmos 5 tipos com outras residências (A* preservados em
exemplos_kml_p3_v6_2026-12-01_atipicos) + B6_MESMAS_LINHAS (ida, ganho confirmado com as mesmas linhas no C1 e no C2: a bike alcança
um veículo anterior ou encurta o acesso) e B7_EXECUTIVO (ganho confirmado em que o C2 usa ônibus executivo).
Base: exemplos atípicos para avaliar a modelagem (30/11, victor: "fora dos ganhos habituais"). Um caso por tipo, sem ponte trocada,
fora das residências já usadas e das refeitas com o Jardim Botânico fechado:
  A1_FRAGIL      volta com ganho confirmado que só aparece em 1–2 das 5 saídas (16h30–16h50) do teste de hora de saída;
  A2_DOMINADO    C2 escolhido e marcado como dominado (há C1 tão rápido quanto, com menos esforço), sem ganho;
  A3_ALTERNATIVA C2 com o mesmo tempo do C1 (±1 min) e menos embarques: ganho de custo generalizado, não de tempo;
  A4_PONTUAL     ida sem C1 pontual na partida de referência, com C2 que chega até 08h;
  A5_PARTIDA     ida sem ganho de tempo, mas o C2 permite sair de casa ≥ 5 min mais tarde.
Cada caso é o mais próximo da mediana do seu grupo (ganho, ou tempo do C2). Leva G3 preservada em exemplos_kml_p3_v5_2026-11-30_g3."""
from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
src = (D / "01_selecionar.py").read_text(encoding="utf-8")
CONS = D.parents[1]; P3 = D.parent
usadas = set()
for f in P3.glob("exemplos_kml_p3_v*/exemplos.csv"):  # só as levas preservadas (a pasta corrente é regravada)
    usadas |= set()
usadas |= set(pd.read_csv(P3 / "casos_jardim_botanico.csv").origem)
db = sqlite3.connect(f"file:{(CONS / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
x = pd.read_sql("select * from rot_p3_resumo", db)
for c in ["ganho", "ganho_confirmado", "ganho_confirmado_robusto"]:
    x[c] = x[c].fillna(0).astype(bool)
x["faixa_renda"] = x.origem_res.map(pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv").set_index("id").faixa_renda)
x["ganho_conf_min"] = x.ganho_janela_s / 60
k = ["origem_res", "campus", "sentido"]
vs = pd.read_sql("select origem_res, campus, sentido, n_ganho from rot_p3_volta_sens", db)
up = pd.read_sql("select origem_res, campus, ganho_partida_min from rot_p3_ultima_partida_ida", db).assign(sentido="ida")
x = x.merge(vs, on=k, how="left").merge(up, on=k, how="left")
base = (~x.origem_res.isin(usadas) & x.ponte_aplicada_c1.fillna("").eq("") & x.ponte_aplicada_c2.fillna("").eq("") & x.porta_s_c2.notna())
ALVOS = [("F4A_TRILHO", "O0440", "P07", "volta", "acesso a uma linha melhor"), ("F4B_ESPERA", "O0730", "P07", "volta", "espera evitada"),
         ("F4C_ACESSO", "O0416", "P07", "volta", "acesso mais curto à mesma linha")]
sel = []
for ex_id, o, c, sn, rot in ALVOS:
    g = x[(x.origem_res == o) & (x.campus == c) & (x.sentido == sn)]
    r = g.iloc[0].copy(); r["ex_id"], r["n_filtro"] = ex_id, 1
    r["rotulo"] = f"{r.cenario[:2]} · {rot} ({r.faixa_renda})"
    sel.append(r)
s = pd.DataFrame(sel).reset_index(drop=True)
resto = src[src.index("# dados do caminho escolhido"):]
resto = resto[:resto.index("j = s[s.ex_id ==")] + resto[resto.index("s[cols].to_csv"):]
# Paretos de todas as rodadas usadas pelo pós-processamento (base, ref_final, vias rápidas, W), para achar o prefixo de bike do C2
DIRS = [d for d in (P3 / "rede_p3s_com_exec").glob("lotes_*") if not d.name.startswith(("lotes_lts3", "lotes_pasm", "lotes_ida_", "lotes_ref_busca"))]
resto = resto.replace('for d in ["lotes_TEC", "lotes_R1", "lotes_R2", "lotes_R3"] for f in (R / d).glob("pareto_*.csv")',
                      'for d in DIRS for f in d.glob("pareto_*.csv")')
assert "for d in DIRS" in resto
ns = dict(globals()); ns.update(R=P3 / "rede_p3s_com_exec", OUT=D, s=s, DIRS=DIRS)
exec(compile(resto, "01_selecionar_resto", "exec"), ns)
e = pd.read_csv(D / "exemplos.csv", dtype={"pattern_c2": str})
walk = {"W10": 10, "W15": 15}
e["walk_lim_c1"] = s.lote_c1.map(walk).values; e["walk_lim_c2"] = s.lote_c2.map(walk).values
e.to_csv(D / "exemplos.csv", index=False)
pd.set_option("display.width", 250)
print(e[["ex_id", "origem_res", "campus", "sentido", "faixa_renda", "status", "min_c1", "min_c2", "routes_c1", "routes_c2", "pattern_c2"]].to_string())
