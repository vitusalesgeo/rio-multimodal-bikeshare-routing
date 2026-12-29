"""10/12/2026 (revisão ponta da casa / ponta do destino). Repete disparidades_p3.py (mesmos pesos e Índice de Concentração) e separa
os ganhos pela ponta em que a bicicleta é usada: casa (ida 10 / volta 01), destino (ida 01 / volta 10) ou as duas (11).
Só leitura do banco. Saída: disparidades_pontas_2026-12-10.json."""
from pathlib import Path
import json, sqlite3, numpy as np, pandas as pd
OUTD = Path(__file__).resolve().parent; P3 = OUTD.parent; CONS = P3.parent
db = sqlite3.connect(f"file:{(CONS / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
a = pd.read_csv(CONS / "amostra_cenarios_cnefe_2026-11-25.csv"); a["w"] = a.peso_celula * a.pop_estimada
r = pd.read_sql("select origem_res, campus, sentido, pattern_c2, ganho_confirmado, ganho_janela_s from rot_p3_resumo", db)
r["g"] = r.ganho_confirmado.fillna(0).astype(bool)
p = r.pattern_c2.astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(2)
casa = ((r.sentido == "ida") & (p == "10")) | ((r.sentido == "volta") & (p == "01"))
dest = ((r.sentido == "ida") & (p == "01")) | ((r.sentido == "volta") & (p == "10"))
r["ponta"] = np.where(~r.g, "", np.where(casa, "casa", np.where(dest, "destino", "ambas")))
r["g_casa"] = r.g & r.ponta.isin(["casa", "ambas"])      # usa a doca perto de casa
r["g_dest_so"] = r.g & (r.ponta == "destino")              # só a ponta do destino
r["gmin"] = np.where(r.g, r.ganho_janela_s / 60, 0.0)
r["gmin_casa"] = np.where(r.g_casa, r.ganho_janela_s / 60, 0.0)
def ci(df, h):
    df = df.sort_values("renda_media_resp"); w = df.w / df.w.sum(); rank = w.cumsum() - w / 2
    mu = float(np.sum(w * df[h])); cov = float(np.sum(w * (df[h] - mu) * (rank - np.sum(w * rank))))
    return round(2 * cov / mu, 3) if mu > 0 else None
wm = lambda g, c: round(float(np.average(g[c], weights=g.w)) * 100, 1)
res = {"ganhos_por_ponta_e_cenario": pd.crosstab(r[r.g].ponta, a.set_index("id").cenario.reindex(r[r.g].origem_res).values).to_dict(),
       "ganhos_por_ponta_e_sentido": pd.crosstab(r[r.g].ponta, r[r.g].sentido).to_dict()}
for sent in ["todos", "ida", "volta"]:
    rr = r if sent == "todos" else r[r.sentido == sent]
    o = rr.groupby("origem_res").agg(f=("g", "mean"), f_casa=("g_casa", "mean"), f_dest=("g_dest_so", "mean"),
                                     gm=("gmin", "mean"), gm_casa=("gmin_casa", "mean")).reset_index()
    o = a.merge(o, left_on="id", right_on="origem_res")
    d = {}
    for nome, df in [("todas", o), ("E1", o[o.cenario == "E1_first_mile"])]:
        d[nome] = {k: {"pct_pares_ganho": {f: wm(g, "f") for f, g in df.groupby("faixa_renda")} if k == "_" else None} for k in []}
        d[nome] = {
            "pct_pares_ganho_por_renda": {f: wm(g, "f") for f, g in df.groupby("faixa_renda")},
            "pct_pares_ganho_usando_casa_por_renda": {f: wm(g, "f_casa") for f, g in df.groupby("faixa_renda")},
            "pct_pares_ganho_so_destino_por_renda": {f: wm(g, "f_dest") for f, g in df.groupby("faixa_renda")},
            "CI_f": ci(df, "f"), "CI_f_casa": ci(df, "f_casa"), "CI_f_dest": ci(df, "f_dest"), "CI_gm": ci(df, "gm"), "CI_gm_casa": ci(df, "gm_casa"),
            "pct_por_cenario": {c: wm(g, "f") for c, g in o.groupby("cenario")} if nome == "todas" else None}
    res[sent] = d
gm = r[r.g].groupby(["sentido", "ponta"]).ganho_janela_s.agg(["size", "median"]); gm["median"] = (gm["median"] / 60).round(1)
res["mediana_min_por_sentido_ponta"] = {f"{a_}|{b_}": [int(v.size), float(v["median"])] for (a_, b_), v in gm.iterrows()}
ge = r[r.g].merge(a[["id", "cenario"]], left_on="origem_res", right_on="id").groupby(["sentido", "cenario"]).ganho_janela_s.agg(["size", "median"])
res["mediana_min_por_sentido_cenario"] = {f"{a_}|{b_}": [int(v.size), round(float(v["median"]) / 60, 1)] for (a_, b_), v in ge.iterrows()}
(OUTD / "disparidades_pontas_2026-12-10.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
r[r.g][["origem_res", "campus", "sentido", "pattern_c2", "ponta", "ganho_janela_s"]].to_csv(OUTD / "ganhos_ponta_usada.csv", index=False)
print("ok")
