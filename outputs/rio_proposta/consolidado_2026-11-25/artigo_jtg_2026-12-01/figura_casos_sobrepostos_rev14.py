"""rev14 (11/12/2026): mar e baías com cor de água no mapa-base (mapa_osm.py + basemap/mar_osm.wkb). Cópia da rev13 (preservada)."""
"""rev13 (11/12/2026): rótulos dos quadros (a.1, d.2…) no mapa geral postos em área livre, com linha-guia quando afastados. Cópia da rev12 (preservada)."""
"""rev12 (11/12/2026): legenda completa em (a), (b), (c) e (d). Cópia da rev11 (preservada)."""
"""rev11 (11/12/2026, pedido do victor): rótulos da grade com a coordenada UTM completa em metros (683000, não 683). Cópia da rev10 (preservada)."""
"""rev10 (11/12/2026, pedido do victor): grade com ~3-5 linhas por eixo; em a, c, d o mapa geral ocupa a largura e todos os quadros
ficam numa faixa abaixo; caminhada de C1 em cinza-escuro tracejado com halo. Cópia de figura_casos_sobrepostos_rev9.py (preservado).
"""
"""Rev9 (11/12/2026, pedidos do victor): cópia da rev8 (preservada). (1) Caminhadas e pedais cortados entre os pontos de partida e chegada:
o detailed_itineraries do r5r devolve as arestas inteiras das pontas (o corte era feito em 03_montar_kml.py e não nesta figura), o que
desenhava trechos de ida e volta além da parada/doca/casa; o comprimento cortado bate com o tempo do roteador (diagnóstico em
exemplos_kml_p3_v9_2026-12-10_destinos/21_diag_caminhadas_fig7.py). (2) Mapa geral recortado ao percurso (proporção do traçado), com
grade UTM em km, seta de norte e escala. (3) Paradas e estações de embarque/desembarque e paradas intermediárias das linhas usadas.
(4) Quadros de detalhe = grupos de eventos (trocas de modo, transferências, docas, chegada), um por local, rotulados A1, A2… (letra do caso
+ número), sem quadros de quadros; arestas caminháveis da rede R5 em cinza fino nos quadros. Saídas *_overlay_rev9."""
"""Rev7 (10/12/2026, pedido do victor via projeto): coluna da direita com os quadros principais menores e, abaixo, dois quadros de detalhe escolhidos automaticamente onde há mais nós por área (trocas de modo, acesso à doca, trechos sobrepostos), com retângulo e letra no quadro de origem; docas do Bike Rio com símbolo próprio (usadas em C2 em destaque, demais docas discretas). Com 3 ou mais quadros principais mantém a grade 2 x 2 e só usa os espaços livres. Base: rev6, abaixo.
Rev6 (10/12/2026, pedidos do victor): rótulos dos passos sempre deslocados com linha-guia, na posição candidata que menos encosta em linhas percorridas, estrela/losango e outros rótulos; letra do quadro ampliado sempre dentro da área visível do mapa geral. Base: rev5, abaixo.
Rev5 (10/12/2026): cópia de figura_casos_sobrepostos_rev4.py (preservado) com a ortofoto 2024 do IPP (Mosaico de true-ortofotos 2024, IPP/PCRJ, CC BY 4.0; mesmo serviço de fig_predios_ortofoto.py) por cima do basemap e por baixo dos itinerários, em baixa opacidade. Basemap inalterado. Saídas *_overlay_rev5."""
"""Rev4 (10/12/2026): cópia de figura_casos_sobrepostos_rev3.py (preservado) lendo exemplos_kml_p3_v9_2026-12-10_destinos: os 4 casos em destinos distintos (D6, D5, D8, D2). Saídas *_overlay_rev4."""
"""Rev3 (10/12/2026): cópia de figura_casos_sobrepostos_rev2.py (preservado) lendo exemplos_kml_p3_v9_2026-12-10_destinos; caso (c) trocado por O0395 (Lapa) -> P07, volta. Saídas *_overlay_rev3."""
"""Rev2 (10/12/2026): cópia de figura_casos_sobrepostos.py (preservado) lendo roteamento_p3/exemplos_kml_p3_v9_2026-12-10_destinos;
caso (a) trocado por O0464 (Barros Filho) -> P07, volta (ganho mantido com E5/E6 e nos 12 dias GPS). Saídas *_overlay_rev2."""
"""Fig. 7 redesenhada (09/12/2026): C1 e C2 sobrepostos num só mapa, com quadros ampliados nos locais de transferência.
Funções de dados copiadas de figura_casos_detalhados.py (preservado). Saídas novas: figuras/fig7_case_{a,b,c,d}_overlay_rev1.pdf/.png."""
from pathlib import Path
import sys
import textwrap
import zipfile

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import numpy as np
import pandas as pd
from shapely import wkt as swkt
from shapely.geometry import Point, box as sbox
from shapely.ops import unary_union

D = Path(__file__).resolve().parent; OUT = D / "figuras"
sys.path.insert(0, str(D))
from mapa_osm import draw_base
import hashlib, urllib.parse, urllib.request
from PIL import Image as _Img
_ORT = Path(__file__).resolve().parent / "figuras" / "ortofotos_ipp2024" / "fig7"; _ORT.mkdir(parents=True, exist_ok=True)
_SERV = "https://pgeo3.rio.rj.gov.br/arcgis/rest/services/Imagens/Mosaico_2024/ImageServer/exportImage"
def ortofoto(ax, bb, px, alpha):
    """Ortofoto IPP 2024 por cima do basemap (zorder 2.7, abaixo dos itinerários, que começam em 3), dessaturada e translúcida."""
    k = hashlib.md5(f"{bb[0]:.0f},{bb[1]:.0f},{bb[2]:.0f},{bb[3]:.0f},{px}".encode()).hexdigest()[:12]; f = _ORT / f"{k}.jpg"
    if not f.exists():
        w = bb[2] - bb[0]; h = bb[3] - bb[1]; sz = f"{px},{max(1, int(round(px * h / w)))}"
        q = urllib.parse.urlencode({"bbox": f"{bb[0]},{bb[1]},{bb[2]},{bb[3]}", "bboxSR": 31983, "imageSR": 31983, "size": sz,
                                    "format": "jpg", "compressionQuality": 85, "f": "image"})
        req = urllib.request.Request(f"{_SERV}?{q}", headers={"User-Agent": "AcademicFigureScript/1.0"})
        with urllib.request.urlopen(req, timeout=180) as r_:
            b_ = r_.read()
        if not b_.startswith(b"\xff\xd8"):
            raise RuntimeError(f"ortofoto: resposta não é JPEG: {b_[:200]!r}")
        f.write_bytes(b_)
    im = np.asarray(_Img.open(f).convert("L").convert("RGB"))
    ax.imshow(im, extent=(bb[0], bb[2], bb[1], bb[3]), origin="upper", alpha=alpha, zorder=2.7, interpolation="bilinear", rasterized=True)

CONS = D.parent; P3 = CONS / "roteamento_p3"; ROOT = CONS.parent; EX = P3 / "exemplos_kml_p3_v9_2026-12-10_destinos"
BLUE, ORANGE, AQUA, VIOLET = "#2a78d6", "#eb6834", "#1baf7a", "#6250d6"
INK, INK2, MUTED, BASE = "#0b0b0b", "#52514e", "#898781", "#c3c2b7"
C1WALK = "#4a4a4a"
MODE_COL = {"bus": BLUE, "rail": VIOLET, "brt": AQUA, "bike": ORANGE, "walk": INK2}
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"], "font.size": 8})
CRS = 31983
HALO = [pe.withStroke(linewidth=2.2, foreground="white")]

