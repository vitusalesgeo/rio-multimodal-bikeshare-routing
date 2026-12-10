# Casos reservados para o artigo

**Enquadramento da discussão (victor, 25/11):** fechar o trabalho com uma discussão de *spatial disparities*. A ideia é cruzar a cobertura de docas (85% das docas a até 600 m ficam no tercil mais rico), os ganhos da integração, o comprometimento de renda com tarifas (incluindo o dilema executivo × tempo) e o efeito do relevo, por renda, raça e território.

## 1. O0081 · Barra da Tijuca → PUC-Rio (P07), ida: first mile e last mile no mesmo par

- Escolhido por victor em 25/11/2026 como exemplo de integração com bike compartilhada nas duas pontas.
- Origem O0081 (Barra da Tijuca, renda R3), no domicílio CNEFE (P2). Destino: Edifício Cardeal Leme (P07). Ida, quinta 12/11/2026, chegada-alvo às 08h.
- **C1:** sai às 07:14 e chega às 07:57:27, em 43,5 min, com 3 embarques: ônibus 550 por 1,7 min até o Jardim Oceânico, metrô L1/L4 até Antero de Quental e ônibus 553 até a Praça Sibélius.
- **C2:** 34,5 min, com 1 embarque (padrão 11). Pedala da doca 261 (Praça Soldado Geraldo da Cruz) até a 257 (Metrô Jardim Oceânico), pega o metrô até Antero de Quental e pedala da doca 82 (Antero de Quental) até a 146 (Planetário da Gávea). Ganho de 9 min e 2 embarques a menos.
- Ressalva para o texto: parte do ganho vem do trecho residual de 1,7 min no 550, imposto pelo limite de 15 min a pé do C1-base (a estação fica a ~19 min a pé). O caso deve ser refeito na P3, com relevo, C1_FLEX e regra de trecho curto, antes de entrar no artigo.
- Arquivos (caso 1): `roteamento_p1/exemplos_kml_p2/individuais/E1_ida_ganho_grande.kml` e `tp_E1_ida_ganho_grande_C1.csv` / `_C2.csv`. Os dados estão em `rot_p2_comparacoes`, no registro origem_res = 'O0081', campus = 'P07', sentido = 'ida'.

## 2. O0011 · Copacabana (renda R1) → PUC-Rio (P07), ida: bike nas duas pontas em torno do metrô, renda baixa

- Escolhido por victor em 25/11/2026 como exemplo de integração para origem de renda R1 (ganho mediano do grupo E1 · ida · R1).
- Origem O0011 (Copacabana, R1), no domicílio CNEFE (P2). Destino: Edifício Cardeal Leme (P07). Ida, quinta 12/11/2026, chegada-alvo às 08h.
- **C1:** 40,5 min, com 3 embarques: ônibus 557 por 1,0 min (Figueiredo Magalhães → ponto final junto ao Metrô Siqueira Campos), metrô L1/L4 até Antero de Quental e ônibus 553 até a Praça Sibélius.
- **C2:** 37,5 min, com 1 embarque (padrão 11). Pedala da doca 305 (Túnel Velho) até a 109 (Metrô Siqueira Campos), pega o metrô até Antero de Quental e pedala da doca 82 até a 146 (Planetário da Gávea). Ganho de 3 min e 2 embarques a menos, ou seja, duas tarifas a menos fora da integração.
- Ressalva: o C1 usa o 557 por 1 min só porque a estação fica no limite de 15 min a pé. Com a regra de trecho curto (P3), o C1 tende a virar caminhada + metrô + 553, e o ganho do C2 se concentra na ponta da PUC. Refazer na P3 antes de usar.
- Arquivos: `roteamento_p1/exemplos_kml_p2/individuais/E1_ida_renda_R1.kml` e `tp_E1_ida_renda_R1_C1.csv` / `_C2.csv`. Os dados estão em `rot_p2_comparacoes`, no registro origem_res = 'O0011', campus = 'P07', sentido = 'ida'.
