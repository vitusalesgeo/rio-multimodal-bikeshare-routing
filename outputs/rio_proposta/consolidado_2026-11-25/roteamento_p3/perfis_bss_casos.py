"""Sensibilidade à disponibilidade da bike (30/11, victor). O C2 de referência (BSS_30_30) presume bike livre e vaga livre, com 30 s
de operação em cada doca (op_s = 60 s por uso). Os perfis BSS_60_60 (1 min em cada doca, op_s = 120 s) e BSS_120_30 (2 min para achar
bike e 30 s para devolver, op_s = 150 s) representam a procura por bike ou vaga. Só os pares com ganho confirmado podem mudar (o perfil
só piora o C2), então são esses que se refazem, na mesma partida da referência → casos_perfis_bss.csv."""
from pathlib import Path
import sqlite3
import pandas as pd

P3 = Path(__file__).resolve().parent
db = sqlite3.connect(f"file:{(P3.parent / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
x = pd.read_sql("select origem_res, campus, sentido from rot_p3_resumo where ganho_confirmado = 1", db)
rf = pd.read_csv(P3 / "casos_ref_final.csv").rename(columns={"origem": "origem_res"})
x = x.merge(rf, on=["origem_res", "campus", "sentido"], how="left")
x["deslocamento_min"] = x.deslocamento_min.fillna(0).astype(int)
x.rename(columns={"origem_res": "origem"})[["origem", "campus", "sentido", "deslocamento_min"]].to_csv(P3 / "casos_perfis_bss.csv", index=False)
print("pares:", len(x), x.sentido.value_counts().to_dict(), "| com deslocamento:", int((x.deslocamento_min != 0).sum()))
