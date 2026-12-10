"""Pares O-D excluídos por proximidade (30/11, victor): residência e prédio a até 20 min a pé pela rede (mesmo limite da caminhada por
trecho do TP); nesses pares nenhuma alternativa com TP ou bike supera a caminhada direta. A exclusão é do PAR (a origem continua nos
demais prédios). Fonte: rede_p3s_jb_com_exec/caminhada_direta.csv (≤ 20 min, ida e volta). Saída: pares_excluidos_proximos.csv."""
from pathlib import Path
import pandas as pd

P3 = Path(__file__).resolve().parent
LIM = 20
w = pd.read_csv(P3 / "rede_p3s_jb_com_exec/caminhada_direta.csv")
w["origem_res"] = w.from_id.where(w.sentido == "ida", w.to_id)
w["campus"] = w.to_id.where(w.sentido == "ida", w.from_id)
e = w[w.travel_time_p50 <= LIM].groupby(["origem_res", "campus"]).travel_time_p50.min().rename("caminhada_direta_min").reset_index()
e.to_csv(P3 / "pares_excluidos_proximos.csv", index=False)
print("pares residência–prédio excluídos:", len(e), "| origens:", e.origem_res.nunique())
