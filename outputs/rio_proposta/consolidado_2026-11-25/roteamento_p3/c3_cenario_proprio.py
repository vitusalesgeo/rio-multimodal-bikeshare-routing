"""C3 (caminhada + bicicleta compartilhada + caminhada) como cenário próprio, avaliado contra C1 como o C2 (victor, 03/12/2026).
Reaproveita, sem alterar, as regras de disparidades_p3.py, pos_processar.py (tarifas) e dia_p3.py:
  ganho C3: c_vence_a de rot_p3_opcao_c (C3 supera em mais de 60 s a referência mais exigente de C1, porta_c1_melhor);
  disparidades: por residência, fração dos pares com ganho e ganho médio (0 sem ganho), peso = peso_celula × pop_estimada,
    Índice de Concentração por renda, todas as residências e só E1;
  tarifas por sentido: custo generalizado = porta + λ·embarques + R$/valor do tempo, λ = 2 min, VOT = renda/176 h × 0,5;
    C3 não tem embarque nem tarifa de TP; bicicleta por viagem: avulso R$ 7,90, mensal R$ 43,90/(22×2), anual R$ 23,49/(22×2);
  dia completo (BU, plano mensal, VOT × 0,5): estratégias {C1, C2, C3} na ida × {C1, C2, C3} na volta.
Só lê o banco (modo ro). Saídas novas: c3_cenario_proprio.json e c3_disparidades_residencias.csv."""
from pathlib import Path
import json
import sqlite3

import numpy as np
import pandas as pd

import tarifas as T

