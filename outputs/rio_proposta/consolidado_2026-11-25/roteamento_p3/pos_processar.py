"""P3 — pós-processamento sobre o Pareto (tempo × embarques) da rodada TEC (rede_p3s_com_exec/lotes_TEC).

Etapa 1 (`python pos_processar.py pontes`): escolhe C1 e C2 por custo generalizado e lista as "pontes" (embarque < 3 min colado
          a caminhada) para as quais é preciso a caminhada direta → pontes_pedidos.csv (pares de pontos).
Etapa R  (`Rscript pontes_caminhada.R`): caminhada direta em rede para esses pares (teto de 40 min) → pontes_caminhada.csv.
Etapa 2 (`python pos_processar.py final`): aplica as pontes, recalcula a escolha para cada variante e grava no banco:
          rot_p3_escolhas (par × variante) e rot_p3_resumo; auditoria em auditoria_p3.json.

Custo generalizado: cg = porta_s + λ·60·embarques + (w − 1)·caminhada_s. Referência λ = 5, w = 1; variantes λ ∈ {2, 5, 8}, w ∈ {1; 1,5; 2}.
C2: exclui candidatos "NAO_APLICAR_MESMO_SERVICO". Ganho de tempo = porta(C1 escolhido) − porta(C2 escolhido) > 60 s.
Robusto = ganho > 60 s em todas as variantes. Quase empate = outra alternativa estruturalmente diferente (outras linhas) a ≤ 180 s
de custo da escolhida.
Ponte (embarques = 2): (a) último embarque curto → nova chegada = desembarque do 1º + caminhada direta até o fim do TP; substitui
se o tempo extra ≤ λ min; (b) primeiro embarque curto → caminhada direta do início do TP até o embarque do 2º; substitui se
chegar até o horário de embarque do 2º. Embarques ≥ 3 com trecho curto ficam marcados (não alterados).
"""
from pathlib import Path
import json
import sqlite3
import sys
import zipfile

import numpy as np
import pandas as pd

CONS = Path.home() / "Documents/Codex/2026-09-07/files-mentioned-by-the-user-rdt2026/outputs/rio_proposta/consolidado_2026-11-25"
import os
# rede: P3_REDE=rede_p3s_sem_exec para o contrafactual sem executivo (tabelas e arquivos com o sufixo _sem_exec) (27/11)
REDE = os.environ.get("P3_REDE", "rede_p3s_com_exec"); SUF = "" if REDE == "rede_p3s_com_exec" else "_" + REDE.replace("rede_p3s_", "")
P3 = CONS / "roteamento_p3"; R = P3 / REDE; L = R / "lotes_TEC"
# variante de sensibilidade (30/11): P3_VAR=lts3 lê lotes_lts3_<k> e grava com sufixo _lts3
VAR = os.environ.get("P3_VAR", "")
SUF0 = SUF
TETO = ("_teto" if os.environ.get("P3_TETO") == "1" else "") + ("_taxa" if os.environ.get("P3_TAXA_BIKE") else "") + (f"_l{os.environ['P3_LAMBDA_TAR']}" if os.environ.get("P3_LAMBDA_TAR") else "")  # 07/12 (parecer 1.4): P3_LAMBDA_TAR=5 usa na análise com tarifas o mesmo λ da análise de tempo; 07/12: P3_TAXA_BIKE=9.99 soma a taxa de retirada (e-bike no Rio) por trecho de bike  # 07/12: só no nome das saídas; as substituições seguem as da rede
# 04/12: P3_AC=1 — variantes roteadas por inteiro nas redes com as regras gerais (ida em rede_p3s_ac_*, volta em rede_p3s_acv_*), com o
# pedal já sem vias rápidas pela regra; lê as duas pastas e dispensa as substituições e a aproximação do Δ. P3_VAR=base é a rodada
# básica (TEC + R1–R3, sem W e sem ref_final) nessas redes e grava com o sufixo _basico.
AC2 = os.environ.get("P3_AC") == "1"
ROOTS = [P3 / REDE.replace("rede_p3s_", "rede_p3s_ac_"), P3 / REDE.replace("rede_p3s_", "rede_p3s_acv_")] if AC2 else [R]
if VAR:
    SUF += "_basico" if VAR == "base" else "_" + VAR; L = R / f"lotes_{VAR}_TEC"
BASICO = os.environ.get("P3_BASICO") == "1" or VAR == "base"  # comparação justa com variantes: só TEC + R1–R3, sem W e sem ref_final
if BASICO and VAR != "base":
    SUF += "_basico"
VARS = [(2, 1.0), (5, 1.0), (8, 1.0), (5, 1.5), (5, 2.0), (15, 1.0)]
VARS_ROB = [(2, 1.0), (5, 1.0), (8, 1.0), (5, 1.5), (5, 2.0)]  # 02/12: λ = 15 (faixa central da literatura) é reportado à parte
REF = (5, 1.0)
CURTO = 180

res = pd.concat([pd.read_csv(f, low_memory=False) for rr in ROOTS for f in sorted((rr / L.name).glob("resultado_*.csv"))], ignore_index=True)
# fronteira tempo × embarques: o RAPTOR devolve 1 caminho por par/minuto; as rodadas com no máximo k = 1, 2, 3 (R1–R3) e 4 (TEC)
# fornecem o melhor caminho para cada k (26/11)
_dirs = [rr / L.name for rr in ROOTS] + [rr / (f"lotes_{VAR}_{k}" if VAR else f"lotes_{k}") for rr in ROOTS for k in (("R1", "R2", "R3") if (BASICO or VAR) else ("R1", "R2", "R3", "W10", "W15")) if (rr / (f"lotes_{VAR}_{k}" if VAR else f"lotes_{k}")).exists()]  # W10/W15: caminhada (27/11)
par = pd.concat([pd.read_csv(f, low_memory=False, dtype={"routes": str, "ride_secs": str, "boards": str, "alights": str}).assign(lote=dd.name.replace("lotes_", ""))
                 for dd in _dirs for f in sorted(dd.glob("pareto_*.csv"))], ignore_index=True)
