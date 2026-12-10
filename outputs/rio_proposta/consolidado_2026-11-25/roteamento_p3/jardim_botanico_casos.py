"""Pares O-D a refazer com o Jardim Botânico fechado (30/11): todas as residências a até 1,6 km do parque (20 min a pé, o limite por
trecho do TP) e qualquer outra cujas matrizes de caminhada (pré, pós, direta) mudaram na rede rede_p3s_jb_com_exec. Todos os pares
dessas residências, ida e volta, com o deslocamento da referência P3 recalculada quando houver → casos_jardim_botanico.csv."""
from pathlib import Path
import pandas as pd

P3 = Path(__file__).resolve().parent
A, B = P3 / "rede_p3s_com_exec", P3 / "rede_p3s_jb_com_exec"
mud = set()
for f in ["caminhada_pre.csv", "caminhada_pos.csv", "caminhada_direta.csv"]:
    a, b = pd.read_csv(A / f), pd.read_csv(B / f)
    k = [c for c in ["from_id", "to_id", "sentido"] if c in a.columns]
    m = a.merge(b, on=k, how="outer", suffixes=("_a", "_b"))
    d = m[m.travel_time_p50_a.fillna(-1) != m.travel_time_p50_b.fillna(-1)]
    print(f, "pares que mudaram:", len(d), "| exemplos:", d.head(5)[k + ["travel_time_p50_a", "travel_time_p50_b"]].values.tolist())
    mud |= set(d.from_id.astype(str)) | set(d.to_id.astype(str))
orig = pd.read_csv(P3 / "jardim_botanico_origens.csv")
perto = set(orig[orig.dist_m <= 1600].id)
alvo = {o for o in mud if o.startswith("O")} | perto
print("residências: perto", len(perto), "| matriz mudou", len({o for o in mud if o.startswith("O")}), "| fora do raio:", sorted({o for o in mud if o.startswith("O")} - perto))
print("docas/prédios com caminhada alterada:", sorted(o for o in mud if not o.startswith("O")))
pares = pd.read_csv(P3.parent / "pares_cenarios_2026-11-25.csv")
c = pares[pares.origem.isin(alvo)][["origem", "destino", "sentido"]].rename(columns={"destino": "campus"}).drop_duplicates()
rf = pd.read_csv(P3 / "casos_ref_final.csv")
c = c.merge(rf, on=["origem", "campus", "sentido"], how="left")
c["deslocamento_min"] = c.deslocamento_min.fillna(0).astype(int)
c.to_csv(P3 / "casos_jardim_botanico.csv", index=False)
print("pares O-D a refazer:", len(c), c.sentido.value_counts().to_dict())
