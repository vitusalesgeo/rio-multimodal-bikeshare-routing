"""Variabilidade dia a dia (08/12, victor: "vamos seguir com essas calibrações"; método inspirado em Braga, Loureiro e Pereira, 2023).

Um GTFS por dia útil observado (9 dias de ter–qui de novembro/2026), com a MESMA regra do 03_gtfs_calibrado.py,
mas usando só as viagens válidas daquele dia:
  - duração: f = duração mediana observada no dia / duração mediana no GTFS, por linha e hora, limitado a [0,7; 1,6];
    aplicado se houver pelo menos 1 viagem observada na linha-hora naquele dia;
  - partidas: se as partidas observadas no dia forem menos de 90% das do GTFS, remove viagens espaçadas até o número observado
    (mínimo 1); nunca acrescenta;
  - as 13 linhas com definição de viagem incompatível (resumo_calibracao.json) e as linhas sem dado ficam como no GTFS.
Entrada: 04_viagens_validas_por_dia.csv (BigQuery). route_id: casado pelo 01_viagens_validas_agregado.csv (servico, sentido, shape_id),
e, se o trajeto não aparecer lá, pelo route_id mais frequente de servico+sentido.
Saída: gtfs_gps_dia/<AAAAMMDD>/rio_integrado_novembro_2026_conectores_gps.zip, fatores e resumo por dia.
Uso: python 05_gtfs_por_dia.py [AAAA-MM-DD ...]   (sem argumento: os 9 dias)
"""
import json, os, sys, zipfile
import numpy as np, pandas as pd

P3 = (__import__("os").environ.get("RIO_ROOT") or str(__import__("pathlib").Path(__file__).resolve().parents[5])) + r"\outputs\rio_proposta\consolidado_2026-11-25\roteamento_p3"
G = P3 + r"\gps_calibracao"
SRC = P3 + r"\gtfs_conectores\rio_integrado_novembro_2026_conectores.zip"
DIAS = ["2026-11-03", "2026-11-04", "2026-11-05", "2026-11-10", "2026-11-11", "2026-11-12", "2026-11-17", "2026-11-18", "2026-11-19"]
dias = sys.argv[1:] or DIAS

mapa = pd.read_csv(G + r"\01_viagens_validas_agregado.csv", dtype=str)[["servico", "sentido", "shape_id", "route_id"]].dropna().drop_duplicates()
m1 = mapa.drop_duplicates(["servico", "sentido", "shape_id"])
m2 = mapa.groupby(["servico", "sentido"]).route_id.agg(lambda s: s.value_counts().index[0]).reset_index()
incompat = set(json.load(open(G + r"\gtfs_gps_v2\resumo_calibracao.json"))["linhas_incompativeis"])  # v2
CIRC = {"O0107AAA0A", "O0167AAA0A", "O0869AAA0A"}  # v2: circulares (ver 03b)

d = pd.read_csv(G + r"\04_viagens_validas_por_dia.csv", dtype={"servico": str, "sentido": str, "shape_id": str, "data": str})
d = d.merge(m1, on=["servico", "sentido", "shape_id"], how="left")
d = d.merge(m2.rename(columns={"route_id": "r2"}), on=["servico", "sentido"], how="left")
d["route_id"] = d.route_id.fillna(d.r2)
print("linhas sem route_id:", int(d.route_id.isna().sum()), "de", len(d))
d = d.dropna(subset=["route_id"])
d["dxn"] = d.dur_med * d.n

zin = zipfile.ZipFile(SRC)
trips = pd.read_csv(zin.open("trips.txt"), dtype=str)
st = pd.read_csv(zin.open("stop_times.txt"), dtype=str)
def seg(s):
    p = s.str.split(":", expand=True).astype(int); return p[0] * 3600 + p[1] * 60 + p[2]
def hms(x):
    x = np.round(x).astype(int); return [f"{v // 3600:02d}:{v % 3600 // 60:02d}:{v % 60:02d}" for v in x]