print("rodadas usadas na fronteira:", [d.name for d in _dirs])
# 10/12: sensibilidade ao limite de embarques (rodar_e5.ps1 / rodar_e6.ps1). P3_EMB=E5 (exige P3_VAR=base e P3_AC=1): a escolha
# principal (resultado_*) passa a ser a rodada com até 5 embarques (lotes_base_E5) e a fronteira ganha k = 5; sufixo _e5.
# P3_EMB=E6: igual, mas nos pares de casos_e6_acima90min.csv (C1 de referência > 90 min) a escolha vem da rodada com até 6
# embarques (lotes_base_E6) e a fronteira ganha k = 6; sufixo _e6. Mesma regra para C1 e C2.
EMB = os.environ.get("P3_EMB", "").upper()
if EMB:
    assert VAR == "base" and AC2 and EMB in ("E5", "E6"), "P3_EMB exige P3_VAR=base, P3_AC=1 e E5/E6"
    SUF += "_" + EMB.lower()
    _K = ["origem_res", "campus", "sentido"]
    _ler = lambda pasta, pat: pd.concat([pd.read_csv(f, low_memory=False, **({"dtype": {"routes": str, "ride_secs": str, "boards": str, "alights": str}} if pat == "pareto" else {})).assign(**({"lote": pasta.replace("lotes_", "")} if pat == "pareto" else {}))
                                         for rr in ROOTS for f in sorted((rr / pasta).glob(f"{pat}_*.csv"))], ignore_index=True)
    res = _ler("lotes_base_E5", "resultado")
    par = pd.concat([par, _ler("lotes_base_E5", "pareto")], ignore_index=True)
    if EMB == "E6":
        r6 = _ler("lotes_base_E6", "resultado")
        k6 = r6[_K].drop_duplicates().assign(_e6=1)
        res = res.merge(k6, on=_K, how="left"); res = pd.concat([res[res._e6.isna()].drop(columns="_e6"), r6], ignore_index=True)
        par = pd.concat([par, _ler("lotes_base_E6", "pareto")], ignore_index=True)
        print("pares com até 6 embarques:", len(k6))
    par = par.drop_duplicates(["origem_res", "campus", "sentido", "alt", "porta_s", "rides", "routes", "ret1", "ret2", "dev1", "dev2"])
    print(f"{EMB}: escolha principal de lotes_base_E5{' + E6' if EMB == 'E6' else ''}; resultado {len(res)} linhas")
# referência de ida recalculada com as regras da P3 (27/11): os pares cujo C1 não chegava até 08h na referência do r5r e que têm
# partida pontual até 45 min antes usam as rodadas lotes_ref_final_<k> (mesmas regras, na nova referência)
_cf = P3 / "casos_ref_final.csv"
if not SUF and _cf.exists():
    rf = pd.read_csv(_cf).rename(columns={"origem": "origem_res"})[["origem_res", "campus"]].assign(sentido="ida", _rf=1)
    def _tira(x):
        x = x.merge(rf, on=["origem_res", "campus", "sentido"], how="left"); return x[x._rf.isna()].drop(columns="_rf")
    res = pd.concat([_tira(res)] + [pd.read_csv(f, low_memory=False) for f in sorted((R / "lotes_ref_final_TEC").glob("resultado_*.csv"))], ignore_index=True)
    par = pd.concat([_tira(par)] + [pd.read_csv(f, low_memory=False, dtype={"routes": str, "ride_secs": str, "boards": str, "alights": str}).assign(lote=k)
                     for k in ("TEC", "R1", "R2", "R3", "W10", "W15") for f in sorted((R / f"lotes_ref_final_{k}").glob("pareto_*.csv"))], ignore_index=True)
    print("pares com referência P3 recalculada:", len(rf))
par = par.drop_duplicates(["origem_res", "campus", "sentido", "alt", "porta_s", "rides", "routes", "ret1", "ret2", "dev1", "dev2"])
# 30/11 (victor): bike não trafega em vias rápidas (≥ 70 km/h; motorway/trunk sem marcação; inclui o Túnel do Pasmado). Matriz de
# pedal corrigida em bike_docas_vias_rapidas.R (desvio por paralelas ou empurrar a bike; Δ medido sem relevo e somado ao pedal com
# relevo). Rede com executivo: os pares O-D afetados (casos_vias_rapidas.csv) foram refeitos em lotes_vr_<k> e substituem os originais.
# Demais variantes (sem executivo, LTS 3, básico): aproximação — soma-se Δ ao porta a porta dos candidatos de C2 que usam pares de docas
# afetados (descarta se o pedal passar de 15 min). Versões anteriores (Pasmado: descarte / lotes_pasm) ficam superadas.
_cv = P3 / "casos_vias_rapidas.csv"
if not SUF and _cv.exists() and (R / "lotes_vr_TEC").exists():
    af = pd.read_csv(_cv).rename(columns={"origem": "origem_res"})[["origem_res", "campus", "sentido"]].assign(_af=1)
    def _tira2(x):
        x = x.merge(af, on=["origem_res", "campus", "sentido"], how="left"); return x[x._af.isna()].drop(columns="_af")
    res = pd.concat([_tira2(res)] + [pd.read_csv(f, low_memory=False) for f in sorted((R / "lotes_vr_TEC").glob("resultado_*.csv"))], ignore_index=True)
    par = pd.concat([_tira2(par)] + [pd.read_csv(f, low_memory=False, dtype={"routes": str, "ride_secs": str, "boards": str, "alights": str}).assign(lote=k)
                     for k in ("TEC", "R1", "R2", "R3", "W10", "W15") for f in sorted((R / f"lotes_vr_{k}").glob("pareto_*.csv"))], ignore_index=True)
    par = par.drop_duplicates(["origem_res", "campus", "sentido", "alt", "porta_s", "rides", "routes", "ret1", "ret2", "dev1", "dev2"])
    print("pares refeitos sem vias rápidas:", len(af))
elif not AC2 and (P3 / "bike_pares_vias_rapidas.csv").exists():
    _bp = pd.read_csv(P3 / "bike_pares_vias_rapidas.csv")
    _dl = dict(zip(zip(_bp.from_id.astype(str), _bp.to_id.astype(str)), _bp.delta))
    _novo = pd.read_csv(P3 / "rede_p3s_com_exec/bike_docas.csv").set_index(["from_id", "to_id"]).travel_time_p50.to_dict()
    if VAR.startswith("ebike"):  # 02/12: e-bike — Δ de todos os pares (medido a 12 km/h) reescalado pela velocidade; pedal da matriz da e-bike
        _v = float(VAR.replace("ebike", ""))
        _bd = pd.read_csv(P3 / "rede_p3s_com_exec/bike_delta_vias_rapidas.csv")
        _bd = _bd[_bd.delta > 0]
        _dl = dict(zip(zip(_bd.from_id.astype(str), _bd.to_id.astype(str)), np.ceil(_bd.delta.clip(upper=60) * 12 / _v)))
        _novo = pd.read_csv(P3 / f"rede_p3s_com_exec/bike_docas_{VAR}.csv").set_index(["from_id", "to_id"]).travel_time_p50.to_dict()
    d1 = np.array([_dl.get((a, b), 0) for a, b in zip(par.ret1.astype(str), par.dev1.astype(str))])
    d2 = np.array([_dl.get((a, b), 0) for a, b in zip(par.ret2.astype(str), par.dev2.astype(str))])
    lon = np.array([(_novo.get((a, b), 0) + x > 15) or (_novo.get((c, e), 0) + y > 15)
                    for a, b, c, e, x, y in zip(par.ret1.astype(str), par.dev1.astype(str), par.ret2.astype(str), par.dev2.astype(str), d1, d2)])
    par = par.assign(porta_s=par.porta_s + 60 * (d1 + d2), chegada_s=par.chegada_s + 60 * (d1 + d2))[~lon]
    print("vias rápidas (aproximação): candidatos com acréscimo", int(((d1 + d2) > 0).sum()), "| descartados (pedal > 15 min):", int(lon.sum()))
