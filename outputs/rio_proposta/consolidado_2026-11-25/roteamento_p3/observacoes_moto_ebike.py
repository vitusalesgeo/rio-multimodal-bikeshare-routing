"""Observações para a discussão do artigo (02/12, victor) — fora dos cenários do modelo.
(1) Moto por app no lugar do trecho de bike do C2: tempo e tarifa em três cenários de preço dinâmico.
(2) E-bike no lugar da bike convencional: quanto o trecho de bike acelera e quantos pares passam a ter ganho.
Premissas (todas declaradas como hipóteses no texto):
  moto: espera pelo motociclista 4 min; 22 km/h na via; distância = distância do trecho de bike (12 km/h × tempo do pedal).
  tarifa da moto: Uber Moto 'preço único' R$ 4,98 até 3 km (lançado em 28/10/2026, inclui o Rio); acima de 3 km, R$ 1,20/km
  adicional (hipótese, sem tabela pública); dinâmico: D1 = ×1,0 (demanda baixa), D2 = ×1,5 (moderada), D3 = ×2,0 (pico).
  bike compartilhada por trecho: avulso R$ 7,90; mensal R$ 43,90 / (22 dias × trechos/dia) (tarifas.py).
  e-bike: 16 km/h (sensibilidade 18 km/h) contra 12 km/h da convencional, sem refazer o roteamento do TP (aproximação);
  tarifa da e-bike: R$ 13,50 por viagem de até 15 min fora dos planos (referência do Bike PE, Recife; valor do Rio a levantar).
Saídas: observacoes_moto_ebike.json e observacoes_moto_ebike_pares.csv."""
from pathlib import Path
import json
import sqlite3
import numpy as np
import pandas as pd

