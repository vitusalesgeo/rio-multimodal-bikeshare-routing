# Especificação da passada 3 (aprovada em 25/11/2026)

Parâmetros e correções adotados a partir da revisão de consistência da P1 e das inspeções em KML. A P3 parte da P2, com as origens já posicionadas nos domicílios do CNEFE, e grava tudo em `roteamento_p3/`. Nada da P1 ou da P2 é sobrescrito.

## 1. Relevo na rede (prioridade 1)

- Reconstruir a rede R5 com MDE em **pasta nova** (`rede_integrada_mde/`), com o mesmo OSM e o mesmo GTFS integrado, sem alterar a `network.dat` atual. A pasta registra os hashes do OSM, do GTFS e do MDE.
- MDE local já encontrado: o ALOS PALSAR RTC de 12,5 m (`Downloads/AP_26956_FBS_F6720_RT1/...dem.tif`, EPSG:32723) **só cobre lon −43,31 a −42,50**, ou seja, Centro, Zona Sul, Tijuca e parte da Zona Norte. Para a Zona Oeste é preciso outro recorte: a cena ALOS vizinha a oeste, Copernicus GLO-30 ou SRTM. Antes de baixar, pedir autorização ao usuário. Depois, fazer o mosaico e recortar para o bbox do `rio.osm.pbf`.
- O r5r aplica o custo de elevação a caminhada e bicicleta (`elevation = "TOBLER"` ou `"MINETTI"`). Usar TOBLER e registrar a escolha.
- Recalcular as matrizes doca → doca e todas as caminhadas e pedaladas com a rede nova.

## 2. C1 de referência e C1_FLEX (prioridade 1)

- **C1_BASE**: até 15 min a pé por trecho e até 3 embarques, como hoje. **C1_FLEX**: até 20 min por trecho e até 4 embarques.
- **Teto de caminhada total no C1** (acesso + transferências + egresso): 30 min. Hoje 312 pares passam desse total. Os caminhos acima do teto são descartados, e o próximo caminho é escolhido.
- Classificar cada ganho do C2 como **robusto**, se supera o C1_BASE e o C1_FLEX, ou **sensível às restrições**, se só supera o C1_BASE.
- Rodar também o C2 com o TP flexível (C2_FLEX), conforme a especificação v3.

## 3. Variabilidade de horário (prioridade 2)

- Ônibus por frequência com fase fixa: medir a robustez com janela de partidas (time window do R5 de 10 min, mediana e percentis) ou com vários sorteios de fase. Registrar a mediana e o percentil 25–75 das durações.
- **Ida: a métrica principal passa a ser a última partida própria** de cada alternativa para chegar até 08h, com resolução de 1 min, como no refino da P2. Comparar a duração numa única partida fica como métrica secundária.

## 4. Classificação e filtros (prioridade 2)

- Guardar o **conjunto de Pareto (tempo × embarques)** das alternativas com bike em cada par, com teto de +10 min ou +20% sobre a mais rápida, o que for menor. Os filtros atuais de plausibilidade continuam valendo: pedal entre 5 e 15 min, limites de caminhada e regra de mesmo serviço.
- Estender a marcação de **"mesmo serviço"** a ônibus e BRT. Os ganhos em que o C2 usa exatamente as mesmas linhas do C1 entram como subclasse própria ("bike alcança veículo anterior" ou "encurta acesso"), sem serem descartados. Na P1 foram 129 casos.
- Marcar como **acesso inviável na janela** os pares de ida sem referência até 08h (205 na P1) e os com C1 saindo antes das 05h (3 na P1).
- Reportar o grupo das docas do Parque Madureira **pela doca efetivamente usada**, não pela marca da origem.
- **Trecho curto de TP (validado por victor em 25/11):** quando um embarque tem menos de ~3 min e a caminhada que o substitui custa até 2 min a mais, preferir a versão a pé, mesmo que passe do limite de 15 min por trecho (como no C1_FLEX), ou marcar o caso. Exemplo na P2: O0081, Barra → PUC, com 550 por 1,7 min até o Jardim Oceânico, enquanto o metrô fica a ~19 min a pé.
  - Refinamento (victor, 25/11): o pedestre tende a aceitar caminhar mais para evitar pagar uma tarifa por poucos minutos de ônibus. A tolerância de caminhada extra passa a depender (a) da tarifa evitada, convertida em minutos por um valor do tempo de referência, com sensibilidade, e (b) do tempo de caminhada de acesso que ainda resta: a substituição só vale se a caminhada total de acesso, com o trecho a pé, ficar até um teto (ex.: 20–25 min, igual ao C1_FLEX). Regra: substituir o embarque curto pela caminhada quando `caminhada_extra ≤ min(tolerância_tarifa, teto_acesso − acesso_já_caminhado)`; caso contrário, manter e marcar. A regra se aplica a C1 e C2, e os parâmetros entram como sensibilidade (tolerâncias de 2, 5 e 8 min).
