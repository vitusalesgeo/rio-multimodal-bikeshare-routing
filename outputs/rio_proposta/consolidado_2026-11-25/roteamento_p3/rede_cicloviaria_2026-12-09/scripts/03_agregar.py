"""Agrega os trechos doca→doca (02_rotear.py) por viagem (par OD × sentido) para C2 e C3, e por estrato (renda, AP, E1/E2/E3, sentido)."""
import sys, json, numpy as np, pandas as pd, geopandas as gpd
BASE, TR, OUT = sys.argv[1:4]; P3 = f"{BASE}/roteamento_p3"; RC = f"{P3}/rede_cicloviaria_2026-12-09"
T = pd.read_csv(TR)
b30 = pd.read_csv(f"{P3}/rede_p3s_com_exec/bike_docas_30min_fabdem.csv").rename(columns={"from_id": "ret", "to_id": "dev", "travel_time_p50": "p30"})
T = T.merge(b30[["ret", "dev", "p30"]], on=["ret", "dev"], how="left"); T["pedal_modelo_min"] = T.pedal_modelo_min.fillna(T.p30 + T.delta.fillna(0))
T["concorda"] = (T.tempo_s / 60 - T.pedal_modelo_min).abs() <= 3
TIP = ["ciclovia", "passeio_compartilhado", "ciclofaixa", "ciclorrota", "sem", "empurrando_via_rapida"]
COLS = [f"m_{k}" for k in TIP] + [f"s_{k}" for k in TIP] + ["comp_m", "tempo_s", "subida_m", "m_lts1", "m_lts2", "m_lts3", "m_lts4", "m_paralela15"]
T = T.set_index(["ret", "dev"])
a = pd.read_csv(f"{BASE}/amostra_cenarios_cnefe_2026-11-25.csv")
ap = gpd.read_file(f"{BASE}/artigo_jtg_2026-12-01/basemap/areas_planejamento_rio.gpkg").to_crs(4326)
ga = gpd.GeoDataFrame(a[["id"]], geometry=gpd.points_from_xy(a.lon, a.lat), crs=4326)
ga = gpd.sjoin_nearest(ga.to_crs(31983), ap.to_crs(31983)[["AP", "geometry"]], how="left").drop_duplicates("id")
a["AP"] = a.id.map(ga.set_index("id").AP); a["w"] = a.peso_celula * a.pop_estimada
A = a.set_index("id")
def soma(legs):
    out = pd.Series(0.0, index=COLS); conc = True
    for k in legs:
        if k in T.index: out += T.loc[k, COLS].astype(float); conc &= bool(T.loc[k, "concorda"])
    out["concorda_modelo"] = conc; return out
r = pd.read_csv(f"{RC}/entrada_c2_resumo.csv"); r = r[r.porta_s_c2.notna()].copy()
c2 = r.apply(lambda x: soma([(a, b) for a, b in [(x.ret1_c2, x.dev1_c2), (x.ret2_c2, x.dev2_c2)] if isinstance(a, str)]), axis=1)
c2 = pd.concat([r[["origem_res", "campus", "sentido", "cenario", "dominado_c2", "ret1_c2", "dev1_c2", "ret2_c2", "dev2_c2"]].reset_index(drop=True),
                c2.reset_index(drop=True)], axis=1)