# 30/11 (victor): Jardim Botânico fechado (pago, 08h–17h). Os pares das residências a até 1,6 km do parque (casos_jardim_botanico.csv)
# foram refeitos na rede sem as trilhas internas (rede_p3s_jb_<com|sem>_exec/lotes_jb_<k>, já com o pedal sem vias rápidas) e
# substituem os anteriores (inclusive os de lotes_vr / ref_final e a aproximação de vias rápidas). Só rede base (sem variantes).
_cj = P3 / "casos_jardim_botanico.csv"; RJ = P3 / REDE.replace("rede_p3s_", "rede_p3s_jb_")
if not VAR and not BASICO and _cj.exists() and (RJ / "lotes_jb_TEC").exists():
    aj = pd.read_csv(_cj).rename(columns={"origem": "origem_res"})[["origem_res", "campus", "sentido"]].assign(_aj=1)
    def _tira3(x):
        x = x.merge(aj, on=["origem_res", "campus", "sentido"], how="left"); return x[x._aj.isna()].drop(columns="_aj")
    res = pd.concat([_tira3(res)] + [pd.read_csv(f, low_memory=False) for f in sorted((RJ / "lotes_jb_TEC").glob("resultado_*.csv"))], ignore_index=True)
    par = pd.concat([_tira3(par)] + [pd.read_csv(f, low_memory=False, dtype={"routes": str, "ride_secs": str, "boards": str, "alights": str}).assign(lote=k)
                     for k in ("TEC", "R1", "R2", "R3", "W10", "W15") for f in sorted((RJ / f"lotes_jb_{k}").glob("pareto_*.csv"))], ignore_index=True)
    par = par.drop_duplicates(["origem_res", "campus", "sentido", "alt", "porta_s", "rides", "routes", "ret1", "ret2", "dev1", "dev2"])
    print("pares refeitos com o Jardim Botânico fechado:", len(aj))
# 04/12 (victor): regras gerais da rede (acesso_regra.py: vias de acesso restrito e interior de áreas fechadas; vias_rapidas_regra.py:
# motorway/trunk e limite ≥ 70 km/h no lugar da lista nominal). Os pares afetados (casos_acesso.csv, acesso_casos.py) foram refeitos
# em rede_p3s_ac_<com|sem>_exec/lotes_ac_<k> e substituem os anteriores (inclusive vr, ref_final e jb). Só rede base (sem variantes).
# Horário dos parques avaliado por sentido: ida em rede_p3s_ac_*, volta em rede_p3s_acv_*.
_ca = P3 / "casos_acesso.csv"; RA = P3 / REDE.replace("rede_p3s_", "rede_p3s_ac_"); RAV = P3 / REDE.replace("rede_p3s_", "rede_p3s_acv_")
if not VAR and not BASICO and _ca.exists() and (RA / "lotes_ac_TEC").exists() and (RAV / "lotes_ac_TEC").exists():
    aa = pd.read_csv(_ca).rename(columns={"origem": "origem_res"})[["origem_res", "campus", "sentido"]].assign(_aa=1)
    def _tira4(x):
        x = x.merge(aa, on=["origem_res", "campus", "sentido"], how="left"); return x[x._aa.isna()].drop(columns="_aa")
    res = pd.concat([_tira4(res)] + [pd.read_csv(f, low_memory=False) for rr in (RA, RAV) for f in sorted((rr / "lotes_ac_TEC").glob("resultado_*.csv"))], ignore_index=True)
    par = pd.concat([_tira4(par)] + [pd.read_csv(f, low_memory=False, dtype={"routes": str, "ride_secs": str, "boards": str, "alights": str}).assign(lote=k)
                     for rr in (RA, RAV) for k in ("TEC", "R1", "R2", "R3", "W10", "W15") for f in sorted((rr / f"lotes_ac_{k}").glob("pareto_*.csv"))], ignore_index=True)
    par = par.drop_duplicates(["origem_res", "campus", "sentido", "alt", "porta_s", "rides", "routes", "ret1", "ret2", "dev1", "dev2"])
    print("pares refeitos com as regras gerais de acesso e vias rápidas:", len(aa))

    def _subst(res, par, casos, roots, pasta, ks, rotulo):  # substitui os pares de `casos` pelas rodadas em <root>/<pasta>_<k>
        cx = pd.read_csv(casos).rename(columns={"origem": "origem_res"})[["origem_res", "campus", "sentido"]].assign(_aa=1)
        tira = lambda x: (lambda y: y[y._aa.isna()].drop(columns="_aa"))(x.merge(cx, on=["origem_res", "campus", "sentido"], how="left"))
        res = pd.concat([tira(res)] + [pd.read_csv(f, low_memory=False) for rr in roots for f in sorted((rr / f"{pasta}_TEC").glob("resultado_*.csv"))], ignore_index=True)
        par = pd.concat([tira(par)] + [pd.read_csv(f, low_memory=False, dtype={"routes": str, "ride_secs": str, "boards": str, "alights": str}).assign(lote=k)
                         for rr in roots for k in ks for f in sorted((rr / f"{pasta}_{k}").glob("pareto_*.csv"))], ignore_index=True)
        print(rotulo, len(cx))
        return res, par.drop_duplicates(["origem_res", "campus", "sentido", "alt", "porta_s", "rides", "routes", "ret1", "ret2", "dev1", "dev2"])
    # 04/12: na rede com executivo, 122 pares da ida estavam em casos_acesso e em casos_ref_final (referência recalculada, partida
    # deslocada); a rodada lotes_ac os fez com deslocamento 0. Refeitos com o deslocamento da referência (lotes_acrf_<k>).
    if not SUF and (P3 / "casos_acesso_rf.csv").exists() and (RA / "lotes_acrf_TEC").exists():
        res, par = _subst(res, par, P3 / "casos_acesso_rf.csv", [RA], "lotes_acrf", ("TEC", "R1", "R2", "R3", "W10", "W15"),
                          "pares de acesso com a referência recalculada (deslocamento da ref_final):")
    # 04/12: sem executivo, os pares de vias rápidas fora de casos_acesso.csv (casos_acesso_sem_extra.csv) também foram refeitos
    # (lotes_acx_<k>), no lugar da aproximação do Δ, que não refaz a baldeação (perder o metrô por segundos não aparecia).
    _cx = P3 / "casos_acesso_sem_extra.csv"
    if SUF and _cx.exists() and (RA / "lotes_acx_TEC").exists() and (RAV / "lotes_acx_TEC").exists():
        ax = pd.read_csv(_cx).rename(columns={"origem": "origem_res"})[["origem_res", "campus", "sentido"]].assign(_aa=1)
        def _tira5(x):
            x = x.merge(ax, on=["origem_res", "campus", "sentido"], how="left"); return x[x._aa.isna()].drop(columns="_aa")
        res = pd.concat([_tira5(res)] + [pd.read_csv(f, low_memory=False) for rr in (RA, RAV) for f in sorted((rr / "lotes_acx_TEC").glob("resultado_*.csv"))], ignore_index=True)
        par = pd.concat([_tira5(par)] + [pd.read_csv(f, low_memory=False, dtype={"routes": str, "ride_secs": str, "boards": str, "alights": str}).assign(lote=k)
                         for rr in (RA, RAV) for k in ("TEC", "R1", "R2", "R3") for f in sorted((rr / f"lotes_acx_{k}").glob("pareto_*.csv"))], ignore_index=True)
        par = par.drop_duplicates(["origem_res", "campus", "sentido", "alt", "porta_s", "rides", "routes", "ret1", "ret2", "dev1", "dev2"])
        print("sem executivo: pares de vias rápidas refeitos fora de casos_acesso:", len(ax))
        # 17 desses pares vinham de casos_vias_rapidas.csv com o deslocamento da referência da rede com executivo; a rede sem
        # executivo não usa a ref_final, então são refeitos com deslocamento 0 (lotes_acx0_<k>)
        if (P3 / "casos_acesso_sem_extra0.csv").exists() and (RA / "lotes_acx0_TEC").exists():
            res, par = _subst(res, par, P3 / "casos_acesso_sem_extra0.csv", [RA], "lotes_acx0", ("TEC", "R1", "R2", "R3"),
                              "sem executivo: pares refeitos com deslocamento 0:")
