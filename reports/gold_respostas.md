# Camada gold: respostas com os dados atuais

Gerado em 01/12/2026 por `python -m src.relatorio_gold`, direto do schema `gold` no Supabase. Para atualizar, rode o comando de novo.

## O modelo hoje

| Tabela | Linhas |
|---|---|
| dim_data | 9.131 |
| dim_partido | 28 |
| dim_deputado | 648 |
| dim_proposicao | 6.783 |
| fato_votacao | 4.280 |
| fato_voto | 16.180 |

- **Votações ligadas a uma proposição da base:** 4.280 de 4.280.
  - pelo campo da API (`uriProposicaoObjeto`): 1.238
  - pelo id da votação (`PROPOSIÇÃO-N`): 3.042
- **Votações nominais** (com voto de cada deputado): 52, das quais **51** têm tema da Camada de IA. As demais são de tipos que a IA não classifica (como PDL).

## 1. Como cada partido votou?

Exemplo: a votação nominal com mais votos do último mês com votação nominal (2026-11).

- **PLP 299/2026** (Orçamento e contas públicas), 23/11/2026, votação `2655570-39`: aprovada, 497 votos.
- Aprovado o Projeto de Lei Complementar nº 299, de 2026, ressalvados os destaques. Sim: 353; Não: 128; Abstenção: 5; Total: 486.

| Partido | Sim | Não | Abstenção | Obstrução | % sim |
|---|---|---|---|---|---|
| PL | 7 | 86 | 0 | 0 | 8 |
| PT | 64 | 0 | 2 | 0 | 100 |
| UNIÃO | 44 | 6 | 0 | 0 | 88 |
| PSD | 42 | 5 | 0 | 0 | 89 |
| PP | 33 | 12 | 0 | 0 | 73 |
| REPUBLICANOS | 36 | 4 | 0 | 0 | 90 |
| MDB | 33 | 4 | 0 | 0 | 89 |
| PODE | 23 | 4 | 0 | 0 | 85 |
| PSB | 17 | 0 | 0 | 0 | 100 |
| PSDB | 15 | 1 | 0 | 0 | 94 |
| PSOL | 0 | 0 | 3 | 10 | – |
| PCdoB | 9 | 0 | 0 | 0 | 100 |
| PDT | 9 | 0 | 0 | 0 | 100 |
| PV | 6 | 0 | 0 | 0 | 100 |
| NOVO | 0 | 5 | 0 | 0 | 0 |
| AVANTE | 4 | 0 | 0 | 0 | 100 |
| PRD | 3 | 0 | 0 | 0 | 100 |
| REDE | 3 | 0 | 0 | 0 | 100 |
| SOLIDARIEDADE | 3 | 0 | 0 | 0 | 100 |
| CIDADANIA | 2 | 0 | 0 | 0 | 100 |
| MISSÃO | 0 | 1 | 0 | 0 | 0 |

Todas as votações nominais de 2026-11:

