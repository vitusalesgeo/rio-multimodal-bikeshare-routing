# Premissas do modelo: justificativa e efeito

Versão 1, de 10/12/2026. Esta é a tabela completa de premissas do artigo JTG (`artigo_jtg_2026-12-01/main_pt.tex`, a partir da versão v29). O artigo traz só as premissas que mais pesam nos 1.710 ganhos confirmados (Seção "Premissas do modelo") e remete a este documento para as demais.

As contagens referem-se ao banco final, `rio_consolidado.sqlite`. As referências usam autor e ano, como no `refs.bib` do artigo.

## No artigo (as que mais pesam nos resultados)

| Premissa | Justificativa | Efeito |
|---|---|---|
| Caminhada limitada a 20 min por trecho (10 e 15 min como sensibilidade); sem teto para a soma dos trechos | Os estudos de caminhada até o transporte público medem o acesso e a saída separadamente, sem teto para a soma (El-Geneidy et al., 2014; Taylor e Somenahalli, 2024). No custo generalizado, o minuto a pé vale em média 1,68 (Wardman, 2004) e 1,65 (Abrantes e Wardman, 2011) minuto no veículo, abaixo da convenção de 2; nos estudos de preferência revelada, 1,84 (Abrantes e Wardman, 2011) | Um teto de 30 min para a soma dos trechos acrescentaria 91 ganhos confirmados (1.801 em vez de 1.710, 5,3% a mais) |
| Embarques de menos de 3 min competem com a caminhada no custo generalizado | Um roteador que minimiza tempo aceita embarques de menos de um minuto que um passageiro trocaria pela caminhada. Sem a regra, 19% dos C1 e 13% dos C2 elegíveis teriam primeiro ou último embarque de menos de 3 min | Penalidade por embarque λ = 5 min na referência; 2, 8 e 15 min como sensibilidade; verificação de "pontes" independente do limite de caminhada |
| Penalidade por embarque e peso da caminhada na escolha do caminho | Pares quase empatados, em que uma caminhada um pouco maior dá uma viagem melhor | λ ∈ {2, 5, 8, 15} e w ∈ {1; 1,5; 2}; 1.580 dos ganhos confirmados (92%) se mantêm em todas as variantes |
| Ganho confirmado contra o C1 mais exigente | Um ganho medido contra uma única partida de C1 pode refletir a grade horária de C1, e não a bicicleta (por exemplo, pegar um veículo anterior) | C2 precisa superar em mais de 60 s a melhor de três referências de C1; μ = 0,6, com 0 e 1 como sensibilidade |
| Ganhos frágeis da volta marcados | Ganhos que só aparecem quando a volta sai exatamente às 16:40 e pega um veículo específico | Roteamento em cinco partidas (16:30–16:50) e, nos casos de mesmas linhas, a cada minuto; 117 ganhos marcados como frágeis, 56 dos 213 ganhos com as mesmas linhas |
| Vias rápidas fechadas à bicicleta (`motorway`, `trunk` e limite de 70 km/h ou mais), LTS 4 como referência | Pedalar ao longo de vias expressas não é plausível nem seguro; a regra usa só atributos do OSM | 5.821 trechos de via fechados à bicicleta; LTS 3 e a lista nominal de vias expressas como sensibilidade |
| Vias de acesso restrito e interior de áreas fechadas | Caminhos privados, militares, de hospitais, presídios, cemitérios e escolas, e de parques pagos ou fora do horário, não estão abertos a quem viaja | 13.409 trechos fechados a pé e 12.590 de bicicleta (ida); com as vias rápidas, 7.662 pares refeitos, e os ganhos confirmados passam de 1.707 para 1.710 |
| Trecho de bicicleta de 5 a 15 min; caminhada até a doca de até 10 min e a partir da doca de até 15 min; 30 s por operação na doca | Escolhas do estudo. A velocidade de 12 km/h fica abaixo dos cerca de 13,5 km/h medidos no pico da manhã no sistema de Lyon (Jensen et al., 2010) | Tempo de busca de 1 a 2 min por doca testado na análise de robustez |
| Ônibus executivos mantidos na rede de referência | Chegar no horário pode justificar uma tarifa maior; os serviços executivos têm tarifa própria | Rede sem ônibus executivos reportada como contrafactual: 1.627 ganhos confirmados, contra 1.710 (4,9% a menos) |

## Só neste documento (regras de consistência e de preparação da rede)

Critério: estas regras não têm sensibilidade própria no artigo e não mudam os ganhos de forma mensurável. Ou já estão descritas no texto, como a elegibilidade na Seção 3.1, ou corrigem casos que um passageiro real não faria.

| Premissa | Justificativa | Efeito |
|---|---|---|
| Sem reembarque na mesma linha | Descer e embarcar de novo na mesma linha não é uma escolha real | Caminhos com linhas repetidas consecutivas são descartados em C1 e C2 |
| C2 que só alcança a doca com embarques extras é descartada | Um embarque extra só para chegar a uma doca, mantendo as linhas de C1, não é um uso plausível da bicicleta | Removida quando é mais de 60 s mais lenta; C2 dominada é mantida e marcada, com margens de 1, 3 e 5 min |
| Elegibilidade: casa a mais de 20 min de caminhada do destino | Escopo: bicicleta como acesso ao transporte público; abaixo disso, a comparação pertinente é com a caminhada | 12.072 pares analisados (168 pares de fora; em 69 deles pedalar desde a doca mais próxima é mais rápido que caminhar, com ganho mediano de 4 min) |
| Conectores em terminais integrados | Os dados abertos não ligam paradas de modos diferentes dentro do mesmo terminal | 27 conectores de pedestre, com transferências de 1 a 3 min |

Os limites de 20 min a pé por trecho e de 30 min para a bicicleta direta, e λ = 5 min, são regras do estudo, e não parâmetros da literatura; por isso são testados por sensibilidade.
