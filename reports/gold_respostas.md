# Camada gold: respostas com os dados atuais

Gerado em 11/12/2026 por `python -m src.relatorio_gold`, direto do schema `gold` no Supabase. Para atualizar, rode o comando de novo.

## O modelo hoje

| Tabela | Linhas |
|---|---|
| dim_data | 9.131 |
| dim_partido | 28 |
| dim_deputado | 649 |
| dim_proposicao | 29.580 |
| fato_votacao | 24.942 |
| fato_voto | 260.155 |

- **Votações ligadas a uma proposição da base:** 24.942 de 24.942.
  - pelo campo da API (`uriProposicaoObjeto`): 8.924
  - pelo id da votação (`PROPOSIÇÃO-N`): 16.018
- **Votações nominais** (com voto de cada deputado): 802, das quais **736** têm tema da Camada de IA. As demais são de tipos que a IA não classifica (como PDL).

## 1. Como cada partido votou?

Exemplo: a votação nominal com mais votos do último mês com votação nominal (2026-12).

- **PL 6155/2026** (Tributação), 09/12/2026, votação `2662639-49`: aprovada, 486 votos.
- Aprovado o Substitutivo ao Projeto de Lei nº 6.155, de 2026, adotado pelo relator da Comissão de Comunicação, ressalvados os destaques. Sim: 361; Não: 122; Abstenção: 2; Total: 485.

| Partido | Sim | Não | Abstenção | Obstrução | % sim |
|---|---|---|---|---|---|
| PL | 19 | 71 | 1 | 0 | 21 |
| PT | 64 | 0 | 0 | 0 | 100 |
| UNIÃO | 45 | 4 | 0 | 0 | 92 |
| PP | 34 | 11 | 0 | 0 | 76 |
| PSD | 31 | 12 | 1 | 0 | 72 |
| REPUBLICANOS | 35 | 5 | 0 | 0 | 88 |
| MDB | 29 | 4 | 0 | 0 | 88 |
| PODE | 23 | 4 | 0 | 0 | 85 |
| PSB | 16 | 0 | 0 | 0 | 100 |
| PSDB | 13 | 3 | 0 | 0 | 81 |
| PSOL | 12 | 0 | 0 | 0 | 100 |
| PCdoB | 11 | 0 | 0 | 0 | 100 |
| PDT | 9 | 0 | 0 | 0 | 100 |
| PV | 6 | 0 | 0 | 0 | 100 |
| AVANTE | 5 | 0 | 0 | 0 | 100 |
| NOVO | 0 | 5 | 0 | 0 | 0 |
| SOLIDARIEDADE | 3 | 1 | 0 | 0 | 75 |
| REDE | 3 | 0 | 0 | 0 | 100 |
| CIDADANIA | 1 | 1 | 0 | 0 | 50 |
| PRD | 2 | 0 | 0 | 0 | 100 |
| MISSÃO | 0 | 1 | 0 | 0 | 0 |

Todas as votações nominais de 2026-12:

| Dia | Proposição | Descrição | Resultado | Sim | Não |
|---|---|---|---|---|---|
| 02/12 | PEC 32/2015 | Rejeitado o Requerimento de Retirada de Pauta. Resultado: 6 votos 'Sim', 21 votos 'Não'. Q | rejeitada | 6 | 21 |
| 02/12 | PLP 150/2022 | Aprovado o Substitutivo ao Projeto de Lei Complementar nº 150, de 2022, adotado pelo relat | aprovada | 396 | 41 |
| 02/12 | PLP 150/2022 | Mantido o texto. Sim: 289; Não: 128; Total: 417. | sem resultado | 289 | 128 |
| 02/12 | PL 3402/2026 | Aprovado o Substitutivo ao Projeto de Lei nº 3.402, de 2026, adotado pelo relator da Comis | aprovada | 295 | 114 |
| 02/12 | REQ 4531/2026 | Aprovado o Requerimento de Urgência (Art. 155 do RICD). Sim: 268; Não: 119; Total: 387. | aprovada | 268 | 119 |
| 02/12 | REQ 4599/2026 | Aprovado o Requerimento de Urgência (Art. 155 do RICD). Sim: 397; Não: 28; Abstenção: 1; T | aprovada | 397 | 28 |
| 03/12 | PL 4675/2025 | Rejeitado o Requerimento. Sim: 166; Não: 277; Abstenção: 2; Total: 445. | rejeitada | 166 | 277 |
| 03/12 | PL 4675/2025 | Aprovada a Subemenda Substitutiva ao Projeto de Lei nº 4.675, de 2025, adotada pelo relato | aprovada | 311 | 160 |
| 04/12 | PEC 34/2024 | Aprovado, em primeiro turno, o Substitutivo à Proposta de Emenda à Constituição nº 34, de  | aprovada | 448 | 3 |
| 04/12 | PEC 34/2024 | Aprovada, em segundo turno, a Proposta de Emenda à Constituição n° 34, de 2024. Sim: 465;  | aprovada | 465 | 0 |
| 08/12 | PEC 32/2015 | Aprovado o Parecer com Complementação de Voto, ressalvado(s) o(s) Destaque(s) com o seguin | aprovada | 22 | 7 |
| 08/12 | PEC 32/2015 | Aprovado o Parecer ressalvado o Destaque com o seguinte Resultado: 22 votos 'Sim', 7 votos | aprovada | 22 | 7 |
| 08/12 | REQ 4638/2026 | Aprovado o Requerimento de Urgência (Art. 155 do RICD). Sim: 318; Não: 153; Abstenção: 4;  | aprovada | 318 | 153 |
| 09/12 | PL 6155/2026 | Aprovado o Substitutivo ao Projeto de Lei nº 6.155, de 2026, adotado pelo relator da Comis | aprovada | 361 | 122 |
| 09/12 | PL 8085/2014 | Aprovada a matéria destacada. Fica mantido o texto do Relator. Resultado: 11 votos 'Sim',  | aprovada | 11 | 5 |
| 09/12 | PL 8085/2014 | Rejeitada a matéria destacada. Fica modificado o texto do Relator. Resultado: 2 votos 'Sim | rejeitada | 2 | 12 |
| 10/12 | PEC 287/2016 | Aprovada a Preferência. Sim: 339; Não: 102; Total: 441. | aprovada | 339 | 102 |
| 10/12 | PEC 287/2016 | Aprovada, em primeiro turno, a Proposta de Emenda à Constituição nº 26, de 2026, ressalvad | aprovada | 356 | 116 |

## 2. Os partidos votam unidos? Quem mais vota contra o próprio partido?

**Coesão** é a porcentagem dos votos (sim ou não) iguais ao voto da maioria do partido naquela votação. A tabela mostra os partidos com pelo menos 200 votos.

| Partido | Votos sim/não | % com a maioria do partido |
|---|---|---|
| NOVO | 2.603 | 99,6 |
| PSOL | 6.870 | 99,1 |
| PCdoB | 5.112 | 98,7 |
| PT | 35.950 | 98,5 |
| REDE | 995 | 98 |
| PV | 2.365 | 97,4 |
| PDT | 8.262 | 94,8 |
| PSB | 8.080 | 92,7 |
| REPUBLICANOS | 22.537 | 92,2 |
| PL | 46.255 | 90,8 |
| SOLIDARIEDADE | 2.239 | 90,2 |
| PODE | 8.802 | 88,4 |
| AVANTE | 3.703 | 88,2 |
| PSD | 21.777 | 85,7 |
| PSDB | 7.052 | 85,6 |
| PP | 23.601 | 84,5 |
| MDB | 18.738 | 84 |
| PRD | 2.070 | 81,5 |
| UNIÃO | 28.885 | 80 |
| CIDADANIA | 1.561 | 79,9 |

Deputados que mais votaram diferente da maioria do partido (com pelo menos 20 votos, em votações com pelo menos 5 votos do partido):

| Deputado | Partido no voto | Votos | Contra a maioria | % contra |
|---|---|---|---|---|
| João Carlos Bacelar | PL | 325 | 220 | 67,7 |
| Soldado Noelio | UNIÃO | 40 | 26 | 65 |
| Robinson Faria | PL | 179 | 115 | 64,2 |
| Mauricio Marcon | PODE | 426 | 253 | 59,4 |
| Osmar Terra | MDB | 208 | 123 | 59,1 |
| Sargento Fahur | PSD | 507 | 299 | 59 |
| Kim Kataguiri | UNIÃO | 441 | 259 | 58,7 |
| Junior Lourenço | PL | 357 | 209 | 58,5 |
| Tiririca | PL | 316 | 184 | 58,2 |
| Evair Vieira de Melo | PP | 457 | 263 | 57,5 |

## 3. Quantas votações foram aprovadas, por mês e por tipo?

| Mês | Votações | Aprovadas | Rejeitadas | Nominais |
|---|---|---|---|---|
| 2024-12 | 884 | 844 | 30 | 61 |
| 2025-02 | 117 | 111 | 6 | 11 |
| 2025-03 | 342 | 334 | 6 | 13 |
| 2025-04 | 1.066 | 1.011 | 48 | 48 |
| 2025-05 | 1.488 | 1.423 | 55 | 69 |
| 2025-06 | 668 | 618 | 34 | 46 |
| 2025-07 | 1.700 | 1.635 | 57 | 65 |
| 2025-08 | 1.828 | 1.705 | 119 | 58 |
| 2025-09 | 1.681 | 1.601 | 66 | 58 |
| 2025-10 | 1.878 | 1.778 | 86 | 64 |
| 2025-11 | 1.414 | 1.350 | 52 | 62 |
| 2025-12 | 1.585 | 1.513 | 52 | 56 |
| 2026-02 | 476 | 451 | 18 | 20 |
| 2026-03 | 1.584 | 1.524 | 43 | 45 |
| 2026-04 | 1.393 | 1.357 | 27 | 22 |
| 2026-05 | 1.535 | 1.487 | 38 | 34 |
| 2026-06 | 732 | 710 | 19 | 14 |
| 2026-07 | 784 | 776 | 8 | 9 |
| 2026-08 | 521 | 512 | 9 | 5 |
| 2026-09 | 303 | 286 | 14 | 3 |
| 2026-10 | 220 | 214 | 5 | 3 |
| 2026-11 | 1.862 | 1.824 | 34 | 18 |
| 2026-12 | 881 | 810 | 62 | 18 |