z = zipfile.ZipFile(P3 / "rede_p3s_com_exec/rio_integrado_novembro_2026_conectores.zip")
routes = pd.read_csv(z.open("routes.txt"), dtype=str).set_index("route_id")
stops = pd.read_csv(z.open("stops.txt"), dtype=str).set_index("stop_id")
stops_g = gpd.GeoSeries(gpd.points_from_xy(stops.stop_lon.astype(float), stops.stop_lat.astype(float)), index=stops.index, crs=4326).to_crs(CRS)
docas = pd.read_csv(ROOT / "piloto_800x8/docas_20261112_1640.csv").drop_duplicates("id").set_index("id")
docas_g = gpd.GeoSeries(gpd.points_from_xy(docas.lon, docas.lat), index=docas.index, crs=4326).to_crs(CRS)
pr = pd.read_csv(ROOT / "banco_analitico/universo_v2/pontos_roteamento.csv").set_index("id")
pr_g = gpd.GeoSeries(gpd.points_from_xy(pr.lon, pr.lat), index=pr.index, crs=4326).to_crs(CRS)
amo = pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv").set_index("id")
CAMPUS = {"P01": "UFRJ Fundão", "P03": "UFRJ Praia Vermelha", "P05": "UERJ Maracanã", "P06": "UERJ Zona Oeste", "P07": "PUC-Rio", "P09": "UFRJ Centro", "P10": "CEFET/RJ", "P11": "IFRJ Realengo", "P12": "UNISUAM", "P13": "UVA Barra"}


def nome_linha(rid):
    r_ = routes.loc[rid]; t = r_.route_type; s = str(r_.route_short_name)
    if t == "2":
        return "rail", "Train " + s.replace("T_", "").replace("_", " ").title()
    if t == "1":
        return "rail", "Metro"
    if t == "0":
        return "rail", "Light rail " + s
    if t == "702":
        return "brt", "BRT " + s
    return "bus", ("Exec. bus " if rid.startswith("E") else "Bus ") + s.replace("LECD", "")


def nome_local_base(i):
    if i in stops.index:
        n = str(stops.loc[i, "stop_name"]).replace(" :: Plataforma ", ", platform ").replace(" :: Plat. ", ", platform ").replace(" :: ", ", ")
        return n if len(n) <= 60 else n[:59] + "…"
    if i in docas.index:
        return "dock " + str(docas.loc[i, "nome_estacao"]).split(" - ", 1)[-1]
    if i in pr.index:
        return CAMPUS.get(i, i) + " (building)"
    return "residence"


def ponto(i):
    for g in (stops_g, docas_g, pr_g):
        if i in g.index:
            return g.loc[i]
    if i in amo.index:
        return gpd.GeoSeries([Point(amo.loc[i, "lon"], amo.loc[i, "lat"])], crs=4326).to_crs(CRS)[0]
    return None


def geo(w):
    return gpd.GeoSeries([swkt.loads(x) for x in w], crs=4326).to_crs(CRS)


def hhmm(s):
    m = int(round(s / 60)); return f"{m // 60:02d}:{m % 60:02d}"


from shapely.ops import substring as _substring
def corta(g, pa, pb, minutos=None, modo="WALK", tol=3.0):
    """rev9: tira das pontas da geometria do r5r o trecho além do ponto de partida/chegada. O detailed_itineraries devolve as arestas
    das pontas inteiras, embora a viagem comece e termine no ponto de ligação (meio da aresta): sem o corte, a figura mostra idas e
    voltas que o roteador não percorre. Corta no ponto da linha mais próximo da partida (primeira ocorrência) e da chegada (última).
    Conferido em 21_diag_caminhadas_fig7.py: o comprimento cortado bate com o tempo do roteador na maioria dos trechos."""
    if g is None or pa is None or pb is None or g.geom_type != "LineString":
        return g
    L = g.length; s = np.append(np.arange(0, L, 1.0), L)
    P = [g.interpolate(x) for x in s]
    da = np.array([pa.distance(p) for p in P]); db = np.array([pb.distance(p) for p in P])
    s0 = s[np.argmax(da <= da.min() + tol)]
    s1 = s[len(db) - 1 - np.argmax((db <= db.min() + tol)[::-1])]
    return _substring(g, s0, s1) if s1 - s0 >= 1 else g


_TRIPS = {}
def paradas_viagem(ex, c):
    """rev9: (stop_id, papel) das paradas servidas por cada viagem entre embarque e desembarque (stop_times do GTFS, com cache)."""
    tp = pd.read_csv(EX / f"tp_{ex}_{c}.csv", dtype={"route_id": str, "board_stop_id": str, "alight_stop_id": str}).sort_values("ride_index")
    sh = pd.read_csv(EX / f"shapes_{ex}_{c}.csv", dtype={"trip_id": str}).drop_duplicates("ride_index").set_index("ride_index")
    out = []
    for _, r_ in tp.iterrows():
        tr = sh.loc[r_.ride_index, "trip_id"]; seq = _TRIPS.get(tr, [])
        ids = list(seq)
        if r_.board_stop_id in ids and r_.alight_stop_id in ids:
            i0, i1 = ids.index(r_.board_stop_id), len(ids) - 1 - ids[::-1].index(r_.alight_stop_id)
            out += [(s_, nome_linha(r_.route_id)[0]) for s_ in ids[i0 + 1:i1]]
    return out


def _carrega_trips(casos_):
    cache = OUT / "fig7_paradas_viagens_rev9.csv"
    if cache.exists():
        st_ = pd.read_csv(cache, dtype=str)
    else:
        alvo = set()
        for _, ex, *_r in casos_:
            for c in ("C1", "C2"):
                alvo |= set(pd.read_csv(EX / f"shapes_{ex}_{c}.csv", dtype={"trip_id": str}).trip_id)
        parts = []
        for ch in pd.read_csv(z.open("stop_times.txt"), dtype=str, usecols=["trip_id", "stop_id", "stop_sequence"], chunksize=2_000_000):
            parts.append(ch[ch.trip_id.isin(alvo)])
        st_ = pd.concat(parts); st_.to_csv(cache, index=False)
    st_["stop_sequence"] = st_.stop_sequence.astype(int)
    for tr, g_ in st_.sort_values("stop_sequence").groupby("trip_id"):
        _TRIPS[tr] = list(g_.stop_id)


