# Piloto da classificação temática (v1)

- Modelo: `gemini-3.5-flash-lite` (free tier), temperatura 0, raciocínio `minimal`
- Prompt: `prompts/classificacao_v1.md` (2324 tokens de instruções por chamada)
- Chamadas: 1 | tokens de entrada: 2743 | tokens de saída (com raciocínio): 515
- Custo no plano pago: US$ 0.00211 (US$ 0.3 / 2.5 por 1 milhão de tokens de entrada / saída)
- Sem classificação: 0

## Resultados

### PL 2629361

> Institui o Dia Nacional de Conscientização sobre o Vírus Linfotrópico de Células T Humanas (HTLV).

- **Tema principal (IA):** Homenagens e datas comemorativas
- **Secundários (IA):** Saúde
- **Resumo (IA):** Cria o Dia Nacional de Conscientização sobre o HTLV, um vírus que pode afetar a imunidade e o sistema nervoso.
- **Confiança:** alta
- **Temas oficiais da Câmara:** Direitos Humanos e Minorias (relev. 0), Homenagens e Datas Comemorativas (relev. 0), Saúde (relev. 0)
- **Concordância:** ampla sim, estrita sim

### PL 2629940

> Institui a Política Nacional de Transição Profissional Tecnológica – PNTPT, destinada à preparação, proteção e requalificação dos trabalhadores diante dos impactos da automação, da inteligência artificial e das novas tecnologias no mercado de trabalho.

- **Tema principal (IA):** Trabalho e previdência
- **Secundários (IA):** Tecnologia, IA e comunicações
- **Resumo (IA):** Cria uma política para requalificar e proteger trabalhadores afetados pela automação e inteligência artificial.
- **Confiança:** alta
- **Temas oficiais da Câmara:** Ciência, Tecnologia e Inovação (relev. 0), Educação (relev. 0), Indústria, Comércio e Serviços (relev. 0), Trabalho e Emprego (relev. 0)
- **Concordância:** ampla sim, estrita sim

### PL 2630724

> Institui tratamento tributário diferenciado para os profissionais de segurança pública dos Estados, do Distrito Federal e dos Municípios, mediante isenção do Imposto sobre a Renda da Pessoa Física incidente sobre os rendimentos de natureza militar, e dá outras providências.

- **Tema principal (IA):** Tributação
- **Secundários (IA):** Segurança pública e justiça criminal
- **Resumo (IA):** Isenta do imposto de renda os rendimentos de profissionais de segurança pública e militares.
- **Confiança:** alta
- **Temas oficiais da Câmara:** Finanças Públicas e Orçamento (relev. 0), Defesa e Segurança (relev. 0), Trabalho e Emprego (relev. 0)
- **Concordância:** ampla sim, estrita sim

### MPV 2632301

> Abre crédito extraordinário, em favor do Ministério do Meio Ambiente e Mudança do Clima, no valor de R$ 337.483.432,00, para os fins que especifica.

- **Tema principal (IA):** Orçamento e contas públicas
- **Secundários (IA):** Meio ambiente e clima
- **Resumo (IA):** Abre crédito extraordinário de R$ 337 milhões para o Ministério do Meio Ambiente e Mudança do Clima.
- **Confiança:** alta
- **Temas oficiais da Câmara:** Finanças Públicas e Orçamento (relev. 0), Meio Ambiente e Desenvolvimento Sustentável (relev. 1)
- **Concordância:** ampla sim, estrita sim

### PL 2637474

> Altera a Lei nº 11.445, de 5 de janeiro de 2007, para instituir a Política Nacional de Modicidade Tarifária dos Serviços de Esgotamento Sanitário, estabelecer o teto nacional de referência correspondente a 30% da tarifa de abastecimento de água, fortalecer a transparência regulatória, assegurar a proporcionalidade da cobrança e proteger os direitos dos usuários dos serviços públicos de saneamento básico.

- **Tema principal (IA):** Saneamento
- **Secundários (IA):** —
- **Resumo (IA):** Define regras para limitar o preço da tarifa de esgoto a 30% do valor da conta de água.
- **Confiança:** alta
- **Temas oficiais da Câmara:** Cidades e Desenvolvimento Urbano (relev. 0), Direito e Defesa do Consumidor (relev. 0), Energia, Recursos Hídricos e Minerais (relev. 0), Finanças Públicas e Orçamento (relev. 0)
- **Concordância:** ampla sim, estrita sim

## Estimativa de custo no plano pago

Medida no piloto: 84 tokens de entrada e 103 de saída por proposição, além das instruções (uma vez por chamada, com 20 proposições por chamada).

| Período | Proposições | Chamadas | Tokens entrada | Tokens saída | Custo (US$) |
|---|---|---|---|---|---|
| 30 dias | 544 | 28 | 110659 | 56032 | 0.1733 |
| 180 dias | 3263 | 164 | 654575 | 336089 | 1.0366 |

30 dias = volume médio de 30 dias do período de 180 dias (PL, PLP, MPV e PEC da silver).