c2["cenario_bike"] = "C2"; c2["n_trechos_bike"] = r.ret1_c2.notna().values.astype(int) + r.ret2_c2.notna().values.astype(int)
c2["papel_bike"] = np.select([r.ret1_c2.notna().values & r.ret2_c2.notna().values, r.ret1_c2.notna().values], ["primeira_e_ultima_milha", "primeira_milha"], "ultima_milha")
c2["ganho"] = r.ganho_confirmado.fillna(0).astype(bool).values
c = pd.read_csv(f"{RC}/entrada_c3_opcao_c.csv"); c = c[c.porta_s_c.notna()].copy()
c3 = c.apply(lambda x: soma([(x.ret, x.dev)]), axis=1)
c3 = pd.concat([c[["origem_res", "campus", "sentido", "ret", "dev"]].reset_index(drop=True), c3.reset_index(drop=True)], axis=1)
c3["cenario_bike"] = "C3"; c3["n_trechos_bike"] = 1; c3["ganho"] = c.c_vence_a.fillna(0).astype(bool).values
rr = pd.read_csv(f"{RC}/entrada_c2_resumo.csv")[["origem_res", "campus", "sentido", "cenario"]]
c3 = c3.merge(rr, how="left", on=["origem_res", "campus", "sentido"])
V = pd.concat([c2, c3], ignore_index=True)
V["m_infra"] = V[["m_ciclovia", "m_passeio_compartilhado", "m_ciclofaixa", "m_ciclorrota"]].sum(axis=1)
V["m_segregada"] = V[["m_ciclovia", "m_passeio_compartilhado"]].sum(axis=1)
V["s_infra"] = V[["s_ciclovia", "s_passeio_compartilhado", "s_ciclofaixa", "s_ciclorrota"]].sum(axis=1)
V["pct_infra_dist"] = V.m_infra / V.comp_m; V["pct_infra_tempo"] = V.s_infra / V.tempo_s
V["pct_segregada_dist"] = V.m_segregada / V.comp_m; V["pct_lts12_dist"] = (V.m_lts1 + V.m_lts2) / V.comp_m
V["pct_infra_ou_paralela"] = (V.m_infra + V.m_paralela15) / V.comp_m
V["faixa_protecao"] = pd.cut(V.pct_infra_dist, [-0.001, 0, 0.25, 0.5, 0.75, 1.0], labels=["0%", "0–25%", "25–50%", "50–75%", "75–100%"])
for k in ["faixa_renda", "faixa_tp", "faixa_doca", "AP", "NM_BAIRRO", "w", "pct_preta_parda"]: V[k] = V.origem_res.map(A[k])
V.to_csv(f"{OUT}/viagens_bike_infra.csv", index=False)
def resumo(g):
    w = g.w
    return pd.Series({"viagens": len(g), "km_bike_mediana": g.comp_m.median() / 1000,
        "pct_dist_ciclovia": g.m_ciclovia.sum() / g.comp_m.sum() * 100, "pct_dist_passeio_compart": g.m_passeio_compartilhado.sum() / g.comp_m.sum() * 100,
        "pct_dist_ciclofaixa": g.m_ciclofaixa.sum() / g.comp_m.sum() * 100, "pct_dist_ciclorrota": g.m_ciclorrota.sum() / g.comp_m.sum() * 100,
        "pct_dist_infra_total": g.m_infra.sum() / g.comp_m.sum() * 100, "pct_tempo_infra_total": g.s_infra.sum() / g.tempo_s.sum() * 100,
        "pct_dist_empurrando": g.m_empurrando_via_rapida.sum() / g.comp_m.sum() * 100,
        "pct_dist_infra_ou_paralela15m": (g.m_infra + g.m_paralela15).sum() / g.comp_m.sum() * 100,
        "pct_dist_lts1_2": (g.m_lts1 + g.m_lts2).sum() / g.comp_m.sum() * 100,
        "media_pct_infra_viagem": g.pct_infra_dist.mean() * 100, "mediana_pct_infra_viagem": g.pct_infra_dist.median() * 100,
        "media_pct_infra_viagem_pond_pop": np.average(g.pct_infra_dist, weights=w) * 100 if w.sum() > 0 else np.nan,
        "pct_viagens_0_infra": (g.pct_infra_dist == 0).mean() * 100, "pct_viagens_50mais_infra": (g.pct_infra_dist >= .5).mean() * 100,
        "pct_viagens_concordam_modelo": g.concorda_modelo.mean() * 100})
CONJ = {"C2_validos": V[V.cenario_bike == "C2"], "C2_ganho_confirmado": V[(V.cenario_bike == "C2") & V.ganho],
        "C3_existe": V[V.cenario_bike == "C3"], "C3_ganho": V[(V.cenario_bike == "C3") & V.ganho]}
geral = pd.DataFrame({k: resumo(g) for k, g in CONJ.items()}).T
geral.round(1).to_csv(f"{OUT}/tab1_resumo_conjuntos.csv")
est = []
for k, g in CONJ.items():
    for e_ in ["faixa_renda", "cenario", "AP", "sentido", "faixa_tp", "papel_bike"]:
        for v_, gg in g.groupby(e_):
            est.append(pd.concat([pd.Series({"conjunto": k, "estrato": e_, "valor": v_}), resumo(gg)]))
est = pd.DataFrame(est); est.round(1).to_csv(f"{OUT}/tab2_por_estrato.csv", index=False)
# cruzado renda × E (ganhos C2)
g = CONJ["C2_ganho_confirmado"]
x = g.groupby(["cenario", "faixa_renda"]).apply(lambda q: pd.Series({"viagens": len(q), "pct_dist_infra": q.m_infra.sum() / q.comp_m.sum() * 100,
    "pct_viagens_50mais": (q.pct_infra_dist >= .5).mean() * 100})).round(1)
x.to_csv(f"{OUT}/tab3_c2ganho_E_x_renda.csv")
# sensibilidade: só viagens cujos trechos concordam com o pedal do modelo (±3 min)
sens = pd.DataFrame({k: resumo(g[g.concorda_modelo]) for k, g in CONJ.items()}).T.round(1); sens.to_csv(f"{OUT}/tab4_sens_concorda_modelo.csv")
# validação dos trechos
TT = T.reset_index(); TT["dif_min"] = TT.tempo_s / 60 - TT.pedal_modelo_min
val = {"trechos": int(len(TT)), "corr_tempo": round(float(np.corrcoef(TT.tempo_s, TT.pedal_modelo_min)[0, 1]), 3),
       "razao_mediana": round(float((TT.tempo_s / 60 / TT.pedal_modelo_min).median()), 3), "pct_dentro_2min": round(float((TT.dif_min.abs() <= 2).mean() * 100), 1),
       "pct_dentro_3min": round(float(TT.concorda.mean() * 100), 1), "snap_mediano_m": round(float(TT.snap_ret_m.median()), 1)}
json.dump({"validacao_trechos": val, "conjuntos": geral.round(2).to_dict(orient="index")}, open(f"{OUT}/auditoria_rede_cicloviaria.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(val, indent=1)); print(geral.round(1).T.to_string()); print(x.to_string())
print(est[est.conjunto.isin(["C2_ganho_confirmado", "C3_ganho"])][["conjunto", "estrato", "valor", "viagens", "pct_dist_infra_total", "pct_dist_ciclovia", "pct_viagens_50mais_infra", "pct_viagens_0_infra", "media_pct_infra_viagem_pond_pop"]].round(1).to_string())
