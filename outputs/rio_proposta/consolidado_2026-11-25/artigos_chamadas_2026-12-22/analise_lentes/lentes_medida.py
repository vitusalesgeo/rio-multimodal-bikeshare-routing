"""Leitura do mesmo resultado sob escolhas de medida diferentes (denominador, recorte, tarifa, grade), por renda e por raça.
Só leitura do banco. Pesos, Índice de Concentração e definições iguais aos de disparidades_p3.py. Saída: lentes_medida.json"""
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
res = {"N_eleg": int(n.sum()), "N_cheio": int(cheio.sum()), "ganhos": int(s.sum())}
res["elegiveis"] = lente(s / n); res["completo"] = lente(s / cheio); res["E1"] = lente(s / n, E1.astype(float))
b2 = base.copy(); b2["g"] *= casa; res["ponta_casa"] = lente(soma(b2) / cheio)
b3 = base.copy(); b3["g"] *= ~casa; res["ponta_destino_eleg"] = lente(soma(b3) / n); res["ponta_destino_cheio"] = lente(soma(b3) / cheio)
sw = {k: round(s[(a.faixa_renda == k).values].sum() / cheio[(a.faixa_renda == k).values].sum() * 100, 1) for k in ["R1", "R2", "R3"]}
res["sem_peso_completo"] = {"R": sw, "Q": {k: round(s[(a.rq == k).values].sum() / cheio[(a.rq == k).values].sum() * 100, 1) for k in ["Q1", "Q2", "Q3", "Q4"]}}
for pl in ["AVULSO", "MENSAL", "ANUAL"]:
    t = pd.read_sql(f"select origem_res, campus, sentido, ganho, ganho_cg from rot_p3_tarifas where cen_tp='BU' and plano_bike='{pl}' and fator_vot=0.5", db)
    t["g"] = ((t.ganho == 1) & (t.ganho_cg == 1)).astype(float); res["tarifa_" + pl] = {"tempo": int(t.ganho.sum()), "vence": int(t.g.sum()), **lente(soma(t) / cheio)}
    if pl != "AVULSO": t3 = t.copy(); t3["g"] = t3.ganho.fillna(0).astype(float); res["tempo_na_base_tarifa_" + pl] = {"n": int(t3.g.sum()), **lente(soma(t3) / cheio)}
    if pl == "AVULSO": t2 = t.copy(); t2["g"] = t2.ganho.fillna(0).astype(float); res["tempo_na_base_tarifa"] = lente(soma(t2) / cheio)

for pl in ["AVULSO", "MENSAL", "ANUAL"]:
    t = pd.read_sql(f"select origem_res, campus, sentido, ganho, ganho_s, porta_s_c1, porta_s_c2, rides_c1, rides_c2, reais_c1, reais_c2, renda, ganho_cg, ganho_cg_s, lambda_emb from rot_p3_tarifas where cen_tp='BU' and plano_bike='{pl}' and fator_vot=0.5", db)
    v0 = 0.5 * t.renda / (176 * 3600)
    d = lambda v: (t.porta_s_c1 - t.porta_s_c2) + 60 * t.lambda_emb * (t.rides_c1 - t.rides_c2) + (t.reais_c1 - t.reais_c2) / v
    chk = (d(v0) - t.ganho_cg_s).abs().max()
    out = {"check_max_dif_s": round(float(chk), 3), "lambda": sorted(t.lambda_emb.dropna().unique().tolist())}
    t["g"] = t.ganho_cg.fillna(0).astype(float); out["cg_todos"] = {"n": int(t.g.sum()), **lente(soma(t) / cheio)}
    ym = np.average(ren, weights=W); out["renda_media_pop"] = round(float(ym), 1)
    for nm, m in [("vot_comum_so_ganho_tempo", t.ganho == 1), ("vot_comum_cg_todos", t.ganho.notna())]:
        t["g"] = ((d(0.5 * ym / (176 * 3600)) > 60) & m).astype(float); out[nm] = {"n": int(t.g.sum()), **lente(soma(t) / cheio)}
    res["vot_" + pl] = out
l5 = {}
for pl in ["AVULSO", "MENSAL", "ANUAL"]:
    l5[pl] = [int(x or 0) for x in db.execute(f"select sum(ganho), sum(ganho_cg), sum(ganho=1 and ganho_cg=1) from rot_p3_tarifas_l5 where cen_tp='BU' and plano_bike='{pl}' and fator_vot=0.5").fetchone()]
res["l5"] = l5
dif = {}
for n_, y in [("renda", ren), ("raca", rac)]:
    x = [ci(s / cheio, y, W * B[b]) - ci(s / n, y, W * B[b]) for b in range(1000)]; dif[n_] = [round(ci(s / cheio, y, W) - ci(s / n, y, W), 3), round(np.percentile(x, 2.5), 3), round(np.percentile(x, 97.5), 3)]
