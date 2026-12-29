"""Leitura do mesmo resultado sob escolhas de medida diferentes (denominador, recorte, tarifa, grade), por renda e por raça.
Só leitura do banco. Pesos, Índice de Concentração e definições iguais aos de disparidades_p3.py. Saída: tarifas_confirmados.json"""
import sys, json, sqlite3, numpy as np, pandas as pd
CONS, OUT = sys.argv[1], sys.argv[2]
db = sqlite3.connect(f"file:{CONS}/rio_consolidado.sqlite?mode=ro&immutable=1", uri=True)
a = pd.read_csv(f"{CONS}/amostra_cenarios_cnefe_2026-11-25.csv").sort_values("id").reset_index(drop=True)
a["w"] = a.peso_celula * a.pop_estimada
a["rq"] = pd.qcut(a.pct_preta_parda, 4, labels=["Q1", "Q2", "Q3", "Q4"]).astype(str)
E1 = (a.cenario == "E1_first_mile").values; E3 = (a.cenario == "E3_last_mile").values
def ci(h, y, w):
    m = w > 0; h, y, w = h[m], y[m], w[m]; i = np.argsort(y, kind="stable"); h, w = h[i], w[i] / w.sum()
    r = np.cumsum(w) - w / 2; mu = (w * h).sum()
    return 2 * (w * (h - mu) * (r - (w * r).sum())).sum() / mu if mu > 0 else np.nan
rng = np.random.default_rng(20261222)
g_ix = [g.index.values for _, g in a.groupby("estrato")]
B = np.zeros((1000, len(a)))
for b in range(1000):
    for ix in g_ix: B[b] += np.bincount(rng.choice(ix, len(ix)), minlength=len(a))
ren, rac, W = a.renda_media_resp.values, a.pct_preta_parda.values, a.w.values
def lente(h, mask=None):
    w = W if mask is None else W * mask
    d = {"R": {k: round(np.average(h[(a.faixa_renda == k).values], weights=w[(a.faixa_renda == k).values]) * 100, 1) for k in ["R1", "R2", "R3"]},
         "Q": {k: round(np.average(h[(a.rq == k).values], weights=w[(a.rq == k).values]) * 100, 1) for k in ["Q1", "Q2", "Q3", "Q4"]},
         "todos": round(np.average(h, weights=w) * 100, 1)}
    for n, y in [("CI_renda", ren), ("CI_raca", rac)]:
        bs = [ci(h, y, w * B[b]) for b in range(1000)]
        d[n] = [round(ci(h, y, w), 3), round(np.nanpercentile(bs, 2.5), 3), round(np.nanpercentile(bs, 97.5), 3)]
    return d
def pares(tab, col="ganho_confirmado"):
    r = pd.read_sql(f"select origem_res, pattern_c2, sentido, {col} as g from {tab}", db); r["g"] = r.g.fillna(0).astype(float); return r
base = pares("rot_p3_resumo"); n = base.groupby("origem_res").size().reindex(a.id).values
p = base.pattern_c2.astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(2)
casa = ((base.sentido == "ida") & (p == "10")) | ((base.sentido == "volta") & (p == "01")) | (p == "11")
def soma(r): return r.groupby("origem_res").g.sum().reindex(a.id).fillna(0).values
s = soma(base); cheio = n + np.where(E3, 10, 0)
# Tarifas só sobre os 1.710 ganhos confirmados: mantém ganho de tempo e tem o menor custo generalizado (ganho=1 e ganho_cg=1)
q = """select t.origem_res, t.sentido, t.campus, t.ganho, t.ganho_cg, t.ganho_cg_s, t.porta_s_c1, t.porta_s_c2, t.rides_c1, t.rides_c2, t.reais_c1, t.reais_c2, t.renda, t.lambda_emb
from {tab} t join rot_p3_resumo r on r.origem_res=t.origem_res and r.campus=t.campus and r.sentido=t.sentido
where r.ganho_confirmado=1 and t.cen_tp='BU' and t.plano_bike='{pl}' and t.fator_vot=0.5"""
ym = np.average(ren, weights=W); res = {"base": lente(s / cheio), "n_base": int(s.sum())}
for tab in ["rot_p3_tarifas", "rot_p3_tarifas_l5"]:
    for pl in ["AVULSO", "MENSAL", "ANUAL"]:
        t = pd.read_sql(q.format(tab=tab, pl=pl), db)
        d = lambda v: (t.porta_s_c1 - t.porta_s_c2) + 60 * t.lambda_emb * (t.rides_c1 - t.rides_c2) + (t.reais_c1 - t.reais_c2) / v
        o = {"linhas": len(t), "dup": int(t.duplicated(["origem_res", "campus", "sentido"]).sum()), "check_max_dif_s": round(float((d(0.5 * t.renda / 633600) - t.ganho_cg_s).abs().max()), 3)}
        for nm, m in [("por_renda", t.ganho_cg == 1), ("igual", d(0.5 * ym / 633600) > 60)]:
            t["g"] = ((t.ganho == 1) & m).astype(float); o[nm] = {"n": int(t.g.sum()), **lente(soma(t) / cheio)}
        res[tab + "_" + pl] = o
json.dump(res, open(OUT, "w"), ensure_ascii=False, indent=1); print(json.dumps(res, ensure_ascii=False))
