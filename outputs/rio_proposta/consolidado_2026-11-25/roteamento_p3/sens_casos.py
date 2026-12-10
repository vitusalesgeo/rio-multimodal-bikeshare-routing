"""04/12 (victor aprovou refazer as sensibilidades nas redes com as regras gerais de acesso).
  python sens_casos.py correcao → casos_acesso_rf.csv     (pares de casos_acesso.csv que também estão em casos_ref_final.csv: a rodada
                                                           lotes_ac os fez com deslocamento 0; refeitos com o deslocamento da referência)
                                  casos_acesso_sem_extra0.csv (pares de casos_acesso_sem_extra.csv com deslocamento ≠ 0, herdado da
                                                           rede com executivo; a rede sem executivo não usa a ref_final → deslocamento 0)
  python sens_casos.py listas    → divide casos_perfis_bss.csv, casos_volta_sens.csv e casos_veiculo_anterior.csv (gerados do banco novo)
                                  por sentido (ida → rede ac, volta → rede acv) e separa a O0069 (Ilha da Gigóia, rodada a partir do píer
                                  na rede gigoia; o acesso fixo na ilha não muda as diferenças medidas nesses testes)."""
import sys
from pathlib import Path
import pandas as pd

P3 = Path(__file__).resolve().parent
k = ["origem", "campus", "sentido"]
GIG = "O0069"

if sys.argv[1] == "correcao":
    a = pd.read_csv(P3 / "casos_acesso.csv")
    rf = pd.read_csv(P3 / "casos_ref_final.csv")
    m = a[k].merge(rf, on=k)
    m = m[m.deslocamento_min != 0]
    m.to_csv(P3 / "casos_acesso_rf.csv", index=False)
    print("casos_acesso_rf:", len(m), m.sentido.value_counts().to_dict())
    x = pd.read_csv(P3 / "casos_acesso_sem_extra.csv")
    x0 = x[x.deslocamento_min != 0].assign(deslocamento_min=0)
    x0.to_csv(P3 / "casos_acesso_sem_extra0.csv", index=False)
    print("casos_acesso_sem_extra0:", len(x0), x0.sentido.value_counts().to_dict())
elif sys.argv[1] == "listas":
    for nome in ("casos_perfis_bss", "casos_volta_sens", "casos_veiculo_anterior"):
        c = pd.read_csv(P3 / f"{nome}.csv")
        g = c[c.origem == GIG]
        c = c[c.origem != GIG]
        for s in ("ida", "volta"):
            c[c.sentido == s].to_csv(P3 / f"{nome}_{s}.csv", index=False)
        g.to_csv(P3 / f"{nome}_gigoia.csv", index=False)
        print(nome, len(c), c.sentido.value_counts().to_dict(), "| O0069:", len(g))
