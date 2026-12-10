"""Sensibilidade 'rota protegida': os trechos doca→doca são re-roteados penalizando arcos sem infraestrutura (×1,5 e ×2,0 no custo,
tempo real inalterado). Mede o ganho de % em infraestrutura, o tempo extra de pedal e se o ganho de C2/C3 sobre C1 resiste
(aproximação aditiva: tempo extra somado à porta; ganho resiste se continuar > 60 s, a regra do ganho confirmado)."""
import sys, numpy as np, pandas as pd
BASE, DIR, OUT = sys.argv[1:4]; RC = f"{BASE}/roteamento_p3/rede_cicloviaria_2026-12-09"
INF = ["m_ciclovia", "m_passeio_compartilhado", "m_ciclofaixa", "m_ciclorrota"]
P = {p: pd.read_csv(f"{DIR}/trechos_pen{p}.csv").set_index(["ret", "dev"]) for p in ["1.0", "1.5", "2.0"]}
for p in P: P[p]["m_infra"] = P[p][INF].sum(axis=1)
r = pd.read_csv(f"{RC}/entrada_c2_resumo.csv"); c = pd.read_csv(f"{RC}/entrada_c3_opcao_c.csv")
c = c.merge(r[["origem_res", "campus", "sentido", "porta_c1_melhor", "cenario"]], on=["origem_res", "campus", "sentido"])
g2 = r[r.ganho_confirmado.fillna(0).astype(bool)].copy(); g2["ganho_s"] = g2.ganho_janela_s
g3 = c[c.c_vence_a.fillna(0).astype(bool)].copy(); g3["ganho_s"] = g3.porta_c1_melhor - g3.porta_s_c
def legs2(x): return [(a, b) for a, b in [(x.ret1_c2, x.dev1_c2), (x.ret2_c2, x.dev2_c2)] if isinstance(a, str)]
g2["legs"] = g2.apply(legs2, axis=1); g3["legs"] = g3.apply(lambda x: [(x.ret, x.dev)], axis=1)
rows = []
for nome, g in [("C2_ganho_confirmado", g2), ("C3_ganho", g3)]:
    for p in P:
        tt = np.array([sum(P[p].loc[k, "tempo_s"] for k in L) for L in g.legs]); t0 = np.array([sum(P["1.0"].loc[k, "tempo_s"] for k in L) for L in g.legs])
        mi = np.array([sum(P[p].loc[k, "m_infra"] for k in L) for L in g.legs]); mm = np.array([sum(P[p].loc[k, "comp_m"] for k in L) for L in g.legs])
        extra = tt - t0
        rows.append({"conjunto": nome, "penalidade": p, "viagens": len(g), "pct_dist_infra": mi.sum() / mm.sum() * 100,
                     "pct_viagens_50mais_infra": (mi / mm >= .5).mean() * 100, "pct_viagens_0_infra": (mi == 0).mean() * 100,
                     "pedal_extra_mediano_s": np.median(extra), "pedal_extra_p90_s": np.percentile(extra, 90),
                     "ganho_resiste_pct": ((g.ganho_s.values - extra) > 60).mean() * 100,
                     "ganho_resiste_n": int(((g.ganho_s.values - extra) > 60).sum())})
s = pd.DataFrame(rows).round(1); s.to_csv(f"{OUT}/tab5_sens_rota_protegida.csv", index=False); print(s.to_string())
