"""Banco consolidado — passo 6: recorte da amostra por cenário e pares a rotear (aprovado em 25/11/2026).

Parte de `amostra_origens` (passo 4) sem alterá-la:
  E1 first mile   : origens com doca até 600 m pela rede — todas (até 40 por estrato), × 10 prédios
  E2 transição    : doca entre 600 e 1.500 m — 20 primeiras por estrato na ordem de seleção, × 10 prédios
  E3 last mile    : doca acima de 1.500 m — 20 primeiras por estrato, × só os prédios com doca a pé
A ordem de seleção do passo 4 alterna as cotas de raça e maximiza a dispersão, então os primeiros 20
de cada estrato preservam a estratificação implícita e o espalhamento.

C1 é roteado em todos os pares. C2 só onde é possível com os parâmetros do modelo
(até 10 min a pé até a retirada; até 15 min a pé depois da devolução; 4,8 km/h = 80 m/min):
  ida   : doca ≤ 800 m da residência (first mile) OU doca ≤ 15 min do prédio (last mile)
  volta : doca ≤ 10 min do prédio (first mile)     OU doca ≤ 1.200 m da residência (last mile)
Tempos prédio–doca: checagem pedonal R5 da v2 (universo_v2/checagem_caminhada_docas.csv, limite 20 min).
`doca_ilha` marca origens cuja doca mais próxima (linha reta) é do par isolado do Parque Madureira (232/233).

Uso (raiz do projeto): python outputs/rio_proposta/consolidado_2026-11-25/scripts/06_amostra_cenarios.py
"""
from pathlib import Path
import datetime as dt
import json
import sqlite3

import geopandas as gpd
import numpy as np
import pandas as pd

ROOT = Path.home() / "Documents/Codex/2026-09-07/files-mentioned-by-the-user-rdt2026"
OUT = ROOT / "outputs/rio_proposta/consolidado_2026-11-25"
CHECK = ROOT / "outputs/rio_proposta/banco_analitico/universo_v2/checagem_caminhada_docas.csv"
N_E2 = N_E3 = 20
WALK_PICKUP_M, WALK_POS_M = 800, 1200
WALK_PICKUP_MIN, WALK_POS_MIN = 10, 15
ILHA = {"S232", "S233"}

db = sqlite3.connect(OUT / "rio_consolidado.sqlite")
if db.execute("select count(*) from sqlite_master where name='amostra_cenarios'").fetchone()[0]:
    raise SystemExit("amostra_cenarios já existe; crie nova versão em vez de sobrescrever")
a = pd.read_sql("select * from amostra_origens", db)
docas = pd.read_sql("select id, lat, lon from estacoes_bss", db)
dest = pd.read_sql("select id, numero, campus, predio from destinos", db)
chk = pd.read_csv(CHECK)
dest = dest.merge(chk[["id", "doca_saida", "min_ate_doca", "doca_chegada", "min_desde_doca"]], on="id", how="left")

# doca mais próxima em linha reta, só para a marca de ilha
P = lambda df: np.c_[gpd.GeoSeries(gpd.points_from_xy(df.lon, df.lat), crs=4326).to_crs(31983).x,
                     gpd.GeoSeries(gpd.points_from_xy(df.lon, df.lat), crs=4326).to_crs(31983).y]
D, X = P(docas), P(a)
a["doca_mais_proxima_reta"] = docas.id.values[[int(np.argmin(np.hypot(*(D - x).T))) for x in X]]
a["doca_ilha"] = a.doca_mais_proxima_reta.isin(ILHA) & (a.dist_bss_rede_m <= 1500)

cen = {"D_ate600": "E1_first_mile", "D_600a1500": "E2_transicao", "D_acima1500": "E3_last_mile"}
a["cenario"] = a.faixa_doca.map(cen)
a = a.sort_values("ordem_selecao")
a["ordem_no_estrato"] = a.groupby("estrato").cumcount() + 1
keep = (a.cenario == "E1_first_mile") | (a.ordem_no_estrato <= N_E2)
s = a[keep].sort_values("id").copy()

dest["doca_pe_predio_ida"] = dest.min_desde_doca <= WALK_POS_MIN      # devolução perto do prédio, ida
dest["doca_pe_predio_volta"] = dest.min_ate_doca <= WALK_PICKUP_MIN    # retirada perto do prédio, volta
dest_e3 = dest[dest.doca_pe_predio_ida | dest.doca_pe_predio_volta].id.tolist()