def itinerario(csv, ex, c):
    """Lista de passos: dict(kind, t, dur, a, b, label, mode, geom, wait)."""
    e = pd.read_csv(EX / csv, dtype={"pattern_c2": str}).set_index("ex_id").loc[ex]
    pattern = str(e.pattern_c2).zfill(2); partida = int(e.partida_urbana_s)
    tp = pd.read_csv(EX / f"tp_{ex}_{c}.csv", dtype={"route_id": str}).sort_values("ride_index").reset_index(drop=True)
    sh = pd.read_csv(EX / f"shapes_{ex}_{c}.csv").drop_duplicates("ride_index").set_index("ride_index")
    rua = pd.read_csv(EX / "rua.csv"); rua = rua[(rua.ex_id == ex) & (rua.c == c)].sort_values("ordem").reset_index(drop=True)
    rua["g"] = [corta(g_, ponto(a_), ponto(b_), m_, md_) for g_, a_, b_, m_, md_ in zip(geo(rua.wkt), rua.a, rua.b, rua.duracao_min, rua.modo)]  # rev9
    pre = c == "C2" and pattern[0] == "1"; pos = c == "C2" and pattern[1] == "1"
    bikes = rua[rua.modo == "BICYCLE"]
    steps = []
    t0 = int(tp.departure_sec.iloc[0])
    if pre:
        b = bikes.iloc[0]; w = rua[rua.ordem < b.ordem]
        seq = [("walk", r_.a, r_.b, r_.duracao_min * 60, r_.g) for _, r_ in w.iterrows()]
        seq += [("op", b.a, b.a, 30, None), ("bike", b.a, b.b, b.duracao_min * 60, b.g), ("op", b.b, b.b, 30, None)]
        tot = sum(s[3] for s in seq); f = (t0 - partida) / tot if t0 > partida else 1.0
        t = t0 - tot * f
        for k, a, bb, d, g in seq:
            steps.append(dict(kind=k, t=t, dur=d * f, a=a, b=bb, geom=g, mode=k if k != "op" else "bike")); t += d * f
    first_board = tp.board_stop_id.iloc[0]; last_alight = tp.alight_stop_id.iloc[-1]
    # acesso
    acc = rua[(rua.modo == "WALK") & (rua.b == first_board)]
    a_acc = acc.a.iloc[0] if len(acc) else (steps[-1]["b"] if steps else e.o)
    t = t0
    steps.append(dict(kind="walk", t=t, dur=float(tp.access_sec.iloc[0]), a=a_acc, b=first_board,
                      geom=acc.g.iloc[0] if len(acc) else None, mode="walk")); t += tp.access_sec.iloc[0]
    # transferências: caminhadas da rua entre desembarque i e embarque i+1, repartidas na proporção da rua
    trans = []
    for i in range(len(tp) - 1):
        al, bo = tp.alight_stop_id[i], tp.board_stop_id[i + 1]
        r_ = rua[(rua.modo == "WALK") & (rua.a == al)]
        trans.append((al, bo, float(r_.duracao_min.iloc[0]) if len(r_) and al != bo else 0.0, r_.g.iloc[0] if len(r_) and al != bo else None))
    wsum = sum(x[2] for x in trans); tsec = float(tp.transfer_sec.iloc[0])
    for i, row in tp.iterrows():
        k, l = nome_linha(row.route_id)
        g = swkt.loads(sh.loc[row.ride_index, "geometry_wkt"]) if row.ride_index in sh.index else None
        g = gpd.GeoSeries([g], crs=4326).to_crs(CRS)[0] if g is not None else None
        steps.append(dict(kind="ride", t=t, wait=float(row.wait_sec), dur=float(row.ride_sec), a=row.board_stop_id, b=row.alight_stop_id,
                          label=l, mode=k, geom=g)); t += row.wait_sec + row.ride_sec
        if i < len(tp) - 1:
            al, bo, wmin, wg = trans[i]
            d = (tsec * wmin / wsum) if wsum > 0 else (tsec / (len(tp) - 1) if al != bo else 0.0)
            if d > 0 and al != bo:
                steps.append(dict(kind="walk", t=t, dur=d, a=al, b=bo, geom=wg, mode="walk"))
            t += d
    eg = rua[(rua.modo == "WALK") & (rua.a == last_alight)]
    b_eg = eg.b.iloc[0] if len(eg) else e.d
    steps.append(dict(kind="walk", t=t, dur=float(tp.egress_sec.iloc[0]), a=last_alight, b=b_eg, geom=eg.g.iloc[0] if len(eg) else None, mode="walk"))
    t += tp.egress_sec.iloc[0]
    if pos:
        b = bikes.iloc[-1]; w = rua[rua.ordem > b.ordem]
        seq = [("op", b.a, b.a, 30, None), ("bike", b.a, b.b, b.duracao_min * 60, b.g), ("op", b.b, b.b, 30, None)]
        seq += [("walk", r_.a, r_.b, r_.duracao_min * 60, r_.g) for _, r_ in w.iterrows()]
        for k, a, bb, d, g in seq:
            steps.append(dict(kind=k, t=t, dur=d, a=a, b=bb, geom=g, mode=k if k != "op" else "bike")); t += d
    return steps, e


def linhas_texto(steps):
    """Um item numerado por local onde algo começa (saída, doca, ponto/estação, transferência) + chegada."""
    base = nome_local_base
    modo_do = {}
    for s in steps:
        if s["kind"] == "ride":
            modo_do.setdefault(s["a"], s); modo_do.setdefault(s["b"], s)
    nomes = {}
    for k_ in modo_do:
        nomes.setdefault(base(k_), set()).add(k_)
    QUAL = {"bus": "bus stop", "brt": "BRT station", "rail": "station"}
    def nl(i):
        n = base(i)
        if i in modo_do and len(nomes.get(n, ())) > 1:
            s = modo_do[i]; q = "metro station" if s["label"] == "Metro" else QUAL[s["mode"]]
            return f"{n} ({q})"
        return n
    itens = []; i = 0
    while i < len(steps):
        s = steps[i]; loc = s["a"]; t = s["t"]; partes = []
        while i < len(steps) and steps[i]["a"] == loc:
            s = steps[i]
            if s["kind"] == "walk":
                if s["dur"] >= 3:  # caminhadas de poucos segundos dentro do mesmo ponto não viram passo
                    partes.append(f"walk {s['dur'] / 60:.1f} min to {nl(s['b'])}")
            elif s["kind"] == "op":
                partes.append("pick up bike (30 s)" if (i + 1 < len(steps) and steps[i + 1]["kind"] == "bike") else "return bike (30 s)")
            elif s["kind"] == "bike":
                partes.append(f"ride {s['dur'] / 60:.1f} min to {nl(s['b'])}")
            elif s["kind"] == "ride":
                partes.append(f"wait {s['wait'] / 60:.1f} min, board {s['label']} at {hhmm(s['t'] + s['wait'])}, ride {s['dur'] / 60:.1f} min to {nl(s['b'])}")
            i += 1
        if partes:
            itens.append(dict(loc=loc, t=t, txt=f"{nl(loc)}: " + "; ".join(partes), mode=steps[i - 1]["mode"]))
    fim = steps[-1]
    itens.append(dict(loc=fim["b"], t=fim["t"] + fim["dur"], txt=f"{nl(fim['b'])}: arrival", mode=None))
    return itens



casos = [("exemplos.csv", "F9A_TRILHO", "a", "(a) Access to a better line", "D6 UFRJ Centro → São Cristóvão, return"),
         ("exemplos.csv", "F9B_ESPERA", "b", "(b) Shorter wait, shorter access", "D5 PUC-Rio → Maracanã, return"),
         ("exemplos.csv", "F9C_MESMAS", "c", "(c) Shorter access to the same lines", "D8 IFRJ Realengo → Gávea, return"),
         ("exemplos.csv", "F9D_ALIMENTADOR", "d", "(d) Replacing a feeder bus", "D2 UFRJ Praia Vermelha → Barra da Tijuca, return")]

# Parte 2 de figura_casos_sobrepostos.py (anexada às funções de dados de figura_casos_detalhados.py, linhas 1–185).
# 09/12/2026: redesenho pedido pelo autor. C1 e C2 no MESMO mapa (C1 = faixa larga e clara na cor do modo; C2 = linha fina
# e cheia), mapa geral menor e quadros ampliados (A, B, C, D) nos locais de transferência, docas e pontas da viagem, ligados
# ao mapa por letras. Itinerário condensado em duas colunas, com a letra do quadro em que cada passo aparece.
# Origem e destino com os mesmos símbolos da Fig. 1 (losango magenta = residência; estrela dourada = prédio universitário).
from matplotlib.patches import FancyBboxPatch
from matplotlib.legend_handler import HandlerTuple

STARCOL, RESCOL = "#ffc400", "#c2187a"
C1A = 0.30  # opacidade da faixa de C1


DOCK_USED, DOCK_OTHER = "#eb6834", "#b06a3a"
def docas_plot(ax, bb, usadas, outras=True, ms=1.0):
    """Docas: as usadas em C2 em destaque; as demais dentro do quadro, discretas."""
    x0_, y0_, x1_, y1_ = bb
    for i_, p_ in docas_g.items():
        if not (x0_ <= p_.x <= x1_ and y0_ <= p_.y <= y1_):
            continue
        if i_ in usadas:
            ax.scatter([p_.x], [p_.y], s=30 * ms, marker="h", c=DOCK_USED, edgecolors=INK, linewidths=0.5, zorder=13)
        elif outras:
            ax.scatter([p_.x], [p_.y], s=13 * ms, marker="h", c="white", edgecolors=DOCK_OTHER, linewidths=0.6, alpha=0.75, zorder=5)


