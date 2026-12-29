# Ligação campus – transporte de alta capacidade (28/12/2026)

Esta análise testa a hipótese de que D2 e D5 se destacam porque a outra doca do trecho de bicicleta fica junto ao metrô.

É só de leitura: nenhum resultado, rede ou tabela do banco foi alterado. O único cálculo novo são caminhadas pela rede de referência (R5, `rede_p3s_ac_com_exec`, 4,8 km/h, relevo Tobler), feitas com uma consulta só de caminhada, sem roteamento de transporte.

## Como rodar

Na raiz do projeto, nesta ordem:

1. `python 01_preparar.py <consolidado>`: gera `estacoes.csv`, `docas.csv` e `campi.csv`.
2. `Rscript 02_caminhadas.R`: gera `caminhada_campus_estacao.csv` e `mais_proximas.csv`.
3. `python 03_analisar.py <consolidado>`: gera as tabelas `01_…` a `05_…` e `resultados.json`.

## Conferência

Reproduzi os números do artigo: 1.710 ganhos, 1.885 trechos de bicicleta (1.260 na ponta do destino), 73,1% dos ganhos com a doca do lado do transporte público a até 300 m de uma estação e 24,9% das docas nessa situação.

## Definições

- **300 m:** distância em linha reta (EPSG 31983) até a estação mais próxima, como no artigo.
- **Modo ligado à bicicleta:** a linha de C2 imediatamente antes ou depois do trecho de bicicleta da ponta do destino.
- **Tempo de bicicleta:** vem de `bike_docas.csv`.
- **Distância entre docas:** em linha reta.
- **Caminhada de C1 na comparação de D2 e D5:** caminhada pela rede da estação mais próxima da doca do lado do transporte público até o campus.
