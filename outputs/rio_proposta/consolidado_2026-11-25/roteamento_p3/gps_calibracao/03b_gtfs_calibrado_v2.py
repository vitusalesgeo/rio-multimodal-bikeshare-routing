"""Gera um GTFS calibrado pelas viagens válidas da SMTR (nov/2026, ter-qui, 9 dias).

Regra (por linha de ônibus e hora de partida da viagem, dia útil U_REG):
  - duração: fator f = duração mediana observada / duração mediana no GTFS, limitado a [0,7; 1,6];
    os horários de cada parada são reescalados a partir da partida no ponto inicial (a partida não muda).
    Só aplicado se houver pelo menos 9 viagens observadas na linha-hora (cerca de 1 por dia).
  - partidas: se as partidas observadas por dia forem menos de 90% das do GTFS, remove viagens do GTFS
    de forma espaçada até o número observado (arredondado, mínimo 1). Nunca acrescenta viagens.
  - linhas sem dado na SMTR (executivos 21xx/23xx/28xx, LECD, BRT etc.), trem, metrô, VLT, barcas: sem mudança.
Entrada: GTFS principal com conectores. Saída: gtfs_conectores_gps/rio_integrado_novembro_2026_conectores_gps.zip
"""
import io, json, zipfile
import numpy as np, pandas as pd

P3 = (__import__("os").environ.get("RIO_ROOT") or str(__import__("pathlib").Path(__file__).resolve().parents[5])) + r"\outputs\rio_proposta\consolidado_2026-11-25\roteamento_p3"
SRC = P3 + r"\gtfs_conectores\rio_integrado_novembro_2026_conectores.zip"
OUTD = P3 + r"\gps_calibracao\gtfs_gps_v2"  # v2 (08/12): circulares compatibilizadas
import os; os.makedirs(OUTD, exist_ok=True)
OUT = OUTD + r"\rio_integrado_novembro_2026_conectores_gps.zip"
NDIAS = 9

obs = pd.read_csv(P3 + r"\gps_calibracao\01_viagens_validas_agregado.csv", dtype={"servico": str, "shape_id": str, "route_id": str})
obs["dur_x_n"] = obs.dur_med_min * obs.n_viagens
o = obs.groupby(["route_id", "hora"]).agg(n_obs=("n_viagens", "sum"), dur_obs=("dur_x_n", "sum")).reset_index()
o["dur_obs"] = o.dur_obs / o.n_obs; o["n_dia_obs"] = o.n_obs / NDIAS
# v2 (08/12, pedido de victor): circulares registradas pela SMTR como UMA viagem de ida e volta (1 sentido) e pelo GTFS como
# duas metades (2 trajetos). Uma volta observada equivale a duas viagens do GTFS: duração /2 e contagem ×2.
CIRC = {"O0107AAA0A", "O0167AAA0A", "O0869AAA0A"}
_c = o.route_id.isin(CIRC)
o.loc[_c, "dur_obs"] = o.loc[_c, "dur_obs"] / 2; o.loc[_c, "n_obs"] = o.loc[_c, "n_obs"] * 2; o.loc[_c, "n_dia_obs"] = o.loc[_c, "n_dia_obs"] * 2

zin = zipfile.ZipFile(SRC)
trips = pd.read_csv(zin.open("trips.txt"), dtype=str)
st = pd.read_csv(zin.open("stop_times.txt"), dtype=str)
def seg(s):
    p = s.str.split(":", expand=True).astype(int); return p[0] * 3600 + p[1] * 60 + p[2]
def hms(x):
    x = np.round(x).astype(int); return [f"{v // 3600:02d}:{v % 3600 // 60:02d}:{v % 60:02d}" for v in x]

