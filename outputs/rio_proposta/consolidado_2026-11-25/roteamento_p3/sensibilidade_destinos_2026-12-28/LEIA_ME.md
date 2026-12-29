# Sensibilidade ao conjunto de destinos (28/12/2026)

Análise somente de leitura sobre `rio_consolidado.sqlite` (`rot_p3_resumo`) e `amostra_cenarios_cnefe_2026-11-25.csv`. Nenhum dado nem roteamento foi alterado.

Objetivo: verificar quanto os resultados principais dependem dos dez campi escolhidos (Seção 3.3 do artigo).

Uso: `python sensibilidade_destinos.py <pasta consolidado_2026-11-25>`. A execução leva cerca de 6 s.

## Definições

As definições são as mesmas do artigo e de `lentes_medida.py`:

- **Peso da residência:** ω = peso_celula × pop_estimada.
- **Universo completo:** os pares elegíveis mais 10 pares sem ganho por residência de E3, que correspondem aos cinco destinos sem doca nos dois sentidos.
- **Índice de Concentração:** calculado pela renda do setor.
- **Mecanismos:** seguem `ap_trilho.py`. Trilho = C2 usa trem, metrô ou VLT e C1 não usa. Menos ônibus = C1 tem mais embarques em ônibus que C2. Mesmas linhas = `routes_c1 == routes_c2`.

## Conferência

Todos os valores do artigo foram reproduzidos:

| Indicador | Valor reproduzido |
|---|---|
| Ganhos confirmados | 1.710 |
| Pares no universo completo | 13.872 |
| Pares elegíveis | 12.072 |
| Parcela com ganho, universo completo | 12,3% |
| Parcela com ganho, pares elegíveis | 14,2% |
| Ganho mediano | 3,3 min |
| Parcelas ponderadas R1 / R2 / R3 | 7,8% / 11,2% / 12,9% |
| Índice de Concentração | 0,113 |
| Mecanismos (menos ônibus / trilho / mesmas linhas) | 803 / 204 / 487 |

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `01_por_destino.csv` | Indicadores de cada destino |
| `02_retiradas.csv` | Retirando um destino por vez; retirando D2 e D5; só com doca; só sem doca |
| `03_subconjuntos.csv` | Os 637 subconjuntos de 5 a 9 destinos |
| `04_subconjuntos_resumo.csv` | Mínimo, P10, mediana, P90 e máximo por tamanho de subconjunto |
| `05_bootstrap.csv` | IC 95% com 1.000 reamostras de residências dentro dos 27 estratos (semente 20261228) |
| `resultados.json` | Conferência e valores de referência |