# 03/12 (victor): O0069 fica na Ilha da Gigóia, sem ponte; o R5 descarta as ruas da ilha e encaixava o ponto 266 m fora dela. Os 20 pares
# foram refeitos a partir do píer do continente (rede_p3s_gigoia_com_exec/lotes_gigoia_<k>, pedal sem vias rápidas) e aqui recebem o
# acesso fixo na ilha (gigoia_acesso.json: caminhada até o píer + espera + travessia), igual para C1 e C2: na ida a saída de casa é
# antecipada (partida_s − A, chegada igual); na volta a chegada em casa é adiada (+A). Só rede base com executivo (sem variantes).
_cgi = P3 / "casos_gigoia.csv"; RG = P3 / "rede_p3s_gigoia_com_exec"; GIG = None
if not SUF and _cgi.exists() and (RG / "lotes_gigoia_TEC").exists():
    GIG = json.loads((P3 / "gigoia_acesso.json").read_text(encoding="utf-8"))
    _A, _PE, _oid = 60 * GIG["acesso_total_min"], 60 * GIG["pe_ilha_min"], GIG["residencia"]

    def _gig(x):
        x = x.copy(); ida = x.sentido == "ida"; vol = ~ida
        for c in [c for c in x.columns if c.startswith("porta_s")]:
            x[c] = x[c] + _A
        for c in [c for c in x.columns if c.startswith("caminhada_s")]:
            x[c] = x[c] + _PE
        for c in [c for c in x.columns if c.startswith("chegada_s")]:
            x.loc[vol, c] = x.loc[vol, c] + _A
        x.loc[ida, "partida_s"] = x.loc[ida, "partida_s"] - _A
        return x
    res = pd.concat([res[res.origem_res != _oid], _gig(pd.concat([pd.read_csv(f, low_memory=False) for f in sorted((RG / "lotes_gigoia_TEC").glob("resultado_*.csv"))], ignore_index=True))], ignore_index=True)
    par = pd.concat([par[par.origem_res != _oid], _gig(pd.concat([pd.read_csv(f, low_memory=False, dtype={"routes": str, "ride_secs": str, "boards": str, "alights": str}).assign(lote=k)
                     for k in ("TEC", "R1", "R2", "R3", "W10", "W15") for f in sorted((RG / f"lotes_gigoia_{k}").glob("pareto_*.csv"))], ignore_index=True))], ignore_index=True)
    par = par.drop_duplicates(["origem_res", "campus", "sentido", "alt", "porta_s", "rides", "routes", "ret1", "ret2", "dev1", "dev2"])
    print("O0069 (Ilha da Gigóia) refeita a partir do píer; acesso na ilha (min):", GIG["acesso_total_min"])
# 30/11 (victor): pares residência–prédio a até 20 min a pé (caminhada direta) saem da análise (pares_excluidos_proximos.csv,
# pares_proximos.py): nenhuma alternativa supera ir a pé. Exclusão por par, em todas as redes e variantes.
_pe = P3 / "pares_excluidos_proximos.csv"
if _pe.exists():
    _ex = pd.read_csv(_pe)[["origem_res", "campus"]].assign(_ex=1)
    def _tira4(x):
        x = x.merge(_ex, on=["origem_res", "campus"], how="left"); return x[x._ex.isna()].drop(columns="_ex")
    _n0 = res[["origem_res", "campus", "sentido"]].drop_duplicates().shape[0]
    res, par = _tira4(res), _tira4(par)
    print("pares excluídos por proximidade (a pé ≤ 20 min):", _n0 - res[["origem_res", "campus", "sentido"]].drop_duplicates().shape[0])
par = par[~((par.alt == "C2") & (par.status_candidato == "NAO_APLICAR_MESMO_SERVICO"))].copy()
chave = ["origem_res", "campus", "sentido"]
par = par.merge(res[chave + ["partida_urbana_s", "interno_inicio_s", "interno_fim_s"]].drop_duplicates(chave), on=chave, how="left")
par["pattern"] = pd.to_numeric(par.pattern, errors="coerce").fillna(0).astype(int).astype(str).str.zfill(2)
rs = par.ride_secs.fillna("").str.split("|")
par["ride1"] = rs.str[0].astype(float); par["rideN"] = rs.str[-1].astype(float)
par["board2"] = par.boards.fillna("").str.split("|").str[1]; par["alight1"] = par.alights.fillna("").str.split("|").str[0]
par["o"] = np.where(par.sentido == "ida", par.origem_res, par.campus); par["d"] = np.where(par.sentido == "ida", par.campus, par.origem_res)
par["tp_from"] = np.where(par.pattern.isin(["10", "11"]), par.dev1, par.o)
par["tp_to"] = np.where(par.pattern.isin(["01", "11"]), par.ret2, par.d)
# 27/11: pontes também em caminhos com 3+ embarques (ex.: O0011 → P07, 557 de 1 min até o metrô Siqueira Campos); a caminhada da
# última ponte parte do penúltimo desembarque
par["alight_pen"] = par.alights.fillna("").str.split("|").str[-2]
par["alight1"] = np.where(par.rides >= 2, par.alight_pen, par.alight1)
par["ponte_ult"] = (par.rides >= 2) & (par.rideN < CURTO)
par["ponte_pri"] = (par.rides >= 2) & (par.ride1 < CURTO) & ~(par.ponte_ult & (par.rides == 2))
par["ponte_disp"] = par.ponte_ult | par.ponte_pri  # com 3+, as duas pontas podem ser trocadas
par["curto_3mais"] = (par.rides >= 3) & ((par.ride1 < CURTO) | (par.rideN < CURTO))

if len(sys.argv) > 1 and sys.argv[1] == "pontes":
    a = par[par.ponte_ult][["alight1", "tp_to"]].rename(columns={"alight1": "a", "tp_to": "b"})
    b = par[par.ponte_pri][["tp_from", "board2"]].rename(columns={"tp_from": "a", "board2": "b"})
    pd.concat([a, b]).dropna().drop_duplicates().to_csv(P3 / f"pontes_pedidos{SUF}.csv", index=False)
    print("pedidos de caminhada:", len(pd.concat([a, b]).drop_duplicates()), "| pontes ult:", int(par.ponte_ult.sum()), "pri:", int(par.ponte_pri.sum()), "| curtos com 3+ embarques:", int(par.curto_3mais.sum()))
    sys.exit()

