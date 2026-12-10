# Rede cicloviária nos trechos de bicicleta compartilhada (C2 e C3) — 09/12/2026

Pergunta (victor, 09/12): que % das viagens de bicicleta passa por rede cicloviária, para saber quais oferecem mais segurança.

Nada foi sobrescrito. Tudo é novo nesta pasta (`roteamento_p3/rede_cicloviaria_2026-12-09/`). O banco só foi lido (modo ro), e o processamento rodou na nuvem para não disputar CPU com a fila GPS do PC.

## Método

1. **Trechos analisados.** Os pares de docas (retirada → devolução) de todos os C2 válidos de `rot_p3_resumo` (8.004 viagens; slots ret1/dev1 e ret2/dev2) e do C3 de `rot_p3_opcao_c` (1.039 viagens). São 1.552 trechos doca→doca únicos (`entrada_c2_resumo.csv`, `entrada_c3_opcao_c.csv`).
2. **Geometria.** O modelo (r5r) guarda só o tempo de pedal desses pares, não o traçado. Por isso cada trecho foi re-roteado no **mesmo `rio.osm.pbf` da rede vigente** (`rede_p3s_ac_com_exec`, já com as regras de acesso), com as mesmas regras:
   - velocidade de 12 km/h, com fator de Tobler pela declividade (MDT FABDEM da rede);
   - vias expressas proibidas (`vias_rapidas_regra.csv`), mas a bike pode ser empurrada a pé (3,6 km/h) onde há passagem de pedestre, como no Δ do modelo;
   - respeito a contramão, a `access` e a `bicycle=no`.

   A rota é a de menor tempo, como no r5r.
3. **Validação contra o pedal do modelo.** Nos 1.552 trechos, a correlação é r = 0,93, a razão mediana é 1,05, 69% ficam a ±2 min e 81% a ±3 min. O snap mediano das docas é de 12 m. A tabela `tab4` repete tudo só com as viagens cujos trechos concordam a ±3 min, e as conclusões não mudam.
4. **Infraestrutura (fonte pública: OpenStreetMap, ODbL; o mesmo extrato do modelo).**
   - **ciclovia**: `highway=cycleway`, ou `cycleway*=track`;
   - **passeio compartilhado**: `path/footway/pedestrian` com `bicycle=designated`;
   - **ciclofaixa**: `cycleway*=lane`;
   - **ciclorrota/faixa compartilhada**: `cycleway*=shared_lane/share_busway`;
   - o resto conta como **sem infraestrutura**.

   A malha cicloviária oficial da prefeitura (pgeo3.rio.rj.gov.br, `Rede_Cicloviaria/MapServer`) existe, mas o host está bloqueado na rede desta sessão. Fica como checagem cruzada pendente.
5. **Medidas complementares.**
   - % em LTS 1–2, a partir de `arestas_lts.rds` (máximo por via, conservador);
   - % "em infraestrutura ou com infraestrutura paralela a ≤ 15 m", que cobre o caso em que o roteador usa a pista ao lado da ciclovia.
6. **Sensibilidade "rota protegida".** Os trechos foram re-roteados com o custo dos arcos sem infraestrutura multiplicado por 1,5 e por 2,0. A tabela mede quanto sobe a % em infraestrutura, o tempo extra de pedal e se o ganho sobre C1 resiste (aproximação aditiva, com o critério de > 60 s).

## Resultados principais (`tab1`, `tab2`, `tab5`)

| Conjunto | Viagens | % distância em infraestrutura | Só ciclovia | Viagens com 0% | Viagens com ≥ 50% |
|---|---|---|---|---|---|
| C2 válidas | 8.004 | 15,7 | 11,1 | 33,9% | 5,7% |
| C2 ganho confirmado | 1.710 | 18,4 | 15,6 | 17,0% | 2,6% |
| C3 existe | 1.039 | 15,3 | 9,6 | 35,0% | 6,4% |
| C3 ganho | 194 | 15,0 | 8,8 | 37,6% | 8,2% |

