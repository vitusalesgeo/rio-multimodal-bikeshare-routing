"""Tabela dos 10 destinos (10/12/2026, victor: "4 casos + tabela de 10"): um par por destino, o mais robusto.
Critério, em ordem: ganho confirmado em todas as 22 tabelas rot_p3_resumo_* (testes de robustez, E5/E6, grades GPS) > volta com
ganho em 5/5 saídas (16:20–17:00) e, para pares com as mesmas linhas, >= 16/21 no teste minuto a minuto (ida não tem teste de saída)
> maior ganho confirmado. Nos destinos dos 4 casos da Fig. 7 usa o próprio caso (todos no nível mais alto do critério). Sem pontes.
Saída: tabela_destinos.csv (nesta pasta)."""
from pathlib import Path
import sqlite3, zipfile
import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent; P3 = D.parent; CONS = P3.parent
db = sqlite3.connect(f"file:{(CONS / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
z = zipfile.ZipFile(P3 / "rede_p3s_com_exec/rio_integrado_novembro_2026_conectores.zip")
rt = pd.read_csv(z.open("routes.txt"), dtype=str).set_index("route_id").route_type
k = ["origem_res", "campus", "sentido"]
x = pd.read_sql("select origem_res, campus, sentido, cenario, porta_s_c1/60.0 c1, porta_s_c2/60.0 c2, ganho_janela_s/60.0 g, routes_c1, routes_c2,"
                " ponte_aplicada_c1 p1, ponte_aplicada_c2 p2 from rot_p3_resumo where ganho_confirmado=1", db)
x = x[x.p1.fillna("").eq("") & x.p2.fillna("").eq("") & x.routes_c1.notna() & x.routes_c2.notna()]
t = [r[0] for r in db.execute("select name from sqlite_master where type='table' and name like 'rot_p3_resumo_%'")]
for tb in t:
    y = pd.read_sql(f"select origem_res, campus, sentido, ganho_confirmado as gc from {tb}", db)
    x = x.merge(y.rename(columns={"gc": tb}), on=k, how="left")
x["n_ok"] = x[t].fillna(0).sum(axis=1).astype(int)
v = pd.read_csv(P3 / "veiculo_anterior_pares.csv")[k + ["n_ganho"]].rename(columns={"n_ganho": "n21"})
s = pd.read_sql("select origem_res, campus, sentido, n_ganho n5 from rot_p3_volta_sens", db)
x = x.merge(v, on=k, how="left").merge(s, on=k, how="left")
rail = lambda r: any(rt.get(i, "3") in ("0", "1", "2") for i in r.split("|"))
L1, L2 = x.routes_c1.str.split("|"), x.routes_c2.str.split("|")
feeder = [(len(b) == len(a) - 1) and (b == a[:-1] or b == a[1:]) for a, b in zip(L1, L2)]
x["mecanismo"] = np.select([x.routes_c2.map(rail) & ~x.routes_c1.map(rail), feeder, x.routes_c1 == x.routes_c2],
                           ["linha melhor (trilho)", "substitui ônibus alimentador", "mesmas linhas"], "troca de linhas")
x["dep_ok"] = (x.sentido == "volta") & (x.n5 == 5) & (x.n21.isna() | (x.n21 >= 16))
x["todas"] = x.n_ok == len(t)
FIG = {("O0261", "P09"): "a", ("O0730", "P07"): "b", ("O0084", "P11"): "c", ("O0081", "P03"): "d"}
x["fig"] = [FIG.get((o, c), "") if sn == "volta" else "" for o, c, sn in zip(x.origem_res, x.campus, x.sentido)]
DEST = {"P01": "D1", "P03": "D2", "P05": "D3", "P06": "D4", "P07": "D5", "P09": "D6", "P10": "D7", "P11": "D8", "P12": "D9", "P13": "D10"}
a = pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv").set_index("id")
x["bairro"] = x.origem_res.map(a.NM_BAIRRO); x["renda"] = x.origem_res.map(a.faixa_renda); x["gdd"] = x.cenario.str[:2]
x = x.sort_values(["campus", "fig", "todas", "dep_ok", "n_ok", "g"], ascending=[True, False, False, False, False, False])
tab = x.groupby("campus").head(1).copy()
tab["destino"] = tab.campus.map(DEST); tab["n_ganhos_destino"] = tab.campus.map(x.groupby("campus").size())
tab["n_ganhos_robustos_destino"] = tab.campus.map(x[x.todas].groupby("campus").size()).fillna(0).astype(int)
tab = tab.sort_values("destino", key=lambda s_: s_.str[1:].astype(int))
cols = ["destino", "campus", "origem_res", "bairro", "renda", "gdd", "sentido", "c1", "c2", "g", "mecanismo", "n_ok", "n5", "n21", "fig",
        "n_ganhos_destino", "n_ganhos_robustos_destino", "routes_c1", "routes_c2"]
tab[cols].to_csv(D / "tabela_destinos.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 40)
print(len(t), "tabelas"); print(tab[cols].to_string())