Por tipo de proposição (combinações com pelo menos 30 votações no mês). A maior parte das votações é simbólica, em comissões, sem voto de cada deputado.

| Mês | Tipo | Votações | Aprovadas |
|---|---|---|---|
| 2024-12 | PL | 717 | 696 |
| 2024-12 | REQ | 72 | 68 |
| 2025-02 | PDL | 47 | 47 |
| 2025-02 | PL | 37 | 32 |
| 2025-03 | REQ | 208 | 208 |
| 2025-03 | PL | 78 | 75 |
| 2025-03 | PDL | 36 | 33 |
| 2025-04 | REQ | 654 | 652 |
| 2025-04 | PL | 298 | 256 |
| 2025-04 | PDL | 72 | 66 |
| 2025-05 | REQ | 706 | 705 |
| 2025-05 | PL | 435 | 385 |
| 2025-05 | PDL | 226 | 217 |
| 2025-05 | TVR | 79 | 79 |
| 2025-06 | REQ | 339 | 339 |
| 2025-06 | PL | 255 | 214 |
| 2025-06 | PDL | 34 | 32 |
| 2025-07 | PL | 926 | 874 |
| 2025-07 | REQ | 356 | 354 |
| 2025-07 | PDL | 169 | 168 |
| 2025-07 | TVR | 128 | 128 |
| 2025-07 | PLP | 83 | 80 |
| 2025-08 | REQ | 683 | 682 |
| 2025-08 | PL | 608 | 560 |
| 2025-08 | SLD | 315 | 251 |
| 2025-08 | TVR | 96 | 96 |
| 2025-08 | PDL | 71 | 69 |
| 2025-09 | PL | 731 | 684 |
| 2025-09 | REQ | 629 | 623 |
| 2025-09 | PDL | 135 | 135 |
| 2025-09 | TVR | 88 | 88 |
| 2025-09 | PLP | 49 | 39 |
| 2025-10 | PL | 1.096 | 1.018 |
| 2025-10 | REQ | 528 | 527 |
| 2025-10 | TVR | 93 | 93 |
| 2025-10 | PDL | 72 | 68 |
| 2025-11 | PL | 586 | 534 |
| 2025-11 | REQ | 530 | 528 |
| 2025-11 | TVR | 151 | 151 |
| 2025-11 | PDL | 65 | 61 |
| 2025-11 | SOR | 30 | 30 |
| 2025-12 | REQ | 749 | 749 |
| 2025-12 | PL | 569 | 524 |
| 2025-12 | PDL | 121 | 119 |
| 2025-12 | TVR | 57 | 57 |
| 2025-12 | PLP | 45 | 29 |
| 2026-02 | REQ | 212 | 211 |
| 2026-02 | PL | 159 | 146 |
| 2026-03 | PL | 699 | 644 |
| 2026-03 | REQ | 537 | 537 |
| 2026-03 | PDL | 191 | 191 |
| 2026-03 | PLP | 82 | 81 |
| 2026-03 | TVR | 53 | 53 |
| 2026-04 | PL | 602 | 572 |
| 2026-04 | REQ | 493 | 493 |
| 2026-04 | TVR | 130 | 130 |
| 2026-04 | PDL | 105 | 104 |
| 2026-04 | PLP | 30 | 29 |
| 2026-05 | PL | 593 | 557 |
| 2026-05 | REQ | 534 | 532 |
| 2026-05 | PDL | 205 | 205 |
| 2026-05 | TVR | 128 | 128 |
| 2026-06 | PL | 319 | 309 |
| 2026-06 | REQ | 218 | 217 |
| 2026-06 | TVR | 88 | 88 |
| 2026-06 | PDL | 54 | 54 |
| 2026-07 | PL | 301 | 295 |
| 2026-07 | TVR | 205 | 205 |
| 2026-07 | REQ | 128 | 128 |
| 2026-07 | PDL | 78 | 78 |
| 2026-07 | MPV | 55 | 53 |
| 2026-08 | PL | 198 | 192 |
| 2026-08 | REQ | 148 | 148 |
| 2026-08 | PDL | 85 | 85 |
| 2026-08 | TVR | 63 | 63 |
| 2026-09 | PL | 106 | 96 |
| 2026-09 | PDL | 104 | 104 |
| 2026-09 | REQ | 68 | 68 |
| 2026-10 | PL | 124 | 124 |
| 2026-10 | REQ | 72 | 72 |
| 2026-11 | PL | 724 | 713 |
| 2026-11 | REQ | 286 | 286 |
| 2026-11 | SLD | 271 | 258 |
| 2026-11 | TVR | 245 | 245 |
| 2026-11 | PDL | 226 | 226 |
| 2026-12 | PL | 580 | 522 |
| 2026-12 | REQ | 105 | 104 |
| 2026-12 | PDL | 90 | 90 |
| 2026-12 | TVR | 63 | 63 |

## 4. Como cada partido votou em cada tema? (Camada de IA)

Porcentagem de votos "sim" (entre sim e não) nas votações nominais, pelo tema da IA da proposição votada. Partidos com as maiores bancadas.

| Tema | PL | PT | UNIÃO | PP | PSD | MDB | REPUBLICANOS | PSOL |
|---|---|---|---|---|---|---|---|---|
| Agropecuária e agronegócio | 56 | 49 | 60 | 61 | 61 | 60 | 60 | 53 |
| Direitos humanos e assistência social | 54 | 71 | 62 | 67 | 73 | 68 | 69 | 56 |
| Economia, negócios e consumidor | 61 | 54 | 55 | 54 | 55 | 59 | 57 | 60 |
| Educação, cultura e esporte | 41 | 70 | 60 | 58 | 61 | 59 | 67 | 69 |
| Energia e mineração | 67 | 62 | 66 | 67 | 67 | 66 | 69 | 50 |
| Estado, política e instituições | 58 | 60 | 63 | 64 | 63 | 64 | 67 | 51 |
| Homenagens e datas comemorativas | 53 | 55 | 50 | 48 | 49 | 50 | 41 | 53 |
| Meio ambiente e clima | 63 | 54 | 72 | 76 | 76 | 75 | 80 | 54 |
| Orçamento e contas públicas | 54 | 65 | 63 | 63 | 65 | 66 | 64 | 52 |
| Saneamento | 29 | 99 | 79 | 79 | 63 | 56 | 90 | 100 |
| Saúde | 53 | 68 | 54 | 55 | 59 | 61 | 56 | 58 |
| Segurança pública e justiça criminal | 60 | 47 | 60 | 55 | 58 | 63 | 59 | 46 |
| Tecnologia, IA e comunicações | 48 | 53 | 51 | 55 | 55 | 54 | 58 | 54 |
| Trabalho e previdência | 49 | 73 | 71 | 73 | 76 | 74 | 73 | 63 |
| Transporte e cidades | 24 | 57 | 55 | 62 | 54 | 58 | 58 | 57 |
| Tributação | 56 | 63 | 64 | 64 | 66 | 64 | 69 | 51 |

**Leia com cuidado:** cada célula soma todas as votações nominais daquele tema, que incluem emendas, destaques e requerimentos sobre a proposição, não só o texto principal. Votar "não" numa emenda pode ser apoiar o projeto. Use como indicador e confira votação por votação (pergunta 1) antes de concluir a posição de um partido.

Proposições por trás de cada tema:

