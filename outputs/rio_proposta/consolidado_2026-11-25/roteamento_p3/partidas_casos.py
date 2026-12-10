"""P3 — casos (--casos) para as rodadas de partida (victor, 27/11).

  python partidas_casos.py ref_busca   → casos_ref_busca.csv: pares de ida cujo C1 (regras da P3, TEC) não chega até 08h na
                                         referência do r5r; deslocamentos -1 … -45 min para achar a última partida pontual.
  python partidas_casos.py ref_final   → casos_ref_final.csv: para esses pares, o maior deslocamento com C1 pontual (nova
                                         referência P3); grava também ref_p3.csv (todos os pares de ida: ref_r5r, deslocamento, ref_p3).
  python partidas_casos.py refino      → casos_refino_c2.csv: refino de 1 min da última partida do C2 entre o último ponto da
                                         grade de 5 min (-20 … +10, relativa à referência P3) em que o C2 bruto chega até 08h e o
                                         seguinte em que não chega (mesma lógica da P2).
"""
from pathlib import Path
import sys

import pandas as pd

R = Path(__file__).resolve().parent / "rede_p3s_com_exec"
P3 = R.parent
etapa = sys.argv[1]
cols = ["origem_res", "campus", "sentido", "deslocamento_min", "partida_s", "chegada_s_c1", "chegada_s_c2_bruto", "ref_s"]


def ler(pasta):
    fs = sorted((R / pasta).glob("resultado_*.csv"))
    return pd.concat([pd.read_csv(f, usecols=cols) for f in fs], ignore_index=True) if fs else pd.DataFrame(columns=cols)


base = ler("lotes_TEC")
base = base[base.sentido == "ida"]
tardio = base[~(base.chegada_s_c1 <= 28800)][["origem_res", "campus"]].drop_duplicates()
if etapa == "ref_busca":
    c = tardio.merge(pd.DataFrame({"deslocamento_min": range(-1, -46, -1)}), how="cross").assign(sentido="ida")
    c.rename(columns={"origem_res": "origem"})[["origem", "campus", "sentido", "deslocamento_min"]].to_csv(P3 / "casos_ref_busca.csv", index=False)
    print("pares sem C1 pontual na referência r5r:", len(tardio), "| casos:", len(c))
elif etapa == "ref_final":
    b = ler("lotes_ref_busca")
    b = b[b.chegada_s_c1 <= 28800]
    novo = b.groupby(["origem_res", "campus"]).deslocamento_min.max().rename("desloc_ref_p3").reset_index()
    ref = base[base.deslocamento_min == 0][["origem_res", "campus", "ref_s"]].drop_duplicates().merge(novo, how="left", on=["origem_res", "campus"])
    ref = ref.merge(tardio.assign(tardio=True), how="left", on=["origem_res", "campus"])
    ref["tardio"] = ref.tardio.fillna(False).astype(bool)
    ref["desloc_ref_p3"] = ref.desloc_ref_p3.where(ref.tardio, 0)
    ref["ref_p3_s"] = ref.ref_s + 60 * ref.desloc_ref_p3
    ref.rename(columns={"ref_s": "ref_r5r_s"}).to_csv(P3 / "ref_p3.csv", index=False)
    f = ref[ref.tardio & ref.desloc_ref_p3.notna()]
    f.rename(columns={"origem_res": "origem", "desloc_ref_p3": "deslocamento_min"}).assign(sentido="ida")[
        ["origem", "campus", "sentido", "deslocamento_min"]].astype({"deslocamento_min": int}).to_csv(P3 / "casos_ref_final.csv", index=False)
    print("tardios:", int(ref.tardio.sum()), "| com nova referência em até 45 min antes:", len(f), "| sem:", int((ref.tardio & ref.desloc_ref_p3.isna()).sum()))
    print(f.desloc_ref_p3.describe())
elif etapa == "refino":
    ref = pd.read_csv(P3 / "ref_p3.csv")
    x = pd.concat([ler("lotes_TEC"), ler("lotes_ref_final_TEC"), ler("lotes_ida_grade_TEC")], ignore_index=True)
    # pares sem referência P3 (C1 sem partida pontual até 45 min antes) usam a referência r5r só como âncora da grade
    ref["ref_p3_s"] = ref.ref_p3_s.fillna(ref.ref_r5r_s)
    x = x[x.sentido == "ida"].merge(ref[["origem_res", "campus", "ref_p3_s"]], on=["origem_res", "campus"])
    x["d_p3"] = ((x.partida_s - x.ref_p3_s) / 60).round().astype(int)  # deslocamento relativo à referência P3
    x["ok"] = x.chegada_s_c2_bruto <= 28800
    x = x.merge(ref[["origem_res", "campus", "ref_r5r_s"]], on=["origem_res", "campus"])
    rows = []
    for (o, c), g in x.groupby(["origem_res", "campus"]):
        g = g.drop_duplicates("partida_s").sort_values("partida_s")
        ok = g[g.ok]
        if ok.empty:
            continue
        ult = int(ok.partida_s.max()); prox = g[g.partida_s > ult].partida_s
        lim = int(prox.min()) if len(prox) else ult
        r5r = int(g.ref_r5r_s.iloc[0])
        rows += [(o, c, "ida", (t - r5r) // 60) for t in range(ult + 60, lim, 60)]  # simular.R desloca a partir da referência r5r
    pd.DataFrame(rows, columns=["origem", "campus", "sentido", "deslocamento_min"]).to_csv(P3 / "casos_refino_c2.csv", index=False)
    print("casos de refino:", len(rows), "pares:", len({(r[0], r[1]) for r in rows}))