| Dia | Proposição | Descrição | Resultado | Sim | Não |
|---|---|---|---|---|---|
| 04/11 | PL 5275/2023 | Rejeitado o Requerimento de Retirada de Pauta. Resultado: 6 votos 'Sim', 9 votos 'Não'. Qu | rejeitada | 6 | 9 |
| 04/11 | PL 3307/2024 | Rejeitado o Requerimento de Retirada de Pauta. Resultado: 4 votos 'Sim', 9 votos 'Não'. Qu | rejeitada | 4 | 9 |
| 04/11 | PL 3389/2024 | Rejeitado o Requerimento de Retirada de Pauta. Resultado: 3 votos 'Sim', 9 votos 'Não'. Qu | rejeitada | 3 | 9 |
| 04/11 | PL 3914/2024 | Rejeitado o Requerimento de Retirada de Pauta. Resultado: 1 voto 'Sim', 10 votos 'Não'. Qu | rejeitada | 1 | 10 |
| 11/11 | PL 5756/2023 | Rejeitado o Requerimento de Retirada de Pauta. Resultado: 7 votos "Sim", 12 votos "Não". Q | rejeitada | 7 | 12 |
| 23/11 | PLP 299/2026 | Rejeitado o Requerimento. Sim: 127; Não: 347; Abstenção: 7; Total: 481. | rejeitada | 127 | 347 |
| 23/11 | PLP 299/2026 | Aprovado o Projeto de Lei Complementar nº 299, de 2026, ressalvados os destaques. Sim: 353 | aprovada | 353 | 128 |
| 23/11 | PLP 299/2026 | Rejeitadas as Emendas de Plenário. Sim: 129; Não: 319; Abstenção: 4; Total: 452. | rejeitada | 129 | 319 |
| 23/11 | PLP 299/2026 | Mantido o texto. Sim: 413; Não: 29; Total: 442. | sem resultado | 413 | 29 |
| 23/11 | PLP 299/2026 | Rejeitada a Emenda de Plenário nº 23. Sim: 146; Não: 315; Abstenção: 1; Total: 462. | rejeitada | 146 | 315 |
| 23/11 | PLP 299/2026 | Rejeitada a Emenda de Plenário nº 38. Sim: 172; Não: 282; Abstenção: 2; Total: 456. | rejeitada | 172 | 282 |
| 23/11 | PLP 299/2026 | Mantido o texto. Sim: 333; Não: 138; Abstenção: 1; Total: 472. | sem resultado | 333 | 138 |
| 23/11 | PLP 299/2026 | Mantido o texto. Sim: 310; Não: 132; Total: 442. | sem resultado | 310 | 132 |
| 23/11 | PLP 299/2026 | Mantido o texto. Sim: 319; Não: 127; Abstenção: 1; Total: 447. | sem resultado | 319 | 127 |
| 23/11 | REQ 4504/2026 | Aprovado o Requerimento de Urgência (Art. 155 do RICD). Sim: 318; Não: 135; Abstenção: 6;  | aprovada | 318 | 135 |
| 24/11 | PL 1969/2022 | Aprovado o Substitutivo ao Projeto de Lei nº 1.969, de 2022, da Comissão de Direitos Human | aprovada | 292 | 147 |
| 24/11 | PL 344/2026 | Aprovado o Parecer com o seguinte resultado: 32 votos "Sim", 7 votos "Não". Quórum de vota | aprovada | 32 | 7 |
| 25/11 | PL 4887/2023 | Aprovado o Substitutivo ao Projeto de Lei nº 4.887, de 2023, adotado pela relatora da Comi | aprovada | 320 | 102 |

## 2. Os partidos votam unidos? Quem mais vota contra o próprio partido?

**Coesão** é a porcentagem dos votos (sim ou não) iguais ao voto da maioria do partido naquela votação. A tabela mostra os partidos com pelo menos 200 votos.

| Partido | Votos sim/não | % com a maioria do partido |
|---|---|---|
| PCdoB | 379 | 99,5 |
| PT | 2.085 | 99,1 |
| PSOL | 379 | 98,9 |
| PDT | 298 | 97,3 |
| PSB | 531 | 96 |
| PL | 3.051 | 94,3 |
| PSDB | 530 | 92,6 |
| PSD | 1.403 | 89 |
| REPUBLICANOS | 1.260 | 88,8 |
| UNIÃO | 1.590 | 88,1 |
| MDB | 1.049 | 87,7 |
| PP | 1.320 | 83,9 |
| PODE | 815 | 81,1 |

Deputados que mais votaram diferente da maioria do partido (com pelo menos 20 votos, em votações com pelo menos 5 votos do partido):

| Deputado | Partido no voto | Votos | Contra a maioria | % contra |
|---|---|---|---|---|
| João Carlos Bacelar | PL | 24 | 19 | 79,2 |
| Sargento Portugal | PODE | 34 | 24 | 70,6 |
| Guilherme Derrite | PP | 22 | 14 | 63,6 |
| Any Ortiz | PP | 30 | 19 | 63,3 |
| Evair Vieira de Melo | REPUBLICANOS | 30 | 16 | 53,3 |
| Geovania de Sá | REPUBLICANOS | 32 | 17 | 53,1 |
| Paulo Litro | UNIÃO | 32 | 17 | 53,1 |
| Pezenti | MDB | 34 | 18 | 52,9 |
| Pedro Lupion | REPUBLICANOS | 23 | 12 | 52,2 |
| Clarissa Tércio | PP | 35 | 18 | 51,4 |

## 3. Quantas votações foram aprovadas, por mês e por tipo?

| Mês | Votações | Aprovadas | Rejeitadas | Nominais |
|---|---|---|---|---|
| 2026-06 | 702 | 680 | 19 | 14 |
| 2026-07 | 784 | 776 | 8 | 9 |
| 2026-08 | 521 | 512 | 9 | 5 |
| 2026-09 | 303 | 286 | 14 | 3 |
| 2026-10 | 108 | 103 | 4 | 3 |
| 2026-11 | 1.862 | 1.824 | 34 | 18 |

Por tipo de proposição (combinações com pelo menos 30 votações no mês). A maior parte das votações é simbólica, em comissões, sem voto de cada deputado.

