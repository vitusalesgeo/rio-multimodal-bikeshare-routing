# Por quais docas passam os ganhos confirmados de C2 (rodada de referência, rot_p3_resumo).
# Saída: docas_utilidade.csv (uma linha por doca) e docas_utilidade.json (resumo).
import json, sqlite3, zipfile
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd

D = Path(__file__).resolve().parent; CONS = D.parent; P3 = CONS / "roteamento_p3"; ROOT = CONS.parent
db = sqlite3.connect(f"file:{(CONS / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
CRS = 31983

r = pd.read_sql("select origem_res, campus, sentido, cenario, ganho_janela_s, routes_c2, ret1_c2, dev1_c2, ret2_c2, dev2_c2 "
                "from rot_p3_resumo where ganho_confirmado = 1", db)
NG = len(r)
# trecho 1 = antes do transporte público; trecho 2 = depois
L = []
for k in (1, 2):
    t = r[r[f"ret{k}_c2"].notna()][["origem_res", "campus", "sentido", "cenario", "ganho_janela_s", f"ret{k}_c2", f"dev{k}_c2"]].copy()
    t.columns = ["origem_res", "campus", "sentido", "cenario", "g", "ret", "dev"]; t["trecho"] = k
    L.append(t)
L = pd.concat(L, ignore_index=True)
# ponta de casa ou ponta do destino: na ida, trecho 1 = casa; na volta, trecho 1 = destino
L["ponta"] = np.where((L.sentido == "ida") == (L.trecho == 1), "casa", "destino")
# doca do lado do transporte público: na ponta antes do TP é a de devolução; depois, a de retirada
L["doca_tp"] = np.where(L.trecho == 1, L.dev, L.ret)
L["doca_ext"] = np.where(L.trecho == 1, L.ret, L.dev)
L["par"] = L.origem_res.astype(str) + "|" + L.campus.astype(str) + "|" + L.sentido

docas = pd.read_csv(ROOT / "piloto_800x8/docas_20261112_1640.csv"); docas = docas[docas.is_installed == True]
docas = gpd.GeoDataFrame(docas, geometry=gpd.points_from_xy(docas.lon, docas.lat), crs=4326).to_crs(CRS)

# estações de média e alta capacidade (mesma regra da Fig. 2)
z = zipfile.ZipFile(P3 / "rede_p3s_com_exec/rio_integrado_novembro_2026_conectores.zip")
routes = pd.read_csv(z.open("routes.txt"), dtype=str)
rt = routes[routes.route_type.isin(["0", "1", "2", "702"])][["route_id", "route_type"]]
tr = pd.read_csv(z.open("trips.txt"), dtype=str, usecols=["route_id", "trip_id"]).merge(rt, on="route_id")
st = pd.concat([c[c.trip_id.isin(tr.trip_id)] for c in pd.read_csv(z.open("stop_times.txt"), dtype=str, usecols=["trip_id", "stop_id"], chunksize=2_000_000)])
sp = pd.read_csv(z.open("stops.txt"), dtype=str); sp["stop_lat"] = sp.stop_lat.astype(float); sp["stop_lon"] = sp.stop_lon.astype(float)
par = sp.set_index("stop_id").get("parent_station", pd.Series(dtype=str)).fillna("")
es = st.drop_duplicates(["trip_id", "stop_id"]).merge(tr[["trip_id", "route_type"]], on="trip_id")[["stop_id", "route_type"]].drop_duplicates()
es["est"] = es.stop_id.map(lambda s: par.get(s) or s)
es = es.drop_duplicates(["est", "route_type"]).merge(sp[["stop_id", "stop_name", "stop_lat", "stop_lon"]], left_on="est", right_on="stop_id", suffixes=("_x", ""))
ES = gpd.GeoDataFrame(es, geometry=gpd.points_from_xy(es.stop_lon, es.stop_lat), crs=4326).to_crs(CRS)
ES["modo"] = ES.route_type.map({"0": "VLT", "1": "Metrô", "2": "Trem", "702": "BRT"})
j = gpd.sjoin_nearest(docas[["id", "nome_estacao", "geometry"]], ES[["stop_name", "modo", "geometry"]], distance_col="dist_est_m").drop_duplicates("id")
docas = docas.merge(j[["id", "stop_name", "modo", "dist_est_m"]], on="id")

# por doca: ganhos (pares-sentido) que passam por ela, em qualquer papel
uso = pd.concat([L[["par", "g", "ret"]].rename(columns={"ret": "id"}), L[["par", "g", "dev"]].rename(columns={"dev": "id"})])
uso = uso.drop_duplicates(["par", "id"])
pg = r.assign(par=r.origem_res.astype(str) + "|" + r.campus.astype(str) + "|" + r.sentido).set_index("par").ganho_janela_s
por = uso.groupby("id").agg(ganhos=("par", "nunique"), min_total=("g", lambda s: s.sum() / 60)).reset_index()
tp = L.groupby("doca_tp").par.nunique().rename("ganhos_lado_tp")
por = por.merge(tp, left_on="id", right_index=True, how="left").fillna({"ganhos_lado_tp": 0})
por = docas[["id", "nome_estacao", "capacity", "stop_name", "modo", "dist_est_m", "lat", "lon"]].merge(por, on="id", how="left").fillna({"ganhos": 0, "min_total": 0, "ganhos_lado_tp": 0})
por = por.sort_values("ganhos", ascending=False)
por.to_csv(D / "docas_utilidade.csv", index=False, encoding="utf-8")

usadas = por[por.ganhos > 0]
# concentração: quantas docas cobrem metade e 80% dos ganhos (cada ganho atribuído à doca do lado do TP, uma por trecho)
cnt = L.groupby("doca_tp").par.nunique().sort_values(ascending=False)
cum = cnt.cumsum() / cnt.sum()
# ganhos cuja doca do lado do TP fica a até 300 m de estação de média/alta capacidade
dtp = L.merge(docas[["id", "dist_est_m", "modo"]], left_on="doca_tp", right_on="id", how="left")
perto = dtp.groupby("par").dist_est_m.min() <= 300
top = usadas.head(15)[["id", "nome_estacao", "ganhos", "ganhos_lado_tp", "stop_name", "modo", "dist_est_m"]]
res = {
    "ganhos_confirmados": NG,
    "trechos_bicicleta": int(len(L)),
    "trechos_por_ponta": L.ponta.value_counts().to_dict(),
    "docas_instaladas": int(len(docas)),
    "docas_usadas": int(len(usadas)), "docas_usadas_pct": round(100 * len(usadas) / len(docas), 1),
    "docas_lado_tp": int(len(cnt)),
    "docas_lado_tp_50pct": int((cum < 0.5).sum() + 1), "docas_lado_tp_80pct": int((cum < 0.8).sum() + 1),
    "top10_lado_tp_pct_trechos": round(100 * cnt.head(10).sum() / cnt.sum(), 1),
    "ganhos_doca_tp_ate300m_estacao": int(perto.sum()), "ganhos_doca_tp_ate300m_estacao_pct": round(100 * perto.mean(), 1),
    "docas_instaladas_ate300m_estacao_pct": round(100 * (docas.dist_est_m <= 300).mean(), 1),
    "top15": top.round(0).to_dict(orient="records"),
}
(D / "docas_utilidade.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
