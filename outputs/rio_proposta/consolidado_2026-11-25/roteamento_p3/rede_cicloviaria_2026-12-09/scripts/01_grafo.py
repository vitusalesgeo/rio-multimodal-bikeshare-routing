"""Grafo cicloviário a partir do mesmo rio.osm.pbf da rede P3 (rede_p3s_ac_com_exec, com regras de acesso), com classificação de
infraestrutura OSM por via, sem vias rápidas (vias_rapidas_regra.csv), custo = tempo a 12 km/h × fator de Tobler pela declividade (MDT FABDEM)."""
import sys, pickle, numpy as np, pandas as pd, osmium, rasterio
from pyproj import Transformer
BASE = sys.argv[1]; OUT = sys.argv[2]
P3 = f"{BASE}/roteamento_p3"
rap = set(pd.read_csv(f"{P3}/vias_rapidas_regra.csv").osm_id.astype(int))
BIKE_HW = {"primary","primary_link","secondary","secondary_link","tertiary","tertiary_link","unclassified","residential","living_street",
           "service","road","track","cycleway","path","trunk","trunk_link","pedestrian","footway","bridleway"}
NO = {"no","private","permit","customers","delivery","agricultural","forestry","use_sidepath"}
def infra(t):
    hw = t.get("highway")
    vals = [t.get(k, "") for k in ("cycleway","cycleway:both","cycleway:left","cycleway:right")]
    if hw == "cycleway": return "ciclovia"
    if any(v in ("track","opposite_track") for v in vals): return "ciclovia"
    if hw in ("path","footway","pedestrian") and t.get("bicycle") == "designated": return "passeio_compartilhado"
    if any(v in ("lane","opposite_lane","buffered_lane") for v in vals): return "ciclofaixa"
    if any(v in ("shared_lane","share_busway","opposite_share_busway","shared") for v in vals) or t.get("bicycle_road") == "yes" or t.get("cyclestreet") == "yes": return "ciclorrota"
    return "sem"
def permitido(t, wid):
    hw = t.get("highway"); b = t.get("bicycle"); acc = t.get("access")
    if wid in rap: return "empurra" if (hw not in ("motorway","motorway_link") or t.get("foot") in ("yes","designated")) and t.get("foot") != "no" else False
    if hw not in BIKE_HW and b not in ("yes","designated"): return False
    if b in NO or b == "dismount": return False
    if hw in ("footway","pedestrian") and b not in ("yes","designated","permissive"): return False
    if acc in NO and b not in ("yes","designated","permissive"): return False
    return True
class H(osmium.SimpleHandler):
    def __init__(s): super().__init__(); s.w = []
    def way(s, w):
        t = {k.k: k.v for k in w.tags}
        if "highway" not in t or t.get("area") == "yes": return
        pm = permitido(t, w.id)
        if not pm: return
        try: nodes = [(n.ref, n.lon, n.lat) for n in w.nodes]
        except osmium.InvalidLocationError: return
        ow = t.get("oneway"); obk = t.get("oneway:bicycle"); cy = [t.get(k,"") for k in ("cycleway","cycleway:left","cycleway:right")]
        one = (ow in ("yes","1","-1") or t.get("junction") == "roundabout") and obk != "no" and not any(v.startswith("opposite") for v in cy)
        if t.get("highway") in ("cycleway","path","footway","pedestrian"): one = one and obk == "yes"
        s.w.append((w.id, t.get("highway"), "empurrando_via_rapida" if pm == "empurra" else infra(t), one, ow == "-1", t.get("name",""), nodes))
h = H(); h.apply_file(f"{P3}/rede_p3s_ac_com_exec/rio.osm.pbf", locations=True)
tr = Transformer.from_crs(4326, 31983, always_xy=True)
dem = rasterio.open(f"{P3}/rede_p3s_ac_com_exec/mdt_fabdem.tif"); trd = Transformer.from_crs(4326, dem.crs, always_xy=True)
rows = []
for wid, hw, inf, one, rev, nm, nodes in h.w:
    for (a, x1, y1), (b, x2, y2) in zip(nodes[:-1], nodes[1:]):
        rows.append((wid, hw, inf, one, rev, nm, a, b, x1, y1, x2, y2))
e = pd.DataFrame(rows, columns=["osm_id","highway","infra","oneway","rev","nome","u","v","lon1","lat1","lon2","lat2"])
e["x1"], e["y1"] = tr.transform(e.lon1.values, e.lat1.values); e["x2"], e["y2"] = tr.transform(e.lon2.values, e.lat2.values)
e["comp_m"] = np.hypot(e.x2 - e.x1, e.y2 - e.y1)
def z(lon, lat):
    xx, yy = trd.transform(lon, lat); v = np.array([p[0] for p in dem.sample(zip(xx, yy))], float); v[v < -100] = np.nan; return v
e["z1"] = z(e.lon1.values, e.lat1.values); e["z2"] = z(e.lon2.values, e.lat2.values)
e[["z1","z2"]] = e[["z1","z2"]].fillna(0)
pickle.dump(e, open(OUT, "wb"))
print(len(h.w), "vias;", len(e), "arcos;", e.groupby("infra").comp_m.sum().div(1000).round(1).to_dict())