def detalhes(alt, zs, nmax):
    """Quadros de detalhe dentro dos quadros principais: centros nos nós (C1, C2) e docas usadas; escolhe os de mais nós por área,
    que se leem mal no quadro de origem; meia-largura entre 70 m e 40% do quadro de origem."""
    pts = [ponto(it["loc"]) for c in alt for it in alt[c][1]]
    pts0 = [(p.x, p.y) for p in pts if p is not None]
    pts = []
    for q in pts0:  # locais distintos (C1 e C2 no mesmo ponto contam uma vez)
        if all(np.hypot(q[0] - a, q[1] - b) > 10 for a, b in pts):
            pts.append(q)
    usadas_ = {s[k__] for s in alt["C2"][0] if s["kind"] == "bike" for k__ in ("a", "b")}
    dks = [(docas_g[i_].x, docas_g[i_].y) for i_ in usadas_ if i_ in docas_g.index]
    for q in dks:
        if all(np.hypot(q[0] - a, q[1] - b) > 10 for a, b in pts):
            pts.append(q)
    cand = []
    for z_ in zs:
        hz_p = z_["hz"]; rr = hz_p * 0.3
        for (x, y) in pts:
            if not z_["box"].contains(Point(x, y)):
                continue
            viz = [(a, b) for a, b in pts if np.hypot(a - x, b - y) < rr and z_["box"].contains(Point(a, b))]
            if len(viz) < 2:
                continue
            xs = [a for a, _ in viz]; ys = [b for _, b in viz]
            ext = max(max(xs) - min(xs), max(ys) - min(ys))
            hz = min(max(ext / 2 + 55, 70), hz_p * 0.4)
            cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
            # densidade relativa ao quadro de origem: mais nós num espaço pequeno = mais difícil de ler
            nd = sum(1 for a, b in dks if abs(a - cx) < hz and abs(b - cy) < hz)
            cand.append(dict(cx=cx, cy=cy, hz=hz, pai=z_["k"], n=len(viz), score=(len(viz) + nd) * hz_p / max(ext, 30)))
    cand = sorted(cand, key=lambda d: -d["score"]); esc = []
    for d in cand:
        if len(esc) >= nmax:
            break
        if all(np.hypot(d["cx"] - e_["cx"], d["cy"] - e_["cy"]) > (d["hz"] + e_["hz"]) * 1.1 for e_ in esc):
            esc.append(d)
        if len(esc) == nmax:
            break

    return esc

def _partes(g):
    return g.geoms if hasattr(g, "geoms") else [g]


def desenha_sob(ax, alt, lw=1.0, rotulos=True, larg=None):
    """C1 (faixa clara) e C2 (linha fina) sobrepostos."""
    for c in ("C1", "C2"):
        for s in alt[c][0]:
            g = s.get("geom")
            if g is None:
                continue
            for p in _partes(g):
                xs, ys = p.xy
                m = s["mode"]
                if c == "C1":
                    if m == "walk":  # rev10: cinza-escuro tracejado com halo branco (antes cinza claro pontilhado, pouco visível)
                        ax.plot(xs, ys, color="white", lw=2.6 * lw, alpha=0.85, solid_capstyle="round", zorder=4)
                        ax.plot(xs, ys, color=C1WALK, lw=1.3 * lw, ls=(0, (2.4, 1.5)), zorder=4.1)
                    else:
                        ax.plot(xs, ys, color=MODE_COL[m], lw=6.0 * lw, alpha=C1A, solid_capstyle="round", solid_joinstyle="round", zorder=3)
                else:
                    if m == "walk":
                        ax.plot(xs, ys, color=INK, lw=1.0 * lw, ls=(0, (1, 1.2)), zorder=7)
                    else:
                        ax.plot(xs, ys, color="white", lw=3.0 * lw, solid_capstyle="round", zorder=6)
                        ax.plot(xs, ys, color=MODE_COL[m], lw=1.7 * lw, solid_capstyle="round", zorder=6.5)
    # rev7: ligação da doca/parada/casa/prédio ao ponto da rede em que o roteador a conecta (traço fino), quando passa de 15 m
    for c in ("C2",):
        for s in alt[c][0]:
            g = s.get("geom")
            if g is None or s["kind"] not in ("walk", "bike"):
                continue
            ps = list(_partes(g)); ini = Point(ps[0].coords[0]); fim = Point(ps[-1].coords[-1])
            for loc, q in ((s["a"], ini), (s["b"], fim)):
                p_ = ponto(loc)
                if p_ is not None and p_.distance(q) > 15:
                    ax.plot([p_.x, q.x], [p_.y, q.y], color="#6f6f6f", lw=0.6 * lw, ls=(0, (2, 1.2)), zorder=6.8)
    if not rotulos:
        return
    # rótulos das linhas: C2 em negrito, C1 em itálico; só nos trechos longos o bastante
    feitos = []
    # rev2: colisão pela caixa aproximada do texto (largura ~ nº de caracteres), na escala do eixo
    larg_pt = ax.get_position().width * ax.figure.get_figwidth() * 72
    u = larg / larg_pt  # metros por ponto
    for c in ("C2", "C1"):
        for s in alt[c][0]:
            if s["kind"] != "ride" or s.get("geom") is None or s["geom"].length < larg * 0.10:
                continue
            txt = s["label"] + (" (C1)" if c == "C1" else "")
            for f in (0.5, 0.35, 0.65, 0.2, 0.8):
                mid = s["geom"].interpolate(f, normalized=True)
                if all(np.hypot(mid.x - a, mid.y - b) > larg * 0.09 and
                       (abs(mid.x - a) > (n_ + len(txt)) * 1.7 * u or abs(mid.y - b) > 8 * u) for a, b, n_ in feitos):
                    break
            else:
                if c == "C1":  # rev2: sem lugar livre, o rótulo do C1 fica de fora (não encobre o do C2)
                    continue
            feitos.append((mid.x, mid.y, len(txt)))
            ax.text(mid.x, mid.y, s["label"] + (" (C1)" if c == "C1" else ""), fontsize=5.6, color=MODE_COL[s["mode"]],
                    fontweight="bold" if c == "C2" else "normal", style="normal" if c == "C2" else "italic", ha="center", va="center",
                    zorder=14, clip_on=True, path_effects=[pe.withStroke(linewidth=2.4, foreground="white")])


