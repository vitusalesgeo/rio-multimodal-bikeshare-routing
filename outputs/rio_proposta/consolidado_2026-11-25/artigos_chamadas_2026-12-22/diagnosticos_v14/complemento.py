"""Diagnósticos pedidos na revisão da v13 (28/12/2026). Só leitura do banco.
(1) caminhada e embarques de C1 e C2; (2) valor do tempo e sensibilidade do preço; (3) ganhos sob operação observada x variabilidade das linhas de ônibus.
Complemento: repete os cálculos de diagnosticos.py e detalha a estabilidade dos ganhos por número de ônibus em C1, por variabilidade das linhas e por campus.
Uso: python complemento.py <consolidado_2026-11-25> <saida.json>"""
import sys, json, sqlite3, numpy as np, pandas as pd
C, OUT = sys.argv[1:3]; R = {}
db = sqlite3.connect(f"file:{C}/rio_consolidado.sqlite?mode=ro&immutable=1", uri=True)
K = ["origem_res", "campus", "sentido"]
q = lambda s: pd.read_sql(s, db)
r = q("select * from rot_p3_resumo"); r["g"] = r.ganho_confirmado.fillna(0) == 1
def dist(x, n=1): x = x.dropna(); return dict(n=len(x), media=round(x.mean(), 2), **{f"p{p}": round(float(np.percentile(x, p)), n) for p in (10, 25, 50, 75, 90)})
# 1 ----------
for nm, d in [("elegiveis", r), ("com_ganho", r[r.g]), ("sem_ganho", r[~r.g]), ("ganho_D5", r[r.g & (r.campus == "P07")])]:
    R["c1_" + nm] = {"cam_c1_min": dist(d.caminhada_s_c1 / 60), "porta_c1_min": dist(d.porta_s_c1 / 60), "cam_c2_min": dist(d.caminhada_s_c2 / 60),
        "emb_c1_pct": (d.rides_c1.value_counts(normalize=True).sort_index() * 100).round(1).to_dict(), "emb_c2_pct": (d.rides_c2.value_counts(normalize=True).sort_index() * 100).round(1).to_dict(),
        "emb_c1_media": round(d.rides_c1.mean(), 2), "emb_c2_media": round(d.rides_c2.mean(), 2)}
d = r[r.g]; dc = (d.caminhada_s_c1 - d.caminhada_s_c2) / 60; de = d.rides_c1 - d.rides_c2
R["reducao_caminhada_ganhos"] = {**dist(dc), "pct_menos_caminhada": round((dc > 1).mean() * 100, 1), "pct_mais_caminhada": round((dc < -1).mean() * 100, 1)}
R["dif_embarques_pct"] = (de.value_counts(normalize=True).sort_index() * 100).round(1).to_dict()
# 2 ----------
t = q("select origem_res,campus,sentido,plano_bike,fator_vot,lambda_emb,ganho,ganho_cg,porta_s_c1,rides_c1,reais_c1,porta_s_c2,rides_c2,reais_c2,pattern_c2,renda from rot_p3_tarifas where cen_tp='BU'")
t = t.merge(r.loc[r.g, K], on=K)
v = t.drop_duplicates("origem_res").renda / 176
R["v_reais_h"] = {"metade_da_renda_residencias_dos_ganhos": dist(v * .5, 2)}
a = pd.read_csv(f"{C}/amostra_cenarios_cnefe_2026-11-25.csv"); R["v_reais_h"]["metade_702"] = dist(a.renda_media_resp / 176 * .5, 2)
R["v_reais_h"]["metade_por_ganho"] = dist(t.drop_duplicates(K).renda / 352, 2)
R["fator"] = {f"{p}|{f}": int(((x.ganho == 1) & (x.ganho_cg == 1)).sum()) for (p, f), x in t.groupby(["plano_bike", "fator_vot"])}
PL = {"AVULSO": 7.90, "MENSAL": 43.90, "ANUAL": 23.49}
h = t[t.fator_vot == .5].copy()
h["tr"] = h.pattern_c2.astype(str).str.replace(".0", "", regex=False).str.zfill(2).map({"10": 1, "01": 1, "11": 2}).fillna(0)
# custo da bicicleta embutido em reais_c2: reaproveita a função original
sys.path.insert(0, f"{C}/roteamento_p3")
import tarifas as T
h["bk"] = [T.bike_por_trecho(p, n) * n if n else 0. for p, n in zip(h.plano_bike, h.tr)]
h["tp2"] = h.reais_c2 - h.bk
def mantidos(preco, fv=.5, vfix=None, plano=None):
    """preco: R$ por trecho de bicicleta (ou None = o do plano). Caminhos = os escolhidos em cada plano; a cada preço vale o de menor custo generalizado."""
    x = h if plano is None else h[h.plano_bike == plano]
    vs = (x.renda / 176 / 3600 * fv) if vfix is None else vfix / 3600
    b = x.bk if preco is None else preco * x.tr
    c1 = x.porta_s_c1 + 60 * x.lambda_emb * x.rides_c1 + x.reais_c1 / vs
    c2 = x.porta_s_c2 + 60 * x.lambda_emb * x.rides_c2 + (x.tp2 + b) / vs
    y = pd.DataFrame({"k": x.origem_res + x.campus + x.sentido, "c1": c1, "c2": c2, "t": x.porta_s_c1 - x.porta_s_c2}).dropna()
    mc1 = y.groupby("k").c1.min(); y = y.sort_values("c2").drop_duplicates("k").set_index("k")
    return int(((mc1.reindex(y.index) - y.c2 > 60) & (y.t > 60)).sum())
