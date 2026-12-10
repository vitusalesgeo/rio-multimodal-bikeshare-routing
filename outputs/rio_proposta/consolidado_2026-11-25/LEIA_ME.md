# Banco consolidado — 25/11/2026

Base nova e enxuta para redefinir origens e destinos antes de um novo roteamento. Não contém resultados de roteamento; as rodadas anteriores ficam onde estão e aparecem só em `catalogo_fontes` (caminho, tamanho, SHA-256). A rodada `universo_v2/rio_roteamento_1200x10.sqlite` é a referência vigente.

## Conteúdo

`rio_consolidado.sqlite`
- `universo_h3`: 36.161 células H3 r10 habitadas, com população e densidade, I01 legado (só ônibus/BRT), distância caminhável à doca pela rede e faixa (`ate_600`, `600_1500`, `acima_1500`, `sem_caminho_no_grafo`), renda média do responsável, moradores do Censo, população de 15–19 e 20–24 anos, bairro IBGE predominante e o vínculo com o painel da v2 (`id_v2`, `painel_v2`).
- `setores_censo_2022`: os 13.782 setores do município com renda e faixas etárias.
- `destinos` e `destinos_acesso`: os 10 prédios e seus acessos internos, copiados da v2.
- `estacoes_bss`: as 402 docas do cadastro usado nas rodadas.
- `catalogo_fontes` e `metadados`.

`rio_consolidado.gpkg` contém as mesmas camadas para o QGIS, em EPSG:31983.

## Método de alocação do Censo

Cada setor é repartido igualmente entre seus endereços residenciais do CNEFE 2022, que são os mesmos que distribuíram a população da grade. A renda da célula é a média de V06004 ponderada pelos responsáveis alocados. 199 endereços ficaram fora dos setores, 414 setores não têm renda divulgada e 312 células ficaram sem renda.

## Acréscimos de 25/11, aditivos

- `raca_setor` e `raca_h3`: cor ou raça das pessoas no Censo 2022 (V01317 a V01321), com `pct_preta_parda` e `pct_branca`. A fonte é `dados_brutos/ibge/Agregados_por_setores_cor_ou_raca_BR.zip`, baixada do FTP do IBGE em 25/11/2026. 4.918 setores têm alguma categoria sob sigilo ("X"), tratada como ausente.
- `i01_h3_integrado` (script `02_i01_integrado.R`): I01 calculado com o GTFS integrado da quinta-feira 12/11/2026 (507 linhas e 52.263 partidas). Inclui o I01 só de média e alta capacidade (BRT=702, metrô, trem e VLT) e a caminhada mínima até uma estação desses modos. A matriz de caminhada está em `i01_integrado/tempos_h3_linha_integrado.csv.gz`. Ela é reaproveitada se o script rodar de novo.
- Vista `universo`: junta `universo_h3`, raça e I01 integrado.

## Amostra de origens 2026-11-25 (script `04_amostra_estratificada.py`)

- Desenho aprovado: 27 estratos explícitos, formados por renda (tercis, com cortes em R$ 2.122,53 e R$ 3.431,20), caminhada até uma estação de BRT, metrô, trem ou VLT (até 10, de 10 a 20 e acima de 20 min) e distância à doca pela rede (até 600, de 600 a 1.500 e acima de 1.500 m).
- O percentual de pretos e pardos entra como estratificação implícita, em quartis dentro de cada estrato. A escolha das células usa dispersão espacial determinística.
- São elegíveis as células com população estimada de pelo menos 20 e com renda, raça, estação a até 120 min e doca alcançável no grafo: 29.949 de 36.161.
- Foram selecionadas 1.062 origens, 40 por estrato. Dois estratos menores entraram inteiros: R1, de 10 a 20 min, doca até 600 m (36 células) e R1, acima de 20 min, doca até 600 m (26 células).
- O resultado está nas tabelas `amostra_origens` (com `peso_celula`) e `amostra_estratos`, na vista `pares_planejados_amostra` (1.062 × 10 × 2 = 21.240 pares direcionais), na camada `amostra_origens` do GeoPackage e no CSV `amostra_origens_2026-11-25.csv`. A auditoria está em `auditoria_amostra_2026-11-25.json`.

## Amostra por cenário (script `06_amostra_cenarios.py`), base para o roteamento

