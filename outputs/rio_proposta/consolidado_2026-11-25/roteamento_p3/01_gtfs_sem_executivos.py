"""P3 — GTFS integrado sem as linhas executivas (route_type 3) para a referência principal.

Lê o rio_integrado_novembro_2026.zip (só leitura) e grava rede_mde_sem_exec/rio_integrado_novembro_2026_sem_exec.zip,
removendo routes de route_type 3 e as trips/stop_times correspondentes (stop_times filtrado em streaming).
Paradas, shapes, calendários e demais arquivos são copiados sem alteração.
"""
from pathlib import Path
import csv
import io
import json
import zipfile

ROOT = Path.home() / "Documents/Codex/2026-09-07/files-mentioned-by-the-user-rdt2026/outputs/rio_proposta"
SRC = ROOT / "banco_analitico/oferta_novembro_2026/rede_integrada/rio_integrado_novembro_2026.zip"
OUTD = ROOT / "consolidado_2026-11-25/roteamento_p3/rede_mde_sem_exec"
OUTD.mkdir(parents=True, exist_ok=True)
DST = OUTD / "rio_integrado_novembro_2026_sem_exec.zip"
aud = {}
with zipfile.ZipFile(SRC) as zi, zipfile.ZipFile(DST, "w", zipfile.ZIP_DEFLATED) as zo:
    routes = list(csv.DictReader(io.TextIOWrapper(zi.open("routes.txt"), encoding="utf-8-sig")))
    exec_ids = {r["route_id"] for r in routes if r["route_type"].strip() == "3"}
    trips = list(csv.DictReader(io.TextIOWrapper(zi.open("trips.txt"), encoding="utf-8-sig")))
    exec_trips = {t["trip_id"] for t in trips if t["route_id"] in exec_ids}
    aud.update(linhas_removidas=len(exec_ids), viagens_removidas=len(exec_trips), linhas_mantidas=len(routes) - len(exec_ids))
    for name in zi.namelist():
        if name == "routes.txt":
            buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=list(routes[0].keys()), lineterminator="\n"); w.writeheader()
            w.writerows(r for r in routes if r["route_id"] not in exec_ids); zo.writestr(name, buf.getvalue())
        elif name == "trips.txt":
            buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=list(trips[0].keys()), lineterminator="\n"); w.writeheader()
            w.writerows(t for t in trips if t["trip_id"] not in exec_trips); zo.writestr(name, buf.getvalue())
        elif name == "stop_times.txt":
            n_in = n_out = 0
            with zi.open(name) as f, zo.open(name, "w") as g:
                rd = io.TextIOWrapper(f, encoding="utf-8-sig"); wr = io.TextIOWrapper(g, encoding="utf-8", newline="")
                header = rd.readline(); wr.write(header)
                idx = next(i for i, c in enumerate(header.strip().split(",")) if c.strip('"') == "trip_id")
                for line in rd:
                    n_in += 1
                    if line.split(",", idx + 1)[idx].strip('"') in exec_trips:
                        continue
                    wr.write(line); n_out += 1
                wr.flush(); wr.detach()
            aud.update(stop_times_entrada=n_in, stop_times_saida=n_out)
        else:
            zo.writestr(name, zi.read(name))
(OUTD / "gtfs_sem_exec_auditoria.json").write_text(json.dumps(aud, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(aud, ensure_ascii=False, indent=1))
