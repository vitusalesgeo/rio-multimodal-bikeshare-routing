"""07/12 (victor, aprovado em 04/12): moto por aplicativo como ACESSO ao transporte público, e não só no trecho doca → doca.
Para cada ganho confirmado do C2, a moto substitui a ponta de bike inteira (caminhada até a doca + pedal + operações + caminhada até o
ponto): da origem (casa na ida, prédio na volta) até o ponto onde o C2 embarca pela primeira vez (padrão 1x), e/ou do ponto onde o C2
desembarca pela última vez até o destino (padrão x1). O transporte público fica o mesmo (mesmos veículos): quem chega antes ao ponto
sai mais tarde de casa; quem chega depois sai mais cedo. Também a moto porta a porta (origem → destino), só como referência de custo.
Lê o caminho escolhido do C2 no Pareto das rodadas (mesmas fontes e prioridade do pos_processar.py) para obter os pontos de embarque e
desembarque e a duração da ponta de bike. Saídas: pontas.csv (uma linha por par) e pernas.csv (uma linha por perna de moto a rotear)."""
from pathlib import Path
import sqlite3
import zipfile
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent; P3 = OUT.parent; CONS = P3.parent; ROOT = CONS.parents[2]
k = ["origem_res", "campus", "sentido"]
db = sqlite3.connect(f"file:{(CONS / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
r = pd.read_sql("select origem_res, campus, sentido, cenario, porta_s_c2, porta_c1_melhor, ganho_janela_s, routes_c2, pattern_c2, "
                "ret1_c2, dev1_c2, ret2_c2, dev2_c2, ganho_fragil from rot_p3_resumo where ganho_confirmado = 1", db)
r["pattern_c2"] = r.pattern_c2.astype(str).str.zfill(2)
KS = ("TEC", "R1", "R2", "R3", "W10", "W15")
fontes = ([P3 / "rede_p3s_com_exec" / f"lotes_{x}" for x in KS] + [P3 / "rede_p3s_com_exec" / f"lotes_ref_final_{x}" for x in KS] +
          [P3 / "rede_p3s_com_exec" / f"lotes_vr_{x}" for x in KS] + [P3 / "rede_p3s_jb_com_exec" / f"lotes_jb_{x}" for x in KS] +
          [P3 / n / f"lotes_ac_{x}" for n in ("rede_p3s_ac_com_exec", "rede_p3s_acv_com_exec") for x in KS] +
          [P3 / "rede_p3s_ac_com_exec" / f"lotes_acrf_{x}" for x in KS] + [P3 / "rede_p3s_gigoia_com_exec" / f"lotes_gigoia_{x}" for x in KS])
COLS = k + ["pattern", "porta_s", "routes", "ret1", "dev1", "ret2", "dev2", "prefix_s", "access_s", "egress_s", "tail_bike", "tail_walk",
            "first_board", "last_alight", "alt"]
alvo = r[k].assign(_a=1)
ps = []
for i, d in enumerate(fontes):
    for f in sorted(d.glob("pareto_*.csv")):
        x = pd.read_csv(f, usecols=COLS, dtype={"routes": str, "first_board": str, "last_alight": str})
        x = x[(x.alt == "C2")].merge(alvo, on=k)
        if len(x):
            ps.append(x.drop(columns="_a").assign(prio=i))
p = pd.concat(ps, ignore_index=True)
p["pattern"] = p.pattern.astype(str).str.zfill(2)
for c in ("ret1", "dev1", "ret2", "dev2"):
    p[c] = p[c].fillna("")
for c in ("ret1_c2", "dev1_c2", "ret2_c2", "dev2_c2"):
    r[c] = r[c].fillna("")
m = r.merge(p, left_on=k + ["routes_c2", "pattern_c2", "ret1_c2", "dev1_c2", "ret2_c2", "dev2_c2"],
            right_on=k + ["routes", "pattern", "ret1", "dev1", "ret2", "dev2"], how="left")
m["dif"] = (m.porta_s - m.porta_s_c2).abs()
m = m.sort_values(["prio", "dif"], ascending=[False, True]).drop_duplicates(k)
print("ganhos confirmados:", len(r), "| caminho do C2 achado no Pareto:", int(m.first_board.notna().sum()))
# ponta de bike: início (padrão 1x) = prefix_s (caminhada + pedal + operações) + access_s (da doca ao ponto);
# fim (padrão x1) = egress_s (do ponto à doca) + pedal + caminhada + 60 s de operações
m["ini"] = m.pattern_c2.str[0] == "1"; m["fim"] = m.pattern_c2.str[1] == "1"
m["ponta_ini_s"] = np.where(m.ini, m.prefix_s + m.access_s, 0)
m["ponta_fim_s"] = np.where(m.fim, m.egress_s + m.tail_bike + m.tail_walk + 60, 0)
# coordenadas: origem (casa) e prédio (ponto de acesso usado no roteamento); pontos de parada do GTFS da rede ac
amo = pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv").set_index("id")
gig = CONS / "roteamento_p3" / "amostra_cenarios_cnefe_2026-11-25_gigoia.csv"
if gig.exists():  # O0069 (Ilha da Gigóia): o roteamento parte do píer do continente; a moto também
    g = pd.read_csv(gig).set_index("id"); amo.loc[g.index, ["lat", "lon"]] = g[["lat", "lon"]]
pr = pd.read_csv(ROOT / "outputs/rio_proposta/banco_analitico/universo_v2/pontos_roteamento.csv").set_index("id")
z = zipfile.ZipFile(P3 / "rede_p3s_ac_com_exec/rio_integrado_novembro_2026_conectores.zip")
st = pd.read_csv(z.open("stops.txt"), dtype={"stop_id": str}).set_index("stop_id")
casa = lambda o: (amo.lat.get(o), amo.lon.get(o)); pred = lambda c: (pr.lat.get(c), pr.lon.get(c))
stop = lambda s: (st.stop_lat.get(s), st.stop_lon.get(s))
pern = []
for t in m.itertuples():
    ori, des = (casa(t.origem_res), pred(t.campus)) if t.sentido == "ida" else (pred(t.campus), casa(t.origem_res))
    pid = f"{t.origem_res}_{t.campus}_{t.sentido}"
    if t.ini and isinstance(t.first_board, str):
        pern.append((pid + "_ini", *ori, *stop(t.first_board)))
    if t.fim and isinstance(t.last_alight, str):
        pern.append((pid + "_fim", *stop(t.last_alight), *des))
    pern.append((pid + "_pp", *ori, *des))
pe = pd.DataFrame(pern, columns=["id", "o_lat", "o_lon", "d_lat", "d_lon"])
print("pernas:", len(pe), "| sem coordenada:", int(pe.isna().any(axis=1).sum()))
pe.dropna().to_csv(OUT / "pernas.csv", index=False)
m[k + ["cenario", "pattern_c2", "porta_s_c2", "porta_c1_melhor", "ganho_janela_s", "ganho_fragil", "first_board", "last_alight",
       "ponta_ini_s", "ponta_fim_s", "prio", "dif"]].to_csv(OUT / "pontas.csv", index=False)
