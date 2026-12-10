"""04/12: resumo da auditoria de acesso sem as áreas abertas por natureza (APAs, zonas de amortecimento, praças), com os
trechos que passam por vias de acesso restrito sem liberação explícita a pé/bicicleta."""
from pathlib import Path
import pandas as pd

A = Path(__file__).resolve().parent / "auditoria_acesso"
vi = pd.read_csv(A / "osm_acesso_vias.csv", usecols=["way_id", "foot", "bicycle", "opening_hours", "name"])
aberta = r"^(Área de Proteção|Zona de Amortecimento|Praça|Largo|Jardim de Alah|Aterro|Parque do Flamengo)"
for nome, modo in [("pe_c1", "foot"), ("bike_c2", "bicycle")]:
    a = pd.read_csv(A / f"cruzamento_areas_{nome}.csv")
    a = a[~a.name.fillna("").str.contains(aberta, regex=True) & a.name.notna()]
    print(f"\n== {nome}: áreas fechadas de fato (sem APA/praça/sem nome)", a.rid.nunique(), "trechos")
    print(a.groupby(a.name + " [" + a.tipo + "]").rid.nunique().sort_values(ascending=False).head(20).to_string())
    v = pd.read_csv(A / f"cruzamento_vias_{nome}.csv").merge(vi[["way_id", modo]], on="way_id", how="left")
    lib = v[modo].fillna("").str.split("|").str[0].isin(["yes", "designated", "permissive"])
    v2 = v[~lib]
    print(f"vias restritas sem liberação {modo}:", v2.rid.nunique(), "trechos;", v2.drop_duplicates(["rid", "way_id"]).access.fillna("(horario)").value_counts().to_dict())
    print(v2.drop_duplicates("way_id")[["way_id", "highway", "access", "opening_hours", "name"]].head(25).to_string())
