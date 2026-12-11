# Roteiro do pitch: Radar Legislativo (10 minutos)

**Formato:** o próprio dashboard é a apresentação. Abra `dashboard/radar_legislativo.html`, clique
em **▶ Apresentar** (tela cheia) e troque de tela com **← →** ou com as teclas **1 a 7**.
Os números abaixo são de 11/12/2026; se o painel for regenerado, **leia o número da tela**, não o
deste roteiro.

| # | Slide | Tempo | Acumulado |
|---|---|---|---|
| 1 | O problema | 1:00 | 1:00 |
| 2 | O pipeline | 1:30 | 2:30 |
| 3 | Demo: o que os dados mostram | 4:00 | 6:30 |
| 4 | A IA: dá para confiar? | 1:30 | 8:00 |
| 5 | Limitações | 1:00 | 9:00 |
| 6 | Próximo passo | 1:00 | 10:00 |

---

## Slide 1: O problema (1:00)

**O que mostrar:** a tela **1 Panorama**, com o período **2 anos** escolhido no topo (o painel abre
em 2026; todos os números deste roteiro são da visão "2 anos").

**Fala:**
> "Os dados da Câmara são abertos, mas não respondem sozinhos a perguntas simples. De que tratam
> os projetos? A Câmara tem uma lista de temas administrativa e, em 40% das proposições, não diz qual
> é o tema principal. Como o meu deputado votou? Na maioria das votações, não há registro. E quanto
> ele gasta? A cota parlamentar é pública, mas nota por nota.
>
> O Radar Legislativo junta, limpa e organiza esses dados todo dia e responde a essas perguntas
> num painel. Um primeiro achado: em 2 anos, a Câmara fez mais de 24 mil votações e aprovou 96%.
> Aprovar é a regra. O filtro de verdade é o que entra na pauta.
>
> E dá para comparar os anos: em 2026, ano de eleição, 9 partidos votaram mais vezes com o Governo
> do que em 2025. O PRD foi de 51% para 70%."

*(aponte o quadro **2025 × 2026** no Panorama; no topo, os botões 2025 e 2026 mostram cada ano
separado)*

---

## Slide 2: O pipeline (1:30)

**O que mostrar:** a tela **7 Sobre os dados**, no quadro "Como os dados chegam aqui". Se houver
tempo, o diagrama do README.

**Fala:**
> "Todo dia às 6h, o n8n dispara o GitHub Actions. Ele roda mais de 230 testes e, se passarem, busca na API
> da Câmara só o que mudou. É uma arquitetura medalhão:
> - a **bronze** guarda o JSON cru, sem alterar;
> - a **silver** tem as tabelas limpas no Postgres do Supabase;
> - a **IA** dá um tema a cada proposição;
> - a **gold** é um modelo estrela, com dois fatos (votação e voto) e quatro dimensões.
>
> Cada carga é uma transação única: se algo falha, o banco fica como estava, e a próxima execução
> continua de onde parou. No fim, um alerta chega no Telegram."
>
> *(se der tempo, mostre `docs/prints/n8n_execucao.png` e `docs/prints/telegram_alerta_10dez.png`)*
>
> "No n8n, a execução das 6h de 10/12: cada etapa com um ✓, do disparo até o Telegram, sem ninguém
> mexer."
>
> "Este é o alerta real de 10/12: 148 proposições e 322 votações novas. E ele avisa quando algo
> dá errado: nesse dia o Gemini estava fora do ar, a carga seguiu e a IA terminou depois, do ponto
> em que parou."
>
> "Uma decisão de que me orgulho: **conferir contra a fonte**. Comparando o total de votações da API
> com o banco mês a mês, descobri que a própria API ignora o último dia de cada consulta: 879
> votações tinham ficado de fora. Corrigi a extração, recuperei tudo, e hoje os totais batem."

---

## Slide 3: Demo: o que os dados mostram (4:00)

**O que mostrar:** as telas **2 a 6**, cerca de 45 segundos cada. Em cada tela, leia **a manchete**
e aponte **o que está em destaque** no gráfico: só o que a manchete cita tem cor.

**Fala (uma frase por tela):**

- **2 Prioridades:**
  > "Em 2 anos, a Câmara votou 619 projetos de Homenagens e datas comemorativas e só 407 de Estado,
  > política e instituições, mesmo com quase o dobro de propostas sobre o Estado. Homenagens são 5%
  > do que se propõe e 9% do que se vota."
