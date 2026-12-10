"""Roteia os trechos doca→doca usados nos C2 (todos os válidos) e no C3 no grafo de 01_grafo.py e mede, por trecho, a distância e o
tempo por tipo de infraestrutura (OSM), por LTS (arestas_lts.rds) e a infraestrutura paralela a ≤ 15 m. Compara o tempo com o pedal do modelo."""
import sys, pickle, json, numpy as np, pandas as pd, geopandas as gpd, pyreadr
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra, connected_components
from scipy.spatial import cKDTree
from shapely.geometry import LineString, MultiLineString
from shapely import STRtree
BASE, ARC, OUT = sys.argv[1:4]; P3 = f"{BASE}/roteamento_p3"; RC = f"{P3}/rede_cicloviaria_2026-12-09"; PEN = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0  # penalidade nos arcos sem infraestrutura (rota protegida); P3 = f"{BASE}/roteamento_p3"; RC = f"{P3}/rede_cicloviaria_2026-12-09"
e = pickle.load(open(ARC, "rb"))
# arcos dirigidos
s = ((e.z2 - e.z1) / e.comp_m.clip(lower=1)).clip(-0.3, 0.3)
f = lambda sl: np.exp(-3.5 * np.abs(sl + 0.05) + 0.175)
V = 12 / 3.6
vv = np.where(e.infra == "empurrando_via_rapida", 3.6 / 3.6, V)  # empurrar a bike a pé (3,6 km/h), como no modelo
fw = e.assign(a=e.u, b=e.v, t=e.comp_m / (vv * f(s)), sent=1)
bw = e.assign(a=e.v, b=e.u, t=e.comp_m / (vv * f(-s)), sent=-1)
e.loc[e.infra == "empurrando_via_rapida", "oneway"] = False; fw = fw.assign(oneway=e.oneway.values); bw = bw.assign(oneway=e.oneway.values)
fw = fw[~(fw.oneway & fw.rev)]; bw = bw[~(bw.oneway & ~bw.rev)]
d = pd.concat([fw, bw], ignore_index=True); d = d[d.comp_m > 0]
nid = pd.Index(pd.unique(np.r_[d.a.values, d.b.values])); d["ia"] = nid.get_indexer(d.a); d["ib"] = nid.get_indexer(d.b)
d["c"] = d.t * np.where(d.infra.isin(["sem", "empurrando_via_rapida"]), PEN, 1.0)
d = d.sort_values("c").drop_duplicates(["ia", "ib"]).reset_index(drop=True)
N = len(nid); G = csr_matrix((d.c.values, (d.ia.values, d.ib.values)), shape=(N, N))
eidx = {(a, b): i for i, (a, b) in enumerate(zip(d.ia.values, d.ib.values))}
nc, lab = connected_components(G, directed=True, connection="strong"); big = np.bincount(lab).argmax()
xy = pd.concat([d[["ia", "x1", "y1"]].set_axis(["i", "x", "y"], axis=1), d[["ib", "x2", "y2"]].set_axis(["i", "x", "y"], axis=1)])
# x1/y1 são do nó u (sentido da via); corrigir para o sentido do arco
xy = pd.concat([e[["u", "x1", "y1"]].set_axis(["n", "x", "y"], axis=1), e[["v", "x2", "y2"]].set_axis(["n", "x", "y"], axis=1)]).drop_duplicates("n").set_index("n")
NX = xy.reindex(nid).values
ok = np.where(lab == big)[0]; kd = cKDTree(NX[ok])
# LTS por via (máximo, conservador)
lts = list(pyreadr.read_r(f"{P3}/arestas_lts.rds").values())[0].groupby("osm_id").bicycle_lts.max()
d["lts"] = d.osm_id.map(lts).fillna(0).astype(int)
# infraestrutura paralela a <= 15 m (para arcos "sem")
inf = e[~e.infra.isin(["sem", "empurrando_via_rapida"])]
geoms = [LineString([(a, b), (c, dd)]) for a, b, c, dd in zip(inf.x1, inf.y1, inf.x2, inf.y2)]
ang_inf = np.arctan2(inf.y2 - inf.y1, inf.x2 - inf.x1).values; tree = STRtree(geoms); tipo_inf = inf.infra.values
# docas e pares
dc = pd.read_csv(f"{BASE}/../piloto_800x8/docas_20261112_1640.csv")
from pyproj import Transformer
tr = Transformer.from_crs(4326, 31983, always_xy=True); dx, dy = tr.transform(dc.lon.values, dc.lat.values)
dist, k = kd.query(np.c_[dx, dy]); dnode = dict(zip(dc.id, ok[k])); dsnap = dict(zip(dc.id, dist))
r = pd.read_csv(f"{RC}/entrada_c2_resumo.csv"); c = pd.read_csv(f"{RC}/entrada_c3_opcao_c.csv")
r = r[r.porta_s_c2.notna()]
legs = pd.concat([r[["ret1_c2", "dev1_c2"]].set_axis(["ret", "dev"], axis=1), r[["ret2_c2", "dev2_c2"]].set_axis(["ret", "dev"], axis=1),
                  c[c.porta_s_c.notna()][["ret", "dev"]]]).dropna().drop_duplicates().reset_index(drop=True)
