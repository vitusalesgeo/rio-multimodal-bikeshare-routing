"""28/12/2026. Passo 3: hipótese "D2 e D5 se destacam porque a outra doca do trecho de bicicleta fica junto ao metrô". Só leitura.
Trechos, ponta e doca do lado do transporte público como em docas_utilidade.py; 300 m em linha reta (EPSG 31983) da estação mais
próxima, como no artigo (73,1% dos ganhos; 24,9% das docas). Modo ligado à bicicleta = linha de C2 imediatamente antes (volta,
trecho 1) ou depois (ida, trecho 2) do trecho de bicicleta da ponta do destino. Tempo de bicicleta: bike_docas.csv (R5, rede de
referência); distância entre docas em linha reta. Caminhadas campus–estação: 02_caminhadas.R."""
import sys, json, sqlite3, zipfile
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd

CONS = Path(sys.argv[1]); OUT = Path(__file__).resolve().parent; P3 = CONS / "roteamento_p3"; CRS = 31983
db = sqlite3.connect(f"file:{(CONS / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
PC = ["P01", "P03", "P05", "P06", "P07", "P09", "P10", "P11", "P12", "P13"]; DID = {p: f"D{i}" for i, p in enumerate(PC, 1)}
r = pd.read_sql("select origem_res, campus, sentido, ganho_janela_s, routes_c1, routes_c2, rides_c1, rides_c2, caminhada_s_c1, caminhada_s_c2, "
                "ret1_c2, dev1_c2, ret2_c2, dev2_c2 from rot_p3_resumo where ganho_confirmado = 1", db)
r["par"] = r.origem_res + "|" + r.campus + "|" + r.sentido; r["D"] = r.campus.map(DID)
L = []
for k in (1, 2):
    t = r[r[f"ret{k}_c2"].notna()][["par", "campus", "D", "sentido", "routes_c1", "routes_c2", f"ret{k}_c2", f"dev{k}_c2"]].copy()
    t.columns = ["par", "campus", "D", "sentido", "routes_c1", "routes_c2", "ret", "dev"]; t["trecho"] = k; L.append(t)
L = pd.concat(L, ignore_index=True)
L["ponta"] = np.where((L.sentido == "ida") == (L.trecho == 1), "casa", "destino")
L["doca_tp"] = np.where(L.trecho == 1, L.dev, L.ret); L["doca_ext"] = np.where(L.trecho == 1, L.ret, L.dev)

es = pd.read_csv(OUT / "estacoes.csv", encoding="utf-8"); dc = pd.read_csv(OUT / "docas.csv", encoding="utf-8")
ES = gpd.GeoDataFrame(es, geometry=gpd.points_from_xy(es.lon, es.lat), crs=4326).to_crs(CRS)
DC = gpd.GeoDataFrame(dc, geometry=gpd.points_from_xy(dc.lon, dc.lat), crs=4326).to_crs(CRS).set_index("id")
dx = np.c_[DC.geometry.x, DC.geometry.y]; ex = np.c_[ES.geometry.x, ES.geometry.y]
Dm = np.sqrt(((dx[:, None, :] - ex[None, :, :]) ** 2).sum(-1))          # docas x estações (m, linha reta)
MOD = ["Metro", "Trem", "BRT", "VLT"]
near = pd.DataFrame(index=DC.index)
near["dist_any"] = Dm.min(1); near["est_any"] = es.nome.values[Dm.argmin(1)]; near["modo_any"] = es.modo.values[Dm.argmin(1)]
for m in MOD:
    mk = (es.modo == m).values; near[f"d_{m}"] = Dm[:, mk].min(1); near[f"e_{m}"] = es.nome.values[mk][Dm[:, mk].argmin(1)]

# conferência com o artigo
dtp = L.merge(near[["dist_any"]], left_on="doca_tp", right_index=True)
perto = dtp.groupby("par").dist_any.min() <= 300
chk = {"ganhos": int(r.shape[0]), "trechos": int(len(L)), "trechos_destino": int((L.ponta == "destino").sum()),
       "pct_ganhos_doca_tp_300m": round(100 * perto.mean(), 1), "pct_docas_300m": round(100 * (near.dist_any <= 300).mean(), 1)}
print("conferencia", chk)

# modo da linha ligada à bicicleta
z = zipfile.ZipFile(P3 / "rede_p3s_ac_com_exec/rio_integrado_novembro_2026_conectores.zip")
rtp = pd.read_csv(z.open("routes.txt"), dtype=str).set_index("route_id").route_type.to_dict()
MT = {"0": "VLT", "1": "Metro", "2": "Trem", "702": "BRT"}
modo_rt = lambda x: MT.get(rtp.get(x, ""), "Onibus")
def ligada(row):
    s = row.routes_c2.split("|") if isinstance(row.routes_c2, str) and row.routes_c2 else []
    if not s: return None
    return s[0] if row.trecho == 1 else s[-1]
L["linha_lig"] = L.apply(ligada, axis=1); L["modo_lig"] = L.linha_lig.map(lambda x: modo_rt(x) if x else "sem TP")

bk = pd.read_csv(P3 / "rede_p3s_ac_com_exec/bike_docas.csv"); bk = bk.set_index(["from_id", "to_id"]).travel_time_p50
L["bike_min"] = [bk.get((a_, b_), np.nan) for a_, b_ in zip(L.ret, L.dev)]
L["bike_reta_m"] = [float(DC.geometry[a_].distance(DC.geometry[b_])) for a_, b_ in zip(L.ret, L.dev)]
L = L.merge(near, left_on="doca_tp", right_index=True, how="left")
LD = L[L.ponta == "destino"].copy()
for m in MOD: LD[f"p_{m}"] = LD[f"d_{m}"] <= 300
LD["p_nenhum"] = ~LD[[f"p_{m}" for m in MOD]].any(axis=1)

# 1. caminhadas campus -> estação mais próxima de cada modo e doca
mp = pd.read_csv(OUT / "mais_proximas.csv", encoding="utf-8"); mp["D"] = mp.campus.map(DID)
t1 = mp.pivot_table(index="D", columns="modo", values=["min", "dist_m"], aggfunc="first")
nomes = mp.pivot_table(index="D", columns="modo", values="nome", aggfunc="first")
T1 = pd.DataFrame(index=[f"D{i}" for i in range(1, 11)])
for m in MOD + ["Doca"]:
    T1[m] = [f"{nomes.at[d, m]} {int(t1.at[d, ('dist_m', m)]) if pd.notna(t1.at[d, ('dist_m', m)]) else '?'} m / {int(t1.at[d, ('min', m)])} min"
             if (d in nomes.index and m in nomes.columns and pd.notna(nomes.at[d, m])) else "> 60 min" for d in T1.index]
T1.to_csv(OUT / "01_caminhada_campus.csv", encoding="utf-8")

# 2-3. ganhos com bicicleta na ponta do destino, por destino (um ganho conta uma vez; trechos da ponta do destino: um por ganho)
def bloco(x):
    n = x.par.nunique(); pc = lambda s: round(100 * s.mean(), 1)
    top = x.est_any.value_counts().head(3); top = "; ".join(f"{k} ({v})" for k, v in top.items())
    d = {"ganhos_ponta_destino": n, **{f"%doca_tp_300m_{m}": pc(x[f"p_{m}"]) for m in MOD}, "%nenhum": pc(x.p_nenhum),
         "bike_mediana_min": x.bike_min.median(), "bike_mediana_reta_m": round(x.bike_reta_m.median()), "estacoes_mais_usadas": top}
    d.update({f"%lig_{m}": pc(x.modo_lig == m) for m in MOD + ["Onibus"]})
    return pd.Series(d)
T2 = LD.groupby("D").apply(bloco).reindex([f"D{i}" for i in range(1, 11)]); T2.loc["Total"] = bloco(LD)
T2.to_csv(OUT / "02_ponta_destino_por_destino.csv", encoding="utf-8")

# 4. D2 e D5: o que C1 faz no lugar do trecho de bicicleta da ponta do destino
w = pd.read_csv(OUT / "caminhada_campus_estacao.csv"); es_id = es.set_index("id")
wm = {}
for _, q in w.iterrows():
    nm = es_id.nome.get(q.ponto)
    if nm is not None: wm.setdefault((q.campus, q.sentido, nm), q["min"]); wm[(q.campus, q.sentido, nm)] = min(wm[(q.campus, q.sentido, nm)], q["min"])
c1 = []
for _, x in LD[LD.D.isin(["D2", "D5"])].iterrows():
    s1 = x.routes_c1.split("|") if isinstance(x.routes_c1, str) and x.routes_c1 else []
    s2 = x.routes_c2.split("|")
    l1 = (s1[0] if x.trecho == 1 else s1[-1]) if s1 else None
    if not s1: cl = "so caminhada"
    elif l1 == x.linha_lig: cl = "mesma linha, caminha ate o campus"
    elif modo_rt(l1) == "Onibus": cl = "onibus ate o campus"
    else: cl = f"outra linha de {modo_rt(l1)}"
    sen = "ponto_para_campus" if x.sentido == "ida" else "campus_para_ponto"
    pe = wm.get((x.campus, sen, x.est_any), np.nan)
    c1.append({"D": x.D, "classe": cl, "modo_c1": modo_rt(l1) if l1 else "", "estacao": x.est_any, "pe_estacao_campus_min": pe,
               "c2_bike_min": x.bike_min, "onibus_a_mais_c1": sum(modo_rt(i) == "Onibus" for i in s1) - sum(modo_rt(i) == "Onibus" for i in s2)})
C1 = pd.DataFrame(c1)
T4 = C1.groupby(["D", "classe"]).size().unstack(fill_value=0)
T4 = (100 * T4.div(T4.sum(1), axis=0)).round(1); T4["n"] = C1.groupby("D").size()
T4["mediana_pe_estacao_campus_min (C1 a pe)"] = C1.groupby("D").pe_estacao_campus_min.median()
T4["mediana_bike_entre_docas_min (C2)"] = C1.groupby("D").c2_bike_min.median()
T4["mediana_onibus_a_mais_C1"] = C1.groupby("D").onibus_a_mais_c1.median()
T4.to_csv(OUT / "04_D2_D5_C1.csv", encoding="utf-8")
C1.to_csv(OUT / "04_D2_D5_C1_pares.csv", index=False, encoding="utf-8")

# 5. D3, D6, D10: caminhada da estação de alta capacidade mais próxima ao campus e o que C1 usa na ponta do destino
rr = pd.read_sql("select campus, sentido, routes_c1 from rot_p3_resumo where routes_c1 is not null and routes_c1 <> ''", db)
rr["l"] = [s.split("|")[-1] if se == "ida" else s.split("|")[0] for s, se in zip(rr.routes_c1, rr.sentido)]
rr["m"] = rr.l.map(modo_rt); rr["D"] = rr.campus.map(DID)
T5 = (100 * pd.crosstab(rr.D, rr.m, normalize="index")).round(1).reindex([f"D{i}" for i in range(1, 11)])
T5.to_csv(OUT / "05_C1_modo_na_ponta_destino.csv", encoding="utf-8")

# 6. total dos 1.710
r["usa_metro"] = r.routes_c2.fillna("").map(lambda s: any(modo_rt(i) == "Metro" for i in s.split("|") if i))
lig = L.groupby("par").modo_lig.apply(lambda s: (s == "Metro").any())
ligd = LD.groupby("par").modo_lig.apply(lambda s: (s == "Metro").any())
T6 = {"%_C2_usa_metro": round(100 * r.usa_metro.mean(), 1), "n_C2_usa_metro": int(r.usa_metro.sum()),
      "%_bike_ligada_ao_metro_qualquer_ponta": round(100 * lig.reindex(r.par).fillna(False).mean(), 1), "n_lig_metro": int(lig.sum()),
      "%_bike_ligada_ao_metro_ponta_destino": round(100 * ligd.reindex(r.par).fillna(False).mean(), 1), "n_lig_metro_destino": int(ligd.sum()),
      "por_destino_%C2_usa_metro": (100 * r.groupby("D").usa_metro.mean()).round(1).to_dict()}
json.dump({"conferencia": chk, "total": T6}, open(OUT / "resultados.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 40); pd.set_option("display.max_colwidth", 80)
for nm, t in [("T1", T1), ("T2", T2), ("T4", T4), ("T5", T5)]: print("==", nm); print(t.to_string())
print("T6", T6)
