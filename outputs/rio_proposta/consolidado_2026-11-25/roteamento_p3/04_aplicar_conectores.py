"""Aplica stops_corrigido.txt (03_conectores_complexos.R) a cópias dos GTFS, em pastas novas:
  gtfs_conectores/rio_integrado_novembro_2026_conectores.zip           (com executivos; referência principal)
  gtfs_conectores/rio_integrado_novembro_2026_sem_exec_conectores.zip  (sem executivos; contrafactual)
e monta rede_plana_conectores/ (OSM + GTFS com executivos, sem relevo) para reauditar os complexos."""
from pathlib import Path
import shutil
import zipfile

ROOT = Path.home() / "Documents/Codex/2026-09-07/files-mentioned-by-the-user-rdt2026/outputs/rio_proposta"
P3 = ROOT / "consolidado_2026-11-25/roteamento_p3"
ORIG = ROOT / "banco_analitico/oferta_novembro_2026/rede_integrada"
stops = (P3 / "stops_corrigido.txt").read_bytes()
out = P3 / "gtfs_conectores"; out.mkdir(exist_ok=True)
for src, nome in [(ORIG / "rio_integrado_novembro_2026.zip", "rio_integrado_novembro_2026_conectores.zip"),
                  (P3 / "rede_mde_sem_exec/rio_integrado_novembro_2026_sem_exec.zip", "rio_integrado_novembro_2026_sem_exec_conectores.zip")]:
    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(out / nome, "w", zipfile.ZIP_DEFLATED) as zo:
        for n in zi.namelist():
            zo.writestr(n, stops if n == "stops.txt" else zi.read(n))
    print("ok", nome)
plana = P3 / "rede_plana_conectores"; plana.mkdir(exist_ok=True)
shutil.copy2(ORIG / "rio.osm.pbf", plana / "rio.osm.pbf")
shutil.copy2(out / "rio_integrado_novembro_2026_conectores.zip", plana / "rio_integrado_novembro_2026_conectores.zip")
print("rede_plana_conectores pronta para construir")