P3 = Path(__file__).resolve().parent; CONS = P3.parent
db = sqlite3.connect(f"file:{(CONS / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
r = pd.read_sql("select origem_res, campus, sentido, cenario, porta_s_c1, porta_c1_melhor, porta_s_c2, ganho_janela_s, ganho_confirmado, "
                "pattern_c2, ret1_c2, dev1_c2, ret2_c2, dev2_c2 from rot_p3_resumo where porta_s_c2 is not null", db)
# 04/12: pedal da rede do sentido (regras gerais de acesso: ida na ac, volta na acv)
bk = {s: pd.read_csv(P3 / f"rede_p3s_{n}_com_exec/bike_docas_vias_rapidas.csv").set_index(["from_id", "to_id"]).travel_time_p50.to_dict()
      for s, n in (("ida", "ac"), ("volta", "acv"))}
r["bike1"] = [bk[s].get((a, b), np.nan) if isinstance(a, str) else 0 for s, a, b in zip(r.sentido, r.ret1_c2, r.dev1_c2)]
r["bike2"] = [bk[s].get((a, b), np.nan) if isinstance(a, str) else 0 for s, a, b in zip(r.sentido, r.ret2_c2, r.dev2_c2)]
r[["bike1", "bike2"]] = r[["bike1", "bike2"]].fillna(0)
r["n_trechos"] = (r.bike1 > 0).astype(int) + (r.bike2 > 0).astype(int)
a = pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv").set_index("id")
r["renda"] = r.origem_res.map(a.renda_media_resp); r["faixa"] = r.origem_res.map(a.faixa_renda)
conf = r[r.ganho_confirmado.fillna(0).astype(bool)].copy()

# (1) moto no lugar de cada trecho de bike
MULT = {"D1": 1.0, "D2": 1.5, "D3": 2.0}
def moto_trecho(tmin):
    km = tmin * 12 / 60
    return 4 + km / 22 * 60, (4.98 + np.maximum(km - 3, 0) * 1.20)
res = {"pares_com_ganho_confirmado": int(len(conf))}
legs = []
for c in ["bike1", "bike2"]:
    t = conf[c]; m = t > 0
    tm, fare = moto_trecho(t[m])
    legs.append(pd.DataFrame({"origem_res": conf.origem_res[m], "faixa": conf.faixa[m], "renda": conf.renda[m], "n_trechos": conf.n_trechos[m],
                              "bike_min": t[m] + 1.0, "moto_min": tm, "tarifa_base": fare}))
L = pd.concat(legs, ignore_index=True)
L["km"] = (L.bike_min - 1) * 12 / 60
L["bike_mensal"] = 43.90 / (22 * 2 * L.n_trechos)
res["trechos_de_bike"] = int(len(L))
res["km_mediano"] = round(float(L.km.median()), 2)
res["trechos_ate_3km_pct"] = round(float((L.km <= 3).mean() * 100), 1)
res["moto_mais_rapida_que_bike_pct"] = round(float((L.moto_min < L.bike_min).mean() * 100), 1)
res["tempo_mediano_min"] = {"bike_com_docas": round(float(L.bike_min.median()), 1), "moto_com_espera": round(float(L.moto_min.median()), 1)}
res["tarifa_mediana_por_trecho_R$"] = {"bike_avulso": 7.90, "bike_mensal": round(float(L.bike_mensal.median()), 2),
                                       **{f"moto_{k}": round(float((L.tarifa_base * v).median()), 2) for k, v in MULT.items()}}
# gasto mensal (22 dias, ida e volta, mesmos trechos) como % da renda do responsável, por faixa
mes = conf.assign(t_mes=2 * 22 * conf.n_trechos)
for k, v in MULT.items():
    f1 = [moto_trecho(t)[1] * v if t > 0 else 0 for t in conf.bike1]; f2 = [moto_trecho(t)[1] * v if t > 0 else 0 for t in conf.bike2]
    mes[f"moto_{k}"] = 2 * 22 * (np.array(f1) + np.array(f2))
mes["bike_mensal"] = 43.90
pct = lambda col: (mes.groupby("faixa").apply(lambda g: float(np.median(g[col] / g.renda * 100)))).round(1).to_dict()
res["gasto_mensal_pct_renda_mediano"] = {"bike_plano_mensal": pct("bike_mensal"), **{f"moto_{k}": pct(f"moto_{k}") for k in MULT}}
res["gasto_mensal_R$_mediano"] = {"bike_plano_mensal": 43.90, **{f"moto_{k}": round(float(mes[f"moto_{k}"].median()), 0) for k in MULT}}

# (2) e-bike
for v in (16, 18):
    poup = (r.bike1 + r.bike2) * (1 - 12 / v)  # min poupados no pedal
    g_novo = r.ganho_janela_s / 60 + poup
    novo = (~r.ganho_confirmado.fillna(0).astype(bool)) & (g_novo > 1)
    res[f"ebike_{v}kmh"] = {"min_poupados_mediano_nos_ganhos": round(float(poup[r.ganho_confirmado.fillna(0).astype(bool)].median()), 1),
                            "ganho_mediano_min": round(float(g_novo[r.ganho_confirmado.fillna(0).astype(bool) | novo].median()), 1),
                            "pares_com_ganho": int((r.ganho_confirmado.fillna(0).astype(bool) | novo).sum()),
                            "novos_pares_com_ganho": int(novo.sum()), "novos_por_faixa": r[novo].faixa.value_counts().to_dict(),
                            "ganho_10min_ou_mais": int((g_novo[r.ganho_confirmado.fillna(0).astype(bool) | novo] >= 10).sum())}
res["ebike_tarifa_por_trecho_R$_referencia_recife"] = 13.50
res["ebike_taxa_por_retirada_R$_rio"] = 9.99  # 04/12: Bike Itaú Rio, taxa de retirada da elétrica (consultado em 03/12/2026)
(P3 / "observacoes_moto_ebike.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
L.to_csv(P3 / "observacoes_moto_ebike_pares.csv", index=False)
print(json.dumps(res, ensure_ascii=False, indent=1))