- E1, first mile: doca a até 600 m da origem. Entram todas as 342 origens dessa faixa, roteadas para os 10 prédios.
- E2, transição: doca entre 600 e 1.500 m. Entram as 20 primeiras de cada estrato, 180 no total, roteadas para os 10 prédios.
- E3, last mile: doca a mais de 1.500 m. Entram as 20 primeiras de cada estrato, 180 no total, roteadas só para os prédios com doca a pé (P03, P05, P07, P09 e P13).
- O C1 é roteado em todos os 12.240 pares direcionais. O C2 só nos 11.190 viáveis: doca a até 800 m (10 min) da retirada ou a até 1.200 m (15 min) depois da devolução, em qualquer das pontas, conforme o sentido.
- As docas do Parque Madureira (232 e 233) foram mantidas. A marca `doca_ilha` identifica as 45 origens que dependem delas, todas do E2.
- Os resultados estão nas tabelas `amostra_cenarios`, `pares_cenarios` e `destinos_docas_pe`, na camada `amostra_cenarios` do GeoPackage, nos CSVs, em `auditoria_amostra_cenarios_2026-11-25.json` e no mapa `mapas/amostra_cenarios_2026-11-25.png`.

## Roteamento P1 (pasta `roteamento_p1/`, 25/11/2026)

- Parâmetros: oferta programada de 12/11/2026 na rede integrada existente (sem reconstrução), ida com a última partida do C1 que chega até 08h (07h quando não há referência) e volta às 16h40. Deslocamento 0, perfil de doca 30+30 s e disponibilidade presumida. O roteador e a triagem do C2 são os mesmos da v2 (`CaminhosExpansao`).
- Ordem de execução: `preparar.R` (caminhadas e referências; 3 threads, porque 7 esgotaram a memória), `simular.R --threads=4` (157 lotes em cerca de 20 min) e `consolidar.py`.
- Resultados no banco: `rot_p1_comparacoes` (12.240 pares direcionais) e `rot_p1_acessibilidade` (prédios alcançáveis em 60, 90 e 120 min, em C1 e no efetivo). A auditoria está em `roteamento_p1/auditoria_rot_p1.json`.
- Outros deslocamentos e perfis: `simular.R --deslocamentos=-10,0,10 --perfis=BSS_30_30,BSS_60_60,BSS_120_30`. Os lotes são gravados com o nome do perfil e reaproveitados quando já existem.

## Caminhada + bike compartilhada sem TP (`roteamento_p1/bss_direto/`)

- Matriz doca → doca de bicicleta até 45 min (`01_matriz_docas.R`). A alternativa direta é composta por `02_bss_direto.py` com as caminhadas da P1, até 10 min para chegar à retirada e até 15 min depois da devolução, 30 s por operação e pedal de no mínimo 5 min. Os tetos de pedal testados são 15, 30 e 45 min.
- O resultado está na tabela `rot_p1_bss_direto`, com tempo, docas e classe contra o melhor entre C1, C2 e caminhada direta, além do ganho de horário de saída na ida. A auditoria está em `bss_direto/auditoria_bss_direto.json`.

## Origens no domicílio CNEFE e passada 2 (`scripts/08_origens_domicilio_cnefe.py`, `roteamento_p2/`)

- Cada origem passa a ser o endereço residencial do CNEFE 2022 que funciona como medoide ponderado pela população da célula, e não mais o centro do hexágono. Os pontos estão na tabela `amostra_cenarios_pontos`, na camada `amostra_origens_cnefe` e em `amostra_cenarios_cnefe_2026-11-25.csv`. O deslocamento mediano em relação ao centro do hexágono é de 33 m (máximo de 78 m).
- A P2 repete a P1 com esses pontos e tenta o C2 em todos os pares. A viabilidade a pé é recalculada na consolidação. A P2 também inclui a grade de partidas da ida, o refino de 1 min da última partida do C2 (`casos_refino.py`), a volta com ±10 min e os perfis 60/60 e 120/30. Tudo é encadeado por `rodar_p2.ps1`.
- A rodada de perfis da P1 foi interrompida em 25/11, porque usava os centros dos hexágonos. Os lotes parciais ficam em `roteamento_p1/lotes_perfis/`.

## Pendências

- Área de Planejamento: falta a tabela que relaciona bairro e AP.
- Roteamento da amostra nova: ainda não foi executado.

## Reprodução

Na raiz do projeto: `python outputs/rio_proposta/consolidado_2026-11-25/scripts/01_construir_universo.py`. O script não sobrescreve um banco que já exista. Os números de auditoria estão em `auditoria_universo.json`.
