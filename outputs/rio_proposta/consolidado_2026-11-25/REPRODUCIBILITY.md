# Reproducibility guide

This guide lets a reader audit the numbers of the article *Door-to-door gains of bike-share as first and last mile to public transport* (Rio de Janeiro; Portuguese manuscript, added to the repository after publication). It describes what is in the repository, what is not, how the pipeline is organised, how each figure and each symbol of the paper maps to a script and a database column, and how to check the headline numbers.

Documents written in Portuguese record the decisions in the order they were taken: `ESPECIFICACAO_P3.md` (specification of the routing round P3), `PREMISSAS_MODELO.md` (full table of model assumptions, with justification and effect), `LEIA_ME.md` and `CASOS_ARTIGO.md`. This file is the entry point for readers.

Updated on 29/12/2026 against version v86 of the Portuguese manuscript and version v14 of the English manuscript on routing and coordination. The routing results did not change; the additions are read-only analyses of the same database (stages 20 to 24) and new versions of figures. Two English manuscripts use these results: *Schedule-based door-to-door routing of bike-share and public transport as a single journey* (article A below) and a companion on measurement choices and inequality (article B).

## 1. What is in the repository and what is not

| Item | In Git | Note |
|---|---|---|
| Code (`.py`, `.R`, `.ps1`, `.java`, `.sql`) of the pipeline that produces the paper's numbers and figures | yes | listed in sections 3 and 4 |
| Documentation (`*.md` of this folder and of `rede_cicloviaria_2026-12-09/`) | yes | |
| References `refs.bib` | yes | |
| Manuscript `main_pt.tex` | no | added after publication |
| Fare table `roteamento_p3/tarifas_2026-11.csv` | yes | values and official sources |
| Results database `rio_consolidado.sqlite` / `.gpkg` | no | 2.3 GB; rebuilt from the inputs, or distributed as a release with hashes (pending) |
| Road and transit networks (`rede_*`), GTFS zips, batches (`lotes_*`), intermediate CSV/JSON, figures (PDF/PNG), orthophotos | no | local products, ignored by `.gitignore` |
| Exploratory scripts, superseded figure revisions, earlier routing rounds (P1, P2), cleanup tools | no | kept locally; not needed to reproduce the paper |

## 2. Inputs and where they come from

| Input | Source | Used by |
|---|---|---|
| Street network | OpenStreetMap extract of November 2026 (`rio.osm.pbf`, ODbL) | networks (`02_construir_redes.R`, `06_`, `07_`, `09_`) |
| Public transport | Integrated GTFS for Thursday 12 Nov 2026 (municipal buses, BRT, metro, commuter rail, light rail), local folder `banco_analitico/oferta_novembro_2026/`, with interchange connectors and ferries added by the scripts | `01_gtfs_sem_executivos.py`, `03_`–`05_` (connectors), `08_gtfs_barcas.py` (ferries) |
| Elevation | FABDEM tiles, mosaic and smoothing in `scripts/10_mosaico_fabdem.py`, `11_suavizar_mdt.py` | `07_construir_redes_fabdem_suav.R` |
| Residences, income, race | IBGE Census 2022 (sectors, CNEFE addresses) | `scripts/01_` to `08_` |
| Bike-share stations | Tembici (Bike Rio), 402 installed stations on 12 Nov 2026 (`outputs/rio_proposta/piloto_800x8/docas_20261112_1640.csv`) | `preparar.R`, `bike_docas_*.R`, figures |
| Fares | Official fare tables of November 2026 and bike-share plans | `roteamento_p3/tarifas_2026-11.csv`, `tarifas.py` |
| Observed bus trips (validation) | Valid trips published by SMTR in the public BigQuery project `rj-smtr` (`monitoramento.viagem_valida`), November 2026 | `gps_calibracao/00_`, `01_`, `04_*.sql`, then `02_`–`06_` |

Software: R 4.5.1, r5r 2.4.0 (R5 7.5.1), Java 21 (custom classes in `roteamento_p3/java/`, `java_exportador/`, `java_osm/`), Python 3.12 with pandas, numpy, geopandas, shapely, matplotlib and pyproj (plus pypdf and pikepdf for `fig_mapas_municipio.py`).

