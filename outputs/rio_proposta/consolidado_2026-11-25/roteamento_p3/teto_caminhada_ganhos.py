"""Ganhos que dependem do teto de 30 min de caminhada do C1 (02/12, victor, caso da Fig. 4a: o C2 troca ônibus por trem desde o
início, mas a bike só entra no fim; o trem a pé ficava fora porque a caminhada total passava de 30 min por ~30 s).
Para cada ganho confirmado, pega o C1 mais rápido SEM o teto (porta_s_c1_sem_teto, rodada TEC; prioridade jb > vr > ref_final > base,
como no pós-processamento) e marca o ganho como dependente do teto quando esse C1 elimina o ganho (fica a ≤ 60 s do C2 oficial ou
melhor). Classifica pelo excesso de caminhada do C1 sem teto sobre 30 min. Saídas: teto_caminhada_ganhos.csv e .json."""
from pathlib import Path
import json
import sqlite3
import pandas as pd

P3 = Path(__file__).resolve().parent
k = ["origem_res", "campus", "sentido"]
fontes = [("base", P3 / "rede_p3s_com_exec/lotes_TEC"), ("ref_final", P3 / "rede_p3s_com_exec/lotes_ref_final_TEC"),
          ("vr", P3 / "rede_p3s_com_exec/lotes_vr_TEC"), ("jb", P3 / "rede_p3s_jb_com_exec/lotes_jb_TEC"),
          # 04/12: regras gerais de acesso (ida na ac, volta na acv) e os 122 pares refeitos com o deslocamento da ref_final
          ("ac", P3 / "rede_p3s_ac_com_exec/lotes_ac_TEC"), ("ac", P3 / "rede_p3s_acv_com_exec/lotes_ac_TEC"),
          ("acrf", P3 / "rede_p3s_ac_com_exec/lotes_acrf_TEC")]
xs = []
for i, (nome, d) in enumerate(fontes):
    for f in d.glob("resultado_*.csv"):
        x = pd.read_csv(f, usecols=k + ["perfil", "porta_s_c1_sem_teto", "caminhada_s_c1_sem_teto", "interno_inicio_s", "interno_fim_s"])
        xs.append(x[x.perfil == "BSS_30_30"].assign(prio=i))
x = pd.concat(xs).sort_values("prio").drop_duplicates(k, keep="last")
db = sqlite3.connect(f"file:{(P3.parent / 'rio_consolidado.sqlite').as_posix()}?mode=ro", uri=True)
r = pd.read_sql("select origem_res, campus, sentido, cenario, porta_s_c2, porta_c1_melhor, ganho_janela_s, routes_c1, routes_c2, pattern_c2 "
                "from rot_p3_resumo where ganho_confirmado = 1", db)
m = r.merge(x, on=k, how="left")
m["walk_sem_teto_min"] = (m.caminhada_s_c1_sem_teto - m.interno_inicio_s.fillna(0) - m.interno_fim_s.fillna(0)) / 60
m["ganho_vs_sem_teto_min"] = (m.porta_s_c1_sem_teto - m.porta_s_c2) / 60
m["dep_teto"] = (m.porta_s_c1_sem_teto < m.porta_c1_melhor - 60) & (m.ganho_vs_sem_teto_min <= 1)
m["excesso_min"] = (m.walk_sem_teto_min - 30).where(m.dep_teto)
m.to_csv(P3 / "teto_caminhada_ganhos.csv", index=False)
d = m[m.dep_teto]
res = {"confirmados": int(len(m)), "dependem_do_teto": int(len(d)),
       "por_excesso_de_caminhada": {"ate_2min": int((d.excesso_min <= 2).sum()), "2a5min": int(d.excesso_min.between(2, 5, inclusive="right").sum()),
                                    "5a10min": int(d.excesso_min.between(5, 10, inclusive="right").sum()), "mais_10min": int((d.excesso_min > 10).sum())},
       "por_sentido": d.sentido.value_counts().to_dict(), "por_padrao": d.pattern_c2.astype(str).value_counts().to_dict(),
       "ganho_mediano_oficial_min": round(float(d.ganho_janela_s.median() / 60), 1),
       "ganho_10mais_que_dependem": int((d.ganho_janela_s >= 600).sum()), "ganho_10mais_total": int((m.ganho_janela_s >= 600).sum())}
(P3 / "teto_caminhada_ganhos.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1))
print(m[(m.origem_res == "O0935") & (m.campus == "P06")][["sentido", "porta_c1_melhor", "porta_s_c1_sem_teto", "porta_s_c2", "walk_sem_teto_min", "dep_teto"]])
