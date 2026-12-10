"""Travessias aquaviárias no GTFS integrado (victor, 03/12/2026: "incorpore isso ao gtfs integrado e avalie os casos em que
utilizar a barca pode significar caminho mínimo multimodal").

Entrada (não alterada): gtfs_conectores/rio_integrado_novembro_2026_conectores.zip.
Saída nova: gtfs_conectores/rio_integrado_novembro_2026_conectores_barcas.zip + barcas_gtfs_fontes.json.

Linhas e fontes
  Barcas Rio (dias úteis; serviço U_REG, o mesmo da data de roteamento 12/11/2026):
    Cocotá–Praça XV   https://barcasrio.com.br/linhas_/1009-4-3/  Cocotá→Praça XV 7h00, 8h00, 9h20; Praça XV→Cocotá 17h30, 18h40, 19h50
                      ("não funciona nos fins de semana e feriados"); travessia 55 min (OSM duration=PT55M; site: "até 61 minutos").
    Arariboia–Praça XV https://barcasrio.com.br/linhas_/1009/  quadro de dias úteis com intervalos por período; travessia 20 min
                      (OSM PT20M; site: "até 22 minutos").
    Charitas–Praça XV https://barcasrio.com.br/linhas_/1009-2/  quadro de dias úteis; travessia 20 min (OSM PT20M; site: "até 28 minutos").
    Paquetá: sem quadro de horários lido no site; fica fora (não há residência nem prédio da amostra em Paquetá).
  Barcos das lagoas da Barra (Ilha da Gigóia, Ilha Primeira, Condado de Cascais, Muzema): sem quadro publicado; guias citam barqueiros
    em vaivém contínuo e espera de poucos minutos (Time Out Rio). HIPÓTESE: intervalo de 10 min das 5h às 24h, travessia de 5 min
    (OSM duration=00:05 na Gigóia e na Ilha Primeira).
  Fora: Praia da Bica–Praça XV (Ecotur Ilha; sem horário encontrado), Ilha Fiscal (passeio da Marinha), 1º Distrito–CIAW (privado),
    Zumbi–Paquetá (access=no), balsas da Lagoa de Marapendi (sem operador público/horário).
Pontos de atracação = extremidades das vias route=ferry do OSM (basemap/barcas_osm_2026-12-03.gpkg do artigo).
"""
from pathlib import Path
import io
import json
import zipfile

import geopandas as gpd
import pandas as pd

P3 = Path(__file__).resolve().parent
ENT = P3 / "gtfs_conectores" / "rio_integrado_novembro_2026_conectores.zip"
SAI = P3 / "gtfs_conectores" / "rio_integrado_novembro_2026_conectores_barcas_v3.zip"  # v3 (03/12): botes a R$ 2 no dia (R$ 5 de madrugada), informado por victor; v2 R$ 5, v1 R$ 10
assert not SAI.exists(), "saída já existe; versionar com outro nome"
osm = gpd.read_file(P3.parent / "artigo_jtg_2026-12-01" / "basemap" / "barcas_osm_2026-12-03.gpkg").to_crs(4326)


def ponta(idx, fim):
    g = osm.geometry.iloc[idx]; ls = g.geoms[0] if hasattr(g, "geoms") else g
    x, y = ls.coords[-1 if fim else 0]
    return round(y, 6), round(x, 6)


STOPS = {  # id: (nome, (lat, lon))
    "BARCA_PRACA_XV": ("Estação Praça XV (Barcas)", ponta(3, True)),
    "BARCA_COCOTA": ("Estação Cocotá (Barcas)", ponta(3, False)),
    "BARCA_ARARIBOIA": ("Estação Arariboia (Barcas)", ponta(0, True)),
    "BARCA_CHARITAS": ("Estação Charitas (Barcas)", ponta(1, False)),
    "BOTE_GIGOIA_ILHA": ("Ilha da Gigóia (píer da ilha)", ponta(6, True)),
    "BOTE_GIGOIA_CONT": ("Jardim Oceânico (píer da Gigóia)", ponta(6, False)),
    "BOTE_PRIMEIRA_A": ("Ilha Primeira (píer)", ponta(9, False)),
    "BOTE_PRIMEIRA_B": ("Ilha Primeira (margem)", ponta(9, True)),
    "BOTE_PRIMEIRA_C": ("Ilha Primeira (margem leste)", ponta(31, False)),
    "BOTE_CASCAIS": ("Condado de Cascais (píer)", ponta(28, False)),
    "BOTE_DOWNTOWN": ("Downtown (píer)", ponta(28, True)),
    "BOTE_MUZEMA": ("Muzema (píer)", ponta(32, False)),
    "BOTE_MUZEMA_B": ("Muzema (margem sul)", ponta(32, True)),
}