No script depends on a path of the authors' machine. The PowerShell drivers and the Python scripts find the repository root from their own location (override with the environment variable `RIO_ROOT`); the R scripts use paths relative to the repository root, which must be the working directory (the drivers set it). The drivers call `Rscript` from `RSCRIPT`, else from the PATH, else from the default Windows install of R 4.5.1. If a folder `r_lib/` exists at the root (or the folder in `R_LIBS_P3`), R loads packages from it first; the authors used sf 1.1.2, rJava 1.0.18 and data.table 1.18.6.1. IBGE municipal and state boundaries used by the figures go in `dados_brutos/ibge/`.

## 3. Pipeline

The mapping of scripts to stages was assembled from the headers and comments of the scripts and from the drivers, which record the exact order used in each run.

| Stage | Scripts | Output |
|---|---|---|
| 1. Universe, sample and scenarios | `scripts/01_construir_universo.py` … `08_origens_domicilio_cnefe.py` | 702 residences, ten buildings, distance-to-dock groups (`amostra_cenarios_cnefe_2026-11-25.csv`) |
| 2. Elevation | `scripts/09_mosaico_mde.py`, `10_mosaico_fabdem.py`, `11_suavizar_mdt.py` | smoothed FABDEM |
| 3. Networks | `roteamento_p3/01_gtfs_sem_executivos.py`, `02_construir_redes.R` … `07_construir_redes_fabdem_suav.R`, `08_gtfs_barcas.py`, `09_rede_barcas.R`, `gigoia_preparar.R` | reference network `rede_p3s_com_exec`, counterfactual `rede_p3s_sem_exec`, ferry network |
| 4. Access rules | `vias_rapidas_regra.py`, `vias_rapidas_lista.py`, `parques_cercados.py`, `acesso_regra.py`, `jardim_botanico_*.py`, `java_osm/*.java`, drivers `rodar_acesso_preparar.ps1`, `rodar_acesso_tudo.ps1`, `rodar_acesso.ps1`, `rodar_acesso_sem_extra.ps1` | networks `rede_p3s_ac*_com_exec` / `_sem_exec` (fast roads and restricted areas closed) |
| 5. Routing (six rounds per pair: TEC, R1–R3, W10, W15) | `preparar.R`, `simular.R`, drivers `rodar_p3.ps1`, `rodar_fronteira.ps1`, `rodar_fronteira_caminhada.ps1` | batches `lotes_*` |
| 6. Bike legs | `bike_docas_vias_rapidas.R`, `bike_docas_lts.R`, `bike_docas_ebike.R`, `bike_docas_pasmado.R`, `bike_pasmado_pares.R`, `pasmado_desmonta.py`, `bike_pares.py` | dock-to-dock times, LTS and e-bike variants |
| 7. Reference departure and window | `janela_c1.R`, `janela_c1_minutos.R`, `ultima_partida_p3.py`, `partidas_casos.py` | C1 benchmarks of Eq. (window) |
| 8. Post-processing: choice, plausibility rules, confirmed gain, fares | `pos_processar.py` (`pontes`, then `final tarifas`), `pontes_caminhada.R`, `tarifas.py`; drivers `rodar_pos_acesso.ps1`, `rodar_pos_acx.ps1`, `pos_gigoia.ps1` | tables `rot_p3_escolhas`, `rot_p3_resumo`, `rot_p3_tarifas` |
| 9. Day-level analysis and own C3 scenario | `dia_p3.py`, `c3_cenario_proprio.py`, `opcao_so_bike.py` | `rot_p3_dia`, `c3_cenario_proprio.json` |
| 10. Robustness | `sens_matrizes.py`, `sens_casos.py`, drivers `rodar_sens_redes.ps1`, `rodar_sens_retomar.ps1`, `rodar_sens_pos.ps1`; `volta_sens_*.py`, `perfis_bss_*.py`, `veiculo_anterior_*.py`, `teto_caminhada_ganhos.py`, `rodar_lts3.ps1`, `rodar_janela_sem_exec.ps1`, `rodar_volta_sens.ps1`, `rodar_perfis_bss.ps1`, `rodar_veiculo_anterior.ps1` | `*_basico`, `*_lts3`, `*_sem_exec`, `*_teto`, `*_l5`, `rot_p3_volta_sens`, `rot_p3_perfis_bss` |
| 11. Boarding limit (5 and 6 boardings) | `rodar_e5.ps1`, `rodar_e6.ps1`, `07_comparar_embarques.py` | `*_basico_e5`, `*_basico_e6`, `embarques_comparacao.json` |
| 12. Validation against observed operation (SMTR) | `gps_calibracao/00_`–`01_`, `04_*.sql` (BigQuery), `02_comparar_gtfs.py`, `03b_gtfs_calibrado_v2.py`, `05b_gtfs_por_dia_v2.py`, `06_comparar_ganhos.py`, drivers `rodar_gps_v3.ps1`, `g2d04_refazer_pos.ps1` (earlier versions `03_`, `05_`, `rodar_gps.ps1`, `rodar_gps_v2.ps1`, `rodar_gps_dias.ps1` produce the inputs reused by v3) | networks and tables `*_g2m_*` (median of the days) and `*_g2dDD_*` (one per weekday), `06_comparacao_ganhos.json` |
| 13. Restricted areas, short trips, audits | `auditoria_*.py/.R`, `cemiterio_pe_*`, `acesso_casos.py`, `pares_proximos.py`, `ap_trilho.py` | exclusions and counts of the paper |
| 14. Ferries | `barcas_comparar.py`, `barcas_sanidade.R` | `barcas_comparacao.json` |
| 15. Observations outside the model (app motorcycles, e-bike) | `observacoes_moto_ebike.py`, `rodar_ebike.ps1`, `moto_acesso/01_pontas.py`, `02_rotas.R`, `03_resumo.py` | `observacoes_moto_ebike.json`, `moto_acesso.json` |
| 16. Cycle infrastructure on the bike legs | `rede_cicloviaria_2026-12-09/scripts/01_grafo.py` … `05_figura.py` (method in that folder's `LEIA_ME.md`) | `viagens_bike_infra.csv`, `tab*.csv` |
| 17. Spatial disparities | `disparidades_p3.py` | `disparidades_p3.json`, `disparidades_residencias.csv` |
| 18. Cases shown in the paper | `exemplos_kml_p3/01_selecionar.py`, `02_extrair.R`, `15_selecionar_fig4.py`, `exemplos_kml_p3_v9_2026-12-10_destinos/18_selecionar_fig7_v9.py`, `02_extrair_fig7_v9.R`, `19_tabela_destinos.py` | case geometries for Figs. 4 and 7 |
| 19. Freeze | `congelar_versao.py` | snapshot with SHA-256 hashes |
| 20. Gains by end of the trip where the bicycle is used | `ponta_usada_2026-12-10/disparidades_pontas_2026-12-10.py` | `disparidades_pontas_2026-12-10.json` |
| 21. Dependence on the ten campuses | `sensibilidade_destinos_2026-12-28/sensibilidade_destinos.py` | `01_`–`05_*.csv`, `resultados.json` |
| 22. Link between campuses and high-capacity stations | `ligacao_campus_alta_capacidade_2026-12-28/01_preparar.py`, `02_caminhadas.R`, `03_analisar.py` | `01_`–`05_*.csv`, `resultados.json` |
| 23. Gains of PUC-Rio by side of arrival on the metro | `ganhos_puc_por_origem_2026-12-28/ganhos_puc.py` | `00_`–`03c_*.csv`, `resultados.json` |
| 24. Analyses of the English articles, in `artigos_chamadas_2026-12-22/` | article A: `diagnosticos_v14/diagnosticos.py`, `complemento.py`, `analise_lentes/tarifas_confirmados.py`; article B: `analise_lentes/lentes_medida.py`, `tarifas_confirmados.py`, `destinos_lentes.py` | one JSON per script |

Usage of the Python scripts of stages 21 to 24 (read-only on the database): `python <script> <path of consolidado_2026-11-25>`; those of stage 24 also take the output JSON as second argument. `02_caminhadas.R` runs from the repository root, and stage 20 needs no argument.

Every stage writes to dated or named folders and tables; earlier results are not overwritten.

## 4. Figures

All figure scripts are in `artigo_jtg_2026-12-01/` and write to `figuras/`. They share `mapa_osm.py` (base map) and `basemap_osm.py`.

| File cited in the manuscript | Script |
|---|---|
| `fig0_workflow_rev3.pdf` | `fig_fluxograma_rev3.py` |
| `fig1_study_area_rev30.pdf` | `figuras_artigo.py` |
| `fig_predios_ortofoto_rev3.pdf` | `fig_predios_ortofoto.py` (downloads IPP 2024 orthophotos) |
| `fig2_selection_rule_rev7.pdf` | `figura_regra_rev7.py` |
| `fig2_selection_rule_rev8.pdf` (article A) | `figura_regra_rev8.py` |
| `fig3_gain_distribution_rev4.pdf` | `fig5_distribuicao_rev4.py` |
| `fig4_mechanisms_rev4.pdf` | `fig4_mecanismos_rev4.py` |
| `fig7_case_{a,b,c,d}_overlay_rev14.pdf` | `exemplos_kml_p3_v9_2026-12-10_destinos/20_arestas_r5_fig7.R`, `basemap/mar_osm.py`, then `figura_casos_sobrepostos_rev14.py` |
| `fig_map_{a,b,c,d}.pdf` (article A) | `artigos_chamadas_2026-12-22/figuras_scripts/fig_mapas_municipio.py`, on the four files above |
| `fig_workflow_multra.pdf` (article A) | `artigos_chamadas_2026-12-22/figuras_scripts/fig_workflow_multra.py` |
| `fig_lenses.pdf` (article B) | `artigos_chamadas_2026-12-22/figuras_scripts/fig_lenses.py` |
| `fig5_robustness_rev5.pdf` | `figura_robustez_rev5.py` |
| `fig8_rede_cicloviaria_rev1.pdf` | `figura_rede_cicloviaria.py` |
| `fig6_disparities_rev12.pdf` | `figura_disparidades_rev12.py` |
| `fig7_income_commitment_rev4.pdf` | `figuras_artigo.py` |
| `fig8_docks_rev3.pdf` | `docas_utilidade.py`, then `fig_docas_rev3.py` |

## 5. From paper symbols to database columns

Table `rot_p3_resumo` has one row per pair (`origem_res`, `campus`, `sentido`).

| Paper | Column | Code reference |
|---|---|---|
| $T_1$, $T_2$ | `porta_s_c1`, `porta_s_c2` | `pos_processar.py`, function `escolher` |
| $n$ | `rides_c1`, `rides_c2` | same |
| $W$ | `caminhada_s_c1`, `caminhada_s_c2` | same |
| $GC$, Eq. (gc) | `cg_c1`, `cg_c2` | `escolher`: `cg = porta_s + lam*60*rides + (wp-1)*caminhada_s (+ tarifa)` |
| $\lambda$, $w$ | `lambda_emb`, `peso_pe` | reference 5 and 1; variants in `VARS`, `VARS_ROB` |
| $\Delta_p$ and gain at the fixed departure | `ganho_s`, `ganho` | `ganho = (ganho_s > 60) & ~atraso_c2` |
| $T_1^{\mathrm{fast}}$ | `porta_c1_rapido` | frontier of the six rounds |
| $T_1^{\mathrm{win}}(\mu)$ | `porta_eq_janela_mu00/06/10`, `porta_janela_c1` | `janela_c1.R`, `pos_processar.py` |
| $\bar T_1$ | `porta_c1_melhor` | `fmin(porta_s_c1, porta_c1_rapido, porta_eq_janela)` |
| $G_p$, $c_p$ | `ganho_janela_s`, `ganho_confirmado` | `ganho_confirmado = ganho & (ganho_janela_s > 60)` |
| robust gain | `ganho_confirmado_robusto` | all variants of `VARS_ROB` |
| fragile gain | `ganho_fragil`, `saidas_com_ganho_volta`; conservative count `ganho_confirmado_conservador` | return trip, five departures |
| fares $F$ | `reais_c1`, `reais_c2` in `rot_p3_tarifas` (plan and regime in `plano_bike`, `cen_tp`) | `tarifas.py`; value of time `renda/176/3600 × fator_vot` |
| share of income $S_p$ | not stored; computed in `pos_processar.py` as `22 * reais / renda`, summarised in `auditoria_tarifas_p3.json` (`comprometimento_mediano_c1`, `comprometimento_mediano_c2_mensal`) | income figure |
| population weight $\omega_o$ | `peso_celula × pop_estimada` in `amostra_cenarios_cnefe_2026-11-25.csv` | `disparidades_p3.py` |
| Concentration Index | `CI_frac_pares_com_ganho`, `CI_ganho_medio` in `disparidades_p3.json` | `ci()` in `disparidades_p3.py` |

Value of time and fares: the generalised cost with fares uses λ = 2 min (the fare already penalises each boarding); the time-only analysis uses λ = 5 min. Fares are fixed by regime (BU, INTEG, SEM_BU), with the social fare of the commuter rail (R$ 5.00); bike-share is AVULSO R$ 7.90, MENSAL R$ 43.90 and ANUAL R$ 23.49 per month, divided by 22 days and the bike legs of the day.

## 6. Constraints of the model and where they live

`PREMISSAS_MODELO.md` has the full table (justification and effect of each assumption). Implementation:

| Constraint | Implemented in |
|---|---|
| 20 min of walking per leg, no cap on the sum (30 min cap as sensitivity) | `simular.R`, `pos_processar.py`, `teto_caminhada_ganhos.py` |
| no re-boarding of the same line | `simular.R`, `pos_processar.py` |
| short boardings (< 3 min) compete with walking on GC | `pontes_caminhada.R`, `pos_processar.py` |
| C2 through extra boardings only to reach a dock is discarded; dominated C2 flagged | `escolher` (`desvio`, `dominado`) |
| confirmed gain against three C1 benchmarks | `pos_processar.py` |
| fast roads closed to bikes (motorway, trunk, limit ≥ 70 km/h), LTS 4 reference | `vias_rapidas_regra.py`, `bike_docas_vias_rapidas.R`, `bike_docas_lts.R` |
| restricted access on foot and by bike (private, military, cemeteries, closed parks) | `acesso_regra.py`, `parques_cercados.py`, `java_osm/RestringirAcesso.java` |
| pairs within 20 min walk excluded | `pares_proximos.py` |
| interchange connectors (27) | `03_conectores_complexos.R`, `04_aplicar_conectores.py` |

`ESPECIFICACAO_P3.md` gives the reasoning for each item, with the cases that triggered it.

## 7. Checking the headline numbers

With the results database at hand (read-only):

```python
import sqlite3, statistics
db = sqlite3.connect("file:rio_consolidado.sqlite?mode=ro", uri=True)
q = lambda s: db.execute(s).fetchall()
q("select count(*) from rot_p3_resumo")                        # 12072 pairs
q("select count(porta_s_c2) from rot_p3_resumo")               # 8004 pairs with a C2
q("select sum(ganho) from rot_p3_resumo")                      # 2303 gains at the fixed departure
q("select sum(ganho_confirmado) from rot_p3_resumo")           # 1710 confirmed gains
q("select sentido, sum(ganho_confirmado) from rot_p3_resumo group by 1")  # ida 740, volta 970
q("select count(*) from rot_p3_resumo where ganho_confirmado=1 and ganho_janela_s>=300")  # 542
q("select count(*) from rot_p3_resumo where ganho_confirmado=1 and ganho_janela_s>=600")  # 71
statistics.median(r[0] for r in q("select ganho_janela_s from rot_p3_resumo where ganho_confirmado=1")) / 60  # 3.275 min
```

These queries were run on 10/12/2026 and returned the values in the comments. The same queries on the tables with a suffix (`rot_p3_resumo_basico`, `_lts3`, `_sem_exec`, `_teto`, `_g2m_com_exec_basico`, `_basico_e5`, …) give the robustness and validation results.

Other numbers: income share in `roteamento_p3/auditoria_tarifas_p3.json` (entries `BU|R1`, `BU|R2`, `BU|R3`); spatial indicators in `roteamento_p3/disparidades_p3.json`; C3 in `c3_cenario_proprio.json`; SMTR validation in `gps_calibracao/06_comparacao_ganhos.json`; walking and boardings of C1 and C2, value of time, price per ride and stability of the gains over the nine observed days in `artigos_chamadas_2026-12-22/diagnosticos_v14/*.json`; boarding limit in `embarques_comparacao.json`; cycle infrastructure in `rede_cicloviaria_2026-12-09/tab*.csv`.

## 8. Pending

- Release of the aggregated tables with SHA-256 hashes, so that readers can run section 7 without rebuilding the networks.
- A new frozen snapshot with `roteamento_p3/congelar_versao.py` for the submitted version.
- Confirm the licences of the inputs before publishing any derived data (OSM is ODbL; check GTFS, FABDEM and the bike-share station list).