- Só cerca de 1/6 da distância pedalada está em infraestrutura cicloviária, e quase toda ela é ciclovia. Ciclofaixa e ciclorrota somam cerca de 3%. Contando a infraestrutura paralela a ≤ 15 m, o valor sobe para cerca de 22–26%.
- **C2 com ganho, por estrato.**
  - Por renda: o valor é praticamente igual (R1 17,5%, R2 19,2%, R3 18,2%).
  - Por AP: o maior valor é da AP3 (29%, quase tudo ciclovia) e o menor da AP1 (14%, com 31% das viagens sem nenhum trecho protegido).
  - Por grupo: E2 e E3 (22–23%) ficam acima de E1 (16%; 27% das viagens de E1 sem infraestrutura).
- **C3 com ganho.** Aqui aparece uma desigualdade clara. Na renda R3, 25% da distância é protegida e 18% das viagens têm ≥ 50% em infraestrutura. Em R1 e R2 são só 8–10% da distância, e 45–53% das viagens não têm nenhum trecho protegido. O n é pequeno (56/62/76).
- **Em todas as C2 válidas.** R3 tem 19% da distância em infraestrutura, contra 13–14% em R1 e R2. Há 28% de viagens sem infraestrutura em R3, contra 35–39% em R1 e R2.
- **Rota protegida (×1,5).** A % em infraestrutura dos C2 com ganho quase dobra, de 18% para 32%, com 2,9 s extra de pedal na mediana (p90: 8,5 s), e 98% dos ganhos resistem. Com ×2,0, sobe para 42%, mas só 81% dos ganhos resistem. No C3 com ganho, ×1,5 leva a 35% em infraestrutura, e 85% dos ganhos resistem.

## Arquivos

- `viagens_bike_infra.csv`: uma linha por viagem (C2/C3), com metros e segundos por tipo de infraestrutura, LTS, infraestrutura paralela, subida, estratos e a flag de concordância com o modelo.
- `trechos_pen1.0.csv` / `.gpkg` (EPSG:31983): trechos doca→doca com as medidas e a geometria. `trechos_pen1.5.csv` e `trechos_pen2.0.csv` são as rotas protegidas.
- `tab1_resumo_conjuntos.csv`, `tab2_por_estrato.csv` (renda, AP, E, sentido, faixa_tp, papel da bike), `tab3_c2ganho_E_x_renda.csv`, `tab4_sens_concorda_modelo.csv`, `tab5_sens_rota_protegida.csv`, `auditoria_rede_cicloviaria.json`.
- `fig_rede_cicloviaria_trechos_bike.png`.
- `scripts/01_grafo.py` … `05_figura.py`: rodam com Python, `geopandas`, `osmium`, `rasterio`, `scipy` e `pyreadr`.

## Proposta para o artigo (não editei o main_pt.tex)

- **Método, 1 parágrafo em "Bicicleta compartilhada"**: "exposição à infraestrutura cicloviária", com as classes OSM, a métrica (% da distância e do tempo pedalados) e a validação (r = 0,93).
- **Resultados, subseção curta "Segurança dos trechos de bicicleta"**: a tabela 1 acima (4 conjuntos) e os painéis (a) e (b) da figura, ou só (b) se faltar espaço. Mensagem: o ganho de tempo vem quase sempre por vias sem proteção (~82% da distância). A rota protegida (×1,5) quase dobra a proteção a custo de segundos e mantém 98% dos ganhos.
- **Disparidades**: uma frase com o resultado do C3 por renda (R3 bem mais protegido) e com AP1 versus AP3. Para o C2 com ganho, a renda não diferencia.
- **Limitações**: a infraestrutura vem do OSM, com cobertura e qualidade de tags variáveis. A checagem cruzada com a malha oficial da prefeitura está pendente. O roteador minimiza tempo e não escolhe infraestrutura, então os números são um limite inferior da exposição possível.
