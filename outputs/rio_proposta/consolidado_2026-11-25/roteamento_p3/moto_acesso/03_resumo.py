"""07/12: tempo e custo da moto por aplicativo (premissas do texto: 4 min de chamada e espera, 22 km/h na via, Uber Moto R$ 4,98 até
3 km e R$ 1,20/km adicional (hipótese), dinâmico D1 = ×1,0, D2 = ×1,5, D3 = ×2,0) com a distância da rota viária do R5.
(1) acesso: a moto substitui a ponta de bike inteira até o ponto de embarque / a partir do ponto de desembarque; TP inalterado.
(2) porta a porta: a viagem toda de moto (com o tempo interno do prédio, igual ao do C1 e do C2), só como referência de custo.
Gasto mensal: 22 dias, ida e volta, mesmas pernas. Saídas: moto_acesso_pares.csv e moto_acesso.json."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent; P3 = OUT.parent; CONS = P3.parent; ROOT = CONS.parents[2]
k = ["origem_res", "campus", "sentido"]
m = pd.read_csv(OUT / "pontas.csv")
ro = pd.read_csv(OUT / "rotas.csv").drop_duplicates("from_id").set_index("from_id").total_distance / 1000
pid = m.origem_res + "_" + m.campus + "_" + m.sentido
for s in ("ini", "fim", "pp"):
    m[f"km_{s}"] = (pid + "_" + s).map(ro)
MULT = {"D1": 1.0, "D2": 1.5, "D3": 2.0}
t_moto = lambda km: 240 + km / 22 * 3600
tarifa = lambda km: np.where(km.notna(), 4.98 + np.maximum(km - 3, 0) * 1.20, 0)
m["moto_ini_s"] = np.where(m.ponta_ini_s > 0, t_moto(m.km_ini), 0)
m["moto_fim_s"] = np.where(m.ponta_fim_s > 0, t_moto(m.km_fim), 0)
ok = ~(((m.ponta_ini_s > 0) & m.km_ini.isna()) | ((m.ponta_fim_s > 0) & m.km_fim.isna()) | m.km_pp.isna())
print("pares com todas as rotas:", int(ok.sum()), "de", len(m)); m = m[ok].copy()
m["porta_moto_s"] = m.porta_s_c2 - m.ponta_ini_s - m.ponta_fim_s + m.moto_ini_s + m.moto_fim_s
m["ganho_bike_min"] = m.ganho_janela_s / 60
m["ganho_moto_min"] = (m.porta_c1_melhor - m.porta_moto_s) / 60
m["moto_vs_bike_min"] = (m.porta_s_c2 - m.porta_moto_s) / 60  # > 0: a moto chega antes que a bike
m["n_motos"] = (m.ponta_ini_s > 0).astype(int) + (m.ponta_fim_s > 0).astype(int)
m["tarifa_acesso"] = tarifa(m.km_ini.where(m.ponta_ini_s > 0)) + tarifa(m.km_fim.where(m.ponta_fim_s > 0))
pr = pd.read_csv(ROOT / "outputs/rio_proposta/banco_analitico/universo_v2/pontos_roteamento.csv").set_index("id")
m["porta_pp_s"] = t_moto(m.km_pp) + m.campus.map(pr.tempo_interno_s).fillna(0)
m["ganho_pp_min"] = (m.porta_c1_melhor - m.porta_pp_s) / 60
m["tarifa_pp"] = tarifa(m.km_pp)
a = pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv").set_index("id")
m["renda"] = m.origem_res.map(a.renda_media_resp); m["faixa"] = m.origem_res.map(a.faixa_renda)
PLANO = 43.90
res = {"pares_com_ganho_confirmado": int(len(m)), "pernas_de_moto_de_acesso": int(m.n_motos.sum()),
       "km_mediano_perna_acesso": round(float(pd.concat([m.km_ini[m.ponta_ini_s > 0], m.km_fim[m.ponta_fim_s > 0]]).median()), 2),
       "km_mediano_porta_a_porta": round(float(m.km_pp.median()), 1),
       "ponta_bike_mediana_min": round(float(pd.concat([m.ponta_ini_s[m.ponta_ini_s > 0], m.ponta_fim_s[m.ponta_fim_s > 0]]).median() / 60), 1),
       "perna_moto_mediana_min": round(float(pd.concat([m.moto_ini_s[m.ponta_ini_s > 0], m.moto_fim_s[m.ponta_fim_s > 0]]).median() / 60), 1)}
res["acesso"] = {"moto_mais_rapida_que_bike_pct": round(float((m.moto_vs_bike_min > 0).mean() * 100), 1),
                 "diferenca_mediana_min_moto_menos_bike": round(float(-m.moto_vs_bike_min.median()), 1),
                 "ganho_mediano_min": {"bike": round(float(m.ganho_bike_min.median()), 1), "moto": round(float(m.ganho_moto_min.median()), 1)},
                 "pares_com_ganho_moto_gt1min": int((m.ganho_moto_min > 1).sum()),
                 "tarifa_mediana_por_viagem_R$": {kk: round(float((m.tarifa_acesso * v).median()), 2) for kk, v in MULT.items()}}
res["porta_a_porta"] = {"tempo_mediano_min": round(float(m.porta_pp_s.median() / 60), 1), "c2_mediano_min": round(float(m.porta_s_c2.median() / 60), 1),
                        "tarifa_mediana_por_viagem_R$": {kk: round(float((m.tarifa_pp * v).median()), 2) for kk, v in MULT.items()}}
mes = lambda col, v: 2 * 22 * m[col] * v
pct = lambda s: (s / m.renda * 100).groupby(m.faixa).median().round(1).to_dict()
res["gasto_mensal_mediano_R$"] = {"bike_plano": PLANO, **{f"acesso_{kk}": round(float(mes("tarifa_acesso", v).median()), 0) for kk, v in MULT.items()},
                                  **{f"porta_a_porta_{kk}": round(float(mes("tarifa_pp", v).median()), 0) for kk, v in MULT.items()}}
res["gasto_mensal_pct_renda_mediano_por_faixa"] = {"bike_plano": pct(pd.Series(PLANO, index=m.index)),
                                                   **{f"acesso_{kk}": pct(mes("tarifa_acesso", v)) for kk, v in MULT.items()},
                                                   **{f"porta_a_porta_{kk}": pct(mes("tarifa_pp", v)) for kk, v in MULT.items()}}
m.to_csv(OUT / "moto_acesso_pares.csv", index=False)
(OUT / "moto_acesso.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1))