R["conferencia_por_plano"] = {p: mantidos(None, plano=p) for p in PL}
R["preco_por_trecho"] = {str(p): mantidos(p) for p in (7.90, 6, 5, 4, 3, 2, 1, .5, 0)}
R["custo_por_trecho_plano"] = {p: [T.bike_por_trecho(p, 1), T.bike_por_trecho(p, 2)] for p in PL}
R["v_fator_caminhos_fixos"] = {p: {str(f): mantidos(None, f, plano=p) for f in (.25, .5, .75, 1., 1.5, 2.)} for p in PL}
vm = float((a.renda_media_resp / 352).median()); R["v_igual_mediana"] = {"v": round(vm, 2), **{p: mantidos(None, vfix=vm, plano=p) for p in PL}}
# 3 ----------
G = f"{C}/roteamento_p3/gps_calibracao/"
b = r[K].merge(q("select origem_res,campus,sentido,ganho_confirmado g0,routes_c1,porta_s_c1 from rot_p3_resumo_basico"), on=K, how="left")
dias = ["03", "04", "05", "10", "11", "12", "17", "18", "19"]
for x in dias:
    b = b.merge(q(f"select origem_res,campus,sentido,ganho_confirmado as d{x} from rot_p3_resumo_g2d{x}_com_exec_basico"), on=K, how="left")
D = b[[f"d{x}" for x in dias]].fillna(0); b["nd"] = D.sum(axis=1); b["g0"] = b.g0.fillna(0)
R["dias_dos_1637"] = b[b.g0 == 1].nd.value_counts().sort_index().to_dict(); R["dias_dos_demais"] = b[b.g0 == 0].nd.value_counts().sort_index().to_dict()
m = pd.read_csv(G + "01_viagens_validas_agregado.csv", dtype=str)[["servico", "sentido", "shape_id", "route_id"]].dropna().drop_duplicates()
o = pd.read_csv(G + "04_viagens_validas_por_dia.csv", dtype={"servico": str, "sentido": str, "shape_id": str})
o = o.merge(m.drop_duplicates(["servico", "sentido", "shape_id"]), on=["servico", "sentido", "shape_id"])
inc = set(json.load(open(G + "gtfs_gps_v2/resumo_calibracao.json"))["linhas_incompativeis"]); o = o[~o.route_id.isin(inc)]
var = {}
for s, hs in (("ida", (6, 7)), ("volta", (16, 17, 18))):
    z = o[o.hora.isin(hs)].copy(); z["x"] = z.dur_med * z.n
    # variação entre dias da duração mediana, no mesmo trajeto e hora, com pelo menos 7 dos 9 dias; e das partidas diárias
    u = z.groupby(["route_id", "sentido", "shape_id", "hora"]).agg(nd=("data", "nunique"), md=("dur_med", "mean"), sd=("dur_med", "std"), nt=("n", "sum")).reset_index()
    u = u[u.nd >= 7]; u["cv"] = u.sd / u.md
    var[s] = u.groupby("route_id").apply(lambda g: np.average(g.cv, weights=g.nt), include_groups=False)
    R[f"cv_linhas_{s}"] = dist(var[s] * 100)
def cvt(rt, s):
    if not isinstance(rt, str): return np.nan
    w = [var[s].get(x, np.nan) for x in rt.split("|")]; w = [x for x in w if x == x]
    return max(w) if w else np.nan
