"""Leitura do mesmo resultado sob escolhas de medida diferentes (denominador, recorte, tarifa, grade), por renda e por raça.
Só leitura do banco. Pesos, Índice de Concentração e definições iguais aos de disparidades_p3.py. Saída: destinos_lentes.json"""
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
    r = pd.read_sql(f"select origem_res, campus, pattern_c2, sentido, {col} as g from {tab}", db); r["g"] = r.g.fillna(0).astype(float); return r
base = pares("rot_p3_resumo"); n = base.groupby("origem_res").size().reindex(a.id).values
p = base.pattern_c2.astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(2)
casa = ((base.sentido == "ida") & (p == "10")) | ((base.sentido == "volta") & (p == "01")) | (p == "11")
def soma(r): return r.groupby("origem_res").g.sum().reindex(a.id).fillna(0).values
# Denominador completo por destino: pares E3 sem doca contam como sem ganho (5 campi sem doca x 2 sentidos).
from itertools import combinations
C = sorted(base.campus.unique()); no = base.groupby(["origem_res", "campus"]).size().unstack(fill_value=0).reindex(a.id).fillna(0)[C].values
g = base.pivot_table(index="origem_res", columns="campus", values="g", aggfunc="sum").reindex(a.id).fillna(0)[C].values
semdoca = [c for j, c in enumerate(C) if no[E3, j].sum() == 0]; ch = no.copy()
for j, c in enumerate(C):
    if c in semdoca: ch[E3, j] = 2
def rec(k):
    k = [C.index(c) for c in k]; N, M, G = no[:, k].sum(1), ch[:, k].sum(1), g[:, k].sum(1); e = np.divide(G, N, out=np.zeros(len(a)), where=N > 0)
    o = {"n_eleg": int(N.sum()), "n_cheio": int(M.sum()), "ganhos": int(G.sum()), "completo": lente(np.divide(G, M, out=np.zeros(len(a)), where=M > 0)), "elegiveis": lente(e, (N > 0).astype(float))}
    return o
res = {"sem_doca": semdoca, "todos": rec(C), "por_campus": {c: [int(ch[:, j].sum()), int(g[:, j].sum())] for j, c in enumerate(C)}}
for nm, fora in [("sem_P07", ["P07"]), ("sem_P03", ["P03"]), ("sem_P03_P07", ["P03", "P07"]), ("so_P03_P07", [c for c in C if c not in ("P03", "P07")]), ("so_campi_com_doca", semdoca), ("so_campi_sem_doca", [c for c in C if c not in semdoca])]:
    res[nm] = rec([c for c in C if c not in fora])
q = []
for m in range(5, 10):
    for k in combinations(range(10), m):
        k = list(k); M, G, N = ch[:, k].sum(1), g[:, k].sum(1), no[:, k].sum(1); h = np.divide(G, M, out=np.zeros(len(a)), where=M > 0); ok = N > 0
        q.append([ci(h, ren, W), ci(h, rac, W), ci(np.divide(G, N, out=np.zeros(len(a)), where=ok), ren, W * ok), ci(np.divide(G, N, out=np.zeros(len(a)), where=ok), rac, W * ok), G.sum() / M.sum()])
q = np.array(q); res["subconjuntos"] = {"n": len(q), "colunas": ["CI_renda", "CI_raca", "CI_renda_eleg", "CI_raca_eleg", "parcela"], "min": q.min(0).round(3).tolist(), "max": q.max(0).round(3).tolist(), "p5": np.percentile(q, 5, axis=0).round(3).tolist(), "p95": np.percentile(q, 95, axis=0).round(3).tolist(), "eleg_menor_que_completo": int((q[:, 2] < q[:, 0]).sum())}
json.dump(res, open(OUT, "w"), ensure_ascii=False, indent=1); print(json.dumps(res, ensure_ascii=False))