def faixa(h0, h1, passo):  # "das h0 às h1 a cada passo" (inclusive)
    t, out = h0, []
    while t <= h1 + 1e-9:
        out.append(t); t += passo
    return out


def hm(s):
    h, m = s.split(":"); return int(h) * 60 + int(m)


def lista(*itens):
    out = []
    for it in itens:
        if isinstance(it, tuple):
            out += faixa(hm(it[0]), hm(it[1]), it[2])
        else:
            out.append(hm(it))
    return sorted(set(out))


ARARIBOIA_XV = lista("5:40", "6:00", "6:15", ("6:30", "10:00", 15), *[f"{h}:{m:02d}" for h in range(10, 17) for m in (0, 20, 40) if (h, m) >= (10, 20) and (h, m) <= (16, 20)],
                     ("16:40", "20:00", 20), "20:20", "20:40", "21:00", "21:20", "21:40", "22:00", "22:30", "23:00", "23:30")
XV_ARARIBOIA = lista("6:00", "6:30", ("6:30", "10:10", 20), *[f"{h}:{m:02d}" for h in range(10, 17) for m in (10, 30, 50) if (h, m) >= (10, 30) and (h, m) <= (16, 10)],
                     ("16:30", "20:30", 15), "20:50", "21:10", "21:30", "21:50", "22:10", "22:30", "23:00", "23:30", "24:00")
XV_CHARITAS = lista(("7:00", "10:00", 20), "10:30", "11:00", "11:30", "12:00", "16:00", "16:40", ("17:00", "20:00", 20), "20:30", "21:00")
CHARITAS_XV = lista(("6:30", "10:30", 20), "10:30", "11:00", "11:30", "12:00", "16:30", ("17:10", "20:10", 20))
BOTE = list(range(5 * 60, 24 * 60, 10))  # hipótese

LINHAS = [  # route_id, nome, agência, [(origem, destino, partidas, duração)]
    ("BARCA_COCOTA", "Cocotá – Praça XV", "BARCAS", [("BARCA_COCOTA", "BARCA_PRACA_XV", lista("7:00", "8:00", "9:20"), 55),
                                                     ("BARCA_PRACA_XV", "BARCA_COCOTA", lista("17:30", "18:40", "19:50"), 55)]),
    ("BARCA_ARARIBOIA", "Arariboia – Praça XV", "BARCAS", [("BARCA_ARARIBOIA", "BARCA_PRACA_XV", ARARIBOIA_XV, 20),
                                                           ("BARCA_PRACA_XV", "BARCA_ARARIBOIA", XV_ARARIBOIA, 20)]),
    ("BARCA_CHARITAS", "Charitas – Praça XV", "BARCAS", [("BARCA_PRACA_XV", "BARCA_CHARITAS", XV_CHARITAS, 20),
                                                         ("BARCA_CHARITAS", "BARCA_PRACA_XV", CHARITAS_XV, 20)]),
    ("BOTE_GIGOIA", "Ilha da Gigóia – Jardim Oceânico", "BOTES", [("BOTE_GIGOIA_ILHA", "BOTE_GIGOIA_CONT", BOTE, 5), ("BOTE_GIGOIA_CONT", "BOTE_GIGOIA_ILHA", BOTE, 5)]),
    ("BOTE_PRIMEIRA", "Ilha Primeira", "BOTES", [("BOTE_PRIMEIRA_A", "BOTE_PRIMEIRA_B", BOTE, 5), ("BOTE_PRIMEIRA_B", "BOTE_PRIMEIRA_A", BOTE, 5),
                                                 ("BOTE_PRIMEIRA_C", "BOTE_PRIMEIRA_A", BOTE, 5), ("BOTE_PRIMEIRA_A", "BOTE_PRIMEIRA_C", BOTE, 5)]),
    ("BOTE_CASCAIS", "Condado de Cascais – Downtown", "BOTES", [("BOTE_CASCAIS", "BOTE_DOWNTOWN", BOTE, 5), ("BOTE_DOWNTOWN", "BOTE_CASCAIS", BOTE, 5)]),
    ("BOTE_MUZEMA", "Muzema", "BOTES", [("BOTE_MUZEMA", "BOTE_MUZEMA_B", BOTE, 5), ("BOTE_MUZEMA_B", "BOTE_MUZEMA", BOTE, 5)]),
]


def t(m):
    return f"{m // 60:02d}:{m % 60:02d}:00"


