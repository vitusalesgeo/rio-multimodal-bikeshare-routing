"""Síntese das disparidades espaciais para a seção 6 do artigo (01/12/2026). Dois níveis:
(1) universo (células H3 elegíveis do banco, ponderadas pela população): cobertura de docas (≤ 600 m pela rede) por tercil de renda e
    por quartil de % de pretos e pardos;
(2) amostra (702 residências, peso = peso_celula × pop_estimada): por residência, a fração dos pares (prédio × sentido) com ganho
    confirmado e o ganho médio (min, 0 quando não há ganho); médias por renda, raça e cenário; Índice de Concentração por renda
    (C = 2·cov_w(h, r)/μ_w, r = posto fracionário ponderado da renda), também condicionado a E1 (doca perto de casa).
Saídas: disparidades_p3.json e disparidades_residencias.csv."""
from pathlib import Path
import json
import sqlite3
import numpy as np
import pandas as pd

P3 = Path(__file__).resolve().parent; CONS = P3.parent
db = sqlite3.connect(f"file:{(CONS / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
u = pd.read_sql("select renda_media_resp, pct_preta_parda, faixa_doca_rede, pop_estimada, caminhada_altacap_min from universo", db)
u = u[u.renda_media_resp.notna() & u.pct_preta_parda.notna() & u.caminhada_altacap_min.notna()
      & u.faixa_doca_rede.isin(["ate_600", "600_1500", "acima_1500"]) & (u.pop_estimada >= 20)].copy()
u["renda"] = pd.qcut(u.renda_media_resp, 3, labels=["R1", "R2", "R3"]).astype(str)
u["raca_q"] = pd.qcut(u.pct_preta_parda, 4, labels=["Q1 (menos pretos e pardos)", "Q2", "Q3", "Q4 (mais pretos e pardos)"]).astype(str)
u["doca600"] = u.faixa_doca_rede.eq("ate_600")
cob = lambda g: round(float(np.average(g.doca600, weights=g.pop_estimada)) * 100, 1)
res = {"universo_celulas": int(len(u)), "universo_pop": int(u.pop_estimada.sum()),
       "pop_com_doca_600m_pct": cob(u),
       "pop_com_doca_600m_pct_por_renda": {k: cob(g) for k, g in u.groupby("renda")},
       "pop_com_doca_600m_pct_por_raca": {k: cob(g) for k, g in u.groupby("raca_q")},
       "parcela_da_pop_coberta_que_e_R3_pct": round(float(u[u.doca600 & (u.renda == "R3")].pop_estimada.sum() / u[u.doca600].pop_estimada.sum() * 100), 1)}
a = pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv")
a["w"] = a.peso_celula * a.pop_estimada
a["raca_q"] = pd.qcut(a.pct_preta_parda, 4, labels=["Q1", "Q2", "Q3", "Q4"]).astype(str)
r = pd.read_sql("select origem_res, campus, sentido, ganho_confirmado, ganho_janela_s from rot_p3_resumo", db)
r["g"] = r.ganho_confirmado.fillna(0).astype(bool)
r["gmin"] = np.where(r.g, r.ganho_janela_s / 60, 0.0)
o = r.groupby("origem_res").agg(frac_pares_ganho=("g", "mean"), ganho_medio_min=("gmin", "mean"), algum_ganho=("g", "max")).reset_index()
o = a.merge(o, left_on="id", right_on="origem_res")
o.to_csv(P3 / "disparidades_residencias.csv", index=False)


def wmean(g, c):
    return round(float(np.average(g[c], weights=g.w)), 3)


def ci(df, h):
    df = df.sort_values("renda_media_resp"); w = df.w / df.w.sum()
    rank = w.cumsum() - w / 2
    mu = float(np.sum(w * df[h]))
    cov = float(np.sum(w * (df[h] - mu) * (rank - np.sum(w * rank))))
    return round(2 * cov / mu, 3) if mu > 0 else None


for nome, df in [("todas", o), ("E1_doca_perto", o[o.cenario == "E1_first_mile"])]:
    res[f"amostra_{nome}"] = {
        "residencias": int(len(df)),
        "pct_residencias_com_algum_ganho": round(wmean(df, "algum_ganho") * 100, 1),
        "frac_pares_com_ganho_por_renda_pct": {k: round(wmean(g, "frac_pares_ganho") * 100, 1) for k, g in df.groupby("faixa_renda")},
        "ganho_medio_por_par_min_por_renda": {k: wmean(g, "ganho_medio_min") for k, g in df.groupby("faixa_renda")},
        "frac_pares_com_ganho_por_raca_pct": {k: round(wmean(g, "frac_pares_ganho") * 100, 1) for k, g in df.groupby("raca_q")},
        "CI_frac_pares_com_ganho": ci(df, "frac_pares_ganho"), "CI_ganho_medio": ci(df, "ganho_medio_min")}
res["amostra_por_cenario_frac_pct"] = {k: round(wmean(g, "frac_pares_ganho") * 100, 1) for k, g in o.groupby("cenario")}
(P3 / "disparidades_p3.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1))
