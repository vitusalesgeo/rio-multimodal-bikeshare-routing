"""Congela a versão de 30/11/2026 da P3: copia banco, auditorias, relatório, especificação e listas de casos para
versoes_2026-11-30_congelada/ (sem sobrescrever se já existir) e grava MANIFESTO.md com tamanho e SHA-256 dos arquivos copiados e
das entradas das redes (OSM, GTFS, MDE). O manifesto vai para o Git; os dados ficam só localmente."""
from pathlib import Path
import hashlib
import shutil
import datetime as dt

P3 = Path(__file__).resolve().parent; CONS = P3.parent
DST = P3 / "versoes_2026-11-30_congelada"
if DST.exists():
    raise SystemExit(f"{DST.name} já existe; nada foi sobrescrito.")
DST.mkdir()
copiar = [CONS / "rio_consolidado.sqlite", CONS / "ESPECIFICACAO_P3.md"] + sorted(P3.glob("auditoria_*.json")) + [
    P3 / n for n in ["RESULTADOS_P3_2026-11-30.md", "RESULTADOS_P3_2026-11-30.html", "RESULTADOS_P3_2026-11-30.pdf",
                     "jardim_botanico_comparacao.json", "volta_sens_resumo.json", "volta_sens_pares.csv", "pares_excluidos_proximos.csv",
                     "casos_jardim_botanico.csv", "casos_vias_rapidas.csv", "casos_ref_final.csv", "vias_rapidas_osm.csv",
                     "jardim_botanico_vias.csv", "tarifas_2026-11.csv", "ref_p3.csv"]] + [P3 / "exemplos_kml_p3/exemplos.csv"]


def sha(f):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


lin = []
for f in copiar:
    if f.exists():
        d = DST / f.name
        shutil.copy2(f, d)
        lin.append(f"| `{f.relative_to(CONS).as_posix()}` | {d.stat().st_size:,} | `{sha(d)}` |".replace(",", "."))
ent = []
for rede in ["rede_p3s_com_exec", "rede_p3s_sem_exec", "rede_p3s_jb_com_exec", "rede_p3s_jb_sem_exec"]:
    for f in sorted((P3 / rede).glob("*")):
        if f.suffix in (".pbf", ".zip", ".tif"):
            ent.append(f"| `roteamento_p3/{rede}/{f.name}` | {f.stat().st_size:,} | `{sha(f)}` |".replace(",", "."))
txt = (f"# Versão congelada da P3 — 30/11/2026\n\nGerado em {dt.datetime.now():%d/%m/%Y %H:%M} por `congelar_versao.py`. Os arquivos ficam só "
       "localmente, em `roteamento_p3/versoes_2026-11-30_congelada/`; este manifesto permite conferir que uma cópia é idêntica.\n\n"
       "## Resultados e documentação copiados\n\n| Arquivo de origem | Bytes | SHA-256 |\n|---|---|---|\n" + "\n".join(lin) +
       "\n\n## Entradas das redes (não copiadas)\n\n| Arquivo | Bytes | SHA-256 |\n|---|---|---|\n" + "\n".join(ent) + "\n")
(DST / "MANIFESTO.md").write_text(txt, encoding="utf-8")
print(len(lin), "arquivos copiados;", len(ent), "entradas de rede")