def nos(ax, alt, thr, pular=(), od=True, ms=1.0):
    """Nós numerados: C2 = círculo branco; C1 = quadrado cinza. Nós próximos são afastados em leque."""
    colocados = []
    # rev6: obstáculos = linhas percorridas (C1 e C2), estrela e losango; rótulo sempre fora deles, com linha-guia
    pos = ax.get_position(); u = (ax.get_xlim()[1] - ax.get_xlim()[0]) / (pos.width * ax.figure.get_figwidth() * 72)  # m por ponto
    rl = 4.6 * u * ms  # raio do rótulo (com folga)
    rotas = unary_union([p for c_ in ("C1", "C2") for s in alt[c_][0] if s.get("geom") is not None for p in _partes(s["geom"])])
    st0 = alt["C1"][0]; ods = [q for q in (ponto(st0[0]["a"]), ponto(st0[-1]["b"])) if q is not None]
    (ax0, ax1), (ay0, ay1) = ax.get_xlim(), ax.get_ylim(); mw, mh = (ax1 - ax0) * 0.04, (ay1 - ay0) * 0.04
    for c in ("C2", "C1"):
        its = alt[c][1]
        for n, it in enumerate(its, 1):
            p = ponto(it["loc"])
            if p is None or any(b_.contains(p) for b_ in pular):
                continue
            x, y = p.x, p.y
            best = None
            for rr in (11, 15, 20, 26):
                for k_ in range(16):
                    ang = np.deg2rad(202.5 + 22.5 * k_)  # começa à esquerda e um pouco abaixo
                    lx, ly = x + rr * u * ms * np.cos(ang), y + rr * u * ms * np.sin(ang)
                    pen = rr * 0.15
                    if not (ax0 + mw < lx < ax1 - mw and ay0 + mh < ly < ay1 - mh) or (lx > ax0 + 0.6 * (ax1 - ax0) and ly < ay0 + 0.17 * (ay1 - ay0)):
                        pen += 1000
                    P = Point(lx, ly)
                    d_r = rotas.distance(P)
                    if d_r < rl:
                        pen += 60 * (1 - d_r / rl)
                    for q in ods:
                        if q.distance(P) < 2.2 * rl:
                            pen += 200
                    for q in colocados:
                        if np.hypot(q[0] - lx, q[1] - ly) < 2.3 * rl:
                            pen += 300
                        if np.hypot(q[2] - lx, q[3] - ly) < 1.2 * rl:
                            pen += 40
                    if best is None or pen < best[0]:
                        best = (pen, lx, ly)
                if best[0] < rr * 0.15 + 1:
                    break
            _, lx, ly = best
            ax.plot([x, lx], [y, ly], color=INK2, lw=0.45, zorder=15)
            colocados.append((lx, ly, x, y))
            ax.scatter([x], [y], s=5, c=INK, zorder=15)
            if c == "C2":
                ax.scatter([lx], [ly], s=44 * ms, marker="o", c="white", edgecolors=INK, linewidths=0.7, zorder=16)
                ax.text(lx, ly, str(n), fontsize=5.0, ha="center", va="center", color=INK, fontweight="bold", zorder=17, clip_on=True)
            else:
                ax.scatter([lx], [ly], s=40 * ms, marker="s", c="#6b6b6b", edgecolors="white", linewidths=0.5, zorder=16)
                ax.text(lx, ly, str(n), fontsize=4.8, ha="center", va="center", color="white", fontweight="bold", zorder=17, clip_on=True)
    if od:  # residência e prédio, por baixo dos números
        for c in ("C1",):
            st = alt[c][0]
            for loc in {st[0]["a"], st[-1]["b"]}:
                p = ponto(loc)
                if p is None:
                    continue
                if loc in pr.index:
                    ax.scatter([p.x], [p.y], s=150 * ms, marker="*", c=STARCOL, edgecolors=INK, linewidths=0.6, zorder=14.5)
                else:
                    ax.scatter([p.x], [p.y], s=60 * ms, marker="D", c=RESCOL, edgecolors="white", linewidths=0.6, zorder=14.5)


def zonas_detalhe(alt, x0, x1):
    """Agrupa os nós (C1 e C2) e os trechos de bicicleta em locais que não se leem no mapa geral."""
    larg = x1 - x0
    pts = []
    for c in alt:
        for it in alt[c][1]:
            p = ponto(it["loc"])
            if p is not None:
                pts.append((p.x, p.y, c))
    bikes = [s["geom"] for s in alt["C2"][0] if s["kind"] == "bike" and s.get("geom") is not None]
    # ligação simples: nós a menos de 6% da largura do mapa ficam no mesmo grupo
    grupos = []
    for x, y, c in pts:
        alvo = [g for g in grupos if any(np.hypot(x - a, y - b) < larg * 0.06 for a, b, _ in g)]
        novo = [(x, y, c)] + [q for g in alvo for q in g]
        grupos = [g for g in grupos if g not in alvo] + [novo]
    zs = []
    for g in grupos:
        xs = [q[0] for q in g]; ys = [q[1] for q in g]
        geo_ = unary_union([Point(q[0], q[1]) for q in g])
        bk = [b for b in bikes if b.distance(geo_) < larg * 0.04 and max(b.bounds[2] - b.bounds[0], b.bounds[3] - b.bounds[1]) < larg * 0.25]
        ux0, uy0, ux1, uy1 = unary_union([geo_] + bk).bounds
        tam = max(ux1 - ux0, uy1 - uy0)
        n_ev = len(g)
        if tam > larg * 0.30 or (n_ev < 3 and not bk):
            continue
        hz = max(tam / 2 + 220, 320)
        prio = (10 if bk else 0) + n_ev + (5 if len({q[2] for q in g}) == 2 else 0)
        zs.append(dict(cx=(ux0 + ux1) / 2, cy=(uy0 + uy1) / 2, hz=hz, prio=prio))
    # quadros que se tocam viram um só (evita o mesmo trecho em dois quadros)
    mudou = True
    while mudou:
        mudou = False
        for i in range(len(zs)):
            for j in range(i + 1, len(zs)):
                a_, b_ = zs[i], zs[j]
                ba = sbox(a_["cx"] - a_["hz"], a_["cy"] - a_["hz"], a_["cx"] + a_["hz"], a_["cy"] + a_["hz"])
                bb_ = sbox(b_["cx"] - b_["hz"], b_["cy"] - b_["hz"], b_["cx"] + b_["hz"], b_["cy"] + b_["hz"])
                if ba.buffer(100).intersects(bb_):
                    ux0, uy0, ux1, uy1 = ba.union(bb_).bounds
                    zs[i] = dict(cx=(ux0 + ux1) / 2, cy=(uy0 + uy1) / 2, hz=max(ux1 - ux0, uy1 - uy0) / 2, prio=a_["prio"] + b_["prio"])
                    del zs[j]; mudou = True; break
            if mudou:
                break
    zs = sorted(zs, key=lambda z_: -z_["prio"])[:4]
    zs = sorted(zs, key=lambda z_: z_["cx"])  # A, B, C, D de oeste para leste
    for k, z_ in zip("ABCD", zs):
        z_["k"] = k; z_["box"] = sbox(z_["cx"] - z_["hz"], z_["cy"] - z_["hz"], z_["cx"] + z_["hz"], z_["cy"] + z_["hz"])
    return zs


def texto_curto(item):
    t = item["txt"]
    for a, b in ((" (building)", ""), ("dock ", "dock "), ("pick up bike (30 s)", "pick up bike"), ("return bike (30 s)", "return bike"),
                 (", platform ", " pl. "), (" min to ", " min → "), ("residence: arrival", "arrival at residence")):
        t = t.replace(a, b)
    return t


def passos_curtos(steps):
    """Mesmo agrupamento de linhas_texto (um item por local), mas só com o que acontece, sem nomes."""
    itens = []; i = 0
    while i < len(steps):
        loc = steps[i]["a"]; partes = []
        while i < len(steps) and steps[i]["a"] == loc:
            s = steps[i]
            if s["kind"] == "walk":
                if s["dur"] >= 3:
                    partes.append(f"walk {s['dur'] / 60:.1f} min")
            elif s["kind"] == "op":
                partes.append("pick up bike" if (i + 1 < len(steps) and steps[i + 1]["kind"] == "bike") else "return bike")
            elif s["kind"] == "bike":
                partes.append(f"bike {s['dur'] / 60:.1f} min")
            elif s["kind"] == "ride":
                partes.append(f"wait {s['wait'] / 60:.1f}, {s['label']} {s['dur'] / 60:.1f} min")
            i += 1
        if partes:
            itens.append("; ".join(partes))
    itens.append("arrival")
    return itens


def escala(ax, x0, x1, y0, y1, fs=5.6, evitar=None):
    half = (x1 - x0) / 2
    km = 5 if half > 9000 else (2 if half > 4000 else (1 if half > 1500 else (0.5 if half > 700 else (0.2 if half > 300 else (0.1 if half > 120 else 0.05)))))
    L = km * 1000; sx, sy = x1 - L - (x1 - x0) * 0.05, y0 + (y1 - y0) * 0.05
    if evitar is not None and sbox(sx, sy - (y1 - y0) * 0.02, sx + L, sy + (y1 - y0) * 0.09).intersects(evitar):  # rev8: canto inferior esquerdo se o direito estiver ocupado
        sx = x0 + (x1 - x0) * 0.05
    ax.plot([sx, sx + L], [sy, sy], color=INK, lw=1.1, zorder=18, solid_capstyle="butt")
    ax.text(sx + L / 2, sy + (y1 - y0) * 0.025, f"{km * 1000:.0f} m" if km < 1 else f"{km:g} km", ha="center", va="bottom", fontsize=fs, color=INK, zorder=18, path_effects=HALO)



