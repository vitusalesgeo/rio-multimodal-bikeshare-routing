"""Tarifas por caminho (P3, 27/11; valores de tarifas_2026-11_rascunho.csv, a confirmar).

Cenários de TP:
  SEM_BU  soma das tarifas unitárias (municipal R$ 5; executivo pela tabela do GTFS; metrô R$ 7,90; trem R$ 7,60).
  BU      Bilhete Único Carioca: R$ 5 cobre até 3 embarques municipais (ônibus, BRT, VLT) em 3 h; o 4º embarque municipal
          paga nova tarifa; executivo, metrô e trem pagos à parte.
  INTEG   BU + integrações com trilhos: ônibus + metrô R$ 8,80 (BRT + metrô R$ 9,70) no lugar de R$ 5 + R$ 7,90; com trem,
          teto do Bilhete Único Intermunicipal (R$ 9,40) para renda até R$ 3.205,20 (embarques não executivos).
Bicicleta (por trecho de bike): AVULSO R$ 7,90; MENSAL R$ 43,90 / (22 dias × trechos por dia); ANUAL R$ 23,49 / (22 × trechos por dia),
com trechos por dia = 2 × trechos de bike no sentido (ida e volta iguais).
07/12 (victor): tarifa social do trem, R$ 5,00 por embarque para renda até R$ 3.205,20 (quem tem o Bilhete Único
Intermunicipal), nos três cenários. Versão anterior em versoes_2026-12-07_pre_tarifa_social/.
"""
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

P3 = Path(__file__).resolve().parent
TREM_SOCIAL = 5.00
MUN, METRO, TREM, BUC_EMB, INT_ONI_METRO, INT_BRT_METRO, BUI, BUI_RENDA = 5.0, 7.90, 7.60, 3, 8.80, 9.70, 9.40, 3205.20
BIKE = {"AVULSO": 7.90, "MENSAL": 43.90, "ANUAL": 23.49}
CEN_TP = ["SEM_BU", "BU", "INTEG"]

z = zipfile.ZipFile(P3 / "rede_p3s_com_exec/rio_integrado_novembro_2026_conectores.zip")
_r = pd.read_csv(z.open("routes.txt"), dtype=str)
_fr = pd.read_csv(z.open("fare_rules.txt"), dtype=str).merge(pd.read_csv(z.open("fare_attributes.txt"), dtype=str), on="fare_id")
_price = dict(zip(_fr.route_id, _fr.price.astype(float)))
TIPO = {}
for rid, rt in zip(_r.route_id, _r.route_type.astype(int)):
    if rt == 1:
        TIPO[rid] = ("METRO", METRO)
    elif rt == 2:
        TIPO[rid] = ("TREM", TREM)
    elif rt == 3 or (rid in _price and _price[rid] > MUN):
        TIPO[rid] = ("EXEC", _price.get(rid, 16.60))
    elif rt == 702:
        TIPO[rid] = ("BRT", MUN)
    else:
        TIPO[rid] = ("MUN", MUN)


def tarifa(routes, renda):
    """Devolve {cenário: R$} para uma sequência 'r1|r2|…'."""
    if not isinstance(routes, str) or not routes:
        return {c: np.nan for c in CEN_TP}
    legs = [TIPO.get(r, ("MUN", MUN)) for r in routes.split("|")]
    mun = [t for t, _ in legs if t in ("MUN", "BRT")]
    exe = sum(p for t, p in legs if t == "EXEC")
    n_metro = sum(t == "METRO" for t, _ in legs); n_trem = sum(t == "TREM" for t, _ in legs)
    trem = TREM_SOCIAL if renda is not None and renda <= BUI_RENDA else TREM  # 07/12: tarifa social do trem (BUI)
    sem = len(mun) * MUN + exe + n_metro * METRO + n_trem * trem
    bu_mun = int(np.ceil(len(mun) / BUC_EMB)) * MUN if mun else 0.0
    bu = bu_mun + exe + n_metro * METRO + n_trem * trem
    integ = bu
    if n_metro and mun:
        integ = min(integ, bu - MUN - METRO + (INT_BRT_METRO if "BRT" in mun else INT_ONI_METRO))
    if n_trem and renda is not None and renda <= BUI_RENDA:
        integ = min(integ, BUI + exe)
    return {"SEM_BU": sem, "BU": bu, "INTEG": integ}


def bike_por_trecho(plano, trechos_sentido):
    if plano == "AVULSO":
        return BIKE["AVULSO"]
    por_dia = 2 * max(trechos_sentido, 1)
    return BIKE[plano] / (22 * por_dia)
