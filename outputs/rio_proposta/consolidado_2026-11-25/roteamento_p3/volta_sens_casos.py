"""Sensibilidade à hora de saída na volta (30/11, victor): ganhos confirmados da volta (saída 16:40) podem depender de pegar ou perder
uma viagem por segundos (ex.: 133 no Miguel Couto, perdido a pé por 46 s). Refaz esses pares saindo 10 e 5 min antes, na hora (controle,
mesma rodada) e 5 e 10 min depois (rodada TEC, rede com o Jardim Botânico fechado e pedal sem vias rápidas) → casos_volta_sens.csv."""
from pathlib import Path
import sqlite3
import pandas as pd

P3 = Path(__file__).resolve().parent
db = sqlite3.connect(f"file:{(P3.parent / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
x = pd.read_sql("select origem_res, campus, sentido, ganho_confirmado from rot_p3_resumo where sentido = 'volta'", db)
x = x[x.ganho_confirmado.fillna(0).astype(bool)]
c = pd.concat([x[["origem_res", "campus", "sentido"]].assign(deslocamento_min=d) for d in (-10, -5, 0, 5, 10)])
c.rename(columns={"origem_res": "origem"}).to_csv(P3 / "casos_volta_sens.csv", index=False)
print("pares:", len(x), "| casos:", len(c))