alvo = trips[trips.route_id.isin(set(o.route_id)) & (trips.service_id == "U_REG")]
s = st[st.trip_id.isin(set(alvo.trip_id))].copy()
s["seq"] = s.stop_sequence.astype(int); s["arr"] = seg(s.arrival_time); s["dep"] = seg(s.departure_time)
ini = s.sort_values("seq").groupby("trip_id").agg(ini=("dep", "first"), fim=("arr", "last"))
t = alvo.merge(ini, left_on="trip_id", right_index=True)
t["hora"] = (t.ini // 3600).astype(int); t["dur"] = (t.fim - t.ini) / 60
g = t.groupby(["route_id", "hora"]).agg(n_gtfs=("trip_id", "size"), dur_gtfs=("dur", "median")).reset_index()
c = g.merge(o, on=["route_id", "hora"], how="left")
# Linhas em que a viagem observada não equivale à do GTFS (ex.: circular contada como uma viagem
# ida+volta na SMTR e como duas no GTFS): razão de duração no entrepico (10h-15h) fora de [0,75; 1,40].
# Nessas linhas nada é alterado (nem duração nem partidas).
ep = c[c.hora.between(10, 14) & c.n_obs.notna()]
base = (ep.dur_obs * ep.n_obs).groupby(ep.route_id).sum() / ep.n_obs.groupby(ep.route_id).sum() / \
       (ep.dur_gtfs * ep.n_obs).groupby(ep.route_id).sum() * ep.n_obs.groupby(ep.route_id).sum()
incompat = set(base[(base < 0.75) | (base > 1.40)].index)
c.loc[c.route_id.isin(incompat), ["n_obs", "dur_obs", "n_dia_obs"]] = np.nan
c["f"] = np.where(c.n_obs >= NDIAS, (c.dur_obs / c.dur_gtfs).clip(0.7, 1.6), 1.0)
c["f"] = c.f.fillna(1.0)
c["n_manter"] = np.where(c.n_dia_obs.notna() & (c.n_dia_obs < 0.9 * c.n_gtfs),
                         np.maximum(1, np.round(c.n_dia_obs)), c.n_gtfs).astype(int)

# viagens a remover: espaçadas dentro de cada linha-hora
remover = set()
for (r, h), grp in t.sort_values("ini").groupby(["route_id", "hora"]):
    k = int(c.loc[(c.route_id == r) & (c.hora == h), "n_manter"].iloc[0])
    if k < len(grp):
        idx = np.unique(np.round(np.linspace(0, len(grp) - 1, k)).astype(int))
        remover |= set(grp.trip_id) - set(grp.trip_id.iloc[idx])
fator = t.merge(c[["route_id", "hora", "f"]], on=["route_id", "hora"]).set_index("trip_id").f
s = s[~s.trip_id.isin(remover)]
s = s.merge(ini.ini, left_on="trip_id", right_index=True)
s["f"] = s.trip_id.map(fator).fillna(1.0)
s["arr2"] = s.ini + (s.arr - s.ini) * s.f; s["dep2"] = s.ini + (s.dep - s.ini) * s.f
s["arrival_time"] = hms(s.arr2.values); s["departure_time"] = hms(s.dep2.values)

st_out = pd.concat([st[~st.trip_id.isin(set(alvo.trip_id))], s[st.columns]], ignore_index=True)
trips_out = trips[~trips.trip_id.isin(remover)]
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zout:
    for n in zin.namelist():
        if n == "stop_times.txt": zout.writestr(n, st_out.to_csv(index=False))
        elif n == "trips.txt": zout.writestr(n, trips_out.to_csv(index=False))
        else: zout.writestr(n, zin.read(n))

c.to_csv(OUTD + r"\fatores_linha_hora.csv", index=False)
pico = c[c.hora.between(6, 8) | c.hora.between(16, 19)]
res = {"linhas_calibradas": int(c[c.n_obs.notna()].route_id.nunique()),
       "linhas_incompativeis": sorted(incompat),
       "viagens_removidas": len(remover), "viagens_alvo": int(len(t)),
       "fator_duracao_pico_p25_med_p75": [round(float(q), 3) for q in pico[pico.f != 1].f.quantile([.25, .5, .75])],
       "linha_hora_no_teto_1_6": int((c.f >= 1.6).sum()), "linha_hora_no_piso_0_7": int((c.f <= 0.7).sum())}
json.dump(res, open(OUTD + r"\resumo_calibracao.json", "w"), indent=1)
print(res, OUT)