rows = []
for o in s.itertuples():
    alvo = dest if o.cenario != "E3_last_mile" else dest[dest.id.isin(dest_e3)]
    for d in alvo.itertuples():
        for sentido in ("ida", "volta"):
            if sentido == "ida":
                fm, lm = o.dist_bss_rede_m <= WALK_PICKUP_M, bool(d.doca_pe_predio_ida)
            else:
                fm, lm = bool(d.doca_pe_predio_volta), o.dist_bss_rede_m <= WALK_POS_M
            rows.append((o.id, d.id, sentido, o.cenario, 1, int(fm or lm), int(fm), int(lm), int(o.doca_ilha)))
pares = pd.DataFrame(rows, columns=["origem", "destino", "sentido", "cenario", "rotear_c1", "rotear_c2",
                                    "c2_first_mile_possivel", "c2_last_mile_possivel", "doca_ilha"])

s.drop(columns=["ordem_no_estrato"]).to_sql("amostra_cenarios", db, index=False)
pares.to_sql("pares_cenarios", db, index=False)
dest[["id", "doca_saida", "min_ate_doca", "doca_chegada", "min_desde_doca", "doca_pe_predio_ida", "doca_pe_predio_volta"]] \
    .to_sql("destinos_docas_pe", db, index=False)
db.execute("create unique index ix_amostra_cen on amostra_cenarios(id)")
db.execute("create unique index ix_pares_cen on pares_cenarios(origem, destino, sentido)")
meta = {"criado_em": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "script": "scripts/06_amostra_cenarios.py",
        "base": "amostra_origens (passo 4)", "n_e2_por_estrato": N_E2, "n_e3_por_estrato": N_E3,
        "c2_viabilidade": {"retirada_max_m": WALK_PICKUP_M, "pos_devolucao_max_m": WALK_POS_M,
                           "predio_retirada_max_min": WALK_PICKUP_MIN, "predio_pos_devolucao_max_min": WALK_POS_MIN},
        "destinos_e3": dest_e3, "doca_ilha": sorted(ILHA),
        "decisoes": "C1 em todos os pares; C2 só nos viáveis; docas do Parque Madureira mantidas com marca doca_ilha"}
db.execute("insert into metadados values (?,?)", ("amostra_cenarios_2026_11_25", json.dumps(meta, ensure_ascii=False)))
db.commit()
db.close()

gpd.GeoDataFrame(s.drop(columns=["ordem_no_estrato"]), geometry=gpd.points_from_xy(s.lon, s.lat), crs=4326).to_crs(31983) \
    .to_file(OUT / "rio_consolidado.gpkg", layer="amostra_cenarios", driver="GPKG")
s.to_csv(OUT / "amostra_cenarios_2026-11-25.csv", index=False, encoding="utf-8")
pares.to_csv(OUT / "pares_cenarios_2026-11-25.csv", index=False, encoding="utf-8")

aud = {"origens": len(s), "origens_por_cenario": s.cenario.value_counts().sort_index().to_dict(),
       "origens_doca_ilha": int(s.doca_ilha.sum()),
       "origens_por_renda_e_cenario": s.groupby(["cenario", "faixa_renda"]).size().unstack().to_dict(orient="index"),
       "destinos_e3": dest_e3, "pares_c1": int(pares.rotear_c1.sum()), "pares_c2": int(pares.rotear_c2.sum()),
       "pares_por_cenario": pares.groupby("cenario")[["rotear_c1", "rotear_c2"]].sum().to_dict(orient="index"),
       "pares_c2_por_via": {"so_first_mile": int(((pares.c2_first_mile_possivel == 1) & (pares.c2_last_mile_possivel == 0)).sum()),
                            "so_last_mile": int(((pares.c2_first_mile_possivel == 0) & (pares.c2_last_mile_possivel == 1)).sum()),
                            "ambas": int(((pares.c2_first_mile_possivel == 1) & (pares.c2_last_mile_possivel == 1)).sum())},
       "comparacao_amostra_anterior": {"origens": 1062, "pares": 21240}}
(OUT / "auditoria_amostra_cenarios_2026-11-25.json").write_text(json.dumps(aud, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(aud, ensure_ascii=False, indent=1))