P3 = Path(__file__).resolve().parent; CONS = P3.parent
db = sqlite3.connect(f"file:{(CONS / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
c = pd.read_sql("select origem_res, campus, sentido, cenario, porta_c1_melhor, porta_s_c, c_vence_a, ganho_confirmado from rot_p3_opcao_c", db)
c["g3"] = c.c_vence_a.astype(bool)
c["g3min"] = np.where(c.g3, (c.porta_c1_melhor - c.porta_s_c) / 60, 0.0)
r = pd.read_sql("select origem_res, campus, sentido, ganho_confirmado, ganho_janela_s from rot_p3_resumo", db)
c = c.merge(r[["origem_res", "campus", "sentido", "ganho_janela_s"]], on=["origem_res", "campus", "sentido"], how="left")
c["g2"] = c.ganho_confirmado.fillna(0).astype(bool)
c["gb"] = c.g2 | c.g3  # alguma bicicleta (C2 ou C3) supera C1
a = pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv")
a["w"] = a.peso_celula * a.pop_estimada
res = {"pares": int(len(c)), "c3_existe": int(c.porta_s_c.notna().sum()), "c3_ganho": int(c.g3.sum()),
       "c3_ganho_mediano_min": round(float(c.loc[c.g3, "g3min"].median()), 1),
       "c3_ganho_por_cenario_sentido": {f"{k[0]}|{k[1]}": int(v) for k, v in c.groupby(["cenario", "sentido"]).g3.sum().items()},
       "c2_ou_c3_ganho": int(c.gb.sum())}

# ---------- disparidades (mesma ponderação e mesmo índice de disparidades_p3.py)
o = c.groupby("origem_res").agg(frac3=("g3", "mean"), gm3=("g3min", "mean"), algum3=("g3", "max"), fracb=("gb", "mean")).reset_index()
o = a.merge(o, left_on="id", right_on="origem_res")
o.to_csv(P3 / "c3_disparidades_residencias.csv", index=False)


def wmean(g, col):
    return float(np.average(g[col], weights=g.w))


def ci(df, h):
    df = df.sort_values("renda_media_resp"); w = df.w / df.w.sum()
    rank = w.cumsum() - w / 2
    mu = float(np.sum(w * df[h]))
    cov = float(np.sum(w * (df[h] - mu) * (rank - np.sum(w * rank))))
    return round(2 * cov / mu, 3) if mu > 0 else None


for nome, df in [("todas", o), ("E1", o[o.cenario == "E1_first_mile"])]:
    res[f"disp_{nome}"] = {
        "frac_pares_c3_por_renda_pct": {k: round(wmean(g, "frac3") * 100, 1) for k, g in df.groupby("faixa_renda")},
        "ganho_medio_c3_por_par_min_por_renda": {k: round(wmean(g, "gm3"), 3) for k, g in df.groupby("faixa_renda")},
        "CI_frac_c3": ci(df, "frac3"), "CI_ganho_medio_c3": ci(df, "gm3"),
        "frac_pares_c2_ou_c3_por_renda_pct": {k: round(wmean(g, "fracb") * 100, 1) for k, g in df.groupby("faixa_renda")},
        "CI_frac_c2_ou_c3": ci(df, "fracb")}
res["disp_por_cenario_frac_c3_pct"] = {k: round(wmean(g, "frac3") * 100, 1) for k, g in o.groupby("cenario")}

# ---------- tarifas por sentido (C3 contra o C1 escolhido de rot_p3_tarifas, mesma λ = 2 e mesmo VOT)
tar = pd.read_sql("select origem_res, campus, sentido, cen_tp, plano_bike, fator_vot, cg_c1, reais_c1, renda, faixa_renda from rot_p3_tarifas where fator_vot = 0.5", db)
tar = tar.drop_duplicates(["origem_res", "campus", "sentido", "cen_tp", "plano_bike"])
tar = tar.merge(c[["origem_res", "campus", "sentido", "porta_s_c", "g3"]], on=["origem_res", "campus", "sentido"])
POR_VIAGEM = {"AVULSO": T.BIKE["AVULSO"], "MENSAL": T.BIKE["MENSAL"] / 44, "ANUAL": T.BIKE["ANUAL"] / 44}
tar["reais_c3"] = tar.plano_bike.map(POR_VIAGEM)
tar["cg_c3"] = tar.porta_s_c + tar.reais_c3 / (tar.renda / 176 / 3600 * 0.5)
tar["c3_vence_cg"] = tar.g3 & (tar.cg_c1 - tar.cg_c3 > 60)
res["tarifas_c3_mantem_vantagem_de_custo"] = {f"{a}|{b}": int(v) for (a, b), v in tar.groupby(["cen_tp", "plano_bike"]).c3_vence_cg.sum().items()}
res["tarifas_c3_ganhos_de_tempo_avaliados"] = int(tar[(tar.cen_tp == "BU") & (tar.plano_bike == "MENSAL")].g3.sum())
bu = tar[(tar.cen_tp == "BU") & (tar.plano_bike == "MENSAL") & tar.g3]
res["c3_gasto_tp_c1_mediano_por_viagem_R$_onde_c3_vence"] = round(float(bu.reais_c1.median()), 2)

# ---------- dia completo com C1, C2 e C3 (BU, plano mensal, VOT × 0,5), como dia_p3.py
rr = pd.read_sql("select origem_res, campus, sentido, porta_s_c1, rides_c1, routes_c1, porta_s_c2, rides_c2, routes_c2, pattern_c2 from rot_p3_resumo", db)
rr = rr.merge(c[["origem_res", "campus", "sentido", "porta_s_c", "g3"]], on=["origem_res", "campus", "sentido"])
amo = a.set_index("id")
rr["renda"] = rr.origem_res.map(amo.renda_media_resp); rr["faixa_renda"] = rr.origem_res.map(amo.faixa_renda)
rr["bt_c2"] = rr.pattern_c2.map({"10": 1, "01": 1, "11": 2, 10: 1, 1: 1, 11: 2}).fillna(0)
for alt in ("c1", "c2"):
    rr[f"tar_{alt}"] = [T.tarifa(x, y)["BU"] for x, y in zip(rr[f"routes_{alt}"], rr.renda)]
rr["porta_s_c3"] = rr.porta_s_c; rr["rides_c3"] = 0; rr["tar_c3"] = 0.0; rr["bt_c3"] = 1
rr["bt_c1"] = 0
ida = rr[rr.sentido == "ida"].set_index(["origem_res", "campus"]); vol = rr[rr.sentido == "volta"].set_index(["origem_res", "campus"])
d = ida.join(vol, lsuffix="_i", rsuffix="_v", how="inner")
vot_s = d.renda_i / 176 / 3600 * 0.5
cg, gasto = {}, {}
for ai in ("c1", "c2", "c3"):
    for av in ("c1", "c2", "c3"):
        e = f"{ai.upper()}+{av.upper()}"
        porta = d[f"porta_s_{ai}_i"] + d[f"porta_s_{av}_v"]
        emb = d[f"rides_{ai}_i"] + d[f"rides_{av}_v"]
        bt = d[f"bt_{ai}_i"] + d[f"bt_{av}_v"]
        mensal = 22 * (d[f"tar_{ai}_i"] + d[f"tar_{av}_v"]) + np.where(bt > 0, T.BIKE["MENSAL"], 0.0)
        cg[e] = porta + 120 * emb + (mensal / 22) / vot_s
        gasto[e] = mensal
cgdf = pd.DataFrame(cg); cgdf = cgdf[cgdf.notna().any(axis=1)]
best = cgdf.idxmin(axis=1, skipna=True)
gm = pd.DataFrame(gasto).loc[best.index]
d = d.loc[best.index].assign(est=best, gasto=[gm.at[i, e] for i, e in zip(best.index, best)])
d["usa_c3"] = d.est.str.contains("C3"); d["usa_bike"] = d.est != "C1+C1"
d["compr"] = d.gasto / d.renda_i
res["dia_BU_MENSAL"] = {
    "pares": int(len(d)), "estrategias": d.est.value_counts().to_dict(),
    "usa_c3_por_renda_pct": (d.groupby("faixa_renda_i").usa_c3.mean() * 100).round(1).to_dict(),
    "usa_bike_por_renda_pct": (d.groupby("faixa_renda_i").usa_bike.mean() * 100).round(1).to_dict(),
    "compr_mediano_por_renda_pct": (d.groupby("faixa_renda_i").compr.median() * 100).round(1).to_dict(),
    "compr_mediano_quem_usa_c3_nos_dois_sentidos_pct": (d[d.est == "C3+C3"].groupby("faixa_renda_i").compr.median() * 100).round(1).to_dict(),
    "pares_c3_c3_por_renda": d[d.est == "C3+C3"].groupby("faixa_renda_i").size().to_dict(),
    "dias_com_c3_em_sentido_sem_ganho_de_tempo": int(sum(((d.est.str[:2] == "C3") & ~d.g3_i.astype(bool)) | ((d.est.str[-2:] == "C3") & ~d.g3_v.astype(bool)))),
    "dias_com_c3": int(d.usa_c3.sum())}
(P3 / "c3_cenario_proprio.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
