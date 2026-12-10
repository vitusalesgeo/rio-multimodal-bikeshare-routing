"""Lista final de vias sem bike (30/11, victor): critério de velocidade (limite ≥ 70 km/h; motorway/trunk sem limite marcado) +
complemento nominal das vias que o victor apontou e que o critério não cobre por inteiro (limite de 60 km/h ou sem marcação no OSM):
Radial Oeste (Av. Rei Pelé), pistas centrais da Presidente Vargas (trechos 'primary'), Viaduto dos Marinheiros, Francisco Bicalho,
Elevado do Joá, Av. Ayrton Senna e Autoestrada Lagoa-Barra (pistas principais), Linha Amarela/Vermelha, Av. Brasil e Av. das Américas
(pistas principais). Ciclovias, calçadas e vias de serviço/locais com o mesmo nome ficam fora. Saída: vias_rapidas_osm.csv (substitui).
"""
import os
from pathlib import Path
import pandas as pd
import pyogrio

os.environ["OSM_MAX_TMPFILE_SIZE"] = "2000"
P3 = Path(__file__).resolve().parent
ln = pyogrio.read_dataframe(P3 / "rede_p3s_com_exec/rio.osm.pbf", layer="lines", columns=["osm_id", "name", "highway", "other_tags"])
ln = ln[ln.highway.notna()]
tg = ln.other_tags.fillna("")
ms = pd.to_numeric(tg.str.extract(r'"maxspeed"=>"(\d+)')[0], errors="coerce")
alt = tg.str.extract(r'"alt_name"=>"([^"]+)"')[0].fillna("")
nm = ln.name.fillna("") + " | " + alt
expressa = ln.highway.isin(["motorway", "trunk", "motorway_link", "trunk_link"])
vel = (ms >= 70) | (expressa & ms.isna())
principal = ln.highway.isin(["motorway", "trunk", "primary", "motorway_link", "trunk_link", "primary_link", "secondary"])
nomes = (nm.str.contains(r"Rei Pel[ée]|Radial Oeste|Viaduto dos Marinheiros|Francisco Bicalho|Elevado do Jo[áa]|Ayrton Senna|Autoestrada Engenheiro Fernando Mac Dowell|Linha Amarela|Linha Vermelha")
         & principal) | (nm.str.contains("Presidente Vargas") & ln.highway.isin(["primary", "primary_link"])) \
        | (nm.str.contains(r"Avenida Brasil|Avenida das Am[ée]ricas") & ln.highway.isin(["motorway", "trunk", "primary", "motorway_link", "trunk_link"]))
ln["criterio"] = pd.Series("", index=ln.index).mask(vel, "velocidade").mask(~vel & nomes, "lista")
out = ln[ln.criterio != ""][["osm_id", "name", "highway", "criterio"]].assign(maxspeed=ms)
out.to_csv(P3 / "vias_rapidas_osm.csv", index=False)
print(out.criterio.value_counts().to_dict())
print(out[out.criterio == "lista"].name.value_counts().head(12).to_dict())