w = pd.read_csv(P3 / f"pontes_caminhada{SUF}.csv").rename(columns={"from_id": "a", "to_id": "b", "travel_time_p50": "pe_min"})
pe = dict(zip(zip(w.a, w.b), w.pe_min * 60))
# tempo do fim do TP no caminho original (segundos desde a partida urbana) = prefixo + total do TP
par["tp_ini_s"] = par.partida_urbana_s + par.prefix_s.fillna(0)
par["tp_fim_s"] = par.last_alight_s + par.egress_s
par["pe_ult"] = [pe.get((x, y)) if f else np.nan for x, y, f in zip(par.alight1, par.tp_to, par.ponte_ult)]
par["pe_pri"] = [pe.get((x, y)) if f else np.nan for x, y, f in zip(par.tp_from, par.board2, par.ponte_pri)]
# 2 embarques: horário exato do desembarque do 1º; 3+: aproximação conservadora pelo embarque do último (inclui transferência e espera)
par["extra_ult_s"] = (np.where(par.rides == 2, par.first_alight_s, par.last_board_s) + par.pe_ult) - par.tp_fim_s
# 2 embarques: chegar a pé ao 2º embarque até o horário dele; 3+: chegar até o desembarque do 1º (conservador: o 2º sai depois)
par["pri_ok"] = (par.tp_ini_s + par.pe_pri) <= np.where(par.rides == 2, par.last_board_s, par.first_alight_s)
par["routes_sem_pri"] = par.routes.fillna("").str.split("|").str[1:].str.join("|")
par["routes_sem_ult"] = par.routes.fillna("").str.split("|").str[:-1].str.join("|")
par["routes_sem_ambos"] = par.routes.fillna("").str.split("|").str[1:-1].str.join("|")


def escolher(lam, wp, custo=None):
    """custo: coluna de par com custo monetário já convertido em segundos (tarifas); somada ao custo generalizado."""
    # 27/11 (victor): a ponte não é mais trocada automaticamente. A versão com o ônibus curto e a versão a pé viram candidatos
    # distintos e o custo generalizado escolhe (tempo + λ por embarque + peso da caminhada + tarifa, se houver): ônibus curto com
    # espera curta e sem tarifa adicional (BU) pode vencer a caminhada. Na ida, a versão a pé só existe se chegar até 08h.
    orig = par.copy(); orig["ponte_aplicada"] = ""
    p = par.copy(); orig["routes_orig"] = orig.routes; p["routes_orig"] = p.routes
    sub_ult = p.ponte_ult & p.pe_ult.notna()
    sub_ult = sub_ult & ~((p.sentido == "ida") & (p.partida_s + p.porta_s + p.extra_ult_s.clip(lower=0) > 28800 + 30))
    sub_pri = p.ponte_pri & p.pe_pri.notna() & p.pri_ok
    p["ponte_aplicada"] = np.select([sub_ult & sub_pri, sub_ult, sub_pri], ["AMBOS", "ULTIMO", "PRIMEIRO"], "")
    p.loc[sub_ult, "porta_s"] = p.porta_s + p.extra_ult_s.clip(lower=0)
    p.loc[sub_ult, "rides"] = p.rides - 1; p.loc[sub_pri, "rides"] = p.rides - 1
    p.loc[sub_ult, "caminhada_s"] = p.caminhada_s + p.pe_ult - p.egress_s
    p.loc[sub_pri, "caminhada_s"] = p.caminhada_s + p.pe_pri - p.access_s
    p.loc[sub_ult, "routes"] = p.routes_sem_ult; p.loc[sub_pri, "routes"] = p.routes_sem_pri; p.loc[sub_ult & sub_pri, "routes"] = p.routes_sem_ambos
    if custo is not None:  # custo (s) da tarifa do caminho efetivo: completo, sem o 1º ou sem o último embarque
        p["_custo"] = np.select([sub_pri & sub_ult, sub_pri, sub_ult], [custo["sem_ambos"], custo["sem_pri"], custo["sem_ult"]], custo["full"])
        p["reais"] = np.select([sub_pri & sub_ult, sub_pri, sub_ult], [custo["reais_sem_ambos"], custo["reais_sem_pri"], custo["reais_sem_ult"]], custo["reais_full"])
        orig["_custo"] = custo["full"].to_numpy(); orig["reais"] = custo["reais_full"].to_numpy()
    else:
        p["reais"] = np.nan; orig["reais"] = np.nan
    # 30/11: a versão a pé da ponte também respeita o teto de 30 min de caminhada total do C1 (sem o interno), como em simular.R
    # (ex.: O0350 → P12, trocar o 167 de 1 min por caminhada levava a 33,7 min a pé)
    # 02/12 (victor): não há teto sobre a SOMA da caminhada (sem respaldo na literatura); vale o limite por trecho. O trecho a pé que
    # substitui o embarque curto tem de caber no limite técnico por trecho (20 min).
    var = p[p.ponte_aplicada != ""]
    var = var[~((var.ponte_aplicada.isin(["ULTIMO", "AMBOS"]) & (var.pe_ult > 1200)) | (var.ponte_aplicada.isin(["PRIMEIRO", "AMBOS"]) & (var.pe_pri > 1200)))]
    p = pd.concat([orig, var], ignore_index=True)
    # ida: candidato que chega depois das 08h não pode ser escolhido (26/11: com k < 4 o melhor caminho na partida de referência pode
    # chegar atrasado, p. ex. O0070 → P11 com um único ônibus chegando 08h04)
    p = p[~((p.sentido == "ida") & (p.partida_s + p.porta_s > 28800 + 30))]
    p["cg"] = p.porta_s + lam * 60 * p.rides + (wp - 1) * p.caminhada_s
    if custo is not None:
        p["cg"] = p.cg + p._custo
    p = p.sort_values(chave + ["alt", "cg", "porta_s", "rides"])
    # 30/11 (victor): só é excluído o C2 INVIÁVEL POR DESVIO — usa exatamente o TP do C1 e acrescenta embarques antes ou depois
    # dele só para alcançar/deixar uma doca, ficando mais lento (ex.: O0099 ← P12: mesmo metrô do C1 + 554 de 2,5 min até a doca,
    # quando do mesmo metrô se anda direto para casa). O C2 "pior em tudo" (mais lento sem reduzir embarques, caminhada nem gasto)
    # continua válido, apenas marcado (dominado), com sensibilidade da folga de tempo (1, 3, 5 min) na auditoria.
    b1 = p[p.alt == "C1"].groupby(chave).head(1)[chave + ["porta_s", "rides", "caminhada_s", "reais", "routes"]].rename(
        columns={"porta_s": "_p1", "rides": "_r1", "caminhada_s": "_w1", "reais": "_m1", "routes": "_rt1"})
    p = p.merge(b1, on=chave, how="left")
    rt2, rt1 = p.routes.fillna(""), p._rt1.fillna("#")
    contem = np.array([(b.startswith(a + "|") or b.endswith("|" + a)) for a, b in zip(rt1, rt2)])
    desvio = (p.alt == "C2") & (p.porta_s > p._p1 + 60) & contem
    p["dominado"] = (p.alt == "C2") & (p.porta_s > p._p1 + 60) & (p.rides >= p._r1) & (p.caminhada_s >= p._w1 - 60) & ~(p.reais < p._m1)
    for folga in (60, 180, 300):
        escolher.__dict__.setdefault("dom", {})[(lam, wp, custo is not None, folga)] = int(((p.alt == "C2") & (p.porta_s > p._p1 + folga) & (p.rides >= p._r1) & (p.caminhada_s >= p._w1 - 60) & ~(p.reais < p._m1)).sum())
    escolher.__dict__.setdefault("desvio", {})[(lam, wp, custo is not None)] = int(desvio.sum())
    p = p[~desvio].drop(columns=["_p1", "_r1", "_w1", "_m1", "_rt1"])
    best = p.groupby(chave + ["alt"]).head(1)
    seg = p.groupby(chave + ["alt"]).nth(1)
    seg = seg[["origem_res", "campus", "sentido", "alt", "cg", "routes"]].rename(columns={"cg": "cg2", "routes": "routes2"})
    best = best.merge(seg, on=chave + ["alt"], how="left")
    best["quase_empate"] = (best.cg2 - best.cg <= 180) & (best.routes2 != best.routes)
    cols = ["porta_s", "chegada_s", "rides", "caminhada_s", "routes", "pattern", "cg", "ponte_aplicada", "quase_empate", "curto_3mais", "ret1", "dev1", "ret2", "dev2", "reais", "lote", "ponte_disp", "routes_orig", "dominado"]
    w1 = best[best.alt == "C1"][chave + cols].add_suffix("_c1").rename(columns={f"{k}_c1": k for k in chave})
    w2 = best[best.alt == "C2"][chave + cols].add_suffix("_c2").rename(columns={f"{k}_c2": k for k in chave})
    out = res[chave + ["cenario", "tipo_referencia", "partida_s"]].drop_duplicates(chave).merge(w1, on=chave, how="left").merge(w2, on=chave, how="left")
    out["chegada_s_c2"] = out.chegada_s_c2.where(out.porta_s_c2.isna(), out.partida_s + out.porta_s_c2)
    out["chegada_s_c1"] = out.chegada_s_c1.where(out.porta_s_c1.isna(), out.partida_s + out.porta_s_c1)
    out["ganho_s"] = out.porta_s_c1 - out.porta_s_c2
    out["ganho_cg_s"] = out.cg_c1 - out.cg_c2
    ida = out.sentido == "ida"
    out["atraso_c2"] = ida & (out.chegada_s_c1 <= 28800) & (out.chegada_s_c2 > 28800)
    out["ganho"] = (out.ganho_s > 60) & ~out.atraso_c2
    out["lambda_emb"], out["peso_pe"] = lam, wp
    return out