zin = zipfile.ZipFile(ENT)
tab = {n: pd.read_csv(zin.open(n), dtype=str, keep_default_na=False) for n in zin.namelist()}
ag = pd.DataFrame([{"agency_id": "BARCAS", "agency_name": "Barcas Rio", "agency_url": "https://barcasrio.com.br/", "agency_timezone": "America/Sao_Paulo", "agency_lang": "pt"},
                   {"agency_id": "BOTES", "agency_name": "Barqueiros das lagoas da Barra (hipótese de oferta)", "agency_url": "https://www.openstreetmap.org/", "agency_timezone": "America/Sao_Paulo", "agency_lang": "pt"}])
st = pd.DataFrame([{"stop_id": k, "stop_name": v[0], "stop_lat": v[1][0], "stop_lon": v[1][1], "location_type": "0"} for k, v in STOPS.items()])
rt, tr, stt = [], [], []
for rid, nome, agid, sentidos in LINHAS:
    rt.append({"route_id": rid, "agency_id": agid, "route_short_name": rid.split("_", 1)[1].title(), "route_long_name": nome, "route_type": "4", "route_color": "1F5F8B", "route_text_color": "FFFFFF"})
    for k, (o, d, partidas, dur) in enumerate(sentidos):
        for p in partidas:
            tid = f"{rid}_{k}_{p:04d}"
            tr.append({"trip_id": tid, "route_id": rid, "service_id": "U_REG", "trip_headsign": STOPS[d][0], "direction_id": str(k % 2)})
            stt += [{"trip_id": tid, "stop_sequence": "0", "stop_id": o, "arrival_time": t(p), "departure_time": t(p), "timepoint": "1"},
                    {"trip_id": tid, "stop_sequence": "1", "stop_id": d, "arrival_time": t(p + dur), "departure_time": t(p + dur), "timepoint": "1"}]
fa = pd.DataFrame([{"fare_id": "BARCA_5", "price": "5.00", "currency_type": "BRL", "payment_method": "0", "transfers": "0", "agency_id": "BARCAS"},
                   {"fare_id": "BARCA_CHARITAS", "price": "7.70", "currency_type": "BRL", "payment_method": "0", "transfers": "0", "agency_id": "BARCAS"},
                   {"fare_id": "BOTE_10", "price": "2.00", "currency_type": "BRL", "payment_method": "0", "transfers": "0", "agency_id": "BOTES"}])
fr = pd.DataFrame([{"fare_id": "BARCA_5", "route_id": "BARCA_COCOTA"}, {"fare_id": "BARCA_5", "route_id": "BARCA_ARARIBOIA"},
                   {"fare_id": "BARCA_CHARITAS", "route_id": "BARCA_CHARITAS"}] + [{"fare_id": "BOTE_10", "route_id": r[0]} for r in LINHAS if r[2] == "BOTES"])
novo = {"agency.txt": ag, "stops.txt": st, "routes.txt": pd.DataFrame(rt), "trips.txt": pd.DataFrame(tr), "stop_times.txt": pd.DataFrame(stt),
        "fare_attributes.txt": fa, "fare_rules.txt": fr}
with zipfile.ZipFile(SAI, "w", zipfile.ZIP_DEFLATED) as zo:
    for n, df in tab.items():
        if n in novo:
            df = pd.concat([df, novo[n]], ignore_index=True).fillna("")
        if n == "feed_info.txt":
            df["feed_version"] = df.feed_version + "_barcas_2026-12-03"
        b = io.StringIO(); df.to_csv(b, index=False); zo.writestr(n, b.getvalue())
res = {"saida": SAI.name, "viagens_por_linha": pd.DataFrame(tr).groupby("route_id").size().to_dict(), "paradas": {k: v[1] for k, v in STOPS.items()},
       "fontes": {"BARCA_*": ["https://barcasrio.com.br/linhas_/1009-4-3/", "https://barcasrio.com.br/linhas_/1009/", "https://barcasrio.com.br/linhas_/1009-2/"],
                  "BOTE_*": "hipótese conservadora: 10 min, 5h–24h, 5 min de travessia, R$ 2 (R$ 2 por pessoa, R$ 5 de madrugada: texto de guia da ilha enviado por victor em 03/12, chalanas 24 h, deck na Av. Armando Lombardi 370, 5 min a pé do metrô Jardim Oceânico); relatos (não oficiais) da Gigóia: 'a cada poucos minutos', 24 h, ~2 min (https://www.ilhadagigoia.com.br/planeje.html, 2026); a cada 5/10 min, ~R$ 5 (https://www.jornaldoestadodorio.com.br/ilha-da-gigoia-um-paraiso-oculto-na-barra-da-tijuca/, ~2019); R$ 2 em 2022 (odiariodeumaviajante.com.br). Muzema, Primeira e Cascais: sem fonte, mesma hipótese"},
       "lidas_em": "2026-12-03"}
(P3 / "gtfs_conectores" / "barcas_gtfs_fontes_v3.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1))