| Tema | Proposição | Votações nominais | Resumo (IA) |
|---|---|---|---|
| Agropecuária e agronegócio | PL 4497/2024 | 12 | Ratifica registros de imóveis e concessões de terras públicas em faixas de fronteira. |
| Agropecuária e agronegócio | PL 4357/2023 | 5 | Altera disposições da lei sobre reforma agrária e política agrícola. |
| Agropecuária e agronegócio | PL 5122/2023 | 4 | Permite a renegociação, anistia e rebate de dívidas de crédito rural para agricultores e pescadores. |
| Agropecuária e agronegócio | PL 4432/2023 | 2 | Cria um cadastro nacional de invasores de propriedades rurais e urbanas. |
| Agropecuária e agronegócio | PL 1765/2022 | 1 | Classifica barragens e sistemas de água voltados para irrigação e pecuária como de utilidade pública. |
| Agropecuária e agronegócio | PL 3558/2024 | 1 | Condiciona a criação de novos assentamentos rurais à comprovação de produtividade e ocupação regular. |
| Agropecuária e agronegócio | PL 5900/2025 | 1 | Estabelece competência do órgão federal de agricultura para análise prévia de normas sobre espécies produtivas. |
| Agropecuária e agronegócio | REQ 1180/2026 | 1 | Requerimento sobre o PL 5900/2025 - Estabelece competência do órgão federal de agricultura para análise prévia de normas sobre espécies produtivas. |
| Agropecuária e agronegócio | REQ 1285/2026 | 1 | Requer votação para sustar instrução normativa sobre requisitos fitossanitários para importação de cacau. |
| Agropecuária e agronegócio | REQ 2042/2025 | 1 | Requerimento sobre o PL 4497/2024 - Ratifica registros de imóveis e concessões de terras públicas em faixas de fronteira. |
| Agropecuária e agronegócio | REQ 2976/2026 | 1 | Requerimento sobre o PL 1448/2026 - Cria um programa nacional voltado para assentamentos periurbanos e semirrurais. |
| Agropecuária e agronegócio | REQ 3746/2025 | 1 | Requerimento sobre o PL 2213/2025 - Permite usar recursos de fundo garantidor para cobrir operações do programa de fortalecimento da agricultura familiar. |
| Agropecuária e agronegócio | REQ 4626/2025 | 1 | Requerimento sobre o PL 3904/2023 - Institui a Política Nacional de Agroecologia e Produção Orgânica. |
| Direitos humanos e assistência social | PEC 27/2024 | 4 | Cria fundo nacional para promover a igualdade racial e a inclusão social de pretos e pardos. |
| Direitos humanos e assistência social | PEC 383/2017 | 4 | Garante recursos mínimos na Constituição para o financiamento da assistência social. |
| Direitos humanos e assistência social | MPV 1313/2025 | 3 | Renomeia o Auxílio Gás para Auxílio Gás do Povo e altera regras de funcionamento do benefício. |
| Direitos humanos e assistência social | PL 3880/2024 | 3 | Inclui a violência vicária na Lei Maria da Penha como forma de violência doméstica contra a mulher. |
| Direitos humanos e assistência social | PL 4614/2024 | 3 | Estabelece novas diretrizes e regras para políticas públicas de assistência social e agricultura familiar. |
| Direitos humanos e assistência social | PEC 34/2024 | 2 | Inclui expressamente a primeira infância como beneficiária de direitos e garantias na Constituição. |
| Direitos humanos e assistência social | PL 2812/2022 | 2 | Revoga a Lei de Alienação Parental. |
| Direitos humanos e assistência social | PL 5594/2023 | 2 | Torna obrigatória a acessibilidade e audiodescrição em eventos públicos e no sistema educacional para deficientes visuais. |
| Direitos humanos e assistência social | REQ 238/2024 | 2 | Requer diligência conjunta de comissões ao Museu Nacional dos Povos Indígenas no Rio de Janeiro. |
| Direitos humanos e assistência social | PEC 208/2019 | 1 | Insere na Constituição diretrizes para o combate à pobreza e garantia de transferência de renda a famílias vulneráveis. |
| Direitos humanos e assistência social | PL 1019/2025 | 1 | Permite a inclusão do registro de deficiência auditiva na Cédula de Identidade. |
| Direitos humanos e assistência social | PL 1969/2022 | 1 | Reconhece a responsabilidade do Estado no desaparecimento de vítimas da Chacina de Acari e define reparações. |
| Direitos humanos e assistência social | PL 385/2024 | 1 | Estabelece regras para a perda de mandato de conselheiros de direitos da criança e do adolescente. |
| Direitos humanos e assistência social | PL 4358/2021 | 1 | Define a destinação dos recursos arrecadados com multas aplicadas em casos de crimes de preconceito racial. |
| Direitos humanos e assistência social | PL 4887/2023 | 1 | Cria protocolo para acolher vítimas de discriminação racial em escolas. |
| Direitos humanos e assistência social | PL 5275/2023 | 1 | Define o sexo biológico como critério exclusivo para políticas públicas e organização governamental. |
| Direitos humanos e assistência social | PLP 41/2026 | 1 | Cria o sistema nacional de combate à violência contra mulheres e destina recursos para ações de proteção. |
| Direitos humanos e assistência social | REQ 239/2024 | 1 | Solicita a convocação de ministra para prestar esclarecimentos sobre exibição de conteúdo impróprio a alunos. |
| Economia, negócios e consumidor | PL 1707/2024 | 6 | Inclui cooperativas de energia solar entre as entidades elegíveis para garantia de risco em operações de crédito. |
| Economia, negócios e consumidor | PL 3899/2012 | 6 | Cria uma política nacional para estimular a produção e o consumo sustentáveis de produtos e serviços. |
| Economia, negócios e consumidor | PL 1708/2025 | 4 | Autoriza o Banco do Nordeste a criar subsidiárias ou empresas controladas. |
| Economia, negócios e consumidor | PL 1625/2026 | 3 | Criminaliza o aumento sem justa causa nos preços de bens de utilidade pública. |
| Economia, negócios e consumidor | PL 5041/2025 | 3 | Garante aos passageiros aéreos o direito ao transporte gratuito de bagagem de mão e item pessoal. |
| Economia, negócios e consumidor | PL 2088/2023 | 2 | Permite suspender concessões comerciais e propriedade intelectual em resposta a medidas internacionais que afetem o Brasil. |
| Economia, negócios e consumidor | PL 4133/2023 | 2 | Estabelece diretrizes para a formulação da política industrial, tecnológica e de comércio exterior. |
| Economia, negócios e consumidor | PL 4675/2025 | 2 | Cria regras de regulação para grandes empresas de mercados digitais e institui superintendência no Cade. |
| Economia, negócios e consumidor | PL 6139/2023 | 2 | Estabelece o sistema brasileiro de apoio oficial ao crédito à exportação e altera leis correlatas. |
| Economia, negócios e consumidor | PLP 150/2022 | 2 | Institui a Política Nacional de Bioeconomia para promover o desenvolvimento sustentável. |
| Economia, negócios e consumidor | PLP 186/2026 | 2 | Atualiza o limite de receita e o número de empregados para o enquadramento como Microempreendedor Individual. |
| Economia, negócios e consumidor | PL 1090/2022 | 1 | Regulamenta a responsabilidade por sucessão para quem adquire um estabelecimento empresarial. |
| Economia, negócios e consumidor | PL 1312/2025 | 1 | Autoriza a criação da Fundação CAIXA. |
| Economia, negócios e consumidor | PL 1769/2019 | 1 | Define padrões de qualidade, percentuais mínimos de cacau e regras de rotulagem para produtos derivados de cacau e chocolates. |
| Economia, negócios e consumidor | PL 3402/2026 | 1 | Altera regras de fundo de investimento e financiamento gerido por instituição financeira federal. |
| Economia, negócios e consumidor | PL 3757/2020 | 1 | Regulamenta a atividade de operação logística e a emissão de títulos por armazéns gerais. |
| Economia, negócios e consumidor | PL 4507/2024 | 1 | Estabelece prazo máximo de trinta dias para empresas de grande porte pagarem micro, pequenas e médias empresas. |
| Economia, negócios e consumidor | PL 638/2019 | 1 | Inclui o trabalho de cuidados não remunerados no sistema oficial de contas nacionais para medir o desenvolvimento do país. |
| Economia, negócios e consumidor | PL 892/2025 | 1 | Cria um programa especial para promover a sustentabilidade na indústria química. |
| Economia, negócios e consumidor | PLP 281/2019 | 1 | Estabelece regimes de resolução para instituições financeiras, de seguros e de mercado de capitais reguladas. |
| Economia, negócios e consumidor | REQ 1260/2025 | 1 | Requerimento sobre o PL 2088/2023 - Permite suspender concessões comerciais e propriedade intelectual em resposta a medidas internacionais que afetem o Brasil. |
| Economia, negócios e consumidor | REQ 153/2025 | 1 | Requer audiência pública na Comissão de Agricultura para debater tarifas de importação impostas pelos Estados Unidos. |
| Economia, negócios e consumidor | REQ 3528/2025 | 1 | Requerimento sobre o PL 6139/2023 - Estabelece o sistema brasileiro de apoio oficial ao crédito à exportação e altera leis correlatas. |
| Economia, negócios e consumidor | REQ 3682/2023 | 1 | Requerimento sobre o PL 10556/2018 - Regulamenta o uso da palavra leite nos rótulos e embalagens de produtos alimentícios. |
| Economia, negócios e consumidor | REQ 4612/2025 | 1 | Requerimento sobre o PL 4675/2025 - Cria regras de regulação para grandes empresas de mercados digitais e institui superintendência no Cade. |
| Economia, negócios e consumidor | REQ 4624/2024 | 1 | Requerimento sobre o PL 1707/2024 - Inclui cooperativas de energia solar entre as entidades elegíveis para garantia de risco em operações de crédito. |
| Economia, negócios e consumidor | REQ 715/2019 | 1 | Requerimento sobre o PL 638/2019 - Inclui o trabalho de cuidados não remunerados no sistema oficial de contas nacionais para medir o desenvolvimento do país. |
| Educação, cultura e esporte | PL 363/2025 | 8 | Altera regras da Política Nacional Aldir Blanc de fomento à cultura. |
| Educação, cultura e esporte | PLP 235/2019 | 5 | Institui oficialmente o Sistema Nacional de Educação. |
| Educação, cultura e esporte | PL 1614/2025 | 3 | Inclui temas de inteligência artificial e proteção de dados na formação continuada de professores. |
| Educação, cultura e esporte | PL 104/2015 | 2 | Proíbe o uso de celulares e aparelhos eletrônicos portáteis dentro das salas de aula. |
| Educação, cultura e esporte | PL 10583/2018 | 2 | Inclui ações de prevenção e combate à sexualização precoce de crianças nas escolas públicas. |
| Educação, cultura e esporte | PL 1924/2025 | 2 | Institui uma estratégia nacional voltada para o desenvolvimento infantil na primeira infância. |
| Educação, cultura e esporte | PL 5414/2016 | 2 | Altera normas da Lei de Diretrizes e Bases da Educação Nacional aplicáveis à educação a distância. |
| Educação, cultura e esporte | PLP 234/2024 | 2 | Concede incentivos e benefícios para fomentar as atividades esportivas no país. |
| Educação, cultura e esporte | PL 1069/2025 | 1 | Cria cadastro nacional de equipes e entidades de esporte punidas por racismo em partidas de futebol. |
| Educação, cultura e esporte | PL 3085/2021 | 1 | Estabelece a adoção de metodologias ativas de aprendizagem nas escolas de ensino fundamental e médio. |
| Educação, cultura e esporte | PL 3118/2024 | 1 | Destina recursos do Fundo Social para assistência estudantil e ações afirmativas na educação superior e profissional. |
| Educação, cultura e esporte | PL 3415/2021 | 1 | Torna obrigatória a realização de visitas técnicas anuais em escolas e creches para cumprimento de normas de segurança. |
| Educação, cultura e esporte | PL 3494/2020 | 1 | Garante afastamento temporário e proteção em avaliações para estudantes e pesquisadoras bolsistas. |
| Educação, cultura e esporte | PL 41/2025 | 1 | Autoriza a criação de uma carteira de identificação nacional para professores no Brasil. |
| Educação, cultura e esporte | PL 5136/2019 | 1 | Proíbe a promoção automática de alunos no ensino fundamental e médio. |
| Educação, cultura e esporte | PL 522/2024 | 1 | Estabelece cota para a participação de artistas mulheres em programações de eventos musicais. |
| Educação, cultura e esporte | PL 533/2024 | 1 | Cria uma política nacional para integrar atividades culturais nas escolas públicas. |
| Educação, cultura e esporte | PL 542/2021 | 1 | Institui semana de saúde mental e inclui o tema nos currículos escolares da educação básica e superior. |
| Educação, cultura e esporte | PL 6056/2025 | 1 | Define períodos específicos do ano para a realização de concursos públicos e vestibulares. |
| Educação, cultura e esporte | PL 6133/2025 | 1 | Cria a Universidade Federal do Esporte. |
| Educação, cultura e esporte | PL 9133/2017 | 1 | Prevê a suspensão de credenciamento de escolas e universidades que negarem matrícula a estudantes. |
| Educação, cultura e esporte | PL 981/2025 | 1 | Destina parte da arrecadação de loterias para premiar escolas, professores e alunos. |
| Educação, cultura e esporte | REQ 1159/2026 | 1 | Requerimento sobre o PL 533/2024 - Cria uma política nacional para integrar atividades culturais nas escolas públicas. |
| Educação, cultura e esporte | REQ 1354/2026 | 1 | Requerimento sobre o PL 759/2026 - Modifica as Diretrizes e Bases da Educação Nacional. |
| Educação, cultura e esporte | REQ 1516/2025 | 1 | Requerimento sobre o PL 363/2025 - Altera regras da Política Nacional Aldir Blanc de fomento à cultura. |
| Educação, cultura e esporte | REQ 2780/2025 | 1 | Requerimento sobre o PL 41/2025 - Autoriza a criação de uma carteira de identificação nacional para professores no Brasil. |
| Educação, cultura e esporte | REQ 4565/2025 | 1 | Altera critérios de financiamento da alimentação escolar para considerar o custo específico das matrículas na região amazônica. |
| Educação, cultura e esporte | REQ 95/2026 | 1 | Requerimento sobre o PL 6132/2025 - Cria uma universidade federal voltada para os povos indígenas. |
| Educação, cultura e esporte | REQ 96/2026 | 1 | Requerimento sobre o PL 6133/2025 - Cria a Universidade Federal do Esporte. |
| Energia e mineração | MPV 1300/2025 | 7 | Altera diversas leis sobre o setor elétrico, tarifas de energia e fontes renováveis. |
| Energia e mineração | PL 3025/2023 | 3 | Estabelece normas mais rígidas de controle de origem, compra, venda e transporte de ouro no país. |
| Energia e mineração | MPV 1304/2025 | 2 | Altera marcos legais dos setores de energia elétrica, petróleo e gás. |
| Energia e mineração | PLP 109/2025 | 2 | Garante à Agência Nacional do Petróleo acesso a informações fiscais para fiscalização do setor. |
| Energia e mineração | PL 1182/2023 | 1 | Concede desconto na tarifa de energia elétrica para abrigos que acolhem pessoas carentes da população LGBTQIAP+. |
| Energia e mineração | PL 1303/2019 | 1 | Exige avaliação, gerenciamento e comunicação de risco ambiental nos planos de aproveitamento de jazidas. |
| Energia e mineração | PL 2780/2024 | 1 | Cria a Política Nacional de Minerais Críticos e Estratégicos e comitê gestor para fomentar o setor mineral. |
| Energia e mineração | PL 327/2021 | 1 | Institui a Política Nacional de Transição Energética e cria o programa de aceleração associado. |
| Energia e mineração | PL 4504/2023 | 1 | Cria programa de auxílio para redistribuir royalties do petróleo a municípios vizinhos a produtores. |
| Energia e mineração | REQ 3336/2026 | 1 | Requerimento sobre o PL 957/2024 - Altera leis do Código de Mineração para reformular normas do setor mineral. |
| Energia e mineração | REQ 3764/2025 | 1 | Requerimento sobre o PL 2780/2024 - Cria a Política Nacional de Minerais Críticos e Estratégicos e comitê gestor para fomentar o setor mineral. |
| Estado, política e instituições | PEC 3/2021 | 10 | Altera regras constitucionais sobre imunidades, prerrogativas e atuação de parlamentares. |
| Estado, política e instituições | PEC 32/2015 | 10 | Reduz para 16 anos a idade para maioridade civil e responsabilidade penal no Brasil. |
| Estado, política e instituições | PL 769/2024 | 9 | Cria cargos comissionados na estrutura administrativa do Supremo Tribunal Federal. |
| Estado, política e instituições | PL 2162/2023 | 8 | Concede anistia a participantes de manifestações políticas ocorridas após as eleições de 2022. |
| Estado, política e instituições | PL 3181/2025 | 8 | Cria cargos comissionados no quadro de pessoal do Superior Tribunal de Justiça. |
| Estado, política e instituições | PL 7906/2014 | 7 | Cria cargos de juiz do trabalho substituto no Tribunal Regional do Trabalho de Minas Gerais. |
| Estado, política e instituições | PL 1694/2025 | 5 | Transforma cargos vagos no quadro de pessoal do Tribunal Regional do Trabalho da 2ª Região sem gerar aumento de gastos. |
| Estado, política e instituições | PLP 177/2023 | 5 | Altera lei complementar sobre a organização político-administrativa regional. |
| Estado, política e instituições | PEC 18/2025 | 4 | Altera a Constituição para redefinir as competências da União, Estados e Municípios em segurança pública. |
| Estado, política e instituições | PEC 42/2024 | 4 | Atribui competência à Câmara dos Deputados para fiscalizar agências reguladoras. |
| Estado, política e instituições | PL 6359/2025 | 4 | Cria novas varas federais nos estados do Amazonas e de Mato Grosso do Sul. |
| Estado, política e instituições | PL 1466/2025 | 3 | Reestrutura carreiras, cargos e remunerações de servidores e empregados públicos do Poder Executivo federal. |
| Estado, política e instituições | PL 1513/2011 | 3 | Dispõe sobre a política de contratação e licenciamento de obras intelectuais financiadas pelo poder público. |
| Estado, política e instituições | PL 2829/2025 | 3 | Altera o plano de carreira e quadro de pessoal do Tribunal de Contas da União. |
| Estado, política e instituições | PL 3420/2023 | 3 | Cria estágio para estudantes de enfermagem no Corpo de Bombeiros Militar do Distrito Federal. |
| Estado, política e instituições | PL 4278/2025 | 3 | Cria cargos e define a composição do Tribunal Regional Federal da 5ª Região. |
| Estado, política e instituições | PL 5490/2025 | 3 | Cria cargos efetivos e comissionados no quadro de pessoal do Conselho Nacional de Justiça. |
| Estado, política e instituições | PEC 169/2019 | 2 | Permite a acumulação remunerada de um cargo de professor com qualquer outro cargo público. |
| Estado, política e instituições | PL 1707/2025 | 2 | Define regras excepcionais para parcerias entre o poder público e organizações da sociedade civil durante calamidades. |
| Estado, política e instituições | PL 2/2025 | 2 | Reestrutura cargos da Justiça Federal da 1ª Região e cria turma recursal no Piauí. |
| Estado, política e instituições | PL 3163/2023 | 2 | Exige sistema de votação não presencial e seguro contra fraudes nas eleições de organizações esportivas. |
| Estado, política e instituições | PL 358/2025 | 2 | Transfere temporariamente a sede do Governo Federal para Belém durante a COP 30 em 2025. |
| Estado, política e instituições | PL 4750/2025 | 2 | Altera regras das carreiras dos servidores do Poder Judiciário da União. |
| Estado, política e instituições | PLP 204/2025 | 2 | Estabelece normas para projetos estratégicos voltados à defesa nacional. |
| Estado, política e instituições | PL 1/2025 | 1 | Cria novas varas e cargos na Justiça Federal em Santa Catarina. |
| Estado, política e instituições | PL 1169/2015 | 1 | Possibilita a recontagem física de votos nas eleições em todas as esferas. |
| Estado, política e instituições | PL 1283/2024 | 1 | Garante gratuidade da justiça para todas as pessoas inscritas no Cadastro Único (CadÚnico). |
| Estado, política e instituições | PL 1382/2025 | 1 | Classifica como crime de responsabilidade o apoio a governos ou organizações que violem a democracia e direitos humanos. |
| Estado, política e instituições | PL 198/2024 | 1 | Regulamenta procedimentos jurídicos sobre divórcio e dissolução de união estável após o falecimento de um dos cônjuges. |
| Estado, política e instituições | PL 2056/2025 | 1 | Destina bens imóveis ilícitos recuperados em favelas para uso social, cultural e esportivo. |
| Estado, política e instituições | PL 2410/2022 | 1 | Altera o Código Civil para dispor sobre regras de reparação por danos à imagem. |
| Estado, política e instituições | PL 3056/2011 | 1 | Modifica a legislação sobre registros públicos e cartórios. |
| Estado, política e instituições | PL 3085/2026 | 1 | Regulamenta o julgamento de recursos especiais repetitivos pelo Superior Tribunal de Justiça. |
| Estado, política e instituições | PL 3292/2025 | 1 | Transforma cargos vagos no Tribunal Regional do Trabalho da 23ª Região sem aumentar despesas. |
| Estado, política e instituições | PL 331/2020 | 1 | Autoriza o governo federal a doar duas aeronaves de asas rotativas para o governo do Paraguai. |
| Estado, política e instituições | PL 344/2026 | 1 | Permite que parlamentares exerçam a advocacia contra órgãos públicos que não sejam os que os remuneram. |
| Estado, política e instituições | PL 3640/2023 | 1 | Regulamenta o processo e o julgamento das ações de controle de constitucionalidade no Supremo Tribunal Federal e altera o Código de Processo Civil. |
| Estado, política e instituições | PL 3879/2024 | 1 | Altera carreiras dos servidores do Ministério Público da União e do Conselho Nacional do Ministério Público. |
| Estado, política e instituições | PL 3914/2024 | 1 | Proíbe a reserva de vagas para pessoas transgênero em universidades públicas e privadas e em concursos públicos. |
| Estado, política e instituições | PL 4303/2024 | 1 | Transforma cargos vagos do Superior Tribunal de Justiça. |
| Estado, política e instituições | PL 4397/2024 | 1 | Proíbe regras em condomínios que restrinjam a locação de imóveis comerciais para partidos políticos. |
| Estado, política e instituições | PL 5865/2019 | 1 | Cria o Cadastro Nacional de Entidades do Terceiro Setor para centralizar informações sobre organizações sociais. |
| Estado, política e instituições | PL 615/2025 | 1 | Altera regras do Serviço Militar obrigatório. |
| Estado, política e instituições | PLP 13/2024 | 1 | Retira do Tribunal Superior Eleitoral a competência para expedir instruções normativas eleitorais. |
| Estado, política e instituições | PLP 143/2020 | 1 | Exclui os servidores da educação pública das restrições de gastos e pessoal impostas durante a pandemia. |
| Estado, política e instituições | PLP 223/2024 | 1 | Dá ao Congresso Nacional a competência para criar Unidades de Conservação da Natureza. |
| Estado, política e instituições | PLP 337/2017 | 1 | Altera a lei orgânica que rege a estrutura e as atribuições da Advocacia-Geral da União. |
| Estado, política e instituições | PLP 453/2017 | 1 | Permite que o Exército execute obras e serviços de engenharia sem licitação em casos específicos. |
| Estado, política e instituições | PLP 6/2024 | 1 | Regulamenta o processo simplificado de divisão de municípios para resolver conflitos de território. |
| Estado, política e instituições | REQ 1090/2026 | 1 | Requer urgência na tramitação de mensagem do Poder Executivo. |
| Estado, política e instituições | REQ 1292/2025 | 1 | Requerimento sobre o PL 769/2024 - Cria cargos comissionados na estrutura administrativa do Supremo Tribunal Federal. |
| Estado, política e instituições | REQ 1293/2025 | 1 | Requerimento sobre o PL 4303/2024 - Transforma cargos vagos do Superior Tribunal de Justiça. |
| Estado, política e instituições | REQ 1294/2025 | 1 | Requerimento sobre o PL 1/2025 - Cria novas varas e cargos na Justiça Federal em Santa Catarina. |
| Estado, política e instituições | REQ 1296/2025 | 1 | Requerimento sobre o PL 2/2025 - Reestrutura cargos da Justiça Federal da 1ª Região e cria turma recursal no Piauí. |
| Estado, política e instituições | REQ 1691/2025 | 1 | Requerimento sobre o PLP 177/2023 - Altera lei complementar sobre a organização político-administrativa regional. |
| Estado, política e instituições | REQ 2060/2025 | 1 | Requerimento sobre o PL 1694/2025 - Transforma cargos vagos no quadro de pessoal do Tribunal Regional do Trabalho da 2ª Região sem gerar aumento de gastos. |
| Estado, política e instituições | REQ 2061/2025 | 1 | Requerimento sobre o PL 7906/2014 - Cria cargos de juiz do trabalho substituto no Tribunal Regional do Trabalho de Minas Gerais. |
| Estado, política e instituições | REQ 22/2025 | 1 | Apresenta moção de repúdio à inelegibilidade de candidata à presidência na França. |
| Estado, política e instituições | REQ 2310/2025 | 1 | Requer regime de urgência para apreciar decreto legislativo que susta efeitos de norma federal. |
| Estado, política e instituições | REQ 3028/2026 | 1 | Requerimento sobre o PL 68/2025 - Amplia medidas de proteção e apoio a mulheres que sofrem violência política em espaços de poder. |
| Estado, política e instituições | REQ 3030/2025 | 1 | Requerimento sobre o PL 3084/2025 - Atualiza o plano de carreiras dos servidores do Poder Judiciário da União. |
| Estado, política e instituições | REQ 3205/2025 | 1 | Requer tramitação em regime de urgência para mensagem específica. |
| Estado, política e instituições | REQ 3387/2025 | 1 | Requer urgência para votar regras mais rígidas contra agressões físicas no Código de Ética da Câmara. |
| Estado, política e instituições | REQ 3557/2026 | 1 | Requer urgência para apreciação de projeto de decreto legislativo na Câmara dos Deputados. |
| Estado, política e instituições | REQ 3559/2025 | 1 | Requer regime de urgência para sustar resolução do Conselho Nacional dos Direitos da Criança e do Adolescente. |
| Estado, política e instituições | REQ 3624/2023 | 1 | Requer tramitação em regime de urgência para projeto de lei complementar. |
| Estado, política e instituições | REQ 3754/2025 | 1 | Requerimento sobre o PL 2829/2025 - Altera o plano de carreira e quadro de pessoal do Tribunal de Contas da União. |
| Estado, política e instituições | REQ 3818/2025 | 1 | Requerimento sobre o PEC 3/2021 - Altera regras constitucionais sobre imunidades, prerrogativas e atuação de parlamentares. |
| Estado, política e instituições | REQ 3834/2025 | 1 | Requerimento sobre o PL 2162/2023 - Concede anistia a participantes de manifestações políticas ocorridas após as eleições de 2022. |
| Estado, política e instituições | REQ 3983/2025 | 1 | Requerimento sobre o PL 4822/2025 - Regulamenta a responsabilidade individualizada dos órgãos partidários por multas eleitorais, vedando descontos em órgãos distintos. |
| Estado, política e instituições | REQ 4016/2025 | 1 | Requerimento sobre o PL 4278/2025 - Cria cargos e define a composição do Tribunal Regional Federal da 5ª Região. |
| Estado, política e instituições | REQ 4037/2025 | 1 | Requerimento sobre o PL 4750/2025 - Altera regras das carreiras dos servidores do Poder Judiciário da União. |
| Estado, política e instituições | REQ 4063/2026 | 1 | Requerimento sobre o PL 4921/2026 - Transforma cargos vagos no Tribunal Regional do Trabalho da 18ª Região sem aumento de despesas. |
| Estado, política e instituições | REQ 4344/2025 | 1 | Requer regime de urgência para criar a Bancada Cristã na Câmara dos Deputados. |
| Estado, política e instituições | REQ 4531/2026 | 1 | Requerimento sobre o PL 8132/2014 - Cria cargos de juiz e amplia a estrutura dos Tribunais Regionais Federais em várias regiões do país. |
| Estado, política e instituições | REQ 4634/2025 | 1 | Requerimento sobre o PLP 204/2025 - Estabelece normas para projetos estratégicos voltados à defesa nacional. |
| Estado, política e instituições | REQ 4790/2024 | 1 | Requerimento sobre o PL 3034/2024 - Autoriza a criação da empresa pública Companhia Docas de Alagoas. |
| Estado, política e instituições | REQ 4906/2024 | 1 | Requer regime de urgência para votação de projeto de lei na Câmara. |
| Estado, política e instituições | REQ 662/2025 | 1 | Requer regime de urgência para apreciação de projeto de lei na Câmara. |
| Homenagens e datas comemorativas | PL 6366/2019 | 8 | Cria o Dia Nacional das Defensoras e Defensores de Direitos Humanos. |
| Homenagens e datas comemorativas | PL 1856/2025 | 3 | Denomina Viaduto Papa Francisco o viaduto localizado na rodovia BR-488 em Aparecida, São Paulo. |
| Homenagens e datas comemorativas | PL 2215/2024 | 2 | Institui o Dia Nacional para a Ação Climática. |
| Homenagens e datas comemorativas | PL 2379/2023 | 2 | Institui o Dia Nacional dos Congados e Reinados no calendário oficial. |
| Homenagens e datas comemorativas | PL 4035/2023 | 2 | Institui o mês de agosto como o período de combate às desigualdades. |
| Homenagens e datas comemorativas | PL 4187/2024 | 2 | Institui o Dia Nacional da Axé Music. |
| Homenagens e datas comemorativas | PL 2119/2024 | 1 | Declara a Parada do Orgulho LGBT+ de São Paulo como patrimônio cultural imaterial do Brasil. |
| Homenagens e datas comemorativas | PL 3127/2024 | 1 | Declara Apolonio de Carvalho como patrono da luta antifascista no país. |
| Homenagens e datas comemorativas | PL 3389/2024 | 1 | Institui o Dia Nacional de Enfrentamento ao Lesbocídio. |
| Homenagens e datas comemorativas | PL 4714/2024 | 1 | Institui o Dia Nacional da Crônica Esportiva em 16 de maio. |
| Homenagens e datas comemorativas | PL 9811/2018 | 1 | Concede ao município de São João Batista, em Santa Catarina, o título de Capital Nacional da Imigração Italiana. |
| Homenagens e datas comemorativas | REQ 1658/2025 | 1 | Requerimento sobre o PL 1856/2025 - Denomina Viaduto Papa Francisco o viaduto localizado na rodovia BR-488 em Aparecida, São Paulo. |
| Homenagens e datas comemorativas | REQ 517/2025 | 1 | Requerimento sobre o PL 4187/2024 - Institui o Dia Nacional da Axé Music. |
| Meio ambiente e clima | PL 2159/2021 | 10 | Estabelece novas regras gerais para o licenciamento ambiental de empreendimentos e atividades no país. |
| Meio ambiente e clima | PL 3469/2024 | 7 | Amplia a capacidade de resposta do poder público com aeronaves e medidas contra incêndios florestais. |
| Meio ambiente e clima | PL 2225/2024 | 2 | Estabelece diretrizes para garantir o direito de crianças e adolescentes ao contato com a natureza. |
| Meio ambiente e clima | PL 5809/2025 | 2 | Modifica a legislação sobre crimes ambientais. |
| Meio ambiente e clima | PL 6969/2013 | 2 | Institui a Política Nacional para a Conservação e o Uso Sustentável do Bioma Marinho Brasileiro. |
| Meio ambiente e clima | MPV 1308/2025 | 1 | Dispõe sobre licenciamento ambiental especial para atividades e empreendimentos estratégicos. |
| Meio ambiente e clima | PL 2131/2024 | 1 | Inclui o monitoramento de eventos climáticos extremos e projeções de chuvas na política nacional de meio ambiente. |
| Meio ambiente e clima | PL 2809/2024 | 1 | Inclui diretrizes de educação sobre como reagir a desastres climáticos nas leis ambientais e de ensino. |
| Meio ambiente e clima | PL 4906/2020 | 1 | Inclui expressamente o Bioma Pantanal nos crimes ambientais de provocação de incêndio em mata ou floresta. |
| Meio ambiente e clima | PL 909/2024 | 1 | Institui o Corredor Ecológico Onça Pintada para proteção da biodiversidade no território brasileiro. |
| Meio ambiente e clima | REQ 1233/2026 | 1 | Requerimento sobre o PL 849/2025 - Reduz os limites da Área de Proteção Ambiental da Baleia Franca, em Santa Catarina. |
| Meio ambiente e clima | REQ 1376/2026 | 1 | Requerimento sobre o PL 3640/2025 - Determina o mapeamento e divulgação de dados sobre os impactos da crise climática na vida de mulheres. |
| Meio ambiente e clima | REQ 1492/2026 | 1 | Requerimento sobre o PL 2898/2025 - Estabelece regime especial de multas ambientais para pequenos produtores rurais de subsistência. |
| Meio ambiente e clima | REQ 176/2026 | 1 | Requerimento sobre o PL 3838/2024 - Exige compensação de pegada de carbono para produtos e serviços da União Europeia usando créditos de preservação ambiental. |
| Meio ambiente e clima | REQ 3762/2025 | 1 | Requerimento sobre o PL 4392/2025 - Reforça medidas de proteção ambiental e integração territorial no bioma Pantanal. |
| Meio ambiente e clima | REQ 3797/2026 | 1 | Requer urgência para apreciar decreto legislativo que susta a ampliação da Estação Ecológica de Taiamã em Mato Grosso. |
| Meio ambiente e clima | REQ 4599/2026 | 1 | Requerimento sobre o PL 4309/2021 - Institui a Política Nacional de Arborização Urbana e cria um sistema nacional de informações sobre o tema. |
| Meio ambiente e clima | REQ 4933/2024 | 1 | Requerimento sobre o PL 4870/2024 - Institui política nacional de visitação a unidades de conservação e autoriza criação de fundo privado. |
| Orçamento e contas públicas | PLP 299/2026 | 9 | Concede novos instrumentos de gestão ao Executivo federal para garantir a estabilidade macroeconômica. |
| Orçamento e contas públicas | PLP 163/2025 | 8 | Exclui gastos temporários com saúde, educação e empréstimos internacionais dos limites de despesas primárias e metas fiscais. |
| Orçamento e contas públicas | PLP 210/2024 | 8 | Altera regras do arcabouço fiscal para garantir a estabilidade econômica e o crescimento do país. |
| Orçamento e contas públicas | PEC 66/2023 | 7 | Limita o pagamento de precatórios por municípios e abre novo prazo para parcelamento de débitos previdenciários. |
| Orçamento e contas públicas | MPV 1268/2024 | 4 | Abre crédito extraordinário de R$ 938 milhões para diversos ministérios voltados à segurança, saúde, meio ambiente e assistência. |
| Orçamento e contas públicas | PLP 128/2025 | 4 | Determina a redução de no mínimo dez por cento em benefícios federais de natureza tributária e financeira. |
| Orçamento e contas públicas | PLP 121/2024 | 3 | Institui programa para renegociação de dívidas de estados e do Distrito Federal com a União. |
| Orçamento e contas públicas | PEC 302/2017 | 2 | Estabelece os Tribunais de Contas como órgãos permanentes de controle externo. |
| Orçamento e contas públicas | PL 1872/2025 | 2 | Cria fundo público para estruturação do Ministério Público da União. |
| Orçamento e contas públicas | PLP 18/2021 | 2 | Permite que serviços de resgate do Corpo de Bombeiros recebam emendas parlamentares individuais para saúde. |
| Orçamento e contas públicas | PLP 22/2025 | 2 | Estende o prazo para liquidação de restos a pagar não processados da Lei de Diretrizes Orçamentárias. |
| Orçamento e contas públicas | PLP 58/2025 | 2 | Concede prazo para estados, Distrito Federal e municípios executarem a reprogramação e transferência de recursos públicos. |
| Orçamento e contas públicas | PLP 77/2026 | 2 | Estabelece regras para benefícios tributários e despesas obrigatórias no orçamento de 2026. |
| Orçamento e contas públicas | MPV 1299/2025 | 1 | Abre crédito extraordinário de R$ 520 milhões para o Ministério da Integração e do Desenvolvimento Regional. |
| Orçamento e contas públicas | PEC 44/2024 | 1 | Destina parte dos recursos de emendas parlamentares individuais para programas e ações na área de esporte. |
| Orçamento e contas públicas | PLP 230/2025 | 1 | Proíbe o corte de recursos financeiros destinados ao fundo de universalização dos serviços de telecomunicações. |
| Orçamento e contas públicas | PLP 262/2019 | 1 | Permite que cooperativas recebam recursos dos fundos de desenvolvimento regional do Nordeste, Amazônia e Centro-Oeste. |
| Orçamento e contas públicas | PLP 74/2026 | 1 | Estabelece regras para benefícios fiscais e despesas obrigatórias no orçamento de 2026. |
| Orçamento e contas públicas | PLP 78/2015 | 1 | Altera regras e destinação de recursos do Fundo Penitenciário Nacional. |
| Orçamento e contas públicas | REQ 2672/2025 | 1 | Requerimento sobre o PL 1881/2025 - Cria fundo público para estruturação e acesso à Justiça pela Defensoria Pública da União. |
| Orçamento e contas públicas | REQ 2779/2025 | 1 | Requerimento sobre o PEC 66/2023 - Limita o pagamento de precatórios por municípios e abre novo prazo para parcelamento de débitos previdenciários. |
| Orçamento e contas públicas | REQ 30/2025 | 1 | Requerimento sobre o PLP 176/2024 - Regulamenta a formulação de programações regionais para os fundos constitucionais de financiamento do Norte, Nordeste e Centro-Oeste. |
| Orçamento e contas públicas | REQ 3288/2025 | 1 | Requerimento sobre o PLP 163/2025 - Exclui gastos temporários com saúde, educação e empréstimos internacionais dos limites de despesas primárias e metas fiscais. |
| Orçamento e contas públicas | REQ 4504/2026 | 1 | Requerimento sobre o PLP 299/2026 - Concede novos instrumentos de gestão ao Executivo federal para garantir a estabilidade macroeconômica. |
| Orçamento e contas públicas | REQ 645/2025 | 1 | Dispõe sobre a extensão de prazo para liquidação de restos a pagar não processados previstos na lei de diretrizes orçamentárias. |
| Saneamento | REQ 4624/2025 | 1 | Requerimento sobre o PL 4949/2024 - Dá prioridade em serviços de saneamento básico para municípios em situação de vulnerabilidade social. |
| Saneamento | REQ 4686/2025 | 1 | Requerimento sobre o PL 1922/2022 - Reconhece formalmente o acesso à água potável e ao esgotamento sanitário como direitos humanos fundamentais. |
| Saúde | MPV 1301/2025 | 4 | Institui o programa para ampliar o atendimento com especialistas no SUS e altera regras de saúde pública. |
| Saúde | PL 2583/2020 | 3 | Cria estratégia para estimular a produção nacional de medicamentos, insumos e equipamentos de saúde. |
| Saúde | PL 1844/2019 | 2 | Proíbe a venda de cigarros e produtos de tabaco perto de escolas e universidades. |
| Saúde | REQ 237/2024 | 2 | Requer audiência pública sobre a rede de urgência em saúde mental e atendimento psiquiátrico no Distrito Federal. |
| Saúde | REQ 28/2025 | 2 | Requer seminário para debater os perigos do uso do mercúrio em procedimentos odontológicos e impactos na saúde. |
| Saúde | PL 127/2024 | 1 | Cria programa de atendimento em saúde mental para idosos de baixa renda. |
| Saúde | PL 1822/2024 | 1 | Garante a internação imediata de jovens dependentes químicos em situação de vulnerabilidade ou risco para tratamento. |
| Saúde | PL 2093/2003 | 1 | Obriga a inclusão de avisos sobre a presença de fenilalanina em rótulos de alimentos e bulas de remédios. |
| Saúde | PL 3307/2024 | 1 | Institui capacitação para profissionais do SUS no atendimento a mulheres lésbicas e bissexuais. |
| Saúde | PL 424/2015 | 1 | Permite dispensa de licitação para a compra de hemoderivados pelo Sistema Único de Saúde. |
| Saúde | PL 9657/2018 | 1 | Garante o direito a cirurgias plásticas reparadoras pelo SUS e por planos de saúde, com ou sem implantes. |
| Saúde | REQ 284/2026 | 1 | Requerimento sobre o PL 68/2026 - Declara de interesse público os medicamentos Mounjaro e Zepbound para facilitar o licenciamento compulsório. |
| Saúde | REQ 4307/2025 | 1 | Requer urgência para projeto que autoriza a venda de medicamentos em farmácias localizadas em supermercados. |
| Saúde | REQ 5220/2025 | 1 | Requerimento sobre o PL 424/2015 - Permite dispensa de licitação para a compra de hemoderivados pelo Sistema Único de Saúde. |
| Segurança pública e justiça criminal | PL 1637/2019 | 9 | Altera regras do Código Penal sobre a aplicação de medida de segurança para pessoas consideradas inimputáveis. |
| Segurança pública e justiça criminal | PL 5582/2025 | 9 | Modifica leis penais e processuais para endurecer o combate às organizações criminosas. |
| Segurança pública e justiça criminal | PL 2876/2025 | 7 | Altera penalidades e regras referentes a disparos de arma de fogo e crimes correlatos. |
| Segurança pública e justiça criminal | PL 6020/2023 | 7 | Torna crime de descumprimento de medida protetiva a aproximação voluntária do agressor, mesmo com consentimento da vítima. |
| Segurança pública e justiça criminal | PL 1804/2015 | 4 | Aumenta a pena para o crime de vilipêndio a cadáver e o classifica como crime hediondo. |
| Segurança pública e justiça criminal | PL 2672/2025 | 4 | Aumenta penas para crimes cometidos contra médicos e profissionais da saúde. |
| Segurança pública e justiça criminal | PL 6240/2013 | 4 | Cria o crime de desaparecimento forçado de pessoa e o classifica como hediondo. |
| Segurança pública e justiça criminal | PL 603/2025 | 3 | Cria o Auxílio Vítima e altera leis penais e de execução penal para dar suporte a vítimas de crimes. |
| Segurança pública e justiça criminal | PL 1342/2019 | 2 | Aumenta a pena para o crime de invasão de domicílio no Código Penal. |
| Segurança pública e justiça criminal | PL 3914/2023 | 2 | Institui o crime de violência patrimonial contra crianças e adolescentes. |
| Segurança pública e justiça criminal | PL 667/2025 | 2 | Permite que guardas municipais adotem a nomenclatura de Polícia Municipal mediante requisitos. |
| Segurança pública e justiça criminal | PL 1112/2023 | 1 | Exige o cumprimento de 80% da pena para progressão de regime em casos de homicídio qualificado. |
| Segurança pública e justiça criminal | PL 2083/2022 | 1 | Endurece regras de execução penal para proteger mulheres vítimas de violência doméstica e tipifica a tortura psicológica nesse contexto. |
| Segurança pública e justiça criminal | PL 233/2025 | 1 | Determina a destruição imediata de drogas apreendidas guardadas na Polícia Federal por mais de dois anos. |
| Segurança pública e justiça criminal | PL 2694/2015 | 1 | Permite a terceirização de atividades desenvolvidas nos estabelecimentos prisionais. |
| Segurança pública e justiça criminal | PL 2942/2024 | 1 | Torna obrigatório o uso de monitoramento eletrônico para agressores em casos de violência doméstica. |
| Segurança pública e justiça criminal | PL 3113/2019 | 1 | Exige exame toxicológico negativo para obter posse ou porte de arma de fogo. |
| Segurança pública e justiça criminal | PL 3244/2020 | 1 | Permite que mulheres vítimas de violência doméstica ajuízem ações de família nos Juizados especializados. |
| Segurança pública e justiça criminal | PL 3535/2021 | 1 | Inclui a guarda compartilhada no crime de subtração de incapazes. |
| Segurança pública e justiça criminal | PL 3575/2024 | 1 | Garante indenização paga pela União a profissionais de segurança pública mortos ou feridos em serviço. |
| Segurança pública e justiça criminal | PL 3780/2023 | 1 | Aumenta as penas para crimes de furto, roubo, receptação e fraudes, além de criar novos tipos penais. |
| Segurança pública e justiça criminal | PL 385/2025 | 1 | Proíbe a realização de atividades comerciais dentro dos estabelecimentos prisionais. |
| Segurança pública e justiça criminal | PL 3976/2020 | 1 | Cria um cadastro de condenados por pedofilia, alterando o Estatuto da Criança e do Adolescente. |
| Segurança pública e justiça criminal | PL 4012/2023 | 1 | Proíbe o uso de armas de fogo por agentes da segurança pessoal do Presidente e de Ministros. |
| Segurança pública e justiça criminal | PL 405/2025 | 1 | Regulamenta o procedimento de revista pessoal em presídios e locais assemelhados. |
| Segurança pública e justiça criminal | PL 4120/2024 | 1 | Estabelece medidas conjuntas entre forças de segurança para combater o crime organizado transnacional. |
| Segurança pública e justiça criminal | PL 4333/2025 | 1 | Altera o Código de Processo Penal para dar mais celeridade a processos decorrentes de prisão em flagrante. |
| Segurança pública e justiça criminal | PL 4620/2024 | 1 | Aumenta penas para porte ilegal de armas e tráfico de drogas quando cometidos com o uso de drones. |
| Segurança pública e justiça criminal | PL 4709/2025 | 1 | Cria medidas de prevenção e punição ao golpe do falso advogado e fraudes eletrônicas, instituindo cadastro de condenados. |
| Segurança pública e justiça criminal | PL 4752/2024 | 1 | Cria o crime de assédio moral no Código Penal Militar. |
| Segurança pública e justiça criminal | PL 488/2019 | 1 | Torna obrigatória a aplicação de penas restritivas de direitos para condenados pelo crime de pedofilia. |
| Segurança pública e justiça criminal | PL 5038/2023 | 1 | Estabelece regras especiais para a produção de provas em processos criminais de violência sexual contra a mulher. |
| Segurança pública e justiça criminal | PL 5807/2025 | 1 | Inclui a adulteração de alimentos na lista de crimes hediondos. |
| Segurança pública e justiça criminal | PL 612/2025 | 1 | Regulamenta a permanência e o acolhimento de crianças junto às mães no sistema prisional. |
| Segurança pública e justiça criminal | PL 6415/2025 | 1 | Cria a política de assistência jurídica obrigatória para vítimas de crimes em situação de vulnerabilidade. |
| Segurança pública e justiça criminal | PL 6717/2016 | 1 | Disciplina regras específicas sobre o porte rural de arma de fogo. |
| Segurança pública e justiça criminal | PL 724/2025 | 1 | Cria o crime de narcoterrorismo na legislação penal. |
| Segurança pública e justiça criminal | PL 727/2026 | 1 | Autoriza mulheres a comprarem e portarem aerossol de extrato vegetal para legítima defesa pessoal. |
| Segurança pública e justiça criminal | PL 767/2025 | 1 | Classifica o crime de organização criminosa como hediondo, aumenta penas e restringe progressão de regime. |
| Segurança pública e justiça criminal | PL 8262/2017 | 1 | Regulamenta procedimentos para a retirada rápida de invasores de propriedades privadas. |
| Segurança pública e justiça criminal | PLP 128/2022 | 1 | Define percentual mínimo de recursos do Fundo Penitenciário Nacional destinado à capacitação de policiais penais e servidores do sistema prisional. |
| Segurança pública e justiça criminal | REQ 2275/2026 | 1 | Requerimento sobre o PL 1944/2026 - Altera regras de execução penal retomando disposições anteriores sobre progressão de regime. |
| Segurança pública e justiça criminal | REQ 2776/2025 | 1 | Requerimento sobre o PL 2859/2023 - Altera dispositivos do Código Penal Militar e do Código de Processo Penal Militar. |
| Segurança pública e justiça criminal | REQ 3690/2026 | 1 | Requerimento sobre o PL 896/2023 - Criminaliza e define punições específicas para atos de misoginia no Código Penal e na lei de crimes resultantes de preconceito. |
| Segurança pública e justiça criminal | REQ 3753/2025 | 1 | Requerimento sobre o PL 226/2024 - Altera regras do Código de Processo Penal sobre conversão de prisão em flagrante em preventiva, coleta de DNA e periculosidade. |
| Segurança pública e justiça criminal | REQ 4201/2025 | 1 | Requerimento sobre o PL 4709/2025 - Cria medidas de prevenção e punição ao golpe do falso advogado e fraudes eletrônicas, instituindo cadastro de condenados. |
| Segurança pública e justiça criminal | REQ 4248/2023 | 1 | Requerimento sobre o PL 8262/2017 - Regulamenta procedimentos para a retirada rápida de invasores de propriedades privadas. |
| Segurança pública e justiça criminal | REQ 4769/2025 | 1 | Requer urgência para tramitação de projeto de lei que altera o Código Penal. |
| Tecnologia, IA e comunicações | PL 8889/2017 | 6 | Regulamenta a oferta de serviços de streaming e conteúdo audiovisual sob demanda. |
| Tecnologia, IA e comunicações | PL 3224/2024 | 4 | Cria campanha nacional para incentivar o uso consciente de redes sociais e jogos eletrônicos. |
| Tecnologia, IA e comunicações | PL 1329/2024 | 3 | Exige fundamentação detalhada e publicidade em ordens judiciais para remoção de conteúdo ou bloqueio de perfis em redes sociais. |
| Tecnologia, IA e comunicações | MPV 1317/2025 | 2 | Reestrutura a Agência Nacional de Proteção de Dados e cria nova carreira pública para a área. |
| Tecnologia, IA e comunicações | PL 2922/2022 | 2 | Torna obrigatória a instalação de tecnologia de localização em tempo real e botão de pânico em celulares. |
| Tecnologia, IA e comunicações | PL 3947/2024 | 1 | Obriga fabricantes de celulares a alertarem usuários sobre possíveis danos à saúde causados pelos aparelhos. |
| Tecnologia, IA e comunicações | PL 4476/2023 | 1 | Regulamenta a definição, emissão e transação de moedas sociais usando tecnologia de registro distribuído. |
| Tecnologia, IA e comunicações | PL 6791/2013 | 1 | Permite direcionar recursos de multas da Anatel para investimentos em telecomunicações em municípios de baixo IDH. |
| Tecnologia, IA e comunicações | REQ 4764/2025 | 1 | Requerimento sobre o PL 3630/2025 - Permite divulgar imagens de pessoas flagradas cometendo crimes em comércios, mudando a lei de proteção de dados. |
| Trabalho e previdência | PEC 221/2019 | 4 | Reduz gradualmente a jornada máxima de trabalho semanal para 36 horas ao longo de dez anos. |
| Trabalho e previdência | PL 1546/2024 | 3 | Exige autorização formal com assinatura reconhecida para descontar mensalidades de associações em benefícios do INSS. |
| Trabalho e previdência | PL 2473/2023 | 3 | Garante direitos trabalhistas e acesso à aposentadoria especial para professores readaptados. |
| Trabalho e previdência | MPV 1296/2025 | 2 | Cria programa para gerenciar benefícios e perícias médicas no INSS. |
| Trabalho e previdência | PEC 14/2021 | 2 | Garante aposentadoria especial, sistema de proteção e vínculo empregatício regular para agentes de saúde e de endemias. |
| Trabalho e previdência | PEC 287/2016 | 2 | Altera regras constitucionais sobre a seguridade social, aposentadorias, benefícios e assistência social. |
| Trabalho e previdência | PL 1663/2023 | 2 | Revoga dispositivos da Consolidação das Leis do Trabalho. |
| Trabalho e previdência | PL 4322/2024 | 2 | Garante liberdade de manifestação política de trabalhadores no interior de empresas privadas. |
| Trabalho e previdência | PL 5756/2023 | 2 | Obriga empresas com mais de 50 funcionários a manterem vestiário feminino. |
| Trabalho e previdência | PL 5773/2019 | 2 | Padroniza o conteúdo de laudos periciais do INSS e acelera processos judiciais relativos ao auxílio-doença. |
| Trabalho e previdência | MPV 1323/2025 | 1 | Altera regras do seguro-desemprego para o pescador artesanal durante o período de defeso. |
| Trabalho e previdência | PL 1183/2019 | 1 | Regulamenta o exercício das profissões de conservador-restaurador de bens culturais e técnico em conservação. |
| Trabalho e previdência | PL 1928/2024 | 1 | Regulamenta a profissão de artista visual no país. |
| Trabalho e previdência | PL 2315/2023 | 1 | Cria programa para inserir mulheres no mercado de trabalho da construção civil. |
| Trabalho e previdência | PL 2947/2025 | 1 | Atribui às comissões de prevenção de acidentes o dever de promover educação climática nas empresas. |
| Trabalho e previdência | PL 3361/2012 | 1 | Modifica regras aplicadas a normas de trabalho portuário e de movimentação de mercadorias. |
| Trabalho e previdência | PL 3550/2015 | 1 | Torna obrigatório a realização de exames oftalmológicos periódicos em trabalhadores. |
| Trabalho e previdência | PL 3935/2008 | 1 | Regulamenta a licença-paternidade para trabalhadores da iniciativa privada. |
| Trabalho e previdência | PL 471/2019 | 1 | Regulamenta regras específicas para a contratação de aprendizes em empreendimentos da agricultura familiar. |
| Trabalho e previdência | PL 6461/2019 | 1 | Institui o Estatuto do Aprendiz para regulamentar os direitos e deveres do jovem aprendiz. |
| Trabalho e previdência | REQ 1092/2025 | 1 | Requerimento sobre o PL 785/2024 - Exige a aprovação em exame nacional de proficiência como requisito obrigatório para médicos obterem registro e exercerem a profissão. |
| Trabalho e previdência | REQ 3680/2025 | 1 | Requerimento sobre o PL 1579/2025 - Garante o direito à alimentação para entregadores que prestam serviços por aplicativo. |
| Trabalho e previdência | REQ 4363/2025 | 1 | Requerimento sobre o PL 1249/2022 - Garante licença remunerada de três dias por mês para mulheres com sintomas graves de fluxo menstrual. |
| Trabalho e previdência | REQ 4625/2025 | 1 | Requerimento sobre o PL 2947/2025 - Atribui às comissões de prevenção de acidentes o dever de promover educação climática nas empresas. |
| Trabalho e previdência | REQ 4890/2024 | 1 | Requer urgência para projeto de lei que regulamenta a profissão de alpinista industrial. |
| Trabalho e previdência | REQ 50/2026 | 1 | Requerimento sobre o PL 6601/2025 - Regulamenta a profissão de trabalhador em refeições coletivas. |
| Trabalho e previdência | REQ 5540/2025 | 1 | Requer urgência para projeto que regulamenta a profissão de doula. |
| Transporte e cidades | PL 8085/2014 | 2 | Torna obrigatória a prática de direção veicular em vias públicas na formação de novos motoristas. |
| Transporte e cidades | MPV 1343/2026 | 1 | Obriga o cadastramento de operações de transporte de cargas e a geração de código identificador para fiscalizar pisos mínimos. |
| Transporte e cidades | PEC 25/2023 | 1 | Regulamenta o direito ao transporte e autoriza criação de taxa pelo uso do sistema viário para financiar transporte coletivo. |
| Transporte e cidades | PL 420/2025 | 1 | Institui programa nacional para promover infraestruturas sustentáveis e resilientes. |
| Transporte e cidades | PL 5666/2023 | 1 | Permite o uso de cabine de segurança blindada em táxis e carros de aplicativo, prevendo financiamento. |
| Transporte e cidades | PL 720/2023 | 1 | Permite que veículos de transporte coletivo privado utilizem as faixas exclusivas de trânsito nas cidades. |
| Transporte e cidades | REQ 3877/2025 | 1 | Requerimento sobre o PL 4527/2025 - Exige estudo prévio de impacto na saúde e na mobilidade antes de autorizar transporte de passageiros por moto em aplicativos. |
| Transporte e cidades | REQ 4381/2025 | 1 | Requerimento sobre o PL 420/2025 - Institui programa nacional para promover infraestruturas sustentáveis e resilientes. |
| Transporte e cidades | REQ 5788/2025 | 1 | Requerimento sobre o PL 3278/2021 - Institui o marco legal do transporte público coletivo urbano e altera leis de mobilidade e financiamento. |
| Tributação | PEC 31/2007 | 9 | Modifica o Sistema Tributário Nacional e unifica a legislação do imposto estadual sobre circulação de mercadorias e serviços. |
| Tributação | PLP 108/2024 | 9 | Institui o Comitê Gestor do Imposto sobre Bens e Serviços e regras de distribuição da arrecadação. |
| Tributação | PL 458/2021 | 8 | Cria regime especial para atualização e regularização de bens e patrimônios lícitos no país. |
| Tributação | PEC 5/2023 | 7 | Altera as regras constitucionais de imunidade tributária para entidades específicas. |
| Tributação | PLP 68/2024 | 5 | Institui novos tributos sobre bens e serviços no âmbito da reforma tributária. |
| Tributação | PL 3965/2021 | 3 | Permite usar dinheiro arrecadado com multas de trânsito para pagar a habilitação de motoristas de baixa renda. |
| Tributação | PLP 114/2026 | 3 | Define regras para renúncias fiscais para mitigar impactos da crise no mercado de energia. |
| Tributação | PEC 72/2023 | 2 | Concede imunidade de IPVA para veículos específicos. |
| Tributação | PL 1087/2025 | 2 | Modifica as regras do imposto de renda para estabelecer alíquotas diferenciadas e tributação mínima para pessoas de alta renda. |
| Tributação | PL 3802/2024 | 2 | Altera regras de tratamento tributário sobre perdas de créditos de instituições financeiras autorizadas pelo Banco Central. |
| Tributação | PL 580/2023 | 2 | Submete a revisão de decisões judiciais tributárias definitivas a regras específicas de ação rescisória. |
| Tributação | PLP 125/2022 | 2 | Estabelece direitos e garantias fundamentais para os contribuintes perante o Fisco. |
| Tributação | PLP 14/2026 | 2 | Reduz alíquotas de PIS/Pasep e Cofins para a indústria química e petroquímica. |
| Tributação | PLP 223/2023 | 2 | Prorroga o prazo para pagamento de impostos por micro e pequenas empresas em áreas de calamidade pública. |
| Tributação | MPV 1303/2025 | 1 | Regulamenta a tributação de aplicações financeiras e ativos virtuais no país. |
| Tributação | PL 278/2026 | 1 | Cria regime especial de tributação para serviços de centros de dados. |
| Tributação | PL 3179/2024 | 1 | Cria nova taxa de fiscalização e concede indenizações a auditores fiscais federais agropecuários. |
| Tributação | PL 3943/2024 | 1 | Concede incentivos no Imposto Territorial Rural para proprietários que previnem e combatem incêndios florestais. |
| Tributação | PL 6155/2026 | 1 | Cria imposto sobre grandes empresas da economia digital que exploram dados e atenção digital. |
| Tributação | PLP 124/2022 | 1 | Estabelece normas gerais para solução de controvérsias e processos administrativos em matéria tributária. |
| Tributação | PLP 167/2024 | 1 | Permite que micro e pequenas empresas do Simples Nacional aproveitem créditos tributários na exportação de bens. |
| Tributação | PLP 21/2026 | 1 | Institui regime especial de tributação unificada para associações esportivas sem fins lucrativos. |
| Tributação | PLP 55/2026 | 1 | Concede isenção de ISS para a organização e realização da Copa do Mundo Feminina de Futebol de 2027. |
| Tributação | PLP 80/2026 | 1 | Prorroga a isenção do adicional ao frete para navegação com origem ou destino no Norte e Nordeste. |
| Tributação | PLP 92/2024 | 1 | Define que o ISS sobre serviços de guincho, guindaste e içamento é devido no local da execução da obra. |
| Tributação | REQ 309/2026 | 1 | Requerimento sobre o PLP 14/2026 - Reduz alíquotas de PIS/Pasep e Cofins para a indústria química e petroquímica. |
| Tributação | REQ 3789/2025 | 1 | Requerimento sobre o PLP 125/2022 - Estabelece direitos e garantias fundamentais para os contribuintes perante o Fisco. |
| Tributação | REQ 3839/2025 | 1 | Requerimento sobre o PLP 104/2025 - Isenta a sardinha em conserva dos novos impostos sobre consumo da reforma tributária na cesta básica. |
| Tributação | REQ 4140/2024 | 1 | Requerimento sobre o PL 3802/2024 - Altera regras de tratamento tributário sobre perdas de créditos de instituições financeiras autorizadas pelo Banco Central. |
| Tributação | REQ 4638/2026 | 1 | Requerimento sobre o PL 6155/2026 - Cria imposto sobre grandes empresas da economia digital que exploram dados e atenção digital. |
| Tributação | REQ 4954/2024 | 1 | Requerimento sobre o PL 3802/2024 - Altera regras de tratamento tributário sobre perdas de créditos de instituições financeiras autorizadas pelo Banco Central. |
| Tributação | REQ 4990/2024 | 1 | Requerimento sobre o PEC 31/2007 - Modifica o Sistema Tributário Nacional e unifica a legislação do imposto estadual sobre circulação de mercadorias e serviços. |

## Limitações

- **Poucas votações nominais** (802 em 180 dias, num ano eleitoral). As perguntas 1, 2 e 4 têm uma base pequena.
- **Não votar não é faltar:** a API lista só quem votou. Faltas exigiriam a lista de presença, que não foi extraída.
- **Partido do voto:** as análises usam `fato_voto.sk_partido`, o partido no momento do voto, e não o partido atual do deputado.
- **Coesão pela maioria simples:** abstenção e obstrução ficam de fora da conta.
- **Tema da IA:** PL, PLP, MPV, PEC, REQ e SLD são classificados. Um REQ que cita um projeto da base herda o tema dele. Votações de outros tipos (como PDL) aparecem como "Não classificado".