- **Proibir reembarque na mesma linha.** Exemplo na P2: C1 476 + 476 + 553, São Cristóvão → PUC. Na consolidação, descartar ou marcar caminhos com `route_id` repetido em embarques consecutivos e escolher o próximo caminho válido. Contar quantos pares de C1 e de C2 são afetados.

## 4b. Ônibus executivos (victor, 25/11)

- As 28 linhas executivas (`route_type` 3, ex.: 2111 Praça Seca–Castelo, LECD) têm tarifa muito acima da convencional e não são uma opção cotidiana realista para estudantes. Na P2, 1.069 de 11.865 C1 usam executivo: 6% no E1, 9% no E2 e 18% no E3. Em 217 ganhos do C2, o C1 usa executivo, e em 313 ganhos o próprio C2 usa.
- ~~Rodar a referência principal sem executivos~~ **Revisto por victor (25/11 22:20 UTC): os executivos permanecem na referência principal** (rede `rede_mde_com_exec`). O estudante pode precisar chegar "a qualquer custo". O executivo entra com **restrição tarifária**, não com exclusão: tarifa própria, fora da integração, com valores e vigência a confirmar. A rede sem executivos fica como **cenário contrafactual "sem executivo"**: para cada par cujo C1 ou C2 usa executivo, comparar o itinerário com e sem executivo (tempo porta a porta, embarques, linhas substitutas, caminhada e tarifa), e também o efeito no comprometimento de renda. Assim se mede quanto custa evitar o executivo, em tempo e em dinheiro.
- **Indicador de comprometimento de renda:** gasto mensal com transporte = custo da ida + custo da volta × dias letivos por mês (referência de 22 dias, com sensibilidade) ÷ renda (rendimento médio do responsável da célula, V06004; também per capita, como sensibilidade). Reportar a distribuição por tercil de renda, cenário e alternativa (C1, C2 e Pareto), para testar se o custo pesa mais para os mais pobres. Calcular nos perfis tarifários P0 (sem BU), P1 (BU com integração) e P2 (BU fora da integração). A bike entra pelo custo avulso ou pelo plano mensal amortizado.

## 4c. Acessos de estações (victor, 25/11)

- Caso O0005, Santa Cruz → UERJ Maracanã: o trem para na estação Maracanã às 07:30, a 366 m em linha reta do Pavilhão João Lyra Filho, mas a rede leva **12 min (991 m)** a pé de lá até o prédio. O roteador prefere seguir até São Cristóvão e voltar de metrô por uma estação, cerca de 5 min a pé. Provável falta da passarela estação–UERJ no OSM, ou ligação da parada ao lado errado da linha férrea.
- Auditar a ligação à rede das estações de trem, metrô, BRT e VLT a até ~1 km dos 10 prédios. Comparar a caminhada em rede com a distância reta e marcar razões acima de 2. Corrigir com acessos explícitos (ponto da estação no acesso real ou conector de passarela), registrados como os acessos internos dos prédios, e reconstruir a rede.

- Maracanã (pesquisa de 25/11): a estação é intermodal (MetrôRio + SuperVia) desde 2014, com Acesso B da SuperVia aberto de segunda a sábado, das 5h às 22h (fonte não oficial). No modelo, METRO_14 fica a 5 min e TREM_69 a 12 min do P05, embora as duas paradas estejam a ~50 m uma da outra. Ação: criar uma conexão interna trem ↔ metrô (1–2 min) válida nos horários do acesso. A passarela sobre a Av. Pres. Castelo Branco, em frente à UERJ, fica como sensibilidade até confirmação. Fazer a mesma checagem nas estações integradas Central, São Cristóvão e Pavuna.

- **Complexos integrados (auditoria de 25/11, `auditoria_complexos_integrados.csv`):** dos 47 pares de paradas de modos diferentes a até 250 m, 27 têm caminhada desproporcional. Casos críticos: Jardim Oceânico BRT↔metrô (156–170 m, 30 min ou sem ligação), Terminal Gentileza VLT↔BRT F1 (sem ligação), Madureira BRT Manaceia↔trem (15–16 min), Maracanã metrô↔trem (12 min), Deodoro BRT↔trem (9 min) e Central trem↔VLT (5 min). Ação: conectores pedonais explícitos em cada complexo (passagens acrescentadas ao recorte OSM numa pasta nova, ou plataformas movidas para o acesso comum), com transferência de 1–3 min. Reauditar e só prosseguir com todos os pares abaixo de ~5 min. Avaliar depois quanto do C1 e do C2 da P2 mudava por essas falhas.

