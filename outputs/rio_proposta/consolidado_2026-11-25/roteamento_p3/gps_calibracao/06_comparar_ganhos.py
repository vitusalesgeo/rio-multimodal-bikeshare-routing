"""Compara os ganhos confirmados das grades calibradas pelo GPS (mediana e dias) com a mesma rodada na grade programada (_basico).
Uso: python 06_comparar_ganhos.py  -> imprime e grava gps_calibracao/06_comparacao_ganhos.json
"""
import json, sqlite3
import pandas as pd
CONS = (__import__("os").environ.get("RIO_ROOT") or str(__import__("pathlib").Path(__file__).resolve().parents[5])) + r"\outputs\rio_proposta\consolidado_2026-11-25"
c = sqlite3.connect(f"file:{CONS}\\rio_consolidado.sqlite?mode=ro", uri=True)
tabs = [r[0] for r in c.execute("select name from sqlite_master where type='table' and name like 'rot_p3_resumo%basico'")]
K = ["origem_res", "campus", "sentido"]
am = pd.read_sql("select * from rot_p3_resumo_basico", c)
fx = None
for col in ("faixa_renda",):
    pass
out = {}
base = am[K + ["cenario", "ganho_confirmado", "ganho_s", "ganho_janela_s"]].rename(columns={"ganho_confirmado": "g0"})
for t in sorted(tabs):
    r = pd.read_sql(f"select origem_res, campus, sentido, cenario, ganho_confirmado, ganho_s, ganho_janela_s from {t}", c)
    g = r.ganho_confirmado.fillna(0).astype(bool)
    mg = pd.concat([r.ganho_s, r.ganho_janela_s], axis=1).min(axis=1)
    m = base.merge(r[K + ["ganho_confirmado"]], on=K, how="outer")
    a, b = m.g0.fillna(0).astype(bool), m.ganho_confirmado.fillna(0).astype(bool)
    out[t.replace("rot_p3_resumo_", "")] = {
        "pares": int(len(r)), "ganhos": int(g.sum()), "pct": round(100 * g.mean(), 1),
        "ge5min": int((g & (mg >= 300)).sum()), "ge10min": int((g & (mg >= 600)).sum()),
        "mediana_min": round(float(mg[g].median() / 60), 1),
        "por_gdd_sentido": r[g].groupby(["cenario", "sentido"]).size().to_dict().__repr__(),
        "mantidos_da_programada": int((a & b).sum()), "perdidos": int((a & ~b).sum()), "novos": int((~a & b).sum())}
for k, v in out.items(): print(k, v)
json.dump(out, open(CONS + r"\roteamento_p3\gps_calibracao\06_comparacao_ganhos.json", "w"), indent=1, ensure_ascii=False)