esc = pd.concat([escolher(l, w_) for l, w_ in VARS], ignore_index=True)
ref = esc[(esc.lambda_emb == REF[0]) & (esc.peso_pe == REF[1])].copy()
_er = esc.merge(pd.DataFrame(VARS_ROB, columns=["lambda_emb", "peso_pe"]), on=["lambda_emb", "peso_pe"])
rob = _er.groupby(chave).ganho.all().rename("ganho_robusto")
ref = ref.merge(rob, on=chave)
ref["ganho_sensivel"] = ref.ganho & ~ref.ganho_robusto
# ida: C1 também pelo menor porta a porta entre as partidas que chegam até 08h (janela_c1.R, 26/11). Ganho confirmado só se o C2
# (na partida de referência) ainda vencer esse melhor C1 por mais de 1 min. O C1 da janela não tem o teto de 30 min de caminhada total
# nem a remoção de pontes, então pode ser um pouco otimista: o teste é conservador contra o C2.
# C1 mais rápido da fronteira (qualquer k, sem penalidade de embarques): o C1 escolhido pelo custo generalizado pode ser mais lento
# (menos embarques), e o ganho de TEMPO confirmado é medido contra o C1 mais rápido disponível.
ref = ref.merge(par[par.alt == "C1"].groupby(chave).porta_s.min().rename("porta_c1_rapido").reset_index(), on=chave, how="left")
# 02/12 (victor): sem teto sobre a soma da caminhada do C1. simular.R ainda descarta C1 com mais de 30 min a pé no total, mas grava o
# C1 mais rápido sem esse teto (porta_s_c1_sem_teto, limite de 20 min por trecho); ele entra aqui como mais um C1 disponível.
if "porta_s_c1_sem_teto" in res.columns and os.environ.get("P3_TETO") != "1":  # 07/12: P3_TETO=1 = teste com teto de 30 min (sufixo _teto)
    _st = res.drop_duplicates(chave, keep="last").set_index(chave).porta_s_c1_sem_teto.rename("porta_c1_sem_teto").reset_index()
    ref = ref.merge(_st, on=chave, how="left")
    ref.loc[(ref.sentido == "ida") & (ref.partida_s + ref.porta_c1_sem_teto > 28800 + 30), "porta_c1_sem_teto"] = np.nan  # ida: só se pontual
    ref["porta_c1_rapido"] = np.fmin(ref.porta_c1_rapido, ref.porta_c1_sem_teto)
_jf = R / "janela_c1_TEC.csv"
if _jf.exists():
    jn = pd.read_csv(_jf).rename(columns={"from_id": "origem_res", "to_id": "campus"}).assign(sentido="ida")
    ref = ref.merge(jn[chave + ["melhor_partida_s", "porta_min_s", "routes_min", "rides_min", "walk_min"]].rename(
        columns={"porta_min_s": "porta_janela_c1", "melhor_partida_s": "partida_janela_c1", "routes_min": "routes_janela_c1",
                 "rides_min": "rides_janela_c1", "walk_min": "caminhada_min_janela_c1"}), on=chave, how="left")
else:
    ref["porta_janela_c1"] = np.nan