- Sensibilidade aprovada por victor (25/11): tempo interno fixo de transferência por complexo integrado (1, 2 e 3 min), somado às transferências entre as paradas reposicionadas.

- **Falha crítica: embarques implausíveis** (victor, 26/11). O exemplo é o 864, de Campo de Marte até a Praça do Canhão (284 m, 49 s): a linha existe, mas nenhum usuário faria esse embarque. O roteador minimiza só o tempo e aceita qualquer embarque que economize segundos. Na P2, **2.242 de 11.865 C1 (19%)** e **572 de 4.494 C2 elegíveis (13%)** têm o primeiro ou o último embarque com menos de 3 min (848 e 244 com menos de 2 min). Entre os 2.679 ganhos, 330 têm trecho curto no C2 e 542 no C1. **Mudança na referência principal da P3, não só como sensibilidade:** escolher os caminhos por custo generalizado = tempo + penalidade por embarque (λ de referência = 5 min, com sensibilidade em 2 e 8 min). Além disso, aplicar uma duração mínima por embarque (descartar embarques com menos de 3 min quando a caminhada que os substitui custa até 5 min a mais, respeitando o teto de acesso).

- **Efeito de borda dos limites de caminhada** (caso Lapa → IFRJ: a caminhada direta estação Realengo → IFRJ tem 15,5 min e passa do limite de 15 por 30 s, o que força o 864 por 49 s). Aprovado por victor (26/11): limite técnico de 20 min por trecho, com a preferência decidida pelo custo generalizado. Como qualquer limite rígido recria o problema (20,1 min, 20,2 min...), acrescentar uma **verificação de "ponte" independente do limite**: para cada embarque curto (< 3 min) colado a um trecho a pé, calcular a caminhada direta entre o ponto anterior e o seguinte com teto largo (40 min) e substituir quando o custo generalizado da caminhada for menor ou igual ao da combinação. Reportar também quantos trechos a pé ficam a até 1 min de qualquer limite (diagnóstico de borda).

- **Acesso um pouco mais longo com ganho no total** (victor, 26/11, a partir do caso P03 → Realengo: 14 min até o ônibus 319 contra 15 min até o metrô Botafogo). Em pares quase empatados, avaliar sempre as alternativas cuja primeira (ou última) caminhada é alguns minutos mais longa, mas que levam a uma viagem melhor no total (menos embarques, linha mais direta, veículo anterior). Implementação: o Pareto da rodada TEC (até 20 min por trecho) já guarda essas opções. O custo generalizado passa a ser `tempo_total + λ_emb × embarques + (w_pé − 1) × caminhada`, com referência λ_emb = 5 min e w_pé = 1,0, e sensibilidade em w_pé = 1,5 e 2,0 (peso de esforço da caminhada). Sensibilidade extra com limite técnico de 25 min, para ver se ainda surgem opções melhores logo acima dos 20 min. Marcar como "quase empate" os pares cuja melhor alternativa, por qualquer critério, fica a até 3 min de outra estruturalmente diferente.

## 5. Indicadores

- Acessibilidade de 60, 90 e 120 min normalizada pelo número de destinos roteados em cada cenário: o E3 tem 5 destinos, o E1 e o E2 têm 10.
- Manter a alternativa "B", só caminhada + bike (tetos de pedal de 15, 30 e 45 min), e a caminhada direta como referências.

## 6. Pendências que continuam abertas

- Caminhada interna para os demais prédios (CT/Fundão, UERJ Maracanã, PUC e outros).
- Tarifas P0 a P2, que vão operar sobre o conjunto de Pareto (tempo × custo).
- Disponibilidade de docas pelo GBFS, com coleta em dias comparáveis e roteamento na data observada.
- Sensibilidade da diferença de cerca de 9 min no metrô (tabela × planejador). GTFS de ônibus de junho aplicado a novembro.

## 7. Versão congelada em 30/11/2026 (decisões de 26 a 30/11)

O texto acima é a especificação aprovada em 25 e 26/11 e foi preservado. Esta seção registra o que mudou até a versão congelada, cujos números estão em `roteamento_p3/RESULTADOS_P3_2026-11-30.md`. O snapshot dos resultados fica em `roteamento_p3/versoes_2026-11-30_congelada/`, com hashes no `MANIFESTO.md`.