alvo = trips[trips.route_id.isin(set(d.route_id)) & (trips.service_id == "U_REG")]
s0 = st[st.trip_id.isin(set(alvo.trip_id))].copy()
s0["seq"] = s0.stop_sequence.astype(int); s0["arr"] = seg(s0.arrival_time); s0["dep"] = seg(s0.departure_time)
ini = s0.sort_values("seq").groupby("trip_id").agg(ini=("dep", "first"), fim=("arr", "last"))
t = alvo.merge(ini, left_on="trip_id", right_index=True)
t["hora"] = (t.ini // 3600).astype(int); t["dur"] = (t.fim - t.ini) / 60
g = t.groupby(["route_id", "hora"]).agg(n_gtfs=("trip_id", "size"), dur_gtfs=("dur", "median")).reset_index()
outros = [n for n in zin.namelist() if n not in ("stop_times.txt", "trips.txt")]
st_fixo = st[~st.trip_id.isin(set(alvo.trip_id))]

for dia in dias:
    o = d[d.data == dia].groupby(["route_id", "hora"]).agg(n_obs=("n", "sum"), dxn=("dxn", "sum")).reset_index()
    o["dur_obs"] = o.dxn / o.n_obs
    _c = o.route_id.isin(CIRC); o.loc[_c, "dur_obs"] = o.loc[_c, "dur_obs"] / 2; o.loc[_c, "n_obs"] = o.loc[_c, "n_obs"] * 2  # v2
    c = g.merge(o[["route_id", "hora", "n_obs", "dur_obs"]], on=["route_id", "hora"], how="left")
    c.loc[c.route_id.isin(incompat), ["n_obs", "dur_obs"]] = np.nan
    c["f"] = np.where(c.n_obs >= 1, (c.dur_obs / c.dur_gtfs).clip(0.7, 1.6), 1.0)
    c["f"] = c.f.fillna(1.0)
    c["n_manter"] = np.where(c.n_obs.notna() & (c.n_obs < 0.9 * c.n_gtfs), np.maximum(1, c.n_obs), c.n_gtfs).astype(int)
    km = c.set_index(["route_id", "hora"]).n_manter
    remover = set()
    for (r, h), grp in t.sort_values("ini").groupby(["route_id", "hora"]):
        k = int(km.loc[(r, h)])
        if k < len(grp):
            idx = np.unique(np.round(np.linspace(0, len(grp) - 1, k)).astype(int))
            remover |= set(grp.trip_id) - set(grp.trip_id.iloc[idx])
    fator = t.merge(c[["route_id", "hora", "f"]], on=["route_id", "hora"]).set_index("trip_id").f
    s = s0[~s0.trip_id.isin(remover)].merge(ini.ini, left_on="trip_id", right_index=True)
    s["f"] = s.trip_id.map(fator).fillna(1.0)
    s["arrival_time"] = hms((s.ini + (s.arr - s.ini) * s.f).values); s["departure_time"] = hms((s.ini + (s.dep - s.ini) * s.f).values)
    outd = G + rf"\gtfs_gps_dia_v2\{dia.replace('-', '')}"; os.makedirs(outd, exist_ok=True)
    with zipfile.ZipFile(outd + r"\rio_integrado_novembro_2026_conectores_gps.zip", "w", zipfile.ZIP_DEFLATED) as zout:
        zout.writestr("stop_times.txt", pd.concat([st_fixo, s[st.columns]], ignore_index=True).to_csv(index=False))
        zout.writestr("trips.txt", trips[~trips.trip_id.isin(remover)].to_csv(index=False))
        for n in outros: zout.writestr(n, zin.read(n))
    c.to_csv(outd + r"\fatores_linha_hora.csv", index=False)
    pico = c[(c.hora.between(6, 8) | c.hora.between(16, 19)) & (c.f != 1)]
    res = {"dia": dia, "linhas_com_dado": int(c[c.n_obs.notna()].route_id.nunique()), "viagens_removidas": len(remover),
           "viagens_alvo": int(len(t)), "partidas_mantidas_pct": round(100 * (1 - len(remover) / len(t)), 1),
           "fator_duracao_pico_p25_med_p75": [round(float(q), 3) for q in pico.f.quantile([.25, .5, .75])],
           "linha_hora_no_teto_1_6": int((c.f >= 1.6).sum()), "linha_hora_no_piso_0_7": int((c.f <= 0.7).sum())}
    json.dump(res, open(outd + r"\resumo.json", "w"), indent=1)
    print(res)
