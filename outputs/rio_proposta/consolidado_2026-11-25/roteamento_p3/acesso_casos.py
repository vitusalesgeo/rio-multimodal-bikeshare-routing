"""04/12: pares O-D afetados pelas regras gerais (acesso + vias rápidas por classe/velocidade), comparando a rede nova de cada
sentido (ida: rede_p3s_ac_com_exec; volta: rede_p3s_acv_com_exec) com a anterior (rede_p3s_jb_com_exec). Um par é refeito quando:
  a) muda (≥ 1 min, ou some/aparece) a caminhada de um ponto da viagem até uma doca, de uma doca até ele, ou a caminhada direta;
  b) muda o pedal de um par de docas que a viagem pode usar: doca de retirada alcançável a pé do ponto de partida (1ª milha) ou doca
     de devolução que alcança a pé o ponto de chegada (última milha);
  c) alguma caminhada de acesso/egresso de C1 escolhida (cemiterio_pe_rotas.gpkg) passa ≥ 30 m por via fechada a pé pela regra.
A residência O0069 (Ilha da Gigóia) fica fora: é roteada a partir do píer em rede própria.
Saídas: casos_acesso_ida.csv, casos_acesso_volta.csv, casos_acesso.csv (os dois) e acesso_casos.json."""
import json, os
from pathlib import Path
import geopandas as gpd
import pandas as pd
import pyogrio

os.environ["OSM_MAX_TMPFILE_SIZE"] = "2000"
P3 = Path(__file__).resolve().parent; CONS = P3.parent
A = P3 / "rede_p3s_jb_com_exec"
REDES = {"ida": P3 / "rede_p3s_ac_com_exec", "volta": P3 / "rede_p3s_acv_com_exec"}
pares0 = pd.read_csv(CONS / "pares_cenarios_2026-11-25.csv")
ex = pd.read_csv(P3 / "pares_excluidos_proximos.csv")[["origem_res", "campus"]].rename(columns={"origem_res": "origem", "campus": "destino"})
pares0 = pares0.merge(ex.assign(_x=1), on=["origem", "destino"], how="left"); pares0 = pares0[pares0._x.isna() & (pares0.origem != "O0069")]
ped = pd.read_csv(P3 / "cemiterio_pe_pedidos.csv", dtype=str)
pe = gpd.read_file(P3 / "cemiterio_pe_rotas.gpkg").to_crs(31983)
lnA = pyogrio.read_dataframe(A / "rio.osm.pbf", layer="lines", columns=["osm_id", "highway"])
lnA = lnA[lnA.highway.notna()].to_crs(31983)
out = {}; todos = []
for s, B in REDES.items():
    o_ = out.setdefault(s, {})

    def dif(nome, chaves):
        a = pd.read_csv(A / nome, dtype={"from_id": str, "to_id": str}); b = pd.read_csv(B / nome, dtype={"from_id": str, "to_id": str})
        m = a.merge(b, on=chaves, how="outer", suffixes=("_a", "_b"))
        d = m[(m.travel_time_p50_a - m.travel_time_p50_b).abs().fillna(99) >= 1]
        o_[nome] = {"antes": len(a), "depois": len(b), "mudaram": len(d)}
        return d, a, b

    pre, pre_a, pre_b = dif("caminhada_pre.csv", ["from_id", "to_id"])
    pos, pos_a, pos_b = dif("caminhada_pos.csv", ["from_id", "to_id"])
    dire, _, _ = dif("caminhada_direta.csv", ["from_id", "to_id", "sentido"])
    bik, _, _ = dif("bike_docas_vias_rapidas.csv", ["from_id", "to_id"])
    pts_walk = set(pre.from_id) | set(pos.to_id) | set(dire.from_id) | set(dire.to_id)
    docas_ret, docas_dev = set(bik.from_id), set(bik.to_id)
    alc_pre = pd.concat([pre_a, pre_b]).groupby("from_id").to_id.apply(set).to_dict()
    alc_pos = pd.concat([pos_a, pos_b]).groupby("to_id").from_id.apply(set).to_dict()
    vv = pd.read_csv(P3 / f"acesso_regra_vias_{s}.csv", dtype={"osm_id": str})
    novas = set(vv.osm_id[vv.fecha_foot & ~vv.ja_foot])
    ln = lnA[lnA.osm_id.isin(novas)].copy(); ln["geometry"] = ln.buffer(3)
    j = gpd.sjoin(pe.reset_index(names="rid"), ln[["geometry"]], predicate="intersects")
    j["m"] = [g.intersection(ln.geometry.loc[i]).length for g, i in zip(j.geometry, j.index_right)]
    pernas = j.groupby("rid").m.sum(); pernas = pernas[pernas >= 30].index
    pp = pe.loc[pernas, ["from_id", "to_id"]]
    pts_c1 = {x for x in pd.concat([pp.from_id, pp.to_id]) if str(x)[:1] in ("O", "P") and len(str(x)) <= 6}
    o_["pernas_c1_afetadas"] = int(len(pernas)); o_["pontos_c1"] = sorted(pts_c1)
    pares = pares0[pares0.sentido == s].copy()
    o = pares.origem.where(pares.sentido == "ida", pares.destino)
    d = pares.destino.where(pares.sentido == "ida", pares.origem)
    pares["a"] = (o.isin(pts_walk) | d.isin(pts_walk)).values
    pares["b"] = [bool(alc_pre.get(x, set()) & docas_ret) or bool(alc_pos.get(y, set()) & docas_dev) for x, y in zip(o, d)]
    pares["c"] = (o.isin(pts_c1) | d.isin(pts_c1)).values
    cs = pares[pares.a | pares.b | pares.c]
    cs = cs[["origem", "destino", "sentido"]].rename(columns={"destino": "campus"}).assign(deslocamento_min=0)
    cs.to_csv(P3 / f"casos_acesso_{s}.csv", index=False); todos.append(cs)
    o_.update({"pares": len(pares), "refeitos": len(cs), "por_motivo": {"a_caminhada": int(pares.a.sum()), "b_pedal": int(pares.b.sum()), "c_c1": int(pares.c.sum())}})
pd.concat(todos).to_csv(P3 / "casos_acesso.csv", index=False)
out["total_refeitos"] = int(sum(len(x) for x in todos))
(P3 / "acesso_casos.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=1))