- **Rede de referência:** `rede_p3s_com_exec`, com FABDEM suavizado (TOBLER), conectores nos complexos integrados e executivos. Pares próximos ao Jardim Botânico usam `rede_p3s_jb_com_exec` (abaixo).
- **Rodadas da fronteira:** TEC (20 min a pé por trecho, até 4 embarques), R1–R3 (até 1, 2 e 3 embarques) e W10/W15 (10 e 15 min a pé por trecho, até 4 embarques). O custo generalizado `porta + λ·60·embarques + (w − 1)·caminhada` escolhe sobre a união das seis rodadas, com λ = 5 e w = 1 de referência, λ em 2 e 8 e w em 1,5 e 2 como sensibilidade.
- **Referência de ida recalculada com as regras da P3** (`lotes_ref_final_*`): o teto de 30 min a pé e a proibição de reembarque na mesma linha valem também na última partida de referência.
- **Pontes:** valem para embarques curtos (menos de 3 min) colados a uma caminhada, com 2 ou mais embarques e nas duas pontas. As versões com o ônibus e a pé competem pelo custo generalizado. A versão a pé respeita o teto de 30 min do C1, e nenhuma troca pode atrasar a ida.
- **Ganho confirmado:** o C2 vence por mais de 60 s o menor de três valores: o C1 escolhido, o C1 mais rápido da fronteira e o C1 da janela de 45 min com o desconto de chegada antecipada μ = 0,6 (sensibilidade em 0 e 1). Na rede sem executivo, a janela também é calculada.
- **Filtro do C2:** sai o C2 inviável por desvio (mesmo TP do C1, com embarques extras só para chegar à doca, e mais lento por mais de 60 s). O C2 dominado fica e é marcado, com folga de 1, 3 e 5 min.
- **Bike:**
  - LTS 4 é a referência e LTS 3 é sensibilidade (decisão de victor, 30/11).
  - Sem bike em vias rápidas: limite de 70 km/h ou mais, ou motorway/trunk sem marcação, mais uma lista nominal (`vias_rapidas_lista.py`).
  - O efeito é medido como Δ entre duas matrizes planas, somado à matriz com relevo (r5r issue #555). Os 4.216 pares afetados foram refeitos (`lotes_vr_*`).
  - O ciclista pode empurrar a bike a pé (Túnel do Pasmado).
- **Áreas de acesso restrito:**
  - Cemitérios foram auditados, sem impacto.
  - O Jardim Botânico é tratado como fechado (pago, 8h–17h). A rede `rede_p3s_jb_*` não tem as 165 trilhas internas (`java_osm/RemoverVias.java`), e os 420 pares das residências a até 1,6 km dele foram refeitos.
- **Pares muito próximos:** pares residência–prédio a até 20 min a pé (caminhada direta) são excluídos por par, num total de 90 pares e 168 pares O-D (`pares_proximos.py`). A base passa a 12.072 pares O-D.
- **Tarifas** (`tarifas_2026-11.csv`):
  - a tarifa entra no custo generalizado pelo valor do tempo renda/176 h × 0,5, com sensibilidade 1,0;
  - regimes BU, INTEG e SEM_BU;
  - bike nos planos avulso, mensal e anual;
  - a viagem do dia combina ida e volta, com o plano contado uma vez.
- **Última partida da ida:** grade e refino de 1 min, de −20 a +10 min.
- **Volta:** sensibilidade à hora de saída (16h30 a 16h50) nas seis rodadas. O ganho confirmado presente em só 1 ou 2 das 5 saídas é marcado como `ganho_fragil`, e `ganho_confirmado_conservador` exclui esses casos.
- **Disponibilidade da bike (01/12):** os perfis BSS_60_60 (1 min por doca) e BSS_120_30 (2 min para retirar, 30 s para devolver) foram testados nos 1.799 pares com ganho confirmado, nas 6 rodadas. Ficam 1.431 (79,5%) e 1.317 (73,2%) ganhos (`perfis_bss_analise.py`, tabela `rot_p3_perfis_bss`).

## Ordem sugerida

1. Obter o MDE para a Zona Oeste e reconstruir a rede em pasta nova.
2. Preparar caminhadas e referências com a rede nova.
3. Rodar a base com C1_BASE, C1_FLEX, C2 e C2_FLEX, guardando o Pareto.
4. Rodar o refino de 1 min da ida.
5. Volta ±10 min e perfis de doca.
6. Consolidar, classificar e auditar.