ref["ganho"] = ref.ganho.fillna(0).astype(bool)
# versão 2 da janela (26/11): todos os minutos; partir mais cedo é descontado pela antecedência da chegada em relação à chegada do C1 na
# partida de referência: porta_equivalente = porta + μ·max(0, chegada_ref − chegada). μ = 0,6 (referência; razão entre os pesos de
# chegada antecipada e tempo de viagem, ordem de Small 1982); sensibilidade μ = 0 (versão 1) e μ = 1 (equivale à última partida).
_jm = R / "janela_c1_minutos_TEC.csv"
MU = [0.0, 0.6, 1.0]; MU_REF = 0.6
if _jm.exists():
    jm = pd.read_csv(_jm, dtype={"routes": str}).rename(columns={"from_id": "origem_res", "to_id": "campus"}).assign(sentido="ida")
    _jj = RJ / "janela_c1_minutos_TEC.csv"  # Jardim Botânico fechado (30/11): janela refeita para as residências próximas
    if not VAR and not BASICO and _cj.exists() and _jj.exists():
        _oj = set(pd.read_csv(_cj).origem)
        jm = pd.concat([jm[~jm.origem_res.isin(_oj)], pd.read_csv(_jj, dtype={"routes": str}).rename(
            columns={"from_id": "origem_res", "to_id": "campus"}).assign(sentido="ida")], ignore_index=True)
    _ja = RA / "janela_c1_minutos_TEC.csv"  # 04/12: regras gerais — janela refeita para as residências dos pares afetados
    if not VAR and not BASICO and _ca.exists() and _ja.exists():
        _oa = set(pd.read_csv(P3 / "casos_acesso_ida.csv").origem)  # a janela é só da ida
        jm = pd.concat([jm[~jm.origem_res.isin(_oa)], pd.read_csv(_ja, dtype={"routes": str}).rename(
            columns={"from_id": "origem_res", "to_id": "campus"}).assign(sentido="ida")], ignore_index=True)
    if GIG is not None and (RG / "janela_c1_minutos_TEC.csv").exists():  # 03/12: O0069 a partir do píer + acesso na ilha
        _gj = pd.read_csv(RG / "janela_c1_minutos_TEC.csv", dtype={"routes": str}).rename(columns={"from_id": "origem_res", "to_id": "campus"}).assign(sentido="ida")
        _gj = _gj.assign(porta_s=_gj.porta_s + _A, partida_s=_gj.partida_s - _A, caminhada_min=_gj.caminhada_min + _PE / 60)
        jm = pd.concat([jm[jm.origem_res != _oid], _gj], ignore_index=True)
    jm = jm.merge(ref[chave + ["chegada_s_c1"]], on=chave, how="inner")
    jm["antecip_s"] = (jm.chegada_s_c1 - (jm.partida_s + jm.porta_s)).clip(lower=0)
    for mu in MU:
        jm["eq"] = jm.porta_s + mu * jm.antecip_s
        b = jm.sort_values(chave + ["eq", "partida_s"], ascending=[True, True, True, True, False]).drop_duplicates(chave)
        tag = f"mu{int(mu * 10):02d}"
        ref = ref.merge(b[chave + ["eq", "partida_s", "porta_s", "routes"]].rename(columns={
            "eq": f"porta_eq_janela_{tag}", "partida_s": f"partida_janela_{tag}", "porta_s": f"porta_janela_{tag}", "routes": f"routes_janela_{tag}"}),
            on=chave, how="left")
        m = np.fmin(np.fmin(ref.porta_s_c1, ref.porta_c1_rapido), ref[f"porta_eq_janela_{tag}"])
        ref[f"ganho_confirmado_{tag}"] = ref.ganho & ((m - ref.porta_s_c2) > 60)
    t0 = f"mu{int(MU_REF * 10):02d}"
    ref["porta_janela_c1"], ref["partida_janela_c1"], ref["routes_janela_c1"] = ref[f"porta_janela_{t0}"], ref[f"partida_janela_{t0}"], ref[f"routes_janela_{t0}"]
    ref["porta_c1_melhor"] = np.fmin(np.fmin(ref.porta_s_c1, ref.porta_c1_rapido), ref[f"porta_eq_janela_{t0}"])
else:
    ref["porta_c1_melhor"] = np.fmin(np.fmin(ref.porta_s_c1, ref.porta_c1_rapido), ref.porta_janela_c1)
ref["ganho_janela_s"] = ref.porta_c1_melhor - ref.porta_s_c2
ref["ganho_confirmado"] = ref.ganho & (ref.ganho_janela_s > 60)
ref["ganho_confirmado_robusto"] = ref.ganho_confirmado & ref.ganho_robusto
# 30/11 (victor): ganho frágil da volta = confirmado, mas presente em só 1–2 das 5 saídas (16h30–16h50) do teste de hora de saída
# (volta_sens_pares.csv, rede com executivo). Fica no resultado, sinalizado; ganho_confirmado_conservador exclui os frágeis.
_vs = P3 / "volta_sens_pares.csv"
if _vs.exists() and not SUF:  # só na rede de referência (o teste foi feito nela)
    _v = pd.read_csv(_vs)[chave + ["n_ganho"]].rename(columns={"n_ganho": "saidas_com_ganho_volta"})
    ref = ref.drop(columns=["saidas_com_ganho_volta"], errors="ignore").merge(_v, on=chave, how="left")
    ref["ganho_fragil"] = ref.ganho_confirmado & (ref.sentido == "volta") & ref.saidas_com_ganho_volta.between(1, 2)
else:
    ref["ganho_fragil"] = False
