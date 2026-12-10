"""10/12 — compara a comparação básica (até 4 embarques) com as sensibilidades E5 (até 5) e E6 (até 6 nos pares com C1 > 90 min).
Mesma régua do gps_calibracao/06_comparar_ganhos.py. Grava embarques_comparacao.json.
"""
import json, sqlite3
import pandas as pd
CONS = (__import__("os").environ.get("RIO_ROOT") or str(__import__("pathlib").Path(__file__).resolve().parents[4])) + r"\outputs\rio_proposta\consolidado_2026-11-25"
c = sqlite3.connect(f"file:{CONS}\\rio_consolidado.sqlite?mode=ro", uri=True)
K = ["origem_res", "campus", "sentido"]
base = pd.read_sql("select * from rot_p3_resumo_basico", c)
out = {}
for nome, t in (("ate4 (basico)", "rot_p3_resumo_basico"), ("E5", "rot_p3_resumo_basico_e5"), ("E6", "rot_p3_resumo_basico_e6")):
    r = pd.read_sql(f"select * from {t}", c)
    g = r.ganho_confirmado.fillna(0).astype(bool)
    mg = pd.concat([r.ganho_s, r.ganho_janela_s], axis=1).min(axis=1)
    m = base[K + ["ganho_confirmado"]].rename(columns={"ganho_confirmado": "g0"}).merge(r[K + ["ganho_confirmado"]], on=K, how="outer")
    a, b = m.g0.fillna(0).astype(bool), m.ganho_confirmado.fillna(0).astype(bool)
    d = {"pares": int(len(r)), "ganhos": int(g.sum()), "pct": round(100 * g.mean(), 1),
         "ge5min": int((g & (mg >= 300)).sum()), "ge10min": int((g & (mg >= 600)).sum()),
         "mediana_min": round(float(mg[g].median() / 60), 2),
         "mantidos_da_ate4": int((a & b).sum()), "perdidos": int((a & ~b).sum()), "novos": int((~a & b).sum())}
    for col in ("rides_c1", "rides_c2"):
        if col in r.columns:
            d[f"{col}_media_nos_ganhos"] = round(float(pd.to_numeric(r.loc[g, col], errors="coerce").mean()), 2)
            d[f"{col}_dist_ganhos"] = pd.to_numeric(r.loc[g, col], errors="coerce").value_counts().sort_index().to_dict()
    out[nome] = d
for k, v in out.items():
    print(k, v)
json.dump(out, open(CONS + r"\roteamento_p3\embarques_comparacao.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=str)