# ---------------------------------------------------------------- rev9: corpo novo (layout, grade, norte, paradas, quadros A1/A2…)
_carrega_trips(casos)
_RW = gpd.read_file(P3 / "exemplos_kml_p3_v9_2026-12-10_destinos/diag_arestas_r5.gpkg", layer="rede_p3s_com_exec")
_RW = _RW[_RW.walk.astype(bool)].to_crs(CRS)
STOPC = {"bus": BLUE, "rail": VIOLET, "brt": AQUA}


def rede_pe(ax, bb):
    """Arestas caminháveis da rede do roteador (R5), cinza fino: mostra calçadas, passarelas e travessias que o basemap não destaca."""
    sub = _RW.iloc[_RW.sindex.query(sbox(*bb), predicate="intersects")]
    for g_ in sub.geometry:
        for p_ in _partes(g_):
            xs, ys = p_.xy; ax.plot(xs, ys, color="#5f5f5f", lw=0.3, alpha=0.55, zorder=2.9, solid_capstyle="butt")


def paradas_plot(ax, alt, ex, ms=1.0, inter=True):
    """Paradas/estações: embarque e desembarque (quadrado branco com borda na cor do modo); intermediárias (ponto pequeno)."""
    usadas_ = {}
    for c in ("C1", "C2"):
        for s in alt[c][0]:
            if s["kind"] == "ride":
                usadas_.setdefault(s["a"], s["mode"]); usadas_.setdefault(s["b"], s["mode"])
        if inter:
            for sid, m in paradas_viagem(ex, c):
                if sid in usadas_ or sid not in stops_g.index:
                    continue
                p_ = stops_g[sid]; ax.scatter([p_.x], [p_.y], s=5 * ms, marker="o", c="white", edgecolors=STOPC[m], linewidths=0.6, zorder=8)
    for sid, m in usadas_.items():
        if sid in stops_g.index:
            p_ = stops_g[sid]; ax.scatter([p_.x], [p_.y], s=16 * ms, marker="s", c="white", edgecolors=STOPC[m], linewidths=0.9, zorder=12)


def grade(ax, x0, x1, y0, y1):
    """Grade UTM 23S (SIRGAS 2000) em km, rótulos nas bordas."""
    span = max(x1 - x0, y1 - y0)
    st_ = next(s for s in (500, 1000, 2000, 5000, 10000) if span / s <= 7)  # rev10: ~3-6 linhas no eixo maior
    xs = np.arange(np.ceil(x0 / st_) * st_, x1, st_); ys = np.arange(np.ceil(y0 / st_) * st_, y1, st_)
    for v in xs:
        ax.axvline(v, color="#4a4a4a", lw=0.35, alpha=0.45, ls=(0, (4, 3)), zorder=2.95)
    for v in ys:
        ax.axhline(v, color="#4a4a4a", lw=0.35, alpha=0.45, ls=(0, (4, 3)), zorder=2.95)
    f = lambda v: f"{v:.0f}"  # rev11: coordenada UTM completa, em metros (antes em km)
    print("  grade", round(span), "m, passo", st_, "m")
    ax.set_xticks(xs); ax.set_yticks(ys)
    ax.set_xticklabels([f(v) for v in xs]); ax.set_yticklabels([f(v) for v in ys], rotation=90, va="center")
    ax.tick_params(labelsize=4.6, length=2, width=0.4, pad=1, colors=INK2)
    ax.text(0.006, 0.008, "UTM 23S (m)", transform=ax.transAxes, ha="left", va="bottom", fontsize=4.3, color=INK2, style="italic", zorder=21, path_effects=[pe.withStroke(linewidth=1.5, foreground="white")])


def norte(ax):
    ax.annotate("", xy=(0.055, 0.975), xytext=(0.055, 0.885), xycoords="axes fraction",
                arrowprops=dict(arrowstyle="-|>,head_width=0.25,head_length=0.5", color=INK, lw=0.9), zorder=20)
    ax.text(0.055, 0.86, "N", transform=ax.transAxes, ha="center", va="top", fontsize=6.5, fontweight="bold", color=INK, zorder=20, path_effects=HALO)


def eventos(alt):
    """Grupos de eventos (locais onde algo começa: embarque, desembarque, troca de modo, docas, chegada) por ligação simples a 300 m."""
    pts = []
    for c in ("C2", "C1"):
        for it in alt[c][1]:
            p = ponto(it["loc"])
            if p is not None and all(np.hypot(p.x - q[0], p.y - q[1]) > 3 for q in pts):
                pts.append((p.x, p.y, it["t"], it["loc"]))
    grupos = []
    for q in pts:
        alvo = [g for g in grupos if any(np.hypot(q[0] - a[0], q[1] - a[1]) < 300 for a in g)]
        grupos = [g for g in grupos if g not in alvo] + [[q] + [x for g in alvo for x in g]]
    zs = []
    for g in grupos:
        if len(g) < 2:
            continue  # um local isolado (p. ex. a casa no início de uma caminhada longa) não mostra troca nenhuma
        xs = [q[0] for q in g]; ys = [q[1] for q in g]
        # caminhadas com as duas pontas no grupo entram inteiras no quadro (até 320 m de lado a lado)
        dentro = lambda loc: (lambda p_: p_ is not None and any(np.hypot(p_.x - q[0], p_.y - q[1]) < 4 for q in g))(ponto(loc))
        for c_ in ("C1", "C2"):
            for s in alt[c_][0]:
                if s["kind"] == "walk" and s.get("geom") is not None and dentro(s["a"]) and dentro(s["b"]):
                    gx0, gy0, gx1, gy1 = s["geom"].bounds
                    if max(gx1, max(xs)) - min(gx0, min(xs)) < 320 and max(gy1, max(ys)) - min(gy0, min(ys)) < 320:
                        xs += [gx0, gx1]; ys += [gy0, gy1]
        ext = max(max(xs) - min(xs), max(ys) - min(ys))
        hz = max(ext / 2 + 70, 110)
        zs.append(dict(cx=(max(xs) + min(xs)) / 2, cy=(max(ys) + min(ys)) / 2, hz=hz, t=min(q[2] for q in g), n=len(g)))
    zs = sorted(zs, key=lambda d: d["t"])
    return zs


