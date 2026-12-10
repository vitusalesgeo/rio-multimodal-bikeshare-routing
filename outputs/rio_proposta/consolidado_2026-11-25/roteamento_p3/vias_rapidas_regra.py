"""04/12 (victor: regras gerais, não listas por nome): vias fechadas à bicicleta = autoestradas e vias expressas do OSM
(highway=motorway|trunk e ligações), com qualquer limite, e qualquer via com maxspeed >= 70 km/h. Substitui a lista nominal de
vias_rapidas_lista.py (que fica como teste de sensibilidade local). Saída: vias_rapidas_regra.csv (mesmo formato)."""
import os
from pathlib import Path
import pandas as pd
import pyogrio

os.environ["OSM_MAX_TMPFILE_SIZE"] = "2000"
P3 = Path(__file__).resolve().parent
ln = pyogrio.read_dataframe(P3 / "rede_p3s_com_exec/rio.osm.pbf", layer="lines", columns=["osm_id", "name", "highway", "other_tags"], read_geometry=False)
ln = ln[ln.highway.notna()]
ms = pd.to_numeric(ln.other_tags.fillna("").str.extract(r'"maxspeed"=>"(\d+)')[0], errors="coerce")
expressa = ln.highway.isin(["motorway", "trunk", "motorway_link", "trunk_link"])
vel = ms >= 70
ln["criterio"] = pd.Series("", index=ln.index).mask(expressa, "classe").mask(vel & ~expressa, "velocidade")
out = ln[ln.criterio != ""][["osm_id", "name", "highway", "criterio"]].assign(maxspeed=ms)
out.to_csv(P3 / "vias_rapidas_regra.csv", index=False)
ant = pd.read_csv(P3 / "vias_rapidas_osm.csv", dtype={"osm_id": str})
print(out.criterio.value_counts().to_dict(), "| antes:", len(ant), "agora:", len(out),
      "| reabertas:", len(set(ant.osm_id) - set(out.osm_id)), "novas:", len(set(out.osm_id) - set(ant.osm_id)))
