"""'Alcançar o veículo anterior' (02/12, victor): a vantagem exige pegar uma viagem específica, o que depende de saída precisa.
Teste: os ganhos confirmados da volta em que C1 e C2 usam as MESMAS linhas são refeitos com saída a cada minuto de 16:30 a 16:50
(21 saídas). O ganho esperado de quem sai num minuto qualquer da janela é a média sobre as 21 saídas (0 quando não há ganho).
Saída: casos_veiculo_anterior.csv (para simular.R --casos)."""
from pathlib import Path
import sqlite3
import pandas as pd

P3 = Path(__file__).resolve().parent
db = sqlite3.connect(f"file:{(P3.parent / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
x = pd.read_sql("select origem_res, campus, sentido, routes_c1, routes_c2 from rot_p3_resumo where ganho_confirmado = 1 and sentido = 'volta'", db)
x = x[x.routes_c1.notna() & (x.routes_c1 == x.routes_c2)]
c = pd.concat([x[["origem_res", "campus", "sentido"]].assign(deslocamento_min=d) for d in range(-10, 11)])
c.rename(columns={"origem_res": "origem"}).to_csv(P3 / "casos_veiculo_anterior.csv", index=False)
print("pares:", len(x), "| casos:", len(c))
