"""Diagnóstico dos pares da volta com ganho confirmado que não mostram ganho em nenhuma saída do teste de hora de saída (30/11).
Compara, na saída 16h40, o resultado oficial (rot_p3_resumo: C1 escolhido + pontes + fronteira de 6 rodadas) com o do teste
(lotes_volta_sens_TEC: C1 mais rápido da rodada TEC e C2 elegível). Saída: volta_sens_75.csv e resumo impresso."""
from pathlib import Path
import sqlite3
import pandas as pd

P3 = Path(__file__).resolve().parent
k = ["origem_res", "campus", "sentido"]
p = pd.read_csv(P3 / "volta_sens_pares.csv")
z = p[p.n_ganho == 0][k]
db = sqlite3.connect(f"file:{(P3.parent / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
r = pd.read_sql("select * from rot_p3_resumo where sentido = 'volta'", db)
cols = ["porta_s_c1", "porta_c1_rapido", "porta_s_c2", "routes_c1", "routes_c2", "rides_c1", "rides_c2", "ponte_aplicada_c1", "ponte_aplicada_c2",
        "lote_c1", "lote_c2", "pattern_c2", "ganho_confirmado", "dominado_c2"]
r = r[k + [c for c in cols if c in r.columns]]
L = P3 / "rede_p3s_jb_com_exec/lotes_volta_sens_TEC"
t = pd.concat([pd.read_csv(f, low_memory=False) for f in L.glob("resultado_*.csv")])
t = t[t.deslocamento_min == 0][k + ["porta_s_c1", "routes_c1", "porta_s_c1_sem_teto", "porta_s_c2_elegivel", "routes_c2_elegivel", "porta_s_c2_bruto",
                                    "routes_c2_bruto", "status_candidato_c2_bruto"]].rename(columns=lambda c: c if c in k else "t_" + c)
d = z.merge(r, on=k, how="left").merge(t, on=k, how="left")
m = lambda s: (s / 60).round(1)
d["of_ganho"] = m(d.porta_s_c1 - d.porta_s_c2); d["of_ganho_vs_rapido"] = m(d.porta_c1_rapido - d.porta_s_c2)
d["t_ganho"] = m(d.t_porta_s_c1 - d.t_porta_s_c2_elegivel)
d["dif_c1_min"] = m(d.t_porta_s_c1 - d.porta_c1_rapido); d["dif_c2_min"] = m(d.t_porta_s_c2_elegivel - d.porta_s_c2)


def causa(x):
    if pd.isna(x.t_porta_s_c2_elegivel):
        return "teste sem C2 elegível" + (" (C2 bruto existe: " + str(x.t_status_candidato_c2_bruto) + ")" if pd.notna(x.t_porta_s_c2_bruto) else "")
    if isinstance(x.ponte_aplicada_c2, str) and x.ponte_aplicada_c2:
        return "ponte aplicada no C2 oficial"
    if x.dif_c2_min > 1:
        return "C2 do teste mais lento (outra rodada na fronteira oficial)"
    if x.dif_c1_min < -1:
        return "C1 do teste mais rápido que o C1 mais rápido oficial"
    return "outra"


d["causa"] = d.apply(causa, axis=1)
d.to_csv(P3 / "volta_sens_75.csv", index=False)
print(len(d)); print(d.causa.value_counts().to_string())
print(d.groupby("causa")[["of_ganho", "of_ganho_vs_rapido", "t_ganho", "dif_c1_min", "dif_c2_min"]].median().to_string())
print("lote_c2 oficial:", d.lote_c2.value_counts().to_dict(), "| lote_c1:", d.lote_c1.value_counts().to_dict())
print("pattern:", d.pattern_c2.value_counts().to_dict(), "| campus:", d.campus.value_counts().head(5).to_dict())
print(d[["origem_res", "campus", "of_ganho_vs_rapido", "t_ganho", "dif_c1_min", "dif_c2_min", "routes_c2", "t_routes_c2_elegivel", "lote_c2", "causa"]].head(25).to_string())
