"""Pares de docas (retirada → devolução) usados nos C2 escolhidos de rot_p3_resumo<SUF> → bike_pares<SUF>.csv (30/11)."""
import sqlite3, sys
from pathlib import Path
import pandas as pd
SUF = sys.argv[1] if len(sys.argv) > 1 else ""
P3 = Path(__file__).resolve().parent
r = pd.read_sql(f"select ret1_c2, dev1_c2, ret2_c2, dev2_c2 from rot_p3_resumo{SUF} where porta_s_c2 is not null", sqlite3.connect(P3.parent / "rio_consolidado.sqlite"))
a = pd.concat([r[["ret1_c2", "dev1_c2"]].set_axis(["ret", "dev"], axis=1), r[["ret2_c2", "dev2_c2"]].set_axis(["ret", "dev"], axis=1)]).dropna()
a.groupby(["ret", "dev"]).size().rename("n_usos").reset_index().to_csv(P3 / f"bike_pares{SUF}.csv", index=False)
print(SUF, len(a), "trechos;", a.drop_duplicates().shape[0], "pares")