print("trechos únicos", len(legs), "docas origem", legs.ret.nunique(), "snap máx m", round(max(dsnap[x] for x in pd.unique(legs[["ret","dev"]].values.ravel())), 1))
res = []; geo = []
for grp in np.array_split(legs.ret.unique(), max(1, legs.ret.nunique() // 40)):
    src = [dnode[x] for x in grp]
    D, P = dijkstra(G, indices=src, return_predecessors=True, limit=3600 * PEN)
    for i, sr in enumerate(grp):
        for dv in legs.loc[legs.ret == sr, "dev"]:
            t = dnode[dv]
            if not np.isfinite(D[i, t]): res.append({"ret": sr, "dev": dv, "rota_ok": False}); continue
            path = [t]
            while path[-1] != src[i]: path.append(P[i, path[-1]])
            path = path[::-1]; ix = [eidx[(a, b)] for a, b in zip(path[:-1], path[1:])]
            q = d.iloc[ix]
            # paralela
            par = np.zeros(len(q), bool); par_tipo = np.array(["sem"] * len(q), object)
            sem = np.where(q.infra.values == "sem")[0]
            if len(sem):
                mids = [LineString([(q.x1.values[j], q.y1.values[j]), (q.x2.values[j], q.y2.values[j])]) for j in sem]
                ang = np.arctan2(q.y2.values[sem] - q.y1.values[sem], q.x2.values[sem] - q.x1.values[sem])
                pi, ti = tree.query(mids, predicate="dwithin", distance=15)
                for a_, b_ in zip(pi, ti):
                    da = abs((ang[a_] - ang_inf[b_] + np.pi / 2) % np.pi - np.pi / 2)
                    if da < np.radians(30) and q.comp_m.values[sem[a_]] >= 5: par[sem[a_]] = True; par_tipo[sem[a_]] = tipo_inf[b_]
            row = {"ret": sr, "dev": dv, "rota_ok": True, "comp_m": q.comp_m.sum(), "tempo_s": q.t.sum(),
                   "subida_m": float(np.clip(np.where(q.sent > 0, q.z2 - q.z1, q.z1 - q.z2), 0, None).sum())}
            for k_ in ["ciclovia", "ciclofaixa", "ciclorrota", "passeio_compartilhado", "sem", "empurrando_via_rapida"]:
                m = q.infra.values == k_; row[f"m_{k_}"] = q.comp_m.values[m].sum(); row[f"s_{k_}"] = q.t.values[m].sum()
            for L in [0, 1, 2, 3, 4]: row[f"m_lts{L}"] = q.comp_m.values[q.lts.values == L].sum()
            row["m_paralela15"] = q.comp_m.values[par].sum()
            res.append(row)
            geo.append({"ret": sr, "dev": dv, "geometry": MultiLineString([[(x1, y1), (x2, y2)] for x1, y1, x2, y2 in zip(q.x1, q.y1, q.x2, q.y2)]),
                        "infra_seq": "|".join(q.infra.values), "pct_infra": 1 - row["m_sem"] / max(row["comp_m"], 1)})
    print("ok", len(res))
R = pd.DataFrame(res)
R["snap_ret_m"] = R.ret.map(dsnap); R["snap_dev_m"] = R.dev.map(dsnap)
# tempo do modelo (rede ac: relevo + Δ vias rápidas)
bd = pd.read_csv(f"{P3}/rede_p3s_ac_com_exec/bike_docas.csv"); dl = pd.read_csv(f"{P3}/rede_p3s_ac_com_exec/bike_delta_vias_rapidas.csv")[["from_id", "to_id", "delta"]]
bd = bd.merge(dl, on=["from_id", "to_id"], how="left"); bd["pedal_modelo_min"] = bd.travel_time_p50 + bd.delta.fillna(0)
b30 = pd.read_csv(f"{P3}/rede_p3s_com_exec/bike_docas_30min_fabdem.csv").rename(columns={"travel_time_p50": "pedal30"})
R = R.merge(bd[["from_id", "to_id", "pedal_modelo_min", "delta"]].rename(columns={"from_id": "ret", "to_id": "dev"}), on=["ret", "dev"], how="left")
R.to_csv(OUT, index=False)
g = gpd.GeoDataFrame(geo, crs=31983); g["geometry"] = g.geometry.line_merge() if hasattr(g.geometry, "line_merge") else g.geometry
g.drop(columns="infra_seq").to_file(OUT.replace(".csv", ".gpkg"), layer="trechos_bike"); print(R.describe().T.round(2).to_string())
