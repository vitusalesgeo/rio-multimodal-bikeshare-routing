"""Pares (ponto → parada) das caminhadas de acesso e de saída do C1 escolhido (rot_p3_resumo) para medir passagens por cemitérios
(30/11). Saída: cemiterio_pe_pedidos.csv (a, b, n)."""
from pathlib import Path
import sqlite3
import numpy as np
import pandas as pd

P3 = Path(__file__).resolve().parent; R = P3 / "rede_p3s_com_exec"
k = ["origem_res", "campus", "sentido"]
r = pd.read_sql("select origem_res, campus, sentido, routes_orig_c1, porta_s_c1 from rot_p3_resumo where porta_s_c1 is not null", sqlite3.connect(P3.parent / "rio_consolidado.sqlite"))
par = pd.concat([pd.read_csv(f, usecols=k + ["alt", "routes", "porta_s", "first_board", "last_alight"], dtype={"routes": str})
                 for d in ["lotes_TEC", "lotes_R1", "lotes_R2", "lotes_R3", "lotes_W10", "lotes_W15"] for f in (R / d).glob("pareto_*.csv")])
par = par[par.alt == "C1"].sort_values("porta_s").drop_duplicates(k + ["routes"])
m = r.merge(par.rename(columns={"routes": "routes_orig_c1"}), on=k + ["routes_orig_c1"], how="left")
m["o"] = np.where(m.sentido == "ida", m.origem_res, m.campus); m["d"] = np.where(m.sentido == "ida", m.campus, m.origem_res)
a = pd.concat([m[["o", "first_board"]].set_axis(["a", "b"], axis=1), m[["last_alight", "d"]].set_axis(["a", "b"], axis=1)]).dropna()
a.groupby(["a", "b"]).size().rename("n").reset_index().to_csv(P3 / "cemiterio_pe_pedidos.csv", index=False)
print("C1 casados:", int(m.first_board.notna().sum()), "de", len(m), "| pedidos distintos:", a.drop_duplicates().shape[0])
