"""Pares O-D a refazer com a matriz de pedal sem vias rápidas (30/11): todo par com algum candidato de C2 (qualquer rodada) que usa um
par de docas cujo pedal mudou (Δ > 0) → casos_vias_rapidas.csv (deslocamento da referência: 0 ou o da referência P3 recalculada).
Também lista os pares de docas afetados (bike_pares_vias_rapidas.csv), usados como descarte conservador onde não há rodada refeita."""
from pathlib import Path
import pandas as pd

P3 = Path(__file__).resolve().parent; R = P3 / "rede_p3s_com_exec"
d = pd.read_csv(R / "bike_delta_vias_rapidas.csv")
bd = pd.read_csv(R / "bike_docas.csv")
bd = bd[(bd.from_id != bd.to_id) & bd.travel_time_p50.between(5, 15)]
af_docas = bd.merge(d[d.delta > 0][["from_id", "to_id", "delta"]], on=["from_id", "to_id"])
af_docas.to_csv(P3 / "bike_pares_vias_rapidas.csv", index=False)
k = ["origem_res", "campus", "sentido"]
par = pd.concat([pd.read_csv(f, usecols=k + ["alt", "ret1", "dev1", "ret2", "dev2"], dtype=str)
                 for dd in R.glob("lotes_*") if not dd.name.startswith(("lotes_lts3", "lotes_ida_", "lotes_ref_busca", "lotes_pasm", "lotes_vr"))
                 for f in dd.glob("pareto_*.csv")])
par = par[par.alt == "C2"]
s = set(map(tuple, af_docas[["from_id", "to_id"]].astype(str).values))
usa = [((a, b) in s) or ((c, e) in s) for a, b, c, e in zip(par.ret1, par.dev1, par.ret2, par.dev2)]
af = par[usa][k].drop_duplicates()
rf = pd.read_csv(P3 / "casos_ref_final.csv").rename(columns={"origem": "origem_res"})
af = af.merge(rf, on=k, how="left")
af["deslocamento_min"] = af.deslocamento_min.fillna(0).astype(int)
af.rename(columns={"origem_res": "origem"}).to_csv(P3 / "casos_vias_rapidas.csv", index=False)
print("pares de docas (5–15 min) afetados:", len(af_docas), "| Δ (min):", af_docas.delta.describe().round(1).to_dict())
print("pares O-D a refazer:", len(af), af.sentido.value_counts().to_dict())