ref["ganho_confirmado_conservador"] = ref.ganho_confirmado & ~ref.ganho_fragil
db =sqlite3.connect(CONS / "rio_consolidado.sqlite")
db.execute(f"drop table if exists rot_p3_escolhas{SUF}{TETO}"); esc.to_sql(f"rot_p3_escolhas{SUF}{TETO}", db, index=False)
db.execute(f"drop table if exists rot_p3_resumo{SUF}{TETO}"); ref.to_sql(f"rot_p3_resumo{SUF}{TETO}", db, index=False)
p2 = pd.read_sql("select origem_res, campus, sentido, porta_s_c1 as p2_c1, porta_s_c2_elegivel as p2_c2, delta_elegivel_s as p2_ganho_s, access_s_c1, egress_s_c1, first_board_s_c1, first_alight_s_c1, last_board_s_c1, last_alight_s_c1, rides_c1 as p2_rides_c1 from rot_p2_comparacoes", db)
db.commit(); db.close()
cmp = ref.merge(p2, on=chave, how="left")
susp = (cmp.access_s_c1 >= 780) | (cmp.egress_s_c1 >= 780) | ((cmp.first_alight_s_c1 - cmp.first_board_s_c1) < 180) | ((cmp.p2_rides_c1 > 1) & ((cmp.last_alight_s_c1 - cmp.last_board_s_c1) < 180))
d1 = (cmp.porta_s_c1 - cmp.p2_c1) / 60
aud = {
    "c2_desvio_descartados_ref": escolher.desvio.get((REF[0], REF[1], False)), "c2_candidatos_dominados_ref_folga_1_3_5min": [escolher.dom.get((REF[0], REF[1], False, x)) for x in (60, 180, 300)],
    "c2_escolhido_dominado_ref": int(ref.dominado_c2.fillna(False).astype(bool).sum()), "c2_com_rota_ida_volta": ref.groupby("sentido").porta_s_c2.count().to_dict(),
    "pares": len(ref), "c1_com_rota": int(ref.porta_s_c1.notna().sum()), "c2_com_rota": int(ref.porta_s_c2.notna().sum()),
    "pontes_aplicadas_c1": ref.ponte_aplicada_c1.value_counts().to_dict(), "pontes_aplicadas_c2": ref.ponte_aplicada_c2.value_counts().to_dict(),
    "curtos_3mais_c1": int(ref.curto_3mais_c1.fillna(False).sum()), "quase_empate_c1": int(ref.quase_empate_c1.fillna(False).sum()),
    "ganhos": int(ref.ganho.sum()), "ganhos_robustos": int(ref.ganho_robusto.sum()), "ganhos_sensiveis": int(ref.ganho_sensivel.sum()),
    "ganhos_confirmados_janela": int(ref.ganho_confirmado.sum()), "ganhos_confirmados_robustos": int(ref.ganho_confirmado_robusto.sum()),
    "ganhos_frageis_volta": int(ref.ganho_fragil.sum()), "ganhos_confirmados_conservador": int(ref.ganho_confirmado_conservador.sum()),
    "confirmados_por_mu": {c: int(ref[c].sum()) for c in ref.columns if c.startswith("ganho_confirmado_mu")},
    "ganhos_com_c1_escolhido_mais_lento_que_o_rapido": int((ref.ganho & (ref.porta_s_c1 - ref.porta_c1_rapido > 60)).sum()),
    "ganho_confirmado_mediano_min": round(float(ref.loc[ref.ganho_confirmado, "ganho_janela_s"].median() / 60), 2),
    "ida_c1_janela_3min_mais_rapido": int(((ref.porta_s_c1 - ref.get("porta_janela_c1", ref.porta_s_c1)) >= 180).sum()),
    "confirmados_por_cenario_sentido": {f"{a}|{b}": int(v) for (a, b), v in ref.groupby(["cenario", "sentido"]).ganho_confirmado.sum().items()},
    "ganho_mediano_min": round(float(ref.loc[ref.ganho, "ganho_s"].median() / 60), 2) if ref.ganho.any() else None,
    "ganhos_por_cenario_sentido": {f"{a}|{b}": int(v) for (a, b), v in ref.groupby(["cenario", "sentido"]).ganho.sum().items()},
    "robustos_por_cenario_sentido": {f"{a}|{b}": int(v) for (a, b), v in ref.groupby(["cenario", "sentido"]).ganho_robusto.sum().items()},
    "variantes": esc.groupby(["lambda_emb", "peso_pe"]).ganho.sum().rename("ganhos").reset_index().to_dict(orient="records"),
    "comparacao_p2": {"c1_p3_menos_p2_min_mediana": round(float(d1.median()), 2), "c1_mais_rapido_3min_ou_mais": int((d1 <= -3).sum()),
                      "c1_suspeitos_p2": int(susp.sum()), "c1_suspeitos_que_ficaram_3min_mais_rapidos": int((susp & (d1 <= -3)).sum()),
                      "ganhos_p2": int((cmp.p2_ganho_s > 60).sum()), "ganhos_p2_mantidos_p3": int(((cmp.p2_ganho_s > 60) & cmp.ganho).sum()),
                      "ganhos_novos_p3": int(((cmp.p2_ganho_s.fillna(0) <= 60) & cmp.ganho).sum())},
}
if "tarifas" in sys.argv:
    # custo monetário no custo generalizado (victor, 27/11): tarifa do caminho (tarifas.py) + bicicleta por plano, convertida em tempo
    # pelo valor do tempo da origem = renda média do responsável (V06004) / 176 h × fator (0,5 referência; 1,0 sensibilidade).
    # λ = 2 min por embarque (o preço do 4º embarque e do executivo já entra pela tarifa). Valores de tarifa: rascunho a confirmar.
    import tarifas as T
    amo = pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv").set_index("id")
    renda = par.origem_res.map(amo.renda_media_resp)
    variantes = {"full": par.routes, "sem_pri": par.routes_sem_pri, "sem_ult": par.routes_sem_ult, "sem_ambos": par.routes_sem_ambos}
    u = pd.DataFrame({"routes": pd.concat(variantes.values()), "renda": pd.concat([renda] * 4)}).drop_duplicates()
    tab = pd.DataFrame([T.tarifa(r, x) for r, x in zip(u.routes, u.renda)], index=pd.MultiIndex.from_frame(u))
    trechos = np.where(par.alt == "C2", par.pattern.map({"10": 1, "01": 1, "11": 2}).fillna(0), 0)
    linhas = []
    for cen in T.CEN_TP:
        tp_v = {k: tab[cen].reindex(pd.MultiIndex.from_arrays([v, renda])).to_numpy() for k, v in variantes.items()}
        for plano in T.BIKE:
            bike_r = np.array([T.bike_por_trecho(plano, t) * t if t else 0.0 for t in trechos]) + float(os.environ.get("P3_TAXA_BIKE", 0)) * trechos
            for fator in (0.5, 1.0):
                vot_s = renda.to_numpy() / 176 / 3600 * fator
                cdf = pd.DataFrame({k: (tp_v[k] + bike_r) / vot_s for k in variantes}, index=par.index)
                cdf = cdf.assign(**{f"reais_{k}": tp_v[k] + bike_r for k in variantes})
                e = escolher(float(os.environ.get("P3_LAMBDA_TAR", 2)), 1.0, cdf)
                e = e.drop_duplicates(chave)
                e["cen_tp"], e["plano_bike"], e["fator_vot"] = cen, plano, fator
                e["renda"] = e.origem_res.map(amo.renda_media_resp); e["faixa_renda"] = e.origem_res.map(amo.faixa_renda)
                e["ganho_cg"] = e.ganho_cg_s > 60
                linhas.append(e)
    tar = pd.concat(linhas, ignore_index=True)
    db = sqlite3.connect(CONS / "rio_consolidado.sqlite")
    db.execute(f"drop table if exists rot_p3_tarifas{SUF}{TETO}"); tar.to_sql(f"rot_p3_tarifas{SUF}{TETO}", db, index=False); db.commit(); db.close()
    # comprometimento de renda: gasto mensal (22 dias, ida + volta do mesmo par) / renda, por tercil
    g = tar.groupby(["origem_res", "campus", "cen_tp", "plano_bike", "fator_vot", "faixa_renda", "renda"], as_index=False)[["reais_c1", "reais_c2"]].sum(min_count=2)
    g["compr_c1"], g["compr_c2"] = 22 * g.reais_c1 / g.renda, 22 * g.reais_c2 / g.renda
    resumo = {
        "ganhos_cg_por_cenario": {f"{a}|{b}|{c}": int(v) for (a, b, c), v in tar.groupby(["cen_tp", "plano_bike", "fator_vot"]).ganho_cg.sum().items()},
        "ganhos_tempo_por_cenario": {f"{a}|{b}|{c}": int(v) for (a, b, c), v in tar.groupby(["cen_tp", "plano_bike", "fator_vot"]).ganho.sum().items()},
        "comprometimento_mediano_c1": {f"{a}|{b}": round(float(v), 4) for (a, b), v in g[(g.plano_bike == "MENSAL") & (g.fator_vot == 0.5)].groupby(["cen_tp", "faixa_renda"]).compr_c1.median().items()},
        "comprometimento_mediano_c2_mensal": {f"{a}|{b}": round(float(v), 4) for (a, b), v in g[(g.plano_bike == "MENSAL") & (g.fator_vot == 0.5)].groupby(["cen_tp", "faixa_renda"]).compr_c2.median().items()},
    }
    (P3 / f"auditoria_tarifas_p3{SUF}{TETO}.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(resumo, ensure_ascii=False, indent=1))

(P3 / f"auditoria_p3{SUF}{TETO}.json").write_text(json.dumps(aud, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
print(json.dumps(aud, ensure_ascii=False, indent=1, default=str))
