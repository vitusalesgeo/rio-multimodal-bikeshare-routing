# Rio multimodal bikeshare routing

Código e documentação do artigo *Ganhos porta a porta da bicicleta compartilhada como primeira e última milha do transporte público* (Rio de Janeiro; manuscrito para o *Journal of Transport Geography*). O estudo compara, para 702 residências e dez prédios de ensino, a melhor viagem só com transporte público (C1) com a melhor viagem que usa a bicicleta compartilhada para chegar ou sair do transporte público (C2), com roteamento porta a porta no R5 (r5r).

Dois artigos em inglês partem dos mesmos resultados, com perguntas distintas: um sobre o método, a origem dos ganhos, a robustez e o preço; outro sobre como as escolhas de medida mudam a leitura da desigualdade. Os scripts próprios deles ficam em `artigos_chamadas_2026-12-22/`.

O repositório guarda só o essencial para reproduzir os números e as figuras dos artigos: o código, a documentação, as referências e a tabela de tarifas. O texto do manuscrito entra depois da publicação. Os dados ficam fora (ver abaixo).

## Por onde começar

Tudo fica em `outputs/rio_proposta/consolidado_2026-11-25/`, caminho citado no artigo:

| Arquivo | Conteúdo |
|---|---|
| `REPRODUCIBILITY.md` | guia de reprodução (em inglês): insumos, ordem dos scripts, figura → script, símbolo → coluna do banco e consultas que reproduzem os números principais |
| `PREMISSAS_MODELO.md` | tabela completa de premissas do modelo, com justificativa e efeito |
| `ESPECIFICACAO_P3.md` | especificação da rodada de roteamento P3 e o porquê de cada regra |
| `LEIA_ME.md`, `CASOS_ARTIGO.md` | histórico da consolidação e casos citados no texto |
| `artigo_jtg_2026-12-01/` | `refs.bib` e os scripts das figuras |
| `artigos_chamadas_2026-12-22/` | análises e figuras próprias dos dois artigos em inglês |
| `scripts/` | amostra (universo H3, estratos, CNEFE) e relevo (FABDEM) |
| `roteamento_p3/` | redes, regras de acesso, roteamento, pós-processamento, tarifas, robustez |
| `roteamento_p3/gps_calibracao/` | validação com as viagens realizadas da SMTR |
| `roteamento_p3/rede_cicloviaria_2026-12-09/` | infraestrutura cicloviária nos trechos de bicicleta |
| `roteamento_p3/sensibilidade_destinos_2026-12-28/` | dependência dos resultados em relação aos dez campi |
| `roteamento_p3/ligacao_campus_alta_capacidade_2026-12-28/` | distância entre os campi e as estações de alta capacidade |
| `roteamento_p3/ganhos_puc_por_origem_2026-12-28/` | ganhos da PUC-Rio pelo lado de onde se chega de metrô |
| `roteamento_p3/moto_acesso/` | observação sobre moto por aplicativo (fora dos cenários) |

## Como reproduzir

1. **Software**: R 4.5.1 com r5r 2.4.0 (R5 7.5.1), Java 21 e Python 3.12 (pandas, numpy, geopandas, shapely, matplotlib, pyproj). Os drivers `rodar_*.ps1` são PowerShell.
   - Nenhum script depende de caminho da máquina dos autores. Os drivers `.ps1` e os scripts Python acham a raiz do repositório pela própria localização; para usar outra raiz, defina `RIO_ROOT`. Os scripts R usam caminhos relativos e devem rodar com a raiz do repositório como diretório de trabalho, como fazem os drivers.
   - `Rscript`: os drivers usam `RSCRIPT`, se definida; senão, o `Rscript` do PATH; senão, a instalação padrão do R 4.5.1 no Windows.
   - Bibliotecas R: se existir a pasta `r_lib/` na raiz (ou a pasta indicada em `R_LIBS_P3`), ela vem antes das demais. Os autores usaram sf 1.1.2, rJava 1.0.18, data.table 1.18.6.1 e r5r 2.4.0.
2. **Insumos** (públicos, baixar e colocar nas pastas indicadas no `REPRODUCIBILITY.md`, seção 2):
   - OpenStreetMap do Rio de Janeiro, novembro de 2026 (`rio.osm.pbf`);
   - GTFS integrado da cidade para quinta-feira, 12/11/2026;
   - FABDEM (tiles que cobrem o município);
   - Censo 2022 do IBGE (setores e CNEFE) e malhas municipais e estaduais do IBGE (`RJ_Municipios_2022`, `RJ_Municipios_2024`, `BR_UF_2022`), em `outputs/rio_proposta/consolidado_2026-11-25/dados_brutos/ibge/`;
   - lista de estações da bicicleta compartilhada (Tembici) em 12/11/2026;
   - viagens válidas da SMTR (BigQuery público `rj-smtr`), pelas consultas `gps_calibracao/*.sql`.
3. **Ordem**: amostra (`scripts/01`–`11`), redes (`roteamento_p3/01`–`09` e regras de acesso), roteamento (`preparar.R`, `simular.R` pelos drivers), pós-processamento (`pos_processar.py`), análises e figuras. A tabela da seção 3 do `REPRODUCIBILITY.md` dá a sequência completa.
4. **Conferência**: as consultas da seção 7 do `REPRODUCIBILITY.md` devolvem os números do texto (12.072 pares, 1.710 ganhos confirmados, mediana de 3,3 min).

## O que não está no repositório

- Banco de resultados `rio_consolidado.sqlite` (2,3 GB), redes do R5, GTFS processados, lotes de roteamento, CSV/JSON intermediários e figuras: são grandes e podem ser recriados a partir dos insumos. Uma cópia congelada com *hashes* é mantida pelos autores.
- Rodadas anteriores (P1, P2), rascunhos de figuras e scripts exploratórios.
- Dados de terceiros sob licença restrita.
- Material de outros produtos do grupo (RDT 2026) e notas de trabalho, que não fazem parte do artigo.

## Licença

Código sob licença MIT (arquivo `LICENSE`). Os insumos de terceiros seguem as licenças das fontes (OpenStreetMap: ODbL).
