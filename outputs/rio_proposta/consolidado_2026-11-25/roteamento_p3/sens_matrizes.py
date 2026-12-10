"""04/12: matrizes de pedal das variantes nas redes com as regras gerais de acesso (rede_p3s_ac_com_exec e rede_p3s_acv_com_exec),
com o efeito das vias rápidas já incluído, para rodar as variantes sem a aproximação do Δ no pós-processamento.
  bike_docas_lts3_vr.csv    = máx(LTS 3 com relevo, pedal sem vias rápidas): LTS 3 já exclui as vias rápidas de LTS 4; o máximo cobre
                              as 606 arestas de vias rápidas com LTS 1–3 sem somar o desvio duas vezes (limite inferior do pedal).
  bike_docas_ebike16_vr.csv = e-bike a 16 km/h com relevo + Δ das vias rápidas medido a 12 km/h e reescalado (ceil(min(Δ, 60)·12/16)),
                              a mesma regra usada antes no pós-processamento.
Pares acima de 15 min deixam de valer. Uso: python sens_matrizes.py <rede>"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

R = Path(__file__).resolve().parent / sys.argv[1]
k = ["from_id", "to_id"]
vr = pd.read_csv(R / "bike_docas_vias_rapidas.csv")[k + ["travel_time_p50"]]
l3 = pd.read_csv(R / "bike_docas_lts3.csv")
m = l3.merge(vr.rename(columns={"travel_time_p50": "vr"}), on=k)  # par sem vias rápidas acima de 15 min (ausente) sai
print("lts3:", len(l3), "→ lts3_vr:", len(m), "| pares com pedal maior que o LTS 3:", int((m.vr > m.travel_time_p50).sum()))
m["travel_time_p50"] = np.maximum(m.travel_time_p50, m.vr)
m.drop(columns="vr").to_csv(R / "bike_docas_lts3_vr.csv", index=False)
e = pd.read_csv(R / "bike_docas_ebike16.csv")
d = pd.read_csv(R / "bike_delta_vias_rapidas.csv")[k + ["delta"]]
e = e.merge(d, on=k, how="left")
e["acr"] = np.ceil(e.delta.fillna(0).clip(upper=60) * 12 / 16)
e["travel_time_p50"] = e.travel_time_p50 + e.acr
print("ebike16:", len(e), "→ ebike16_vr:", int((e.travel_time_p50 <= 15).sum()), "| com acréscimo:", int((e.acr > 0).sum()))
e.drop(columns=["delta", "acr"])[e.travel_time_p50 <= 15].to_csv(R / "bike_docas_ebike16_vr.csv", index=False)
