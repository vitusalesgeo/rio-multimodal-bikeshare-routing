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

CONS = D.parent; P3 = CONS / "roteamento_p3"; ROOT = CONS.parent; EX = P3 / "exemplos_kml_p3_v9_2026-12-10_destinos"
BLUE, ORANGE, AQUA, VIOLET = "#2a78d6", "#eb6834", "#1baf7a", "#6250d6"
INK, INK2, MUTED, BASE = "#0b0b0b", "#52514e", "#898781", "#c3c2b7"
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


def itinerario(csv, ex, c):
    """Lista de passos: dict(kind, t, dur, a, b, label, mode, geom, wait)."""
    e = pd.read_csv(EX / csv, dtype={"pattern_c2": str}).set_index("ex_id").loc[ex]
    pattern = str(e.pattern_c2).zfill(2); partida = int(e.partida_urbana_s)
    tp = pd.read_csv(EX / f"tp_{ex}_{c}.csv", dtype={"route_id": str}).sort_values("ride_index").reset_index(drop=True)
    sh = pd.read_csv(EX / f"shapes_{ex}_{c}.csv").drop_duplicates("ride_index").set_index("ride_index")
    rua = pd.read_csv(EX / "rua.csv"); rua = rua[(rua.ex_id == ex) & (rua.c == c)].sort_values("ordem").reset_index(drop=True)
    rua["g"] = list(geo(rua.wkt))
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
                    if m == "walk":
                        ax.plot(xs, ys, color=MUTED, lw=1.0 * lw, ls=(0, (1, 1.4)), zorder=4)
                    else:
                        ax.plot(xs, ys, color=MODE_COL[m], lw=6.0 * lw, alpha=C1A, solid_capstyle="round", solid_joinstyle="round", zorder=3)
                else:
                    if m == "walk":
                        ax.plot(xs, ys, color=INK, lw=1.0 * lw, ls=(0, (1, 1.2)), zorder=7)
                    else:
                        ax.plot(xs, ys, color="white", lw=3.0 * lw, solid_capstyle="round", zorder=6)
                        ax.plot(xs, ys, color=MODE_COL[m], lw=1.7 * lw, solid_capstyle="round", zorder=6.5)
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
    for c in ("C2", "C1"):
        its = alt[c][1]
        for n, it in enumerate(its, 1):
            p = ponto(it["loc"])
            if p is None or any(b_.contains(p) for b_ in pular):
                continue
            x, y = p.x, p.y
            # rev2: conta os vizinhos pela posição real E pela deslocada (antes, dois nós no mesmo ponto caíam no mesmo leque)
            perto = [q for q in colocados if min(np.hypot(q[0] - x, q[1] - y), np.hypot(q[2] - x, q[3] - y)) < thr]
            if perto:
                # rev2: primeiro ângulo do leque cujo rótulo não cai sobre outro já colocado (nem sobre o ponto de outro nó)
                for k_ in range(len(perto), len(perto) + 10):
                    ang = np.deg2rad(35 + 70 * k_); r = thr * 1.1 * (1 + 0.3 * (len(perto) - 1)) * (1 + 0.25 * (k_ // 5))
                    lx, ly = x + r * np.cos(ang), y + r * np.sin(ang)
                    (ax0, ax1), (ay0, ay1) = ax.get_xlim(), ax.get_ylim(); mw, mh = (ax1 - ax0) * 0.05, (ay1 - ay0) * 0.05
                    dentro = ax0 + mw < lx < ax1 - mw and ay0 + mh < ly < ay1 - mh and not (lx > ax0 + 0.6 * (ax1 - ax0) and ly < ay0 + 0.17 * (ay1 - ay0))
                    if dentro and all(min(np.hypot(q[0] - lx, q[1] - ly), np.hypot(q[2] - lx, q[3] - ly)) >= thr * 0.9 for q in colocados):
                        break
                ax.plot([x, lx], [y, ly], color=INK2, lw=0.45, zorder=15)
            else:
                lx, ly = x, y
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


def escala(ax, x0, x1, y0, y1, fs=5.6):
    half = (x1 - x0) / 2
    km = 5 if half > 9000 else (2 if half > 4000 else (1 if half > 1500 else (0.5 if half > 700 else 0.2)))
    L = km * 1000; sx, sy = x1 - L - (x1 - x0) * 0.05, y0 + (y1 - y0) * 0.05
    ax.plot([sx, sx + L], [sy, sy], color=INK, lw=1.1, zorder=18, solid_capstyle="butt")
    ax.text(sx + L / 2, sy + (y1 - y0) * 0.025, f"{km * 1000:.0f} m" if km < 1 else f"{km:g} km", ha="center", va="bottom", fontsize=fs, color=INK, zorder=18, path_effects=HALO)


W = 7.2
MW, MH = 4.25, 3.0           # mapa geral (pol.)
ZW = W - 0.12 - MW - 0.18 - 0.05  # coluna dos quadros
for csv, ex, sufx, tit, sub in casos:
    alt = {}
    for c in ("C1", "C2"):
        st, e = itinerario(csv, ex, c); alt[c] = (st, linhas_texto(st))
    geoms = [s["geom"] for c in alt for s in alt[c][0] if s.get("geom") is not None]
    pts = [ponto(it["loc"]) for c in alt for it in alt[c][1]]
    x0, y0, x1, y1 = unary_union(geoms + [p for p in pts if p is not None]).bounds
    m = max(x1 - x0, y1 - y0) * 0.05; x0, x1, y0, y1 = x0 - m, x1 + m, y0 - m, y1 + m
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; asp = MH / MW
    hw = max((x1 - x0) / 2, (y1 - y0) / 2 / asp); hh = hw * asp
    x0, x1, y0, y1 = cx - hw, cx + hw, cy - hh, cy + hh
    larg = x1 - x0
    zs = zonas_detalhe(alt, x0, x1)
    caixas = [z_["box"] for z_ in zs]
    # itinerário mínimo (09/12, pedido do autor): só o que acontece em cada passo, sem nomes de locais; C1-n / C2-n como no mapa
    import textwrap as _tw
    curtos = {c: passos_curtos(alt[c][0]) for c in alt}
    assert all(len(curtos[c]) == len(alt[c][1]) for c in alt)
    kc = 0
    for a_, b_ in zip(alt["C1"][1], alt["C2"][1]):
        if a_["txt"] == b_["txt"] and hhmm(a_["t"]) == hhmm(b_["t"]):
            kc += 1
        else:
            break
    LH, GAP, SUBW = 0.092, 0.03, 1.72
    listas = {}
    for c in ("C1", "C2"):
        ls_ = [(f"{c}-{n_}", it, _tw.wrap(curtos[c][n_ - 1], 27)) for n_, it in enumerate(alt[c][1], 1)]
        if c == "C2" and kc >= 2:
            ls_ = [(f"C2-1…{kc}", None, [f"= C1-1…{kc}"])] + ls_[kc:]
        listas[c] = ls_
    def _alt_sub(ls_):
        h_ = [len(w_) * LH + GAP for *_, w_ in ls_]; k_ = int(np.ceil(len(ls_) / 2))
        return max(sum(h_[:k_]), sum(h_[k_:]))
    txth = 0.2 + max(_alt_sub(listas[c]) for c in listas)
    TOP = 0.48; LEGH = 0.42
    H = TOP + MH + LEGH + txth + 0.05
    fig = plt.figure(figsize=(W, H))
    fig.text(0.012, 1 - 0.08 / H, tit, fontsize=9, fontweight="bold", va="top", color=INK)
    tc1, tc2 = float(e.min_c1), float(e.min_c2)
    fig.text(0.012, 1 - 0.27 / H, f"{sub}  ·  C1 {tc1:.1f} min  ·  C2 {tc2:.1f} min door to door (gain {tc1 - tc2 + 1e-9:.1f} min)", fontsize=7.2, va="top", color=INK2)
    # mapa geral
    ax = fig.add_axes([0.12 / W, 1 - (TOP + MH) / H, MW / W, MH / H])
    draw_base(ax, (x0, y0, x1, y1), "cidade" if larg > 14000 else "bairro", escala=0.8)
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    for s_ in ax.spines.values():
        s_.set_color(BASE); s_.set_linewidth(0.6)
    desenha_sob(ax, alt, larg=larg)
    nos(ax, alt, thr=larg * 0.03, pular=caixas)
    for z_ in zs:
        ax.add_patch(Rectangle((z_["cx"] - z_["hz"], z_["cy"] - z_["hz"]), 2 * z_["hz"], 2 * z_["hz"], fill=False, ec=INK, lw=0.8, zorder=19))
        _cima = z_["cy"] + z_["hz"] + (y1 - y0) * 0.05 < y1
        ax.text(z_["cx"] - z_["hz"], z_["cy"] + z_["hz"] if _cima else z_["cy"] - z_["hz"], z_["k"], fontsize=7, fontweight="bold", color=INK,
                ha="right", va="bottom" if _cima else "top", zorder=19,
                path_effects=[pe.withStroke(linewidth=2, foreground="white")])
    escala(ax, x0, x1, y0, y1)
    # quadros ampliados: grade 2 x 2 (ou coluna, se forem até 2)
    n = len(zs); zx0 = (0.12 + MW + 0.18) / W
    if n:
        cols = 1 if n == 1 else 2; rows = int(np.ceil(n / cols))
        lado = min((ZW - 0.1 * (cols - 1)) / cols, (MH - 0.1 * (rows - 1)) / rows)
        for i, z_ in enumerate(zs):
            r_, c_ = divmod(i, cols)
            l_ = zx0 + c_ * (lado + 0.1) / W; b_ = 1 - (TOP + (r_ + 1) * lado + r_ * 0.1) / H
            ins = fig.add_axes([l_, b_, lado / W, lado / H])
            bb = (z_["cx"] - z_["hz"], z_["cy"] - z_["hz"], z_["cx"] + z_["hz"], z_["cy"] + z_["hz"])
            draw_base(ins, bb, "rua", escala=0.7)
            ins.set_xlim(bb[0], bb[2]); ins.set_ylim(bb[1], bb[3]); ins.set_aspect("equal")
            desenha_sob(ins, alt, lw=1.15, larg=bb[2] - bb[0])
            nos(ins, alt, thr=(bb[2] - bb[0]) * 0.085, ms=0.95)
            ins.set_xlim(bb[0], bb[2]); ins.set_ylim(bb[1], bb[3]); ins.set_xticks([]); ins.set_yticks([])
            for s_ in ins.spines.values():
                s_.set_color(INK); s_.set_linewidth(0.8)
            ins.text(0.03, 0.97, z_["k"], transform=ins.transAxes, fontsize=8, fontweight="bold", ha="left", va="top", color=INK, zorder=20,
                     bbox=dict(boxstyle="square,pad=0.2", fc="white", ec=INK, lw=0.6))
            escala(ins, *bb[0::2], *bb[1::2], fs=5.0)
    # legenda
    sw = lambda col: Line2D([], [], color=col, lw=1.7)
    leg_y = 1 - (TOP + MH + 0.06) / H
    fig.legend(handles=[sw(BLUE), sw(VIOLET), sw(AQUA), sw(ORANGE), Line2D([], [], color=INK, lw=1, ls=(0, (1, 1.2)))],
               labels=["Bus", "Train / metro", "BRT", "Bike-share", "Walk"], loc="upper left", bbox_to_anchor=(0.1 / W, leg_y), ncol=5,
               frameon=False, fontsize=6.0, handlelength=1.6, columnspacing=1.0, borderaxespad=0)
    fig.legend(handles=[Line2D([], [], color="#8a8a8a", lw=6, alpha=0.45), Line2D([], [], color="#3a3a3a", lw=1.7),
                        Line2D([], [], marker="s", ls="", ms=5.5, mfc="#6b6b6b", mec="white"), Line2D([], [], marker="o", ls="", ms=6, mfc="white", mec=INK),
                        Line2D([], [], marker="D", ls="", ms=4.5, mfc=RESCOL, mec="white"), Line2D([], [], marker="*", ls="", ms=8, mfc=STARCOL, mec=INK, mew=0.5)],
               labels=["C1 (wide band)", "C2 (thin line)", "C1 step (C1-n)", "C2 step (C2-n)", "Residence", "University building"],
               loc="upper left", bbox_to_anchor=(0.1 / W, leg_y - 0.17 / H), ncol=6, frameon=False, fontsize=6.0, handlelength=1.6,
               columnspacing=1.0, borderaxespad=0)
    # itinerário: C1 | C2, cada um em duas subcolunas
    for j, c in enumerate(("C1", "C2")):
        left = 0.12 + j * 3.55
        nome = f"C1 · walk + public transport · {tc1:.1f} min" if c == "C1" else f"C2 · bike-share + public transport · {tc2:.1f} min"
        fig.text(left / W, (0.05 + txth) / H, nome, fontsize=6.6, fontweight="bold", va="top", ha="left", color=INK)
        ls_ = listas[c]; k_ = int(np.ceil(len(ls_) / 2))
        for sc, parte in enumerate((ls_[:k_], ls_[k_:])):
            x_ = left + sc * SUBW; y_ = 0.05 + txth - 0.2
            for rot, item, w_ in parte:
                fc, tc = ("#6b6b6b", "white") if c == "C1" else ("white", INK)
                fig.text(x_ / W, y_ / H, rot, fontsize=5.0, fontweight="bold", va="top", ha="left", color=tc,
                         bbox=dict(boxstyle="round,pad=0.18" if c == "C2" else "square,pad=0.18", fc=fc, ec=INK if c == "C2" else "none", lw=0.5))
                if item is not None:
                    p = ponto(item["loc"]); kz = next((z_["k"] for z_ in zs if p is not None and z_["box"].contains(p)), "")
                    fig.text((x_ + 0.34) / W, y_ / H, hhmm(item["t"]), fontsize=5.5, va="top", ha="left", color=INK, fontweight="bold")
                    fig.text((x_ + 0.60) / W, y_ / H, kz, fontsize=5.5, va="top", ha="left", color=INK, fontweight="bold")
                fig.text((x_ + 0.70) / W, y_ / H, "\n".join(w_), fontsize=5.4, va="top", ha="left", color=INK2, linespacing=1.12,
                         style="italic" if item is None else "normal")
                y_ -= len(w_) * LH + GAP
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"fig7_case_{sufx}_overlay_rev4.{ext}", dpi=300)
    plt.close(fig)
    print("ok", sufx, [len(alt[c][1]) for c in alt], "zonas", [(z_["k"], round(z_["hz"])) for z_ in zs], "H", round(H, 2))