| Mês | Tipo | Votações | Aprovadas |
|---|---|---|---|
| 2026-06 | PL | 305 | 295 |
| 2026-06 | REQ | 207 | 206 |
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
| 2026-10 | PL | 48 | 48 |
| 2026-10 | REQ | 43 | 43 |
| 2026-11 | PL | 724 | 713 |
| 2026-11 | REQ | 286 | 286 |
| 2026-11 | SLD | 271 | 258 |
| 2026-11 | TVR | 245 | 245 |
| 2026-11 | PDL | 226 | 226 |

## 4. Como cada partido votou em cada tema? (Camada de IA)

Porcentagem de votos "sim" (entre sim e não) nas votações nominais, pelo tema da IA da proposição votada. Partidos com as maiores bancadas.

| Tema | PL | PT | UNIÃO | PP | PSD | MDB | REPUBLICANOS | PSOL |
|---|---|---|---|---|---|---|---|---|
| Direitos humanos e assistência social | 41 | 98 | 84 | 85 | 96 | 74 | 93 | 91 |
| Economia, negócios e consumidor | 61 | 43 | 44 | 61 | 60 | 63 | 62 | 42 |
| Educação, cultura e esporte | 100 | 0 | 0 | 80 | 33 | 50 | 80 | – |
| Energia e mineração | 99 | 0 | 90 | 97 | 85 | 88 | 95 | 0 |
| Estado, política e instituições | 62 | 69 | 68 | 64 | 71 | 70 | 63 | 68 |
| Homenagens e datas comemorativas | – | 0 | 100 | – | – | – | – | 0 |
| Meio ambiente e clima | 99 | 0 | 86 | 93 | 82 | 85 | 95 | 0 |
| Orçamento e contas públicas | 54 | 60 | 64 | 64 | 64 | 64 | 65 | 31 |
| Saúde | 19 | 81 | 80 | 76 | 95 | 85 | 83 | 67 |
| Segurança pública e justiça criminal | 2 | 100 | 70 | 71 | 78 | 86 | 48 | 100 |
| Trabalho e previdência | 93 | 0 | 27 | 78 | 17 | 0 | 57 | 0 |
| Transporte e cidades | 1 | 0 | 5 | 4 | 3 | 7 | 3 | 0 |
| Tributação | 71 | 51 | 57 | 56 | 57 | 57 | 59 | 0 |

**Leia com cuidado:** cada célula soma todas as votações nominais daquele tema, que incluem emendas, destaques e requerimentos sobre a proposição, não só o texto principal. Votar "não" numa emenda pode ser apoiar o projeto. Use como indicador e confira votação por votação (pergunta 1) antes de concluir a posição de um partido.

Proposições por trás de cada tema:

| Tema | Proposição | Votações nominais | Resumo (IA) |
|---|---|---|---|
| Direitos humanos e assistência social | PL 1969/2022 | 1 | Reconhece a responsabilidade do Estado no desaparecimento de vítimas da Chacina de Acari e define reparações. |
| Direitos humanos e assistência social | PL 4887/2023 | 1 | Cria protocolo para acolher vítimas de discriminação racial em escolas. |
| Direitos humanos e assistência social | PL 5275/2023 | 1 | Define o sexo biológico como critério exclusivo para políticas públicas e organização governamental. |
| Direitos humanos e assistência social | PLP 41/2026 | 1 | Cria o sistema nacional de combate à violência contra mulheres e destina recursos para ações de proteção. |
| Economia, negócios e consumidor | PL 4133/2023 | 2 | Estabelece diretrizes para a formulação da política industrial, tecnológica e de comércio exterior. |
| Economia, negócios e consumidor | PLP 186/2026 | 2 | Atualiza o limite de receita e o número de empregados para o enquadramento como Microempreendedor Individual. |
| Economia, negócios e consumidor | PL 4507/2024 | 1 | Estabelece prazo máximo de trinta dias para empresas de grande porte pagarem micro, pequenas e médias empresas. |
| Economia, negócios e consumidor | PLP 281/2019 | 1 | Estabelece regimes de resolução para instituições financeiras, de seguros e de mercado de capitais reguladas. |
| Educação, cultura e esporte | PL 5414/2016 | 2 | Altera normas da Lei de Diretrizes e Bases da Educação Nacional aplicáveis à educação a distância. |
| Energia e mineração | REQ 3336/2026 | 1 | Requerimento sobre o PL 957/2024 - Altera leis do Código de Mineração para reformular normas do setor mineral. |
| Estado, política e instituições | PEC 32/2015 | 4 | Reduz para 16 anos a idade para maioridade civil e responsabilidade penal no Brasil. |
| Estado, política e instituições | PL 3085/2026 | 1 | Regulamenta o julgamento de recursos especiais repetitivos pelo Superior Tribunal de Justiça. |
| Estado, política e instituições | PL 344/2026 | 1 | Permite que parlamentares exerçam a advocacia contra órgãos públicos que não sejam os que os remuneram. |
| Estado, política e instituições | PL 3914/2024 | 1 | Proíbe a reserva de vagas para pessoas transgênero em universidades públicas e privadas e em concursos públicos. |
| Estado, política e instituições | PLP 337/2017 | 1 | Altera a lei orgânica que rege a estrutura e as atribuições da Advocacia-Geral da União. |
| Estado, política e instituições | REQ 3557/2026 | 1 | Requer urgência para apreciação de projeto de decreto legislativo na Câmara dos Deputados. |
| Estado, política e instituições | REQ 4063/2026 | 1 | Requerimento sobre o PL 4921/2026 - Transforma cargos vagos no Tribunal Regional do Trabalho da 18ª Região sem aumento de despesas. |
| Homenagens e datas comemorativas | PL 3389/2024 | 1 | Institui o Dia Nacional de Enfrentamento ao Lesbocídio. |
| Meio ambiente e clima | REQ 1233/2026 | 1 | Requerimento sobre o PL 849/2025 - Reduz os limites da Área de Proteção Ambiental da Baleia Franca, em Santa Catarina. |
| Meio ambiente e clima | REQ 1492/2026 | 1 | Requerimento sobre o PL 2898/2025 - Estabelece regime especial de multas ambientais para pequenos produtores rurais de subsistência. |
| Meio ambiente e clima | REQ 3797/2026 | 1 | Requer urgência para apreciar decreto legislativo que susta a ampliação da Estação Ecológica de Taiamã em Mato Grosso. |
| Orçamento e contas públicas | PLP 299/2026 | 9 | Concede novos instrumentos de gestão ao Executivo federal para garantir a estabilidade macroeconômica. |
| Orçamento e contas públicas | PLP 230/2025 | 1 | Proíbe o corte de recursos financeiros destinados ao fundo de universalização dos serviços de telecomunicações. |
| Orçamento e contas públicas | PLP 74/2026 | 1 | Estabelece regras para benefícios fiscais e despesas obrigatórias no orçamento de 2026. |
| Orçamento e contas públicas | REQ 4504/2026 | 1 | Requerimento sobre o PLP 299/2026 - Concede novos instrumentos de gestão ao Executivo federal para garantir a estabilidade macroeconômica. |
| Saúde | PL 3307/2024 | 1 | Institui capacitação para profissionais do SUS no atendimento a mulheres lésbicas e bissexuais. |
| Saúde | PL 424/2015 | 1 | Permite dispensa de licitação para a compra de hemoderivados pelo Sistema Único de Saúde. |
| Saúde | PL 9657/2018 | 1 | Garante o direito a cirurgias plásticas reparadoras pelo SUS e por planos de saúde, com ou sem implantes. |
| Segurança pública e justiça criminal | REQ 3690/2026 | 1 | Requer urgência para votação de projeto que pune crimes praticados em razão de misoginia. |
| Trabalho e previdência | PL 1183/2019 | 1 | Regulamenta o exercício das profissões de conservador-restaurador de bens culturais e técnico em conservação. |
| Trabalho e previdência | PL 1928/2024 | 1 | Regulamenta a profissão de artista visual no país. |
| Trabalho e previdência | PL 5756/2023 | 1 | Obriga empresas com mais de 50 funcionários a manterem vestiário feminino. |
| Transporte e cidades | MPV 1343/2026 | 1 | Obriga o cadastramento de operações de transporte de cargas e a geração de código identificador para fiscalizar pisos mínimos. |
| Tributação | PLP 114/2026 | 3 | Define regras para renúncias fiscais para mitigar impactos da crise no mercado de energia. |
| Tributação | PLP 80/2026 | 1 | Prorroga a isenção do adicional ao frete para navegação com origem ou destino no Norte e Nordeste. |

## Limitações

- **Poucas votações nominais** (52 em 180 dias, num ano eleitoral). As perguntas 1, 2 e 4 têm uma base pequena.
- **Não votar não é faltar:** a API lista só quem votou. Faltas exigiriam a lista de presença, que não foi extraída.
- **Partido do voto:** as análises usam `fato_voto.sk_partido`, o partido no momento do voto, e não o partido atual do deputado.
- **Coesão pela maioria simples:** abstenção e obstrução ficam de fora da conta.
- **Tema da IA:** PL, PLP, MPV, PEC, REQ e SLD são classificados. Um REQ que cita um projeto da base herda o tema dele. Votações de outros tipos (como PDL) aparecem como "Não classificado".
