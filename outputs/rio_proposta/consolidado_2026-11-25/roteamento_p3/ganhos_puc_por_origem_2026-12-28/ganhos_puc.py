"""28/12/2026. De onde vêm os ganhos da PUC-Rio (D5 = P07)? Pergunta: a futura estação Gávea (Linha 4, ligada só a São Conrado)
reduziria parte deles? Só leitura do banco e dos lotes de roteamento já existentes (nada é roteado de novo).
Ganhos = ganho_confirmado = 1 em rot_p3_resumo (1.710; mu = 0,6). Trechos, ponta e docas como em
ligacao_campus_alta_capacidade_2026-12-28/03_analisar.py. Estações de embarque/desembarque de cada viagem: colunas boards/alights
dos arquivos pareto_*.csv dos lotes (mesma origem, destino, sentido, linhas e docas do caminho escolhido em C2).
AP da residência: sjoin com basemap/areas_planejamento_rio.gpkg; bairro: NM_BAIRRO da amostra.
Uso: python ganhos_puc.py <pasta consolidado_2026-11-25>."""
import sys, json, sqlite3, zipfile
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd

CONS = Path(sys.argv[1]); OUT = Path(__file__).resolve().parent; P3 = CONS / "roteamento_p3"
db = sqlite3.connect(f"file:{(CONS / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
CAMPUS = "P07"

# ---- conferência: 1.710 ganhos, D5 = 51,7%
allg = pd.read_sql("select campus from rot_p3_resumo where ganho_confirmado = 1", db)
r = pd.read_sql("select origem_res, campus, sentido, partida_s, routes_c2, routes_orig_c2, pattern_c2, ganho_confirmado, ganho_janela_s, "
                "ret1_c2, dev1_c2, ret2_c2, dev2_c2 from rot_p3_resumo where campus = ?", db, params=(CAMPUS,))
exc = pd.read_csv(P3 / "pares_excluidos_proximos.csv"); n_exc = int((exc.campus == CAMPUS).sum())
r["g"] = r.ganho_confirmado.fillna(0).astype(bool)
chk = {"ganhos_total": int(len(allg)), "ganhos_D5": int(r.g.sum()), "pct_D5_dos_ganhos": round(100 * r.g.sum() / len(allg), 1),
       "pares_D5_roteados": int(len(r)), "pares_D5_excluidos_proximos (x2 sentidos)": n_exc,
       "pct_D5_com_ganho": round(100 * r.g.mean(), 1)}
print("conferencia", chk)

# ---- AP e bairro da residência
a = pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv")
ap = gpd.read_file(CONS / "artigo_jtg_2026-12-01/basemap/areas_planejamento_rio.gpkg")
A = gpd.GeoDataFrame(a[["id", "NM_BAIRRO", "lat", "lon"]], geometry=gpd.points_from_xy(a.lon, a.lat), crs=4326).to_crs(ap.crs)
A = gpd.sjoin(A, ap[["AP", "geometry"]], how="left", predicate="within")
miss = A.AP.isna()
if miss.any():  # pontos na borda: AP mais próxima
    A.loc[miss, "AP"] = gpd.sjoin_nearest(A.loc[miss, ["id", "geometry"]], ap[["AP", "geometry"]]).AP.values
A = A.drop_duplicates("id").set_index("id")
BARRA = {"Barra da Tijuca", "Recreio dos Bandeirantes", "Joá", "Itanhangá", "Camorim", "Vargem Pequena", "Vargem Grande", "Grumari"}
SCR = {"São Conrado", "Rocinha", "Vidigal"}
TIJ = {"Tijuca", "Alto da Boa Vista", "Praça da Bandeira", "Maracanã", "Vila Isabel", "Andaraí", "Grajaú"}
def grupo(ap_, b):
    if ap_ == "AP4": return "AP4 Barra/Recreio/Joá/Itanhangá*" if b in BARRA else "AP4 Jacarepaguá (região)"
    if ap_ == "AP2": return "AP2 São Conrado/Rocinha/Vidigal" if b in SCR else ("AP2 Tijuca/Vila Isabel" if b in TIJ else "AP2 Zona Sul restante")
    return ap_
A["grupo"] = [grupo(x, b) for x, b in zip(A.AP, A.NM_BAIRRO)]
r["grupo"] = r.origem_res.map(A.grupo); r["bairro"] = r.origem_res.map(A.NM_BAIRRO)
ORD = ["AP1", "AP2 Zona Sul restante", "AP2 São Conrado/Rocinha/Vidigal", "AP2 Tijuca/Vila Isabel", "AP3",
       "AP4 Barra/Recreio/Joá/Itanhangá*", "AP4 Jacarepaguá (região)", "AP5"]

# ---- 1. por grupo e sentido (D5 tem doca: universo completo = pares roteados)
t = r.groupby(["grupo", "sentido"]).agg(pares=("g", "size"), ganhos=("g", "sum")).unstack("sentido").fillna(0)
T1 = pd.DataFrame(index=ORD)
for s in ("ida", "volta"):
    T1[f"ganhos_{s}"] = t[("ganhos", s)]; T1[f"pares_{s}"] = t[("pares", s)]
    T1[f"%_{s}"] = (100 * T1[f"ganhos_{s}"] / T1[f"pares_{s}"]).round(1)
T1["ganhos"] = T1.ganhos_ida + T1.ganhos_volta; T1["pares"] = T1.pares_ida + T1.pares_volta
T1["%"] = (100 * T1.ganhos / T1.pares).round(1); T1["%_dos_ganhos_D5"] = (100 * T1.ganhos / r.g.sum()).round(1)
T1.loc["Total"] = T1.sum(numeric_only=True)
for c in ("%_ida", "%_volta", "%"):
    s = c.replace("%", "").strip("_"); s = f"_{s}" if s else ""
    T1.loc["Total", c] = round(100 * T1.loc["Total", f"ganhos{s}"] / T1.loc["Total", f"pares{s}"], 1)
T1.loc["Total", "%_dos_ganhos_D5"] = 100.0
T1 = T1.fillna(0)
for c in T1.columns:
    if not c.startswith("%"): T1[c] = T1[c].astype(int)
T1.to_csv(OUT / "01_D5_por_origem_sentido.csv", encoding="utf-8")

# ---- GTFS: modo da linha e estação (parent_station) de cada parada
z = zipfile.ZipFile(P3 / "rede_p3s_ac_com_exec/rio_integrado_novembro_2026_conectores.zip")
rtp = pd.read_csv(z.open("routes.txt"), dtype=str).set_index("route_id").route_type.to_dict()
MT = {"0": "VLT", "1": "Metro", "2": "Trem", "702": "BRT"}; modo = lambda x: MT.get(rtp.get(x, ""), "Onibus")
st = pd.read_csv(z.open("stops.txt"), dtype=str).set_index("stop_id")
par_ = st.parent_station.where(st.parent_station.notna() & (st.parent_station != ""), st.index.to_series())
nome = par_.map(st.stop_name).fillna(st.stop_name).to_dict()

# ---- paradas do caminho C2 escolhido: lotes pareto (todas as rodadas das redes usadas no pós-processamento), só P07
CH = ["origem_res", "campus", "sentido", "partida_s", "routes", "ret1", "dev1", "ret2", "dev2", "boards", "alights"]
fs = [f for d in ("rede_p3s_com_exec", "rede_p3s_ac_com_exec", "rede_p3s_acv_com_exec", "rede_p3s_jb_com_exec")
      for f in (P3 / d).glob("lotes_*/pareto_*.csv")]
L = []
for f in fs:
    x = pd.read_csv(f, usecols=lambda c: c in CH, dtype=str)
    x = x[x.campus == CAMPUS]
    if len(x): L.append(x)
PA = pd.concat(L, ignore_index=True).dropna(subset=["routes", "boards"])
nz = lambda v: "" if pd.isna(v) or v == "" else str(v).removesuffix(".0")
for c in ("ret1", "dev1", "ret2", "dev2"): PA[c] = PA[c].map(nz)
PA["k"] = PA.origem_res + "|" + PA.sentido + "|" + PA.routes + "|" + PA.ret1 + "|" + PA.dev1 + "|" + PA.ret2 + "|" + PA.dev2
PA["bk"] = PA.boards + "#" + PA.alights
print("arquivos pareto lidos", len(fs), "linhas P07", len(PA))

G = r[r.g].copy()
for c in ("ret1_c2", "dev1_c2", "ret2_c2", "dev2_c2"): G[c] = G[c].map(nz)
def chave(rt): return G.origem_res + "|" + G.sentido + "|" + rt.fillna("") + "|" + G.ret1_c2 + "|" + G.dev1_c2 + "|" + G.ret2_c2 + "|" + G.dev2_c2
G["k1"] = chave(G.routes_c2); G["k2"] = chave(G.routes_orig_c2)
G["ps"] = G.partida_s.map(nz)
# por chave: paradas mais frequentes, preferindo a mesma partida
cnt = PA.groupby(["k", "bk"]).size().rename("n").reset_index().sort_values("n", ascending=False).drop_duplicates("k").set_index("k").bk
PA["kp"] = PA.k + "@" + PA.partida_s.map(nz)
cntp = PA.groupby(["kp", "bk"]).size().rename("n").reset_index().sort_values("n", ascending=False).drop_duplicates("kp").set_index("kp").bk
G["bk"] = (G.k1 + "@" + G.ps).map(cntp)
for alt in (G.k1, G.k2 + "@" + G.ps, G.k2):
    m = G.bk.isna(); src = cntp if "@" in str(alt.iloc[0]) else cnt; G.loc[m, "bk"] = alt[m].map(src)
G["rt_use"] = np.where((G.k1 + "@" + G.ps).isin(cntp.index) | G.k1.isin(cnt.index), G.routes_c2, G.routes_orig_c2)
print("ganhos D5 com paradas encontradas", int(G.bk.notna().sum()), "de", len(G))

# ---- trecho de bicicleta na ponta do destino e a estação/linha ligada a ele
p = G.pattern_c2.astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(2)
# pattern: 1o dígito = bike no início, 2o = bike no fim. Ponta do destino: ida -> fim; volta -> início
G["bike_dest"] = np.where(G.sentido == "ida", p.str[1] == "1", p.str[0] == "1")
rows = []
for _, x in G.iterrows():
    d = {"origem_res": x.origem_res, "sentido": x.sentido, "grupo": x.grupo, "bairro": x.bairro, "ganho_min": x.ganho_janela_s / 60,
         "bike_dest": bool(x.bike_dest), "paradas": isinstance(x.bk, str)}
    rts = x.rt_use.split("|") if isinstance(x.rt_use, str) and x.rt_use else []
    if rts and isinstance(x.bk, str):
        bo, al = [s.split("|") for s in x.bk.split("#")]
        i = len(rts) - 1 if x.sentido == "ida" else 0            # viagem ligada à bicicleta da ponta do destino
        lig_stop = al[i] if x.sentido == "ida" else bo[i]; outra = bo[i] if x.sentido == "ida" else al[i]
        d.update({"linha_lig": rts[i], "modo_lig": modo(rts[i]), "estacao_lig": nome.get(lig_stop, lig_stop),
                  "outra_ponta_viagem": nome.get(outra, outra),
                  "embarque_inicial": nome.get(bo[0], bo[0]), "modo_inicial": modo(rts[0]),
                  "linhas": " > ".join(f"{modo(q)}:{q}" for q in rts)})
    elif rts:
        d.update({"linha_lig": rts[-1] if x.sentido == "ida" else rts[0]}); d["modo_lig"] = modo(d["linha_lig"])
    rows.append(d)
D = pd.DataFrame(rows); D.to_csv(OUT / "00_D5_ganhos_detalhe.csv", index=False, encoding="utf-8")

# ---- 2. ganhos com bicicleta na ponta do destino: estação ligada à bicicleta
B = D[D.bike_dest]
lab = np.where(B.modo_lig == "Metro", "Metrô " + B.estacao_lig.fillna("?"),
               np.where(B.modo_lig.isna(), "sem transporte público", B.modo_lig.fillna("") + " " + B.estacao_lig.fillna("")))
T2 = pd.Series(lab).value_counts().rename("ganhos").to_frame(); T2["%"] = (100 * T2.ganhos / len(B)).round(1)
T2.loc["Total"] = [len(B), 100.0]
T2.to_csv(OUT / "02_D5_estacao_ligada_bike_destino.csv", encoding="utf-8")

# ---- 3-4. ganhos que usam Antero de Quental: lado de chegada pelo metrô
AQ = B[(B.modo_lig == "Metro") & B.estacao_lig.fillna("").str.contains("Antero", case=False)].copy()
OESTE = ("Jardim Oceânico", "São Conrado")
AQ["lado"] = np.where(AQ.outra_ponta_viagem.fillna("").str.contains("|".join(OESTE), case=False), "oeste (Jardim Oceânico/São Conrado)",
                      "leste (Ipanema, Zona Sul, Centro, Tijuca, Zona Norte)")
AQ.loc[AQ.outra_ponta_viagem.isna(), "lado"] = "sem paradas"
T3 = AQ.groupby("lado").agg(ganhos=("ganho_min", "size"), ganho_mediano_min=("ganho_min", "median"))
T3["%"] = (100 * T3.ganhos / len(AQ)).round(1); T3.loc["Total"] = [len(AQ), AQ.ganho_min.median(), 100.0]
T3["ganho_mediano_min"] = T3.ganho_mediano_min.round(1)
T3b = AQ.groupby(["lado", "outra_ponta_viagem"]).size().rename("ganhos").reset_index().sort_values(["lado", "ganhos"], ascending=[True, False])
T3c = pd.crosstab(AQ.grupo, [AQ.lado, AQ.sentido]).reindex([g for g in ORD if g in set(AQ.grupo)])
T3.to_csv(OUT / "03_D5_antero_lado.csv", encoding="utf-8"); T3b.to_csv(OUT / "03b_D5_antero_estacao_outra_ponta.csv", index=False, encoding="utf-8")
T3c.to_csv(OUT / "03c_D5_antero_lado_por_origem.csv", encoding="utf-8")

json.dump({"conferencia": chk, "ganhos_com_paradas": int(G.bk.notna().sum()), "ganhos_bike_ponta_destino": int(len(B)),
           "ganhos_antero": int(len(AQ))}, open(OUT / "resultados.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
for nm, tt in [("T1", T1), ("T2", T2), ("T3", T3), ("T3b", T3b), ("T3c", T3c)]: print("==", nm); print(tt.to_string())
