"""28/12/2026. Sensibilidade dos resultados ao conjunto de destinos (justificativa dos dez campi, Seção 3.3). Só leitura do banco.
Mesmas tabelas, pesos (omega = peso_celula x pop_estimada), universo completo (+10 pares sem ganho por residência de E3, os cinco
destinos sem doca nos dois sentidos) e Índice de Concentração de lentes_medida.py / disparidades_p3.py. Mecanismos como ap_trilho.py
(trilho: C2 usa trem/metrô/VLT e C1 não; menos ônibus: embarques em ônibus de C1 > C2) e 'mesmas linhas' = routes_c1 == routes_c2.
Uso: python sensibilidade_destinos.py <pasta consolidado_2026-11-25>. Saídas: CSVs e resultados.json nesta pasta."""
import sys, json, sqlite3, zipfile, itertools
from pathlib import Path
import numpy as np, pandas as pd

CONS = Path(sys.argv[1]); OUT = Path(__file__).resolve().parent
db = sqlite3.connect(f"file:{(CONS / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
a = pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv").sort_values("id").reset_index(drop=True)
a["w"] = a.peso_celula * a.pop_estimada
oix = {o: i for i, o in enumerate(a.id)}; NO = len(a)
E3 = (a.cenario == "E3_last_mile").values; W = a.w.values; REN = a.renda_media_resp.values
FR = a.faixa_renda.values
PC = ["P01", "P03", "P05", "P06", "P07", "P09", "P10", "P11", "P12", "P13"]; DN = [f"D{i}" for i in range(1, 11)]
dix = {p: i for i, p in enumerate(PC)}
SEMDOCA = np.array([d in ("D1", "D4", "D7", "D8", "D9") for d in DN])

r = pd.read_sql("select origem_res, campus, sentido, pattern_c2, routes_c1, routes_c2, ganho_confirmado, ganho_janela_s from rot_p3_resumo", db)
r["g"] = r.ganho_confirmado.fillna(0).astype(bool)
p = r.pattern_c2.astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(2)
casa = ((r.sentido == "ida") & (p == "10")) | ((r.sentido == "volta") & (p == "01"))
dest = ((r.sentido == "ida") & (p == "01")) | ((r.sentido == "volta") & (p == "10"))
r["ponta"] = np.where(casa, "so_casa", np.where(dest, "so_destino", "ambas"))
z = zipfile.ZipFile(CONS / "roteamento_p3/rede_p3s_ac_com_exec/rio_integrado_novembro_2026_conectores.zip")
rt = pd.read_csv(z.open("routes.txt"), dtype=str).set_index("route_id").route_type.astype(int).to_dict()
def modos(s):
    if not isinstance(s, str) or not s: return 0, 0
    t = [rt.get(x, -1) for x in s.split("|")]; return sum(x in (0, 1, 2) for x in t), sum(x not in (0, 1, 2) for x in t)
for c in ("c1", "c2"):
    m = r[f"routes_{c}"].map(modos); r[f"tr_{c}"] = m.str[0]; r[f"on_{c}"] = m.str[1]
r["m_trilho"] = (r.tr_c2 > 0) & (r.tr_c1 == 0)
r["m_menos_on"] = r.on_c1 > r.on_c2
r["m_mesmas"] = r.routes_c1.fillna("") == r.routes_c2.fillna("#")
r["oi"] = r.origem_res.map(oix); r["di"] = r.campus.map(dix)
g = r[r.g].reset_index(drop=True); gmin = g.ganho_janela_s.values / 60

# matrizes residência x destino
N = np.zeros((NO, 10)); G = np.zeros((NO, 10))
np.add.at(N, (r.oi.values, r.di.values), 1); np.add.at(G, (g.oi.values, g.di.values), 1)
C = N + np.where(E3[:, None] & SEMDOCA[None, :], 2, 0)   # universo completo

def ci(h, y, w):
    m = w > 0; h, y, w = h[m], y[m], w[m]; i = np.argsort(y, kind="stable"); h, w = h[i], w[i] / w.sum()
    rk = np.cumsum(w) - w / 2; mu = (w * h).sum()
    return 2 * (w * (h - mu) * (rk - (w * rk).sum())).sum() / mu if mu > 0 else np.nan

def wmed(x, w):
    i = np.argsort(x); x, w = x[i], w[i]; c = np.cumsum(w); return float(x[np.searchsorted(c, c[-1] / 2)])

def ind(S, mult=None):
    """Indicadores para o conjunto de destinos S (máscara booleana de 10); mult = multiplicidade das residências (bootstrap)."""
    mu = np.ones(NO) if mult is None else mult
    n = N[:, S].sum(1); c = C[:, S].sum(1); s = G[:, S].sum(1)
    sel = S[g.di.values]; gw = mu[g.oi.values][sel]; gm = gmin[sel]
    ww = W * mu; fc = np.divide(s, c, out=np.zeros(NO), where=c > 0); fe = np.divide(s, n, out=np.zeros(NO), where=n > 0)
    d = {"pares_completo": float((mu * c).sum()), "pares_eleg": float((mu * n).sum()), "ganhos": float((mu * s).sum())}
    d["pct_completo"] = 100 * d["ganhos"] / d["pares_completo"]; d["pct_eleg"] = 100 * d["ganhos"] / d["pares_eleg"]
    d["pct_completo_pond"] = 100 * np.average(fc, weights=ww * (c > 0)); d["pct_eleg_pond"] = 100 * np.average(fe, weights=ww * (n > 0))
    d["mediana_min"] = wmed(gm, gw) if gm.size else np.nan
    for k in ("R1", "R2", "R3"):
        m = (FR == k) & (c > 0); d[k] = 100 * np.average(fc[m], weights=ww[m])
    d["R3_menos_R1"] = d["R3"] - d["R1"]
    d["IC"] = ci(fc, REN, ww * (c > 0))
    if mult is None:
        gs = g[sel]
        for k in ("m_menos_on", "m_trilho", "m_mesmas"): d[k] = 100 * gs[k].mean() if len(gs) else np.nan
    return d

TODOS = np.ones(10, bool)
ref = ind(TODOS)
chk = {"ganhos": ref["ganhos"], "pares_completo": ref["pares_completo"], "pares_eleg": ref["pares_eleg"], "pct_completo": round(ref["pct_completo"], 1),
       "pct_eleg": round(ref["pct_eleg"], 1), "mediana_min": round(ref["mediana_min"], 1), "R": [round(ref[k], 1) for k in ("R1", "R2", "R3")],
       "IC": round(ref["IC"], 3), "mecanismos_n": [int(g[k].sum()) for k in ("m_menos_on", "m_trilho", "m_mesmas")]}
print("conferencia", chk)

# 1. por destino
rows = []
for j, dn in enumerate(DN):
    gd = g[g.di == j]
    rows.append({"destino": dn, "codigo": PC[j], "doca_proxima": not SEMDOCA[j], "pares_completo": int(C[:, j].sum()), "pares_eleg": int(N[:, j].sum()),
                 "ganhos": len(gd), "pct_completo": 100 * len(gd) / C[:, j].sum(), "pct_eleg": 100 * len(gd) / N[:, j].sum(),
                 "mediana_min": gd.ganho_janela_s.median() / 60 if len(gd) else np.nan,
                 **{k: int((gd.ponta == k).sum()) for k in ("so_casa", "so_destino", "ambas")}})
pd.DataFrame(rows).round(2).to_csv(OUT / "01_por_destino.csv", index=False)

# 2-4. cenários de retirada
cen = {"referencia (10)": TODOS}
for j, dn in enumerate(DN):
    S = TODOS.copy(); S[j] = False; cen[f"sem {dn}"] = S
S = TODOS.copy(); S[[1, 4]] = False; cen["sem D2 e D5"] = S
cen["so com doca (D2,D3,D5,D6,D10)"] = ~SEMDOCA; cen["so sem doca (D1,D4,D7,D8,D9)"] = SEMDOCA.copy()
K = ["ganhos", "pct_completo", "pct_eleg", "mediana_min", "R1", "R2", "R3", "IC", "m_menos_on", "m_trilho", "m_mesmas"]
t2 = pd.DataFrame({k: {kk: ind(v)[kk] for kk in K} for k, v in cen.items()}).T
t2.round(3).to_csv(OUT / "02_retiradas.csv")

# 5. todos os subconjuntos de 5 a 9 destinos
sub = []
for k in range(5, 10):
    for comb in itertools.combinations(range(10), k):
        S = np.zeros(10, bool); S[list(comb)] = True; d = ind(S)
        sub.append({"k": k, "destinos": "+".join(DN[i] for i in comb), "pct_completo": d["pct_completo"], "mediana_min": d["mediana_min"], "R3_menos_R1": d["R3_menos_R1"], "IC": d["IC"]})
sub = pd.DataFrame(sub); sub.round(3).to_csv(OUT / "03_subconjuntos.csv", index=False)
q = lambda x: pd.Series({"n": len(x), "min": x.min(), "p10": x.quantile(.1), "mediana": x.median(), "p90": x.quantile(.9), "max": x.max()})
t5 = {m: sub.groupby("k")[m].apply(q).unstack() for m in ("pct_completo", "mediana_min", "R3_menos_R1", "IC")}
pd.concat(t5, names=["indicador"]).round(3).to_csv(OUT / "04_subconjuntos_resumo.csv")

# 6. bootstrap de residências dentro dos 27 estratos
rng = np.random.default_rng(20261228)
gix = [gg.index.values for _, gg in a.groupby("estrato")]
B = np.zeros((1000, NO))
for b in range(1000):
    for ix in gix: B[b] += np.bincount(rng.choice(ix, len(ix)), minlength=NO)
KB = ["pct_completo", "pct_eleg", "pct_completo_pond", "pct_eleg_pond", "mediana_min", "R1", "R2", "R3", "R3_menos_R1", "IC"]
bs = pd.DataFrame([{k: ind(TODOS, B[b])[k] for k in KB} for b in range(1000)])
t6 = pd.DataFrame({"estimativa": {k: ref[k] for k in KB}, "ic95_inf": bs.quantile(.025), "ic95_sup": bs.quantile(.975)})
t6.round(3).to_csv(OUT / "05_bootstrap.csv")
json.dump({"conferencia": chk, "n_estratos": len(gix), "referencia": {k: (round(v, 3) if isinstance(v, float) else v) for k, v in ref.items()}},
          open(OUT / "resultados.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(pd.DataFrame(rows).round(1).to_string(index=False)); print(t2.round(2).to_string())
for m, t in t5.items(): print(m); print(t.round(2).to_string())
print(t6.round(3).to_string())