W = 7.2; LEFT = 0.30; BOT_LAB = 0.16
for csv, ex, sufx, tit, sub in casos:
    alt = {}
    for c in ("C1", "C2"):
        st, e = itinerario(csv, ex, c); alt[c] = (st, linhas_texto(st))
    geoms = [s["geom"] for c in alt for s in alt[c][0] if s.get("geom") is not None]
    pts = [ponto(it["loc"]) for c in alt for it in alt[c][1]]
    x0, y0, x1, y1 = unary_union(geoms + [p for p in pts if p is not None]).bounds
    m = max(x1 - x0, y1 - y0) * 0.06; x0, x1, y0, y1 = x0 - m, x1 + m, y0 - m, y1 + m
    w_, h_ = x1 - x0, y1 - y0
    # mapa geral na proporção do traçado: altura até 3,2 pol., largura até 4,0 pol.
    LARGO = sufx in ("a", "c", "d"); AVW = W - LEFT - 0.12
    MH = 3.2; MW = MH * w_ / h_
    if LARGO:  # rev10: mapa na largura útil da folha; altura até 3,8 pol.
        MH = min(3.8, AVW * h_ / w_); MW = MH * w_ / h_
        if MW < AVW:
            MW = AVW; cx_ = (x0 + x1) / 2; w_ = h_ * MW / MH; x0, x1 = cx_ - w_ / 2, cx_ + w_ / 2
    elif MW > 4.0:
        MW = 4.0; MH = MW * h_ / w_
    if MW < 3.0 and not LARGO:  # rev11: mapa de (b) mais largo (3,0 pol.), com mais contexto leste-oeste na mesma escala; traçado muito alongado: alarga um pouco o recorte para caberem os rótulos
        MW = 3.0; cx_ = (x0 + x1) / 2; w_ = h_ * MW / MH; x0, x1 = cx_ - w_ / 2, cx_ + w_ / 2
    larg = x1 - x0
    zs = eventos(alt)
    L = sufx.upper()
    for k, z_ in enumerate(zs, 1):
        z_["k"] = f"{sufx}.{k}"; z_["box"] = sbox(z_["cx"] - z_["hz"], z_["cy"] - z_["hz"], z_["cx"] + z_["hz"], z_["cy"] + z_["hz"])
    n = len(zs); caixas = [z_["box"] for z_ in zs]
    # quadros: à direita do mapa, na grade que der o maior lado; se o lado ficar pequeno, numa faixa abaixo do mapa
    ZW = W - LEFT - MW - 0.15 - 0.05; GP = 0.08
    best = (0, 1, 1)
    for cols in range(1, n + 1):
        rows = int(np.ceil(n / cols))
        s_ = min((ZW - (cols - 1) * GP) / cols, (MH - (rows - 1) * GP) / rows)
        if s_ > best[0]:
            best = (s_, cols, rows)
    lado, cols, rows = best
    abaixo = lado < 1.25
    kr = n
    if abaixo:  # parte à direita do mapa (o que couber) e o resto numa faixa abaixo, todos do mesmo tamanho (até 1,65 pol.)
        for s_ in np.arange(1.65, 1.0, -0.02):
            cr = int((ZW + GP) // (s_ + GP)); rr = int((MH + GP) // (s_ + GP)); cb = int((W - LEFT - 0.05 + GP) // (s_ + GP))
            if cr * rr + cb >= n:
                break
        lado = s_; cols = max(cr, 1); kr = min(cr * rr, n)
    if LARGO:  # rev10: todos os quadros abaixo do mapa, mesmo tamanho, uma fileira (duas se ficarem pequenos)
        rows = 1 if (AVW - (n - 1) * GP) / n >= 1.25 else 2
        cols = int(np.ceil(n / rows)); lado = min((AVW - (cols - 1) * GP) / cols, 1.9); abaixo = True; kr = 0
        OFF = (AVW - (cols * lado + (cols - 1) * GP)) / 2
    # itinerário
    import textwrap as _tw
    curtos = {c: passos_curtos(alt[c][0]) for c in alt}
    kc = 0
    for a_, b_ in zip(alt["C1"][1], alt["C2"][1]):
        if a_["txt"] == b_["txt"] and hhmm(a_["t"]) == hhmm(b_["t"]):
            kc += 1
        else:
            break
    LH, GAPT, SUBW = 0.092, 0.03, 1.72
    listas = {}
    for c in ("C1", "C2"):
        ls_ = [(f"{c}-{n_}", it, _tw.wrap(curtos[c][n_ - 1], 27)) for n_, it in enumerate(alt[c][1], 1)]
        if c == "C2" and kc >= 2:
            ls_ = [(f"C2-1…{kc}", None, [f"= C1-1…{kc}"])] + ls_[kc:]
        listas[c] = ls_
    def _alt_sub(ls_):
        h__ = [len(w__) * LH + GAPT for *_, w__ in ls_]; k__ = int(np.ceil(len(ls_) / 2))
        return max(sum(h__[:k__]), sum(h__[k__:]))
    txth = 0.2 + max(_alt_sub(listas[c]) for c in listas)
    LEG = True  # rev12: legenda completa nos quatro casos (cada caso é um float próprio)
    TOP = 0.40; LEGH = 0.42 if LEG else 0.06
    MAPA_H = MH + BOT_LAB + ((lado + 0.12) if abaixo else 0)
    MAPA_H = max(MAPA_H, (rows * lado + (rows - 1) * GP) if not abaixo else 0)
    if LARGO:
        MAPA_H = MH + BOT_LAB + 0.12 + rows * lado + (rows - 1) * GP
    H = TOP + MAPA_H + LEGH + txth + 0.05
    fig = plt.figure(figsize=(W, H))
    fig.text(0.012, 1 - 0.08 / H, tit, fontsize=9, fontweight="bold", va="top", color=INK)
    tc1, tc2 = float(e.min_c1), float(e.min_c2)
    fig.text(0.012, 1 - 0.25 / H, f"{sub}  ·  C1 {tc1:.1f} min  ·  C2 {tc2:.1f} min door to door (gain {tc1 - tc2 + 1e-9:.1f} min)", fontsize=7.2, va="top", color=INK2)
    # mapa geral
    ax = fig.add_axes([LEFT / W, 1 - (TOP + MH) / H, MW / W, MH / H])
    draw_base(ax, (x0, y0, x1, y1), "cidade" if larg > 14000 else "bairro", escala=0.8)
    ortofoto(ax, (x0, y0, x1, y1), 1600, 0.12)
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal")
    grade(ax, x0, x1, y0, y1)
    for s_ in ax.spines.values():
        s_.set_color(BASE); s_.set_linewidth(0.6)
    desenha_sob(ax, alt, larg=larg)
    paradas_plot(ax, alt, ex, ms=0.8)
    nos(ax, alt, thr=larg * 0.03, pular=caixas)
    # rev13: rótulo de cada quadro numa área livre (fora de rotas, pontos, outros retângulos e rótulos); linha-guia quando afastado
    for z_ in zs:
        ax.add_patch(Rectangle((z_["cx"] - z_["hz"], z_["cy"] - z_["hz"]), 2 * z_["hz"], 2 * z_["hz"], fill=False, ec=INK, lw=0.8, zorder=19))
    _u = (x1 - x0) / (MW * 72)  # metros por ponto
    _rota = unary_union(geoms).buffer(2.5 * _u)
    _pp = unary_union([p.buffer(6 * _u) for p in pts if p is not None])
    _bx = [z_["box"] for z_ in zs]; _feitos = []
    _mx, _my = (x1 - x0) * 0.01, (y1 - y0) * 0.01
    for z_ in zs:
        lw_, lh_ = len(z_["k"]) * 4.3 * _u, 7.5 * _u
        cands = []
        for dist in (2, 7, 13, 20, 30, 42):
            for ang in (0, 180, 90, 270, 45, 135, 315, 225, 30, 150, 210, 330, 60, 120, 240, 300):
                a_ = np.radians(ang); ux, uy = np.cos(a_), np.sin(a_)
                # centro do rótulo: da borda do retângulo, na direção ang, a dist pontos
                k_ = min(abs(z_["hz"] / ux) if abs(ux) > 1e-6 else 1e9, abs(z_["hz"] / uy) if abs(uy) > 1e-6 else 1e9)
                eX_ = abs(lw_ / 2 / ux) if abs(ux) > 1e-6 else 1e9; eY_ = abs(lh_ / 2 / uy) if abs(uy) > 1e-6 else 1e9
                r_ = k_ + dist * _u + min(eX_, eY_)
                cx_, cy_ = z_["cx"] + ux * r_, z_["cy"] + uy * r_
                rb = sbox(cx_ - lw_ / 2, cy_ - lh_ / 2, cx_ + lw_ / 2, cy_ + lh_ / 2)
                pen = 0
                if not (x0 + _mx < rb.bounds[0] and rb.bounds[2] < x1 - _mx and y0 + _my < rb.bounds[1] and rb.bounds[3] < y1 - _my):
                    pen += 100
                pen += 10 * rb.intersects(_rota) + 10 * rb.intersects(_pp)
                pen += 20 * sum(rb.intersects(b_) for b_ in _bx) + 20 * sum(rb.intersects(f_) for f_ in _feitos)
                cands.append((pen, dist, cx_, cy_, rb))
        pen, dist, cx_, cy_, rb = min(cands, key=lambda c: (c[0], c[1]))
        _feitos.append(rb)
        ax.text(cx_, cy_, z_["k"], fontsize=6.5, fontweight="bold", color=INK, ha="center", va="center", zorder=19.5,
                path_effects=[pe.withStroke(linewidth=2, foreground="white")])
        if dist > 2:
            from shapely.ops import nearest_points
            p1, p2 = nearest_points(z_["box"].exterior, rb)
            ax.plot([p1.x, p2.x], [p1.y, p2.y], color=INK, lw=0.45, zorder=19.4, solid_capstyle="butt")
    escala(ax, x0, x1, y0, y1, evitar=unary_union(geoms))
    norte(ax)
    usadas = {s[k__] for s in alt["C2"][0] if s["kind"] == "bike" for k__ in ("a", "b")}
    docas_plot(ax, (x0, y0, x1, y1), usadas, outras=False, ms=0.8)
    # quadros de detalhe
    for i_, z_ in enumerate(zs):
        if LARGO:
            r_, c_ = divmod(i_, cols)
            l_ = LEFT + OFF + c_ * (lado + GP); t_ = TOP + MH + BOT_LAB + 0.12 + r_ * (lado + GP)
        elif i_ >= kr:
            l_ = LEFT + (i_ - kr) * (lado + GP); t_ = TOP + MH + BOT_LAB + 0.12
        else:
            r_, c_ = divmod(i_, cols)
            l_ = LEFT + MW + 0.15 + c_ * (lado + GP); t_ = TOP + r_ * (lado + GP)
        ins = fig.add_axes([l_ / W, 1 - (t_ + lado) / H, lado / W, lado / H])
        bb = (z_["cx"] - z_["hz"], z_["cy"] - z_["hz"], z_["cx"] + z_["hz"], z_["cy"] + z_["hz"])
        draw_base(ins, bb, "rua", escala=0.7)
        ortofoto(ins, bb, 900, 0.28)
        rede_pe(ins, bb)
        ins.set_xlim(bb[0], bb[2]); ins.set_ylim(bb[1], bb[3]); ins.set_aspect("equal")
        desenha_sob(ins, alt, lw=1.15, larg=bb[2] - bb[0], rotulos=True)
        paradas_plot(ins, alt, ex, ms=1.1)
        docas_plot(ins, bb, usadas, ms=0.9)
        nos(ins, alt, thr=(bb[2] - bb[0]) * 0.085, ms=0.95)
        ins.set_xlim(bb[0], bb[2]); ins.set_ylim(bb[1], bb[3]); ins.set_xticks([]); ins.set_yticks([])
        for s_ in ins.spines.values():
            s_.set_color(INK); s_.set_linewidth(0.8)
        ins.text(0.03, 0.97, z_["k"], transform=ins.transAxes, fontsize=7.5, fontweight="bold", ha="left", va="top", color=INK, zorder=20,
                 bbox=dict(boxstyle="square,pad=0.2", fc="white", ec=INK, lw=0.6))
        escala(ins, *bb[0::2], *bb[1::2], fs=5.0)
    # legenda
    sw = lambda col: Line2D([], [], color=col, lw=1.7)
    _fl = fig.legend if LEG else (lambda *a, **k: None)
    leg_y = 1 - (TOP + MAPA_H + 0.04) / H
    _fl(handles=[sw(BLUE), sw(VIOLET), sw(AQUA), sw(ORANGE), Line2D([], [], color=INK, lw=1, ls=(0, (1, 1.2))), Line2D([], [], color=C1WALK, lw=1.3, ls=(0, (2.4, 1.5))),
                 Line2D([], [], marker="s", ls="", ms=4, mfc="white", mec=BLUE, mew=0.9), Line2D([], [], marker="o", ls="", ms=2.5, mfc="white", mec=BLUE, mew=0.6),
                 Line2D([], [], color="#5f5f5f", lw=0.5, alpha=0.7)],
        labels=["Bus", "Train / metro", "BRT", "Bike-share", "Walk (C2)", "Walk (C1)", "Stop / station used (board, alight)", "Intermediate stop", "Walkable link (router network)"],
        loc="upper left", bbox_to_anchor=(0.1 / W, leg_y), ncol=9, frameon=False, fontsize=5.5, handlelength=1.5, columnspacing=0.8, borderaxespad=0)
    _fl(handles=[Line2D([], [], color="#8a8a8a", lw=6, alpha=0.45), Line2D([], [], color="#3a3a3a", lw=1.7),
                 Line2D([], [], marker="s", ls="", ms=5.5, mfc="#6b6b6b", mec="white"), Line2D([], [], marker="o", ls="", ms=6, mfc="white", mec=INK),
                 Line2D([], [], marker="D", ls="", ms=4.5, mfc=RESCOL, mec="white"), Line2D([], [], marker="*", ls="", ms=8, mfc=STARCOL, mec=INK, mew=0.5),
                 Line2D([], [], marker="h", ls="", ms=5, mfc=DOCK_USED, mec=INK, mew=0.5), Line2D([], [], marker="h", ls="", ms=4, mfc="white", mec=DOCK_OTHER, mew=0.6),
                 Line2D([], [], color="#6f6f6f", lw=0.8, ls=(0, (2, 1.2)))],
        labels=["C1 (wide band)", "C2 (thin line)", "C1 step (C1-n)", "C2 step (C2-n)", "Residence", "University building", "Dock used by C2", "Other dock", "Link to street network"],
        loc="upper left", bbox_to_anchor=(0.1 / W, leg_y - 0.17 / H), ncol=9, frameon=False, fontsize=5.3, handlelength=1.2, columnspacing=0.7, borderaxespad=0)
    for j, c in enumerate(("C1", "C2")):
        left = 0.12 + j * 3.55
        nome = f"C1 · walk + public transport · {tc1:.1f} min" if c == "C1" else f"C2 · bike-share + public transport · {tc2:.1f} min"
        fig.text(left / W, (0.05 + txth) / H, nome, fontsize=6.6, fontweight="bold", va="top", ha="left", color=INK)
        ls_ = listas[c]; k_ = int(np.ceil(len(ls_) / 2))
        for sc, parte in enumerate((ls_[:k_], ls_[k_:])):
            x_ = left + sc * SUBW; y_ = 0.05 + txth - 0.2
            for rot, item, w__ in parte:
                fc, tc = ("#6b6b6b", "white") if c == "C1" else ("white", INK)
                fig.text(x_ / W, y_ / H, rot, fontsize=5.0, fontweight="bold", va="top", ha="left", color=tc,
                         bbox=dict(boxstyle="round,pad=0.18" if c == "C2" else "square,pad=0.18", fc=fc, ec=INK if c == "C2" else "none", lw=0.5))
                if item is not None:
                    p = ponto(item["loc"]); kz = next((z_["k"] for z_ in zs if p is not None and z_["box"].contains(p)), "")
                    fig.text((x_ + 0.34) / W, y_ / H, hhmm(item["t"]), fontsize=5.5, va="top", ha="left", color=INK, fontweight="bold")
                    fig.text((x_ + 0.60) / W, y_ / H, kz, fontsize=5.3, va="top", ha="left", color=INK, fontweight="bold")
                fig.text((x_ + 0.78) / W, y_ / H, "\n".join(w__), fontsize=5.4, va="top", ha="left", color=INK2, linespacing=1.12,
                         style="italic" if item is None else "normal")
                y_ -= len(w__) * LH + GAPT
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"fig7_case_{sufx}_overlay_rev14.{ext}", dpi=300)
    plt.close(fig)
    print("ok", sufx, "mapa", round(MW, 2), "x", round(MH, 2), "quadros", [(z_["k"], round(z_["hz"]), z_["n"]) for z_ in zs], "lado", round(lado, 2), "abaixo", abaixo, "H", round(H, 2))
