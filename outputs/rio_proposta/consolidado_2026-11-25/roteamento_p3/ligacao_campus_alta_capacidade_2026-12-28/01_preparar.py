"""28/12/2026. Ligação campus – transporte de alta capacidade. Passo 1: estações (mesma regra de docas_utilidade.py: route_type 0 VLT,
1 metrô, 2 trem, 702 BRT, agregadas pela parent_station, GTFS de rede_p3s_com_exec), docas instaladas em 12/11/2026 e entradas dos
campi, gravadas em CSV para o passo 2 (caminhadas pela rede, 02_caminhadas.R). Só leitura."""
import sys, zipfile
from pathlib import Path
import pandas as pd

CONS = Path(sys.argv[1]); OUT = Path(__file__).resolve().parent; ROOT = CONS.parent; P3 = CONS / "roteamento_p3"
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
es["modo"] = es.route_type.map({"0": "VLT", "1": "Metro", "2": "Trem", "702": "BRT"})
es = es.rename(columns={"stop_name": "nome", "stop_lat": "lat", "stop_lon": "lon"})
es["id"] = es.est + "_" + es.modo
es[["id", "est", "nome", "modo", "lat", "lon"]].to_csv(OUT / "estacoes.csv", index=False, encoding="utf-8")
d = pd.read_csv(ROOT / "piloto_800x8/docas_20261112_1640.csv"); d = d[d.is_installed == True]
d[["id", "nome_estacao", "lat", "lon"]].to_csv(OUT / "docas.csv", index=False, encoding="utf-8")
p = pd.read_csv(ROOT / "banco_analitico/universo_v2/pontos_roteamento.csv", encoding="utf-8")
p[p.id.str.match(r"^P\d+$")][["id", "lat", "lon"]].to_csv(OUT / "campi.csv", index=False, encoding="utf-8")
print(es.modo.value_counts().to_dict(), len(d), "docas")