b["cv"] = [cvt(x, s) for x, s in zip(b.routes_c1, b.sentido)]
b["obs"] = b.nd >= 5; b["grp"] = np.where(b.campus == "P07", "PUC", "outros")
R["sem_onibus_medido"] = {"n": int(b.cv.isna().sum()), "g0": round(b[b.cv.isna()].g0.mean() * 100, 1), "obs": round(b[b.cv.isna()].obs.mean() * 100, 1)}
e = b[b.cv.notna()].copy(); e["terc"] = e.groupby("sentido").cv.transform(lambda s: pd.qcut(s, 3, labels=False, duplicates="drop"))
def tab(e, by): return {str(k): dict(n=len(x), cv_med=round(x.cv.median() * 100, 1), prog=round(x.g0.mean() * 100, 1), obs=round(x.obs.mean() * 100, 1), n_prog=int(x.g0.sum()), n_obs=int(x.obs.sum()),
    todos9=int((x.nd == 9).sum()), mant9=round((x[x.g0 == 1].nd == 9).mean() * 100, 1), mant5=round((x[x.g0 == 1].nd >= 5).mean() * 100, 1), novos=int(((x.g0 == 0) & x.obs).sum())) for k, x in e.groupby(by)}
R["terc"] = tab(e, "terc"); R["terc_sentido"] = tab(e, ["sentido", "terc"])
R["terc_por_campus"] = tab(e, ["campus", "terc"])
R["ganho_por_campus"] = r.groupby("campus").g.sum().to_dict()
R["total_obs"] = {"obs>=5": int(b.obs.sum()), "9dias": int((b.nd == 9).sum()), "pelo_menos_1": int((b.nd > 0).sum()), "corr_mesmos": int(((b.g0 == 1) & (b.nd == 9)).sum())}
S = {}
b["cl"] = np.where(b.cv.notna(), "bus", "sem"); b.loc[b.cv.notna(), "cl"] = "T" + e.terc.astype(int).astype(str)
b["c1ok"] = b.porta_s_c1.notna()
b["exec_ou_sem_dado"] = b.routes_c1.fillna("").str.contains(r"(?:^|\|)[OE]\d", regex=True) & b.cv.isna()
for n, x in b[b.c1ok].groupby("cl"): S[n] = dict(n=len(x), cv=[round(100*x.cv.min(),1), round(100*x.cv.max(),1)], g0=int(x.g0.sum()), d5=int((x[x.g0==1].nd>=5).sum()), d9=int((x[x.g0==1].nd==9).sum()), obs5=int(x.obs.sum()), onibus_sem_medida=int(x.exec_ou_sem_dado.sum()))
# por tipo de mudança: ganhos em que C1 e C2 têm as mesmas linhas x menos ônibus
f = b.merge(r[K + ["routes_c2", "rides_c1", "rides_c2", "g"]], on=K); nb = lambda s: sum(x[:1] in "OE" for x in str(s).split("|"))
f["m"] = np.where(f.routes_c1 == f.routes_c2, "mesmas", np.where([nb(x) > nb(y) for x, y in zip(f.routes_c1, f.routes_c2)], "menos_onibus", "outras"))
for n, x in f[f.g0 == 1].groupby("m"): S["mud_" + n] = [len(x), int((x.nd >= 5).sum()), int((x.nd == 9).sum())]
g = f[f.g0 == 1]; nbus = g.routes_c1.map(nb)
for k, x in g.groupby(nbus): S[f"onibus_c1_{k}"] = [len(x), int((x.nd >= 5).sum()), int((x.nd == 9).sum())]
S["campus"] = {k: [len(x), int((x.nd >= 5).sum()), int((x.nd == 9).sum())] for k, x in g.groupby("campus")}
# preço zero: por que não mantém todos
x = h[h.plano_bike == "ANUAL"]; S["tp_c2_maior"] = int((x.tp2 > x.reais_c1 + .01).sum()); S["n"] = len(x); S["nao_mais_rapido"] = int(((x.porta_s_c1 - x.porta_s_c2) <= 60).sum()); S["tarifa_tp_igual"] = int((abs(x.tp2 - x.reais_c1) < .01).sum())
S["emb4"] = int((r[r.g].rides_c1 == 4).sum()); S["sem_c1"] = int(r.porta_s_c1.isna().sum()); S["cam20"] = [round(100*(r[r.g].caminhada_s_c1 > 1200).mean(),1), round(100*(r[r.porta_s_c1.notna()].caminhada_s_c1 > 1200).mean(),1)]
json.dump(S, open(OUT, "w"), ensure_ascii=False, indent=1, default=str)
for k, x in S.items(): print(k, x)
