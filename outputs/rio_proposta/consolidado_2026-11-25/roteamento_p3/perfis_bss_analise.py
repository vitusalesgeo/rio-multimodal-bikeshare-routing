"""Disponibilidade da bike (30/11–01/12): para os pares com ganho confirmado, C2 elegível mais rápido entre as 6 rodadas em cada perfil
(BSS_30_30 = controle, BSS_60_60, BSS_120_30), comparado ao C1 de referência do ganho confirmado (porta_c1_melhor: menor entre o C1
escolhido, o mais rápido da fronteira e o da janela). O C2 no controle é o mais rápido (não o de menor custo generalizado), então o
teste mede quanto do ganho cai com o tempo extra de operação nas docas; a perda é aplicada ao C2 oficial:
porta_C2_perfil_oficial = porta_s_c2 + (C2_perfil − C2_controle). Saídas: perfis_bss_pares.csv, perfis_bss_resumo.json, rot_p3_perfis_bss."""
from pathlib import Path
import json
import sqlite3
import pandas as pd

P3 = Path(__file__).resolve().parent
# 04/12: rodadas refeitas nas redes com as regras gerais de acesso (ida na ac, volta na acv; O0069 a partir do píer, lotes_perfis_g2_<k>)
RR = [P3 / "rede_p3s_ac_com_exec", P3 / "rede_p3s_acv_com_exec", P3 / "rede_p3s_gigoia_com_exec"]
if not (RR[0] / "lotes_perfis_TEC").exists():
    RR = [P3 / "rede_p3s_jb_com_exec"]
k = ["origem_res", "campus", "sentido"]
x = pd.concat([pd.read_csv(f, usecols=k + ["perfil", "porta_s_c2_elegivel"]).assign(rodada=d.name)
               for R in RR for d in sorted(R.glob("lotes_perfis_*")) for f in d.glob("resultado_*.csv")], ignore_index=True)
print("rodadas:", sorted(x.rodada.unique()))
c2 = x.groupby(k + ["perfil"]).porta_s_c2_elegivel.min().unstack("perfil")
db = sqlite3.connect(P3.parent / "rio_consolidado.sqlite")
r = pd.read_sql("select origem_res, campus, sentido, cenario, porta_s_c2, porta_c1_melhor, ganho_janela_s, ganho_fragil, pattern_c2 from rot_p3_resumo where ganho_confirmado = 1", db)
p = r.merge(c2.reset_index(), on=k, how="left")
for pf in ["BSS_60_60", "BSS_120_30"]:
    extra = (p[pf] - p.BSS_30_30)  # NaN se o C2 deixa de existir no perfil
    p[f"extra_{pf}_s"] = extra
    p[f"ganho_{pf}_s"] = p.porta_c1_melhor - (p.porta_s_c2 + extra)
    p[f"mantem_{pf}"] = p[f"ganho_{pf}_s"] > 60
a = pd.read_csv(P3.parent / "amostra_cenarios_cnefe_2026-11-25.csv").set_index("id")
p["faixa_renda"] = p.origem_res.map(a.faixa_renda)
p.to_csv(P3 / "perfis_bss_pares.csv", index=False)
res = {"pares": int(len(p)), "sem_controle": int(p.BSS_30_30.isna().sum())}
for pf in ["BSS_60_60", "BSS_120_30"]:
    m = p[f"mantem_{pf}"]
    res[pf] = {"mantem": int(m.sum()), "pct": round(100 * m.mean(), 1), "c2_some": int(p[pf].isna().sum()),
               "acrescimo_mediano_min": round(float(p[f"extra_{pf}_s"].median() / 60), 1),
               "ganho_mediano_min_entre_mantidos": round(float(p.loc[m, f"ganho_{pf}_s"].median() / 60), 1),
               "mantem_por_sentido": p[m].sentido.value_counts().to_dict(), "mantem_por_cenario": p[m].cenario.value_counts().to_dict(),
               "pct_mantem_por_renda": p.groupby("faixa_renda")[f"mantem_{pf}"].mean().mul(100).round(1).to_dict(),
               "mantem_por_padrao": p[m].pattern_c2.astype(str).value_counts().to_dict(),
               "mantem_sem_frageis": int((m & ~p.ganho_fragil.fillna(0).astype(bool)).sum())}
(P3 / "perfis_bss_resumo.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
db.execute("drop table if exists rot_p3_perfis_bss"); p.to_sql("rot_p3_perfis_bss", db, index=False); db.commit(); db.close()
print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
