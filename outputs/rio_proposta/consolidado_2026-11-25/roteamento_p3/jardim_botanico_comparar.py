"""Antes × depois do Jardim Botânico fechado (30/11): rot_p3_resumo do banco guardado em versoes_2026-11-30_pre_jb × banco atual,
no total e nos 420 pares refeitos → jardim_botanico_comparacao.json."""
from pathlib import Path
import json
import sqlite3
import pandas as pd

P3 = Path(__file__).resolve().parent
k = ["origem_res", "campus", "sentido"]


def ler(f):
    x = pd.read_sql("select * from rot_p3_resumo", sqlite3.connect(f"file:{f.as_posix()}?mode=ro", uri=True))
    for c in ["ganho", "ganho_confirmado", "ganho_confirmado_robusto"]:
        x[c] = x[c].fillna(0).astype(bool)
    return x


a, b = ler(P3 / "versoes_2026-11-30_pre_jb/rio_consolidado.sqlite"), ler(P3.parent / "rio_consolidado.sqlite")
aj = pd.read_csv(P3 / "casos_jardim_botanico.csv").rename(columns={"origem": "origem_res"})[k]
res = {}
for nome, x in [("antes", a), ("depois", b)]:
    s = x.merge(aj, on=k)
    res[nome] = {"confirmados_total": int(x.ganho_confirmado.sum()), "robustos_total": int(x.ganho_confirmado_robusto.sum()),
                 "c2_existe_total": int(x.porta_s_c2.notna().sum()),
                 "confirmados_420": int(s.ganho_confirmado.sum()), "c2_existe_420": int(s.porta_s_c2.notna().sum()),
                 "porta_c1_mediana_420_min": round(float(s.porta_s_c1.median() / 60), 1), "porta_c2_mediana_420_min": round(float(s.porta_s_c2.median() / 60), 1)}
m = a.merge(aj, on=k).merge(b, on=k, suffixes=("_a", "_b"))
m["d_c1"] = (m.porta_s_c1_b - m.porta_s_c1_a) / 60; m["d_c2"] = (m.porta_s_c2_b - m.porta_s_c2_a) / 60
res["pares_c1_mudou_mais_1min"] = int((m.d_c1.abs() > 1).sum()); res["pares_c2_mudou_mais_1min"] = int((m.d_c2.abs() > 1).sum())
res["por_origem"] = m.groupby("origem_res").agg(d_c1_med=("d_c1", "median"), d_c2_med=("d_c2", "median"),
                                                conf_a=("ganho_confirmado_a", "sum"), conf_b=("ganho_confirmado_b", "sum")).round(1).reset_index().to_dict("records")
res["O0021_P11_ida"] = m[(m.origem_res == "O0021") & (m.campus == "P11") & (m.sentido == "ida")][
    ["porta_s_c1_a", "porta_s_c1_b", "porta_s_c2_a", "porta_s_c2_b", "routes_c1_a", "routes_c1_b", "routes_c2_a", "routes_c2_b",
     "ganho_confirmado_a", "ganho_confirmado_b"]].to_dict("records")
(P3 / "jardim_botanico_comparacao.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