- **3 Calendário eleitoral:**
  > "Em outubro de 2026, mês da eleição, foram 220 votações: 88% menos que em outubro de 2025. O
  > calendário eleitoral pesa."
- **4 Transparência:**
  > "Cada quadradinho é 1% das votações. Em quase 97% delas, não existe registro de como o seu
  > deputado votou: são votações simbólicas."
- **5 Quem decide:**
  > "Classifiquei os partidos em duas camadas: a ideologia vem de uma pesquisa acadêmica com
  > cientistas políticos, e o comportamento vem do voto, comparado à orientação do governo. O centro
  > ideológico está vazio, que é o achado da pesquisa. E quem vence é a direita independente, com
  > 99% das votações. A direita de oposição, PL e NOVO, fica do lado vencedor em só 47%."
- **6 Cota parlamentar:**
  > "Em 24 meses, os deputados usaram R$ 505 milhões da cota, e divulgação do mandato é 37% disso.
  > Como o teto da cota muda com a distância até Brasília, comparo cada deputado com a mediana do
  > seu estado."
  >
  > **Escolha um deputado no seletor** e mostre a diferença para a mediana.

---

## Slide 4: A IA: dá para confiar? (1:30)

**O que mostrar:** a tela **7 Sobre os dados**: os cartões do topo, o gráfico da revisão manual e
o quadro "Quanto custa a IA".

**Fala:**
> "A IA, o Gemini Flash-Lite, classifica cada proposição com uma lista fixa de 16 temas e um prompt
> versionado, com temperatura zero e saída JSON validada. Assim, todo mundo usa o mesmo critério.
>
> Medi a qualidade de dois jeitos:
> - contra os temas oficiais da Câmara, a concordância é de 93%;
> - numa revisão manual de 60 casos sorteados, 95% estavam certos e nenhum errado.
>
> E o custo foi zero, no plano gratuito. No plano pago, classificar os 2 anos inteiros custaria
> poucos dólares: menos de 30 centavos de dólar por mil proposições, e manter em dia custaria
> centavos por mês. Quase todo o custo vem da resposta do modelo, não do texto que eu mando."
>
> *(mostre o quadro **"Quanto custa a IA"**: US$ 6,57 para classificar os 2 anos, US$ 0,26 por mil
> proposições e cerca de US$ 0,29 por mês para manter em dia)*

---

## Slide 5: Limitações (1:00)

**O que mostrar:** o quadro **Limitações**, na tela **7 Sobre os dados**.

**Fala:**
> "Três limitações, ditas com franqueza:
> - só 802 das 24 mil votações são nominais, então a análise de voto tem uma base menor do que o
>   total sugere;
> - a revisão manual tem 60 casos, com margem de cerca de 5 pontos, e a maioria foi julgada pela
>   própria IA, conferida por mim nos casos duvidosos;
> - a API não informa ausências, e a cota parlamentar não é o custo total do deputado: ela não
>   inclui salário nem assessores."

---

## Slide 6: Próximo passo (1:00)

**O que mostrar:** a tela **1 Panorama**, para fechar no início.

**Fala:**
> "Os próximos passos são três:
> - um 17º tema de IA para direito de família e direito civil, que hoje caem em 'Estado' (seria a
>   versão 2 do prompt, comparável com a 1 no banco);
> - acompanhar o projeto até virar lei, porque hoje uma votação é só uma etapa;
> - investigar por que a cota parlamentar cai na campanha.
>
> O Radar Legislativo roda sozinho todo dia, com testes, conferências e alerta, e transforma dados
> abertos em respostas que qualquer eleitor entende. Obrigado."

---

## Checklist antes de apresentar

- [ ] Regenerar o painel (`python -m src.dashboard`) e conferir os números de cada manchete.
- [ ] Escolher o período **2 anos** no topo **antes** de entrar no modo apresentação (trocar o
  período recarrega a página e sai da tela cheia).
- [ ] Testar o modo apresentação (▶ Apresentar, ← →) no computador da apresentação.
- [ ] Deixar um deputado já escolhido na tela 6 (o seletor começa no primeiro da lista).
- [ ] Ter o README aberto numa aba, caso perguntem do modelo estrela ou das decisões.
- [ ] Conferir que o alerta das 6h chegou no Telegram no dia (prova de que a rotina roda sozinha).
- [ ] Republicar o painel (artifact) depois de regenerar, se for apresentar pelo link.
- [ ] Cronometrar um ensaio: se passar de 10 min, corte a fala da tela 2 (Prioridades).