res["dif_completo_menos_eleg"] = dif
res["ganhos_zona"] = pd.read_sql("select campus, count(*) n, sum(ganho_confirmado) g from rot_p3_resumo group by 1", db).to_dict("records")

sen = {}
for nome, tab, col in [("mu00","rot_p3_resumo","ganho_confirmado_mu00"),("mu10","rot_p3_resumo","ganho_confirmado_mu10"),("robusto_lw","rot_p3_resumo","ganho_confirmado_robusto"),("partida_fixa","rot_p3_resumo","ganho"),("lts3","rot_p3_resumo_lts3","ganho_confirmado"),("sem_exec","rot_p3_resumo_sem_exec","ganho_confirmado"),("emb5","rot_p3_resumo_basico_e5","ganho_confirmado"),("ebike","rot_p3_resumo_ebike16","ganho_confirmado")]:
    r = pares(tab, col); sen[nome] = {"n": int(r.g.sum()), **lente(soma(r) / cheio)}
res["sens"] = sen
b5 = base.copy(); b5["g"] = (pd.read_sql("select ganho_confirmado g, ganho_janela_s j from rot_p3_resumo", db).eval("g==1 and j>=300")).astype(float); res["ganho5min"] = {"n": int(b5.g.sum()), **lente(soma(b5) / cheio)}
res["renda_hora_R"] = {k: round(float(np.average(ren[(a.faixa_renda==k).values], weights=W[(a.faixa_renda==k).values])), 0) for k in ["R1","R2","R3"]}
res["pop_R"] = {k: round(float(W[(a.faixa_renda==k).values].sum()/W.sum()),3) for k in ["R1","R2","R3"]}
e3 = {k: round(float(W[(a.faixa_renda==k).values & E3].sum()/W[(a.faixa_renda==k).values].sum()*100),1) for k in ["R1","R2","R3"]}; res["pct_E3_por_renda"] = e3
res["pct_E3_por_raca"] = {k: round(float(W[(a.rq==k).values & E3].sum()/W[(a.rq==k).values].sum()*100),1) for k in ["Q1","Q2","Q3","Q4"]}
gp = {}
for nome, tab in [("programada_basica", "rot_p3_resumo_basico"), ("mediana", "rot_p3_resumo_g2m_com_exec_basico")] + [(d, f"rot_p3_resumo_g2d{d}_com_exec_basico") for d in ["03", "04", "05", "10", "11", "12", "17", "18", "19"]]:
    r = pares(tab); gp[nome] = {"ganhos": int(r.g.sum()), "completo": lente(soma(r) / cheio)}
res["gps"] = gp
u = pd.read_sql("select renda_media_resp, pct_preta_parda, faixa_doca_rede, pop_estimada, caminhada_altacap_min from universo", db)
c = {"renda": u.renda_media_resp.notna(), "raca": u.pct_preta_parda.notna(), "altacap": u.caminhada_altacap_min.notna(), "doca": u.faixa_doca_rede.isin(["ate_600", "600_1500", "acima_1500"]), "pop20": u.pop_estimada >= 20}
ok = np.logical_and.reduce(list(c.values())); wm = lambda m, col: round(float((u[col] * u.pop_estimada)[m & u[col].notna()].sum() / u.pop_estimada[m & u[col].notna()].sum()), 3)
res["quadro"] = {"celulas": len(u), "pop": int(u.pop_estimada.sum()), "elegiveis": int(ok.sum()), "pop_eleg": int(u.pop_estimada[ok].sum()),
  "fora_por": {k: [int((~v).sum()), int(u.pop_estimada[~v].sum())] for k, v in c.items()}, "renda_dentro_fora": [wm(ok, "renda_media_resp"), wm(~ok, "renda_media_resp")], "pp_dentro_fora": [wm(ok, "pct_preta_parda"), wm(~ok, "pct_preta_parda")]}
v = u[ok].copy(); dc = v.faixa_doca_rede.eq("ate_600").astype(float).values
res["cobertura_CI"] = [round(ci(dc, v[k].values, v.pop_estimada.values.astype(float)), 3) for k in ["renda_media_resp", "pct_preta_parda"]]
res["corte_raca_amostra"] = [round(x, 3) for x in a.pct_preta_parda.quantile([.25, .5, .75])]
res["corr_renda_raca_amostra"] = round(a[["renda_media_resp", "pct_preta_parda"]].corr("spearman").iloc[0, 1], 2)
json.dump(res, open(OUT, "w"), ensure_ascii=False, indent=1); print(json.dumps(res, ensure_ascii=False))
