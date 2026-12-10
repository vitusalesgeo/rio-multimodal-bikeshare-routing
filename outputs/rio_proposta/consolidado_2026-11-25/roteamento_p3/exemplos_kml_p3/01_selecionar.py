"""P3 — exemplos para KML (26/11): um ganho confirmado e robusto por cenário × sentido (mediana do ganho confirmado, sem ponte
aplicada, para que o caminho desenhado seja exatamente o roteado) + casos do artigo (O0081 e O0011 → P07, ida) + O0070 → P11 (ida),
discutido com o victor. Saída: exemplos.csv no formato lido por 02_extrair.R / 05_kml_detalhado.py.
"""
from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd

CONS = Path.home() / "Documents/Codex/2026-09-07/files-mentioned-by-the-user-rdt2026/outputs/rio_proposta/consolidado_2026-11-25"
P3 = CONS / "roteamento_p3"; R = P3 / "rede_p3s_com_exec"; OUT = P3 / "exemplos_kml_p3"
BANK = CONS.parent / "banco_analitico"
db = sqlite3.connect(f"file:{(CONS / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
x = pd.read_sql("select * from rot_p3_resumo", db)
for c in ["ganho", "ganho_confirmado", "ganho_confirmado_robusto"]:
    x[c] = x[c].fillna(0).astype(bool)
x["faixa_renda"] = x.origem_res.map(pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv").set_index("id").faixa_renda)
x["ganho_conf_min"] = x.ganho_janela_s / 60
ok = x.ganho_confirmado_robusto & x.ponte_aplicada_c1.fillna("").eq("") & x.ponte_aplicada_c2.fillna("").eq("") & x.porta_s_c2.notna()
CASOS = [(f"{c[:2]}_{s}", f"{c[:2]} · {s} · ganho confirmado (P3)", dict(cenario=c, sentido=s))
         for c in ["E1_first_mile", "E2_transicao", "E3_last_mile"] for s in ["ida", "volta"]]
sel = []
for ex_id, rot, f in CASOS:
    g = x[ok & (x.cenario == f["cenario"]) & (x.sentido == f["sentido"])]
    alvo = g.ganho_conf_min.median()
    r = g.assign(_d=(g.ganho_conf_min - alvo).abs()).sort_values(["_d", "origem_res", "campus"]).iloc[0].copy()
    r["ex_id"], r["rotulo"], r["n_filtro"] = ex_id, rot, len(g)
    sel.append(r)
for o, c, ex_id, rot in [("O0081", "P07", "ART_O0081", "Artigo · Barra → P07 · ida"), ("O0011", "P07", "ART_O0011", "Artigo · Copacabana → P07 · ida"),
                         ("O0070", "P11", "CASO_O0070", "Lapa → P11 (Realengo) · ida · partida fixa × janela")]:
    r = x[(x.origem_res == o) & (x.campus == c) & (x.sentido == "ida")].iloc[0].copy()
    r["ex_id"], r["rotulo"], r["n_filtro"] = ex_id, rot, 1
    sel.append(r)
s = pd.DataFrame(sel).reset_index(drop=True)

# dados do caminho escolhido (prefixo de bike, partida urbana) a partir dos Paretos (TEC e R1–R3)
ch = ["origem_res", "campus", "sentido"]
par = pd.concat([pd.read_csv(f, low_memory=False, dtype={"routes": str})
                 for d in ["lotes_TEC", "lotes_R1", "lotes_R2", "lotes_R3"] for f in (R / d).glob("pareto_*.csv")], ignore_index=True)
par = par.merge(s[ch], on=ch)
res = pd.concat([pd.read_csv(f, low_memory=False) for f in (R / "lotes_TEC").glob("resultado_*.csv")], ignore_index=True)
res = res.merge(s[ch], on=ch).drop_duplicates(ch)[ch + ["partida_urbana_s", "interno_inicio_s", "interno_fim_s"]]
s = s.merge(res, on=ch, how="left")


def pega(r, alt):
    p = par[(par.origem_res == r.origem_res) & (par.campus == r.campus) & (par.sentido == r.sentido) & (par.alt == alt)
            & (par.routes == r[f"routes_{alt.lower()}"]) & (par.porta_s == r[f"porta_s_{alt.lower()}"])]
    return p.iloc[0] if len(p) else None


s["o"] = np.where(s.sentido == "ida", s.origem_res, s.campus)
s["d"] = np.where(s.sentido == "ida", s.campus, s.origem_res)
pref = []
for _, r in s.iterrows():
    p = pega(r, "C2")
    pref.append(p.prefix_s if p is not None else np.nan)
s["prefix_s_c2"] = pref
s["c2_var"] = np.where(s.porta_s_c2.notna(), "elegivel", "")
s["pattern_c2"] = pd.to_numeric(s.pattern_c2, errors="coerce").fillna(0).astype(int).astype(str).str.zfill(2)
s["status"] = np.where(s.ganho_confirmado, "GANHO_TEMPO", np.where(s.ganho, "GANHO_NAO_CONFIRMADO", "SEM_GANHO"))
s["min_c1"], s["min_c2"] = s.porta_s_c1 / 60, s.porta_s_c2 / 60
s["doca_ilha"] = 0
s["tp_c1_from"], s["tp_c1_to"], s["tp_c1_s"] = s.o, s.d, s.partida_urbana_s
antes = s.pattern_c2.isin(["10", "11"]); depois = s.pattern_c2.isin(["01", "11"])
s["tp_c2_from"] = np.where(antes, s.dev1_c2, s.o)
s["tp_c2_to"] = np.where(depois, s.ret2_c2, s.d)
s["tp_c2_s"] = (s.partida_urbana_s + s.prefix_s_c2.fillna(0)).astype(int)
s["status_candidato_c2"] = s.status
s["ganho_elegivel_min"] = s.ganho_s / 60; s["ganho_bruto_min"] = s.ganho_s / 60
for k in ["ret_30", "dev_30", "pe_pre_30", "pedal_30", "pe_pos_30", "min_bss_30", "classe_bss_30"]:
    s[k] = None
cols = ["ex_id", "rotulo", "n_filtro", "cenario", "sentido", "status", "faixa_renda", "doca_ilha", "origem_res", "campus", "o", "d",
        "partida_s", "partida_urbana_s", "interno_inicio_s", "interno_fim_s", "min_c1", "routes_c1", "rides_c1", "chegada_s_c1",
        "c2_var", "min_c2", "routes_c2", "rides_c2", "chegada_s_c2", "pattern_c2", "ret1_c2", "dev1_c2", "ret2_c2", "dev2_c2",
        "status_candidato_c2", "ganho_elegivel_min", "ganho_bruto_min", "tp_c1_from", "tp_c1_to", "tp_c1_s", "tp_c2_from", "tp_c2_to", "tp_c2_s",
        "ret_30", "dev_30", "pe_pre_30", "pedal_30", "pe_pos_30", "min_bss_30", "classe_bss_30",
        "porta_c1_rapido", "porta_janela_c1", "partida_janela_c1", "routes_janela_c1", "ganho_conf_min", "ganho_confirmado_robusto", "ganho_robusto"]
# sem C1 pontual pelas regras da P3 na partida de referência (p. ex. O0081 → P07): desenha o C1 da janela, marcado no rótulo
sem = s.routes_c1.isna() & s.routes_janela_c1.notna()
s.loc[sem, "tp_c1_s"] = s.loc[sem, "partida_janela_c1"].astype(int)
s.loc[sem, "routes_c1"] = s.loc[sem, "routes_janela_c1"]
s.loc[sem, "min_c1"] = s.loc[sem, "porta_janela_c1"] / 60
s.loc[sem, "chegada_s_c1"] = s.loc[sem, "partida_janela_c1"] + s.loc[sem, "porta_janela_c1"]
s.loc[sem, "rides_c1"] = s.loc[sem, "routes_c1"].str.count(r"\|") + 1
s.loc[sem, "rotulo"] = s.loc[sem, "rotulo"] + " (C1 da janela: sem C1 pontual pelas regras da P3)"
# C1 na melhor partida da janela (só C1) para o caso O0070 → P11, para comparar com o C1 da partida de referência
j = s[s.ex_id == "CASO_O0070"].iloc[0].copy()
j["ex_id"], j["rotulo"] = "CASO_O0070_JANELA", "Lapa → P11 · ida · C1 na melhor partida da janela (chega até 08h)"
j["partida_s"] = j["partida_urbana_s"] = j["tp_c1_s"] = int(j.partida_janela_c1)
j["routes_c1"], j["min_c1"] = j.routes_janela_c1, j.porta_janela_c1 / 60
j["rides_c1"] = len(str(j.routes_janela_c1).split("|")); j["chegada_s_c1"] = j.partida_janela_c1 + j.porta_janela_c1
for k in ["c2_var", "routes_c2", "pattern_c2", "ret1_c2", "dev1_c2", "ret2_c2", "dev2_c2"]:
    j[k] = ""
j["min_c2"] = j["rides_c2"] = j["chegada_s_c2"] = np.nan; j["status"] = "SO_C1"
s = pd.concat([s, j.to_frame().T], ignore_index=True)
s[cols].to_csv(OUT / "exemplos.csv", index=False)
pd.set_option("display.width", 250)
print(s[["ex_id", "n_filtro", "origem_res", "campus", "sentido", "status", "min_c1", "min_c2", "pattern_c2", "routes_c1", "routes_c2", "tp_c2_s", "ganho_conf_min"]].to_string())
