"""Compara viagens válidas da SMTR (nov/2026, ter-qui) com o GTFS usado no roteamento (dia útil U_REG).

Para cada linha (route_id), trajeto (shape_id) e hora de partida:
  - partidas por dia: observado (n_viagens / n_dias) vs GTFS
  - duração da viagem completa: mediana observada vs GTFS
Saída: 02_comparacao_linha_hora.csv e 02_resumo.json
"""
import json, zipfile
import numpy as np, pandas as pd

G = (__import__("os").environ.get("RIO_ROOT") or str(__import__("pathlib").Path(__file__).resolve().parents[5])) + r"\outputs\rio_proposta\consolidado_2026-11-25\roteamento_p3"
obs = pd.read_csv(G + r"\gps_calibracao\01_viagens_validas_agregado.csv", dtype={"servico": str, "shape_id": str, "route_id": str})
zf = zipfile.ZipFile(G + r"\gtfs_conectores\rio_integrado_novembro_2026_conectores.zip")
trips = pd.read_csv(zf.open("trips.txt"), dtype=str)
routes = set(obs.route_id.dropna())
trips = trips[trips.route_id.isin(routes) & trips.service_id.str.startswith("U")]
print("trips GTFS", len(trips), "service_ids", trips.service_id.unique()[:5])
st = pd.read_csv(zf.open("stop_times.txt"), dtype={"trip_id": str}, usecols=["trip_id", "arrival_time", "departure_time", "stop_sequence"])
st = st[st.trip_id.isin(set(trips.trip_id))]
def seg(s):
    h, m, x = s.str.split(":", expand=True).astype(int).T.values
    return h * 3600 + m * 60 + x
st["dep"] = seg(st.departure_time); st["arr"] = seg(st.arrival_time)
g = st.sort_values("stop_sequence").groupby("trip_id").agg(ini=("dep", "first"), fim=("arr", "last"))
t = trips.merge(g, left_on="trip_id", right_index=True)
t["hora"] = (t.ini // 3600).astype(int); t["dur_min"] = (t.fim - t.ini) / 60
gt = t.groupby(["route_id", "shape_id", "hora"]).agg(n_gtfs=("trip_id", "size"), dur_gtfs=("dur_min", "median")).reset_index()

obs["n_dia_obs"] = obs.n_viagens / 9.0  # 9 dias na extração
o = obs.groupby(["route_id", "servico", "shape_id", "hora"]).agg(n_dia_obs=("n_dia_obs", "sum"), dur_obs=("dur_med_min", "median"),
                                                             dias=("n_dias", "max")).reset_index()
# casamento por shape; se o shape não existir no GTFS, casa por route_id+hora (somando trajetos)
c = o.merge(gt, on=["route_id", "shape_id", "hora"], how="outer", indicator=True)
shp_ok = c["_merge"].value_counts().to_dict()
r_o = o.groupby(["route_id", "hora"]).agg(n_dia_obs=("n_dia_obs", "sum"), dur_obs=("dur_obs", "median")).reset_index()
r_g = gt.groupby(["route_id", "hora"]).agg(n_gtfs=("n_gtfs", "sum"), dur_gtfs=("dur_gtfs", "median")).reset_index()
r = r_o.merge(r_g, on=["route_id", "hora"], how="outer").fillna({"n_dia_obs": 0, "n_gtfs": 0})
r.to_csv(G + r"\gps_calibracao\02_comparacao_linha_hora.csv", index=False)

def faixa(df, h0, h1):
    x = df[(df.hora >= h0) & (df.hora < h1)]
    a = x.groupby("route_id").agg(obs=("n_dia_obs", "sum"), gtfs=("n_gtfs", "sum"))
    a = a[a.gtfs > 0]
    razao = a.obs / a.gtfs
    d = x.dropna(subset=["dur_obs", "dur_gtfs"]); d = d[d.dur_gtfs > 0]
    rd = d.dur_obs / d.dur_gtfs
    return {"linhas": int(len(a)), "partidas_obs_dia": round(float(a.obs.sum()), 0), "partidas_gtfs": int(a.gtfs.sum()),
            "razao_partidas_total": round(float(a.obs.sum() / a.gtfs.sum()), 3),
            "razao_partidas_linha_p25_med_p75": [round(float(q), 2) for q in razao.quantile([.25, .5, .75])],
            "linhas_com_menos_de_70pct": int((razao < 0.7).sum()),
            "razao_duracao_p25_med_p75": [round(float(q), 2) for q in rd.quantile([.25, .5, .75])],
            "dur_obs_menos_gtfs_med_min": round(float((d.dur_obs - d.dur_gtfs).median()), 1),
            "n_linha_hora_dur": int(len(d))}

res = {"casamento_shape": shp_ok,
       "linhas_obs": int(obs.route_id.nunique()), "linhas_gtfs_casadas": int(gt.route_id.nunique()),
       "manha_06_09": faixa(r, 6, 9), "tarde_16_20": faixa(r, 16, 20), "dia_todo": faixa(r, 0, 24)}
json.dump(res, open(G + r"\gps_calibracao\02_resumo.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(res, indent=1, ensure_ascii=False))
