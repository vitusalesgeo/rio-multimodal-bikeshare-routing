"""Pasmado "desmonta e empurra" (victor, 30/11): nos 114 pares de docas cujo pedal passa pelo Túnel do Pasmado, o trecho no túnel é
feito a pé empurrando a bike (calçada de pedestres; foot=yes no OSM): tempo extra = comprimento no túnel × (1/4,8 − 1/12 km/h),
arredondado para cima em minutos (a matriz de pedal é em minutos inteiros). Gera:
  rede_p3s_com_exec/bike_docas_pasmado_desmonta.csv (matriz de pedal com o acréscimo; demais pares iguais)
  casos_pasmado.csv: pares O-D com algum candidato de C2 nesses pares de docas (todas as rodadas), com o deslocamento da referência
                     (0, ou o da referência P3 recalculada), para refazer só eles com --casos.
"""
from pathlib import Path
import numpy as np
import pandas as pd

P3 = Path(__file__).resolve().parent; R = P3 / "rede_p3s_com_exec"
bp = pd.read_csv(P3 / "bike_pares_pasmado.csv")
bp["extra_min"] = np.ceil(bp.m_tunel / 1000 * (60 / 4.8 - 60 / 12)).astype(int)
bd = pd.read_csv(R / "bike_docas.csv")
bd = bd.merge(bp[["from_id", "to_id", "extra_min"]], on=["from_id", "to_id"], how="left")
bd["travel_time_p50"] = bd.travel_time_p50 + bd.extra_min.fillna(0).astype(int)
bd.drop(columns="extra_min").to_csv(R / "bike_docas_pasmado_desmonta.csv", index=False)
k = ["origem_res", "campus", "sentido"]
par = pd.concat([pd.read_csv(f, usecols=k + ["alt", "ret1", "dev1", "ret2", "dev2", "deslocamento_min"], dtype=str)
                 for d in R.glob("lotes_*") if not d.name.startswith(("lotes_lts3", "lotes_ida_", "lotes_ref_busca", "lotes_pasm")) for f in d.glob("pareto_*.csv")])
par = par[par.alt == "C2"]
s = set(map(tuple, bp[["from_id", "to_id"]].astype(str).values))
usa = [((a, b) in s) or ((c, d) in s) for a, b, c, d in zip(par.ret1, par.dev1, par.ret2, par.dev2)]
af = par[usa][k].drop_duplicates()
rf = pd.read_csv(P3 / "casos_ref_final.csv").rename(columns={"origem": "origem_res"})
af = af.merge(rf, on=["origem_res", "campus", "sentido"], how="left")
af["deslocamento_min"] = af.deslocamento_min.fillna(0).astype(int)
af.rename(columns={"origem_res": "origem"}).to_csv(P3 / "casos_pasmado.csv", index=False)
print("acréscimo (min):", bp.extra_min.value_counts().to_dict(), "| pares O-D afetados:", len(af), af.sentido.value_counts().to_dict())
