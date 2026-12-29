# Ganhos da PUC-Rio (D5 = P07) por origem — 28/12/2026

Análise só de leitura: nada foi roteado de novo, e o artigo e as saídas existentes não foram alterados.
A pergunta é se a futura estação Gávea (Linha 4, ligada só a São Conrado) reduziria parte desses ganhos.

**Como rodar** (cerca de 25 s):

```
python ganhos_puc.py <pasta consolidado_2026-11-25>
```

**De onde vêm os dados**
- Ganhos: os 1.710 com `ganho_confirmado = 1` (mu = 0,6), em `rot_p3_resumo` (`rio_consolidado.sqlite`, aberto só para leitura).
- Estações de embarque e desembarque do caminho C2 escolhido: colunas `boards` e `alights` dos `lotes_*/pareto_*.csv` das redes com_exec, ac, acv e jb. O caminho é casado pela residência, sentido, linhas, docas e partida, e foi encontrado em 715 dos 716 ganhos.
- Área de Planejamento: cruzamento espacial com `basemap/areas_planejamento_rio.gpkg`. Bairro: `NM_BAIRRO` da amostra.
- O grupo «AP4 Barra…\*» inclui também Camorim e as Vargens, como na RA da Barra.

**Conferência**
- D5 tem 716 ganhos, ou 41,9% dos 1.710.
- Esses 716 são 51,7% dos 1.386 pares de D5: 1.404 menos 18, porque 9 residências ficam próximas demais e saem nos dois sentidos.
- D5 tem doca, por isso o universo completo é igual aos pares roteados.

**Saídas**
- `00_D5_ganhos_detalhe.csv`: um ganho por linha, com a estação ligada à bicicleta e a outra ponta da viagem de metrô.
- `01_D5_por_origem_sentido.csv`: ganhos, pares e porcentagem com ganho, por grupo de origem e sentido.
- `02_D5_estacao_ligada_bike_destino.csv`: parada ou estação onde o trecho de bicicleta da ponta do destino se liga ao transporte público.
- `03_D5_antero_lado.csv`: para os ganhos com ligação no metrô Antero de Quental, o lado de onde o passageiro chega pelo metrô. O lado é dado pela outra ponta da viagem de metrô: na ida, a estação de embarque; na volta, a de desembarque. Oeste é Jardim Oceânico ou São Conrado. Inclui o ganho mediano.
- `03b_D5_antero_estacao_outra_ponta.csv`: a mesma separação, estação por estação.
- `03c_D5_antero_lado_por_origem.csv`: a mesma separação por origem e sentido.
- `resultados.json`: resumo dos números principais.
