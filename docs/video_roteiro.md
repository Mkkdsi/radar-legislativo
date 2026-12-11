# Roteiro do vídeo: Radar Legislativo (Google Flow, Omni 1.2 Flash)

**22 cenas · 22 clipes · 5 min 25 s** · tudo em português do Brasil · 16:9 (1920 × 1080).

Cada cena é **um clipe de até 15 s** gerado em **Frames para vídeo**: a *imagem inicial* é o primeiro quadro e a *imagem final* é o último. **A imagem final de uma cena é a imagem inicial da seguinte**, então os clipes se emendam sem corte e o modelo nunca precisa inventar uma tela: os números do painel vêm sempre dos prints reais.

## Como montar no Flow

1. **Novo projeto** no Flow, formato **16:9**, modelo **Omni 1.2 Flash**, duração do clipe conforme a cena (15 s; a última, 10 s).
2. **Para cada cena, na ordem:** escolha **Frames para vídeo**, envie a **imagem inicial** e a **imagem final** indicadas, cole o **prompt** inteiro (o bloco cinza) e gere 2 a 4 variações.
3. **Escolha a melhor variação** conferindo, nesta ordem: os números e textos continuam idênticos ao print; a voz é a mesma das cenas anteriores; o clipe termina parado na imagem final.
4. **Adicione o clipe à cena (Scenebuilder)** logo depois do anterior. Como o último quadro de um é o primeiro do outro, a emenda fica invisível.
5. **Legendas:** o texto de "Legenda" de cada cena é para pôr na edição (no Flow ou num editor como o CapCut), não para o modelo desenhar.
6. **Exporte** em 1080p.

**Se algo não sair como o esperado:**

- **Números ou letras deformados:** gere de novo; se insistir, troque "push-in" por "câmera parada" naquele trecho (o zoom é o que mais deforma texto).
- **A voz mudou de uma cena para outra:** gere outra variação; a descrição da voz é idêntica em todos os prompts para ajudar. Último recurso: gerar os clipes sem fala e gravar a narração inteira de uma vez por cima, na edição.
- **O Omni 1.2 Flash não aceitar imagem final:** use só a imagem inicial e apague do prompt a linha da imagem final; a emenda vira um corte seco, que quase não aparece porque o clipe seguinte começa na mesma tela.
- **Extend:** só faz sentido se uma tela precisar de mais de 15 s, porque ele continua a mesma imagem. Este roteiro já divide as telas longas em duas cenas (8–9, 10–11, 14–15, 16–17, 18–19), então ele não é necessário. Confira no Flow se o Omni 1.2 Flash oferece Extend antes de contar com ele.

## Imagens de subsídio (`docs/prints/video/`)

| Imagem | O que é | Usada em |
|---|---|---|
| `01_abertura.png` | Abertura: o problema | início da cena 1 |
| `02_fluxo.png` | Como funciona: o fluxo completo | fim da cena 1, início da cena 2 |
| `03_rotina_diaria.png` | Extração diária | fim da cena 2, início da cena 3 |
| `04_conferencia.png` | Conferência com a fonte | fim da cena 3, início da cena 4 |
| `05_bronze_silver.png` | Bronze e silver | fim da cena 4, início da cena 5 |
| `06_ia.png` | A camada de IA | fim da cena 5, início da cena 6 |
| `07_gold.png` | Camada gold: modelo estrela | fim da cena 6, início da cena 7 |
| `08_panorama.png` | Painel 1: Panorama | fim da cena 7, início da cena 8 |
| `09_panorama_2025x2026.png` | Painel 1: 2025 × 2026 | fim da cena 8, início da cena 9 |
| `10_prioridades.png` | Painel 2: Prioridades | fim da cena 9, início da cena 10 |
| `11_prioridades_grafico.png` | Painel 2: o gráfico | fim da cena 10, início da cena 11 |
| `12_calendario.png` | Painel 3: Calendário eleitoral | fim da cena 11, início da cena 12 |
| `13_transparencia.png` | Painel 4: Transparência | fim da cena 12, início da cena 13 |
| `14_quem_decide.png` | Painel 5: Quem decide (método) | fim da cena 13, início da cena 14 |
| `15_quem_decide_blocos.png` | Painel 5: quem vence | fim da cena 14, início da cena 15 |
| `16_cota.png` | Painel 6: Cota parlamentar | fim da cena 15, início da cena 16 |
| `17_cota_graficos.png` | Painel 6: comparação por estado | fim da cena 16, início da cena 17 |
| `18_sobre_dados.png` | Painel 7: Sobre os dados | fim da cena 17, início da cena 18 |
| `19_sobre_dados_custo.png` | Painel 7: quanto custa a IA | fim da cena 18, início da cena 19 |
| `20_n8n.png` | A rotina no n8n | fim da cena 19, início da cena 20 |
| `21_telegram.png` | Alerta no Telegram | fim da cena 20, início da cena 21 |
| `22_encerramento.png` | Encerramento | fim da cena 21, início da cena 22 |

## Elementos comuns (já incluídos em cada prompt)

- **Voz:** Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
- **Estilo:** Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
- **Áudio:** Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
- **Restrições:** Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.

Se quiser outra voz (masculina, por exemplo), troque a linha VOZ **em todos os prompts**, igual em todos.

## Cenas

### Cena 1: Abertura: o problema (15 s)

- **Imagem inicial:** `docs/prints/video/01_abertura.png`
- **Imagem final:** `docs/prints/video/02_fluxo.png`
- **Legenda:** Dados abertos não respondem sozinhos
- **Narração (31 palavras):** "Os dados da Câmara dos Deputados são abertos, mas não respondem sozinhos. De que tratam os projetos? Como o meu deputado votou? Quem vence as votações? E quanto cada deputado gasta?"

```text
Vídeo de 15 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGENS: o primeiro quadro é exatamente a imagem inicial (01_abertura.png); o último quadro é exatamente a imagem final (02_fluxo.png), parada.
CENA: Slide de abertura do Radar Legislativo: título grande "Os dados da Câmara são abertos. Mas não respondem sozinhos." e quatro cartões brancos com perguntas.
CÂMERA E TEMPO:
- 0–2 s: imagem inicial parada, enquadramento completo.
- 2–11 s: push-in muito lento (de 100% para 106%) em direção ao centro dos quatro cartões; cada cartão recebe, em sequência, um leve contorno roxo (#7445C9) brilhante por cerca de 2 s, na ordem em que a narração cita a pergunta: superior esquerdo, superior direito, inferior esquerdo, inferior direito.
- 11–13 s: a câmera volta suavemente a 100%.
- 13–15 s: transição de deslize horizontal suave: a imagem atual sai para a esquerda e a imagem final entra pela direita, sem desfoque, ocupando a tela inteira; o último meio segundo é a imagem final, parada.
DESTAQUE: os quatro cartões de perguntas, um de cada vez, acompanhando a fala. O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 14,5 s): "Os dados da Câmara dos Deputados são abertos, mas não respondem sozinhos. De que tratam os projetos? Como o meu deputado votou? Quem vence as votações? E quanto cada deputado gasta?"
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```

### Cena 2: Como funciona: o fluxo completo (15 s)

- **Imagem inicial:** `docs/prints/video/02_fluxo.png`
- **Imagem final:** `docs/prints/video/03_rotina_diaria.png`
- **Legenda:** Uma rotina automática, todo dia às 6h
- **Narração (35 palavras):** "O Radar Legislativo é uma rotina automática. Todo dia, às seis da manhã, ela busca os dados na API da Câmara, limpa, organiza, classifica cada proposição com inteligência artificial e atualiza a base do painel."

```text
Vídeo de 15 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGENS: o primeiro quadro é exatamente a imagem inicial (02_fluxo.png); o último quadro é exatamente a imagem final (03_rotina_diaria.png), parada.
CENA: Diagrama horizontal com nove caixas ligadas por setas roxas: n8n, GitHub Actions, API da Câmara, Bronze, Silver, IA, Gold, Painel, Telegram; abaixo, três cartões (238 testes, 2 anos, R$ 0).
CÂMERA E TEMPO:
- 0–1 s: imagem inicial parada.
- 1–12 s: a câmera faz um travelling lento da esquerda para a direita ao longo da fileira de caixas, com zoom leve (até 110%); cada caixa ganha contorno roxo no momento em que a narração a menciona, e a seta seguinte se ilumina em roxo, como um pulso de dados percorrendo o fluxo.
- 12–13 s: a câmera volta ao enquadramento completo.
- 13–15 s: transição de deslize horizontal suave: a imagem atual sai para a esquerda e a imagem final entra pela direita, sem desfoque, ocupando a tela inteira; o último meio segundo é a imagem final, parada.
DESTAQUE: o caminho do dado, caixa por caixa, da esquerda para a direita. O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 14,5 s): "O Radar Legislativo é uma rotina automática. Todo dia, às seis da manhã, ela busca os dados na API da Câmara, limpa, organiza, classifica cada proposição com inteligência artificial e atualiza a base do painel."
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```

### Cena 3: Extração diária (15 s)

- **Imagem inicial:** `docs/prints/video/03_rotina_diaria.png`
- **Imagem final:** `docs/prints/video/04_conferencia.png`
- **Legenda:** Testes primeiro. Depois, só o que mudou.
- **Narração (34 palavras):** "O n8n dispara o GitHub Actions. Primeiro rodam duzentos e trinta e oito testes; se algum falhar, a rotina nem começa. Depois, a API é consultada só desde a última execução que deu certo."

```text
Vídeo de 15 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGENS: o primeiro quadro é exatamente a imagem inicial (03_rotina_diaria.png); o último quadro é exatamente a imagem final (04_conferencia.png), parada.
CENA: Slide "O n8n acorda às 6h e chama o GitHub Actions": linha do tempo com seis caixas (06h00, Testes, Extração, Carga, IA + Gold, ~06h45) e três cartões embaixo (execução de 11/12/2026 com 15 votações; Incremental; À prova de falhas).
CÂMERA E TEMPO:
- 0–1 s: imagem inicial parada.
- 1–6 s: push-in suave para a linha do tempo; a caixa "06h00" pulsa em roxo, depois "Testes".
- 6–11 s: a câmera desliza para a direita acompanhando "Extração" e "Carga", que ganham contorno roxo.
- 11–13 s: pull-back para o enquadramento completo; o cartão "Execução de 11/12/2026" recebe um brilho roxo sutil.
- 13–15 s: transição de deslize horizontal suave: a imagem atual sai para a esquerda e a imagem final entra pela direita, sem desfoque, ocupando a tela inteira; o último meio segundo é a imagem final, parada.
DESTAQUE: a ordem da rotina: disparo, testes, extração incremental. O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 14,5 s): "O n8n dispara o GitHub Actions. Primeiro rodam duzentos e trinta e oito testes; se algum falhar, a rotina nem começa. Depois, a API é consultada só desde a última execução que deu certo."
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```

### Cena 4: Conferência com a fonte (15 s)

- **Imagem inicial:** `docs/prints/video/04_conferencia.png`
- **Imagem final:** `docs/prints/video/05_bronze_silver.png`
- **Legenda:** A própria API escondia votações
- **Narração (35 palavras):** "Cada carga é conferida contra a fonte, mês a mês. Assim descobrimos que a própria API ignorava o último dia de cada consulta. Pedindo um dia a mais, recuperamos oitocentas e setenta e nove votações."

```text
Vídeo de 15 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGENS: o primeiro quadro é exatamente a imagem inicial (04_conferencia.png); o último quadro é exatamente a imagem final (05_bronze_silver.png), parada.
CENA: Slide "Conferir contra a fonte": três cartões grandes com os números 3, 228 e 879 e, embaixo, a faixa "Hoje, o total do banco bate com o da API em todos os meses".
CÂMERA E TEMPO:
- 0–1 s: imagem inicial parada.
- 1–5 s: zoom lento no cartão "3" e depois no cartão "228", lado a lado, para mostrar o contraste.
- 5–10 s: a câmera desliza até o cartão "879", que recebe contorno roxo e um leve brilho.
- 10–13 s: pull-back suave até a faixa de baixo, com o texto verde "bate com o da API" em evidência.
- 13–15 s: transição de deslize horizontal suave: a imagem atual sai para a esquerda e a imagem final entra pela direita, sem desfoque, ocupando a tela inteira; o último meio segundo é a imagem final, parada.
DESTAQUE: o salto de 3 para 228 e as 879 votações recuperadas. O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 14,5 s): "Cada carga é conferida contra a fonte, mês a mês. Assim descobrimos que a própria API ignorava o último dia de cada consulta. Pedindo um dia a mais, recuperamos oitocentas e setenta e nove votações."
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```

### Cena 5: Bronze e silver (15 s)

- **Imagem inicial:** `docs/prints/video/05_bronze_silver.png`
- **Imagem final:** `docs/prints/video/06_ia.png`
- **Legenda:** Bronze guarda o original. Silver organiza.
- **Narração (33 palavras):** "A arquitetura é medalhão. A bronze guarda o JSON original, sem alteração. A silver organiza tudo em tabelas limpas no PostgreSQL. E cada carga é uma transação única: se algo falha, nada muda."

```text
Vídeo de 15 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGENS: o primeiro quadro é exatamente a imagem inicial (05_bronze_silver.png); o último quadro é exatamente a imagem final (06_ia.png), parada.
CENA: Slide "Bronze guarda o original. Silver organiza.": dois cartões grandes (Bronze com faixa cor de bronze; Silver com faixa prateada) e três cartões menores (100%, Upsert, Partido).
CÂMERA E TEMPO:
- 0–1 s: imagem inicial parada.
- 1–5 s: push-in no cartão Bronze; a faixa superior cor de bronze brilha suavemente.
- 5–9 s: a câmera desliza para o cartão Silver; a faixa prateada brilha.
- 9–13 s: pull-back até ver os três cartões de baixo; o cartão "Upsert" ganha contorno roxo.
- 13–15 s: transição de deslize horizontal suave: a imagem atual sai para a esquerda e a imagem final entra pela direita, sem desfoque, ocupando a tela inteira; o último meio segundo é a imagem final, parada.
DESTAQUE: as duas camadas, na ordem: bronze, depois silver. O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 14,5 s): "A arquitetura é medalhão. A bronze guarda o JSON original, sem alteração. A silver organiza tudo em tabelas limpas no PostgreSQL. E cada carga é uma transação única: se algo falha, nada muda."
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```

### Cena 6: A camada de IA (15 s)

- **Imagem inicial:** `docs/prints/video/06_ia.png`
- **Imagem final:** `docs/prints/video/07_gold.png`
- **Legenda:** 16 temas, sempre o mesmo critério
- **Narração (35 palavras):** "Depois, o Gemini dá um tema a cada proposição, com uma lista fixa de dezesseis temas. Foram mais de vinte e seis mil, com quase noventa e três por cento de concordância com a Câmara."

```text
Vídeo de 15 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGENS: o primeiro quadro é exatamente a imagem inicial (06_ia.png); o último quadro é exatamente a imagem final (07_gold.png), parada.
CENA: Slide da camada de IA: título "O Gemini dá um tema a cada proposição, sempre com o mesmo critério", dezesseis etiquetas de temas e quatro cartões (26.326; 92,6%; 95%; US$ 0).
CÂMERA E TEMPO:
- 0–1 s: imagem inicial parada.
- 1–6 s: travelling lento sobre as dezesseis etiquetas de temas, da esquerda para a direita, como uma leitura; as etiquetas acendem levemente em roxo, uma após a outra.
- 6–12 s: a câmera desce para os quatro cartões; "26.326" e depois "92,6%" recebem contorno roxo.
- 12–13 s: pull-back ao enquadramento completo.
- 13–15 s: transição de deslize horizontal suave: a imagem atual sai para a esquerda e a imagem final entra pela direita, sem desfoque, ocupando a tela inteira; o último meio segundo é a imagem final, parada.
DESTAQUE: a lista fixa de temas e os cartões 26.326 e 92,6%. O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 14,5 s): "Depois, o Gemini dá um tema a cada proposição, com uma lista fixa de dezesseis temas. Foram mais de vinte e seis mil, com quase noventa e três por cento de concordância com a Câmara."
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```

### Cena 7: Camada gold: modelo estrela (15 s)

- **Imagem inicial:** `docs/prints/video/07_gold.png`
- **Imagem final:** `docs/prints/video/08_panorama.png`
- **Legenda:** Um modelo estrela: qualquer pergunta vira um filtro
- **Narração (34 palavras):** "Na camada gold, os dados viram um modelo estrela: dois fatos, a votação e o voto, cercados por quatro dimensões. Qualquer pergunta vira um filtro. E seis conferências garantem que nenhuma soma se perde."

```text
Vídeo de 15 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGENS: o primeiro quadro é exatamente a imagem inicial (07_gold.png); o último quadro é exatamente a imagem final (08_panorama.png), parada.
CENA: Slide da camada gold: no centro, dois cartões roxos (fato_votacao e fato_voto); à esquerda e à direita, quatro cartões brancos de dimensões (dim_proposicao, dim_data, dim_deputado, dim_partido); embaixo, a faixa das 6 conferências.
CÂMERA E TEMPO:
- 0–1 s: imagem inicial parada.
- 1–6 s: push-in lento no centro, nos dois cartões de fatos, que brilham em roxo.
- 6–10 s: linhas finas roxas animadas surgem ligando cada dimensão aos fatos, formando uma estrela (as linhas aparecem por cima do slide, sem mudar nenhum texto).
- 10–13 s: pull-back; a faixa "6 conferências" ganha leve destaque; as linhas somem suavemente.
- 13–15 s: transição de deslize horizontal suave: a imagem atual sai para a esquerda e a imagem final entra pela direita, sem desfoque, ocupando a tela inteira; o último meio segundo é a imagem final (a primeira tela do painel), parada.
DESTAQUE: os dois fatos no centro e as quatro dimensões ao redor. O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 14,5 s): "Na camada gold, os dados viram um modelo estrela: dois fatos, a votação e o voto, cercados por quatro dimensões. Qualquer pergunta vira um filtro. E seis conferências garantem que nenhuma soma se perde."
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```

### Cena 8: Painel 1: Panorama (15 s)

- **Imagem inicial:** `docs/prints/video/08_panorama.png`
- **Imagem final:** `docs/prints/video/09_panorama_2025x2026.png`
- **Legenda:** 24.942 votações, 96% aprovadas
- **Narração (34 palavras):** "Agora, o painel. Em dois anos, a Câmara fez quase vinte e cinco mil votações e aprovou noventa e seis por cento. Aprovar é a regra: o filtro é o que entra na pauta."

```text
Vídeo de 15 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGENS: o primeiro quadro é exatamente a imagem inicial (08_panorama.png); o último quadro é exatamente a imagem final (09_panorama_2025x2026.png), parada.
CENA: Tela Panorama do painel Radar Legislativo, visão "2 anos": manchete "De dezembro de 2024 a dezembro de 2026, a Câmara fez 24.942 votações e aprovou 96% delas", três cartões (24.942; 95,7%; 604) e o início do quadro 2025 × 2026.
CÂMERA E TEMPO:
- 0–1 s: imagem inicial parada.
- 1–7 s: push-in lento na manchete (até 112%), lendo da esquerda para a direita.
- 7–10 s: a câmera desce até os três cartões; o cartão "95,7%" recebe contorno roxo.
- 10–15 s: rolagem vertical suave para baixo (como rolar a página) até enquadrar exatamente o quadro "2025 × 2026" da imagem final; o último meio segundo é a imagem final, parada.
DESTAQUE: a manchete e o cartão de aprovação. O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 14,5 s): "Agora, o painel. Em dois anos, a Câmara fez quase vinte e cinco mil votações e aprovou noventa e seis por cento. Aprovar é a regra: o filtro é o que entra na pauta."
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```

### Cena 9: Painel 1: 2025 × 2026 (15 s)

- **Imagem inicial:** `docs/prints/video/09_panorama_2025x2026.png`
- **Imagem final:** `docs/prints/video/10_prioridades.png`
- **Legenda:** No ano da eleição, 9 partidos votaram mais com o Governo
- **Narração (33 palavras):** "Dá para comparar os anos. Em dois mil e vinte e seis, ano de eleição, nove partidos votaram mais com o Governo. O PRD foi de cinquenta e um para setenta por cento."

```text
Vídeo de 15 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGENS: o primeiro quadro é exatamente a imagem inicial (09_panorama_2025x2026.png); o último quadro é exatamente a imagem final (10_prioridades.png), parada.
CENA: Quadro "2025 × 2026" do Panorama: frase sobre 9 partidos que votaram mais com o Governo, PRD (51% → 70%), CIDADANIA (54% → 67%), UNIÃO (60% → 72%), e a tabela comparando os dois anos.
CÂMERA E TEMPO:
- 0–1 s: imagem inicial parada.
- 1–7 s: push-in lento na frase do topo; o trecho "PRD (51% → 70%)" recebe um sublinhado roxo animado que se desenha da esquerda para a direita.
- 7–12 s: a câmera desce devagar pela tabela, linha a linha, até "Lado vencedor: Direita de oposição".
- 12–15 s: transição de deslize horizontal suave: a imagem atual sai para a esquerda e a imagem final entra pela direita, sem desfoque, ocupando a tela inteira (a próxima tela do painel); o último meio segundo é a imagem final, parada.
DESTAQUE: a frase do PRD e a tabela 2025 × 2026. O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 14,5 s): "Dá para comparar os anos. Em dois mil e vinte e seis, ano de eleição, nove partidos votaram mais com o Governo. O PRD foi de cinquenta e um para setenta por cento."
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```

### Cena 10: Painel 2: Prioridades (15 s)

- **Imagem inicial:** `docs/prints/video/10_prioridades.png`
- **Imagem final:** `docs/prints/video/11_prioridades_grafico.png`
- **Legenda:** 619 homenagens × 407 de Estado
- **Narração (33 palavras):** "O que a Câmara prioriza? Ela votou seiscentos e dezenove projetos de homenagens e só quatrocentos e sete sobre Estado, política e instituições, mesmo com quase o dobro de propostas sobre o Estado."

```text
Vídeo de 15 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGENS: o primeiro quadro é exatamente a imagem inicial (10_prioridades.png); o último quadro é exatamente a imagem final (11_prioridades_grafico.png), parada.
CENA: Tela Prioridades: manchete "A Câmara votou 619 projetos de 'Homenagens e datas comemorativas' e só 407 de 'Estado, política e instituições'" e o gráfico de barras logo abaixo.
CÂMERA E TEMPO:
- 0–1 s: imagem inicial parada.
- 1–8 s: push-in lento na manchete; os números "619" e "407" ganham um leve brilho roxo, um depois do outro.
- 8–15 s: rolagem vertical suave para baixo com leve zoom até enquadrar exatamente o gráfico "Fatia de cada tema" da imagem final; o último meio segundo é a imagem final, parada.
DESTAQUE: os números 619 e 407 da manchete. O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 14,5 s): "O que a Câmara prioriza? Ela votou seiscentos e dezenove projetos de homenagens e só quatrocentos e sete sobre Estado, política e instituições, mesmo com quase o dobro de propostas sobre o Estado."
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```

### Cena 11: Painel 2: o gráfico (15 s)

- **Imagem inicial:** `docs/prints/video/11_prioridades_grafico.png`
- **Imagem final:** `docs/prints/video/12_calendario.png`
- **Legenda:** Homenagens: 5% do que se propõe, 9% do que se vota
- **Narração (36 palavras):** "No gráfico, a barra clara é a fatia de cada tema no que se propõe; a escura, no que se vota. Homenagens são cinco por cento das propostas e nove por cento do que é votado."

```text
Vídeo de 15 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGENS: o primeiro quadro é exatamente a imagem inicial (11_prioridades_grafico.png); o último quadro é exatamente a imagem final (12_calendario.png), parada.
CENA: Gráfico "Fatia de cada tema: no que se propõe × no que se vota": para cada um dos 17 temas, uma barra clara (o que se propõe) e uma escura (o que se vota); as barras de "Homenagens e datas comemorativas" (topo) e "Estado, política e instituições" (base) estão em roxo.
CÂMERA E TEMPO:
- 0–1 s: imagem inicial parada.
- 1–6 s: zoom lento na primeira linha, "Homenagens e datas comemorativas", com o rótulo "5,0% → 9,4%" em evidência.
- 6–10 s: a câmera desce suavemente pelas barras até a última linha, "Estado, política e instituições" ("8,9% → 6,1%").
- 10–12 s: pull-back ao gráfico inteiro.
- 12–15 s: transição de deslize horizontal suave: a imagem atual sai para a esquerda e a imagem final entra pela direita, sem desfoque, ocupando a tela inteira (a próxima tela do painel); o último meio segundo é a imagem final, parada.
DESTAQUE: as duas barras roxas: a de cima (homenagens) e a de baixo (Estado). O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 14,5 s): "No gráfico, a barra clara é a fatia de cada tema no que se propõe; a escura, no que se vota. Homenagens são cinco por cento das propostas e nove por cento do que é votado."
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```

### Cena 12: Painel 3: Calendário eleitoral (15 s)

- **Imagem inicial:** `docs/prints/video/12_calendario.png`
- **Imagem final:** `docs/prints/video/13_transparencia.png`
- **Legenda:** Outubro de 2026: 88% menos votações
- **Narração (32 palavras):** "O calendário eleitoral pesa. Em outubro de dois mil e vinte e seis, mês da eleição, foram só duzentas e vinte votações: oitenta e oito por cento menos que no outubro anterior."

```text
Vídeo de 15 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGENS: o primeiro quadro é exatamente a imagem inicial (12_calendario.png); o último quadro é exatamente a imagem final (13_transparencia.png), parada.
CENA: Tela Calendário eleitoral: manchete "Em outubro de 2026, mês da eleição, a Câmara fez 220 votações, 88% menos que em outubro de 2025 (1.878)" e o gráfico de colunas por mês, com out/25 e out/26 em roxo.
CÂMERA E TEMPO:
- 0–1 s: imagem inicial parada.
- 1–5 s: push-in lento na manchete.
- 5–12 s: a câmera desce até o gráfico de colunas e faz um travelling da coluna alta roxa "out/25" (1.878) até a coluna baixa roxa "out/26" (220), com leve zoom em cada uma.
- 12–15 s: transição de deslize horizontal suave: a imagem atual sai para a esquerda e a imagem final entra pela direita, sem desfoque, ocupando a tela inteira (a próxima tela do painel); o último meio segundo é a imagem final, parada.
DESTAQUE: o contraste entre as duas colunas roxas de outubro. O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 14,5 s): "O calendário eleitoral pesa. Em outubro de dois mil e vinte e seis, mês da eleição, foram só duzentas e vinte votações: oitenta e oito por cento menos que no outubro anterior."
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```

### Cena 13: Painel 4: Transparência (15 s)

- **Imagem inicial:** `docs/prints/video/13_transparencia.png`
- **Imagem final:** `docs/prints/video/14_quem_decide.png`
- **Legenda:** Em 96,8% das votações, não há registro
- **Narração (32 palavras):** "E como o seu deputado votou? Em noventa e seis vírgula oito por cento das votações, não há registro. São votações simbólicas: o presidente anuncia o resultado sem registrar quem votou como."

```text
Vídeo de 15 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGENS: o primeiro quadro é exatamente a imagem inicial (13_transparencia.png); o último quadro é exatamente a imagem final (14_quem_decide.png), parada.
CENA: Tela Transparência: manchete "Em 96,8% das votações, não há registro de como o seu deputado votou", três cartões (802; 13,9%; 94,3%) e uma grade de 100 quadradinhos com só 3 em roxo.
CÂMERA E TEMPO:
- 0–1 s: imagem inicial parada.
- 1–6 s: push-in lento na manchete; "96,8%" ganha brilho roxo.
- 6–12 s: a câmera desce até a grade de quadradinhos e aproxima dos três quadrados roxos no canto superior esquerdo, contrastando com os 97 cinzas.
- 12–15 s: transição de deslize horizontal suave: a imagem atual sai para a esquerda e a imagem final entra pela direita, sem desfoque, ocupando a tela inteira (a próxima tela do painel); o último meio segundo é a imagem final, parada.
DESTAQUE: o 96,8% e os três quadradinhos roxos entre 100. O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 14,5 s): "E como o seu deputado votou? Em noventa e seis vírgula oito por cento das votações, não há registro. São votações simbólicas: o presidente anuncia o resultado sem registrar quem votou como."
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```

### Cena 14: Painel 5: Quem decide (método) (15 s)

- **Imagem inicial:** `docs/prints/video/14_quem_decide.png`
- **Imagem final:** `docs/prints/video/15_quem_decide_blocos.png`
- **Legenda:** Ideologia + comportamento: duas camadas
- **Narração (35 palavras):** "Quem vence as votações? Os partidos são classificados em duas camadas: a ideologia vem de uma pesquisa com cientistas políticos; o comportamento vem do voto, comparado à orientação do Governo. E o centro ficou vazio."

```text
Vídeo de 15 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGENS: o primeiro quadro é exatamente a imagem inicial (14_quem_decide.png); o último quadro é exatamente a imagem final (15_quem_decide_blocos.png), parada.
CENA: Tela Quem decide: manchete "A direita independente vence 99% das votações; a direita de oposição (PL e NOVO), só 47%", textos de base e "Como ler", e a faixa colorida dos blocos (Esquerda, Centro-esq., Centro vazio, Centro-dir., Direita independente, Direita oposição).
CÂMERA E TEMPO:
- 0–1 s: imagem inicial parada.
- 1–6 s: push-in suave no parágrafo "Como ler", que ganha um realce roxo translúcido.
- 6–9 s: a câmera desce até a faixa colorida dos blocos; a faixa listrada "Centro (vazio)" recebe destaque.
- 9–15 s: rolagem vertical suave para baixo com leve zoom até enquadrar exatamente os cartões dos blocos da imagem final; o último meio segundo é a imagem final, parada.
DESTAQUE: o método em duas camadas e o centro vazio. O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 14,5 s): "Quem vence as votações? Os partidos são classificados em duas camadas: a ideologia vem de uma pesquisa com cientistas políticos; o comportamento vem do voto, comparado à orientação do Governo. E o centro ficou vazio."
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```

### Cena 15: Painel 5: quem vence (15 s)

- **Imagem inicial:** `docs/prints/video/15_quem_decide_blocos.png`
- **Imagem final:** `docs/prints/video/16_cota.png`
- **Legenda:** Direita independente: 99%. Direita de oposição: 47%.
- **Narração (35 palavras):** "O resultado: a direita independente, que negocia voto a voto, fica do lado vencedor em noventa e nove por cento das votações. A direita de oposição, PL e Novo, em quarenta e sete por cento."

```text
Vídeo de 15 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGENS: o primeiro quadro é exatamente a imagem inicial (15_quem_decide_blocos.png); o último quadro é exatamente a imagem final (16_cota.png), parada.
CENA: Cartões dos blocos: Esquerda, Centro-esquerda, Centro (vazio), Centro-direita, Direita · independente (99% do lado vencedor) e Direita · oposição (47% do lado vencedor), cada um com faixa colorida no topo.
CÂMERA E TEMPO:
- 0–1 s: imagem inicial parada.
- 1–7 s: zoom lento no cartão "Direita · independente"; a linha "99% do lado vencedor" ganha brilho roxo.
- 7–12 s: a câmera desliza para o cartão vizinho "Direita · oposição"; a linha "47% do lado vencedor" ganha brilho roxo.
- 12–15 s: transição de deslize horizontal suave: a imagem atual sai para a esquerda e a imagem final entra pela direita, sem desfoque, ocupando a tela inteira (a próxima tela do painel); o último meio segundo é a imagem final, parada.
DESTAQUE: o 99% e o 47%, lado a lado. O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 14,5 s): "O resultado: a direita independente, que negocia voto a voto, fica do lado vencedor em noventa e nove por cento das votações. A direita de oposição, PL e Novo, em quarenta e sete por cento."
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```

### Cena 16: Painel 6: Cota parlamentar (15 s)

- **Imagem inicial:** `docs/prints/video/16_cota.png`
- **Imagem final:** `docs/prints/video/17_cota_graficos.png`
- **Legenda:** R$ 505,3 milhões em 24 meses
- **Narração (33 palavras):** "E quanto custa? Em vinte e quatro meses, os deputados usaram quinhentos e cinco milhões de reais da cota parlamentar. Só a divulgação do mandato levou trinta e sete por cento desse total."

```text
Vídeo de 15 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGENS: o primeiro quadro é exatamente a imagem inicial (16_cota.png); o último quadro é exatamente a imagem final (17_cota_graficos.png), parada.
CENA: Tela Cota parlamentar: manchete "Em 24 meses, os deputados usaram R$ 505,3 milhões da cota parlamentar; só divulgação do mandato levou 37%" e três cartões (R$ 505,3 milhões; R$ 42,1 mil; 607).
CÂMERA E TEMPO:
- 0–1 s: imagem inicial parada.
- 1–8 s: push-in lento na manchete; "R$ 505,3 milhões" e "37%" ganham brilho roxo, um depois do outro.
- 8–15 s: rolagem vertical suave para baixo até enquadrar exatamente os dois gráficos da imagem final ("Em que a cota é gasta" e "Gasto típico por estado"); o último meio segundo é a imagem final, parada.
DESTAQUE: o total e a fatia da divulgação do mandato. O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 14,5 s): "E quanto custa? Em vinte e quatro meses, os deputados usaram quinhentos e cinco milhões de reais da cota parlamentar. Só a divulgação do mandato levou trinta e sete por cento desse total."
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```

### Cena 17: Painel 6: comparação por estado (15 s)

- **Imagem inicial:** `docs/prints/video/17_cota_graficos.png`
- **Imagem final:** `docs/prints/video/18_sobre_dados.png`
- **Legenda:** Cada deputado comparado com a mediana do seu estado
- **Narração (33 palavras):** "O teto da cota inclui viagens a Brasília. Por isso, a mediana muda por estado: de trinta e um mil reais por mês no Distrito Federal a cinquenta e um mil em Roraima."

```text
Vídeo de 15 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGENS: o primeiro quadro é exatamente a imagem inicial (17_cota_graficos.png); o último quadro é exatamente a imagem final (18_sobre_dados.png), parada.
CENA: Dois gráficos de barras: à esquerda, "Em que a cota é gasta" (Divulgação do mandato 37% em roxo); à direita, "Gasto típico por estado", de RR (R$ 51,3 mil, roxo) no topo a DF (R$ 31,3 mil, roxo) na base.
CÂMERA E TEMPO:
- 0–1 s: imagem inicial parada.
- 1–4 s: leve zoom na barra roxa "Divulgação do mandato".
- 4–12 s: a câmera vai para o gráfico da direita: começa na barra roxa "RR" no topo e desce suavemente, barra a barra, até a barra roxa "DF" na base.
- 12–15 s: transição de deslize horizontal suave: a imagem atual sai para a esquerda e a imagem final entra pela direita, sem desfoque, ocupando a tela inteira (a próxima tela do painel); o último meio segundo é a imagem final, parada.
DESTAQUE: as barras roxas RR (topo) e DF (base). O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 14,5 s): "O teto da cota inclui viagens a Brasília. Por isso, a mediana muda por estado: de trinta e um mil reais por mês no Distrito Federal a cinquenta e um mil em Roraima."
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```

### Cena 18: Painel 7: Sobre os dados (15 s)

- **Imagem inicial:** `docs/prints/video/18_sobre_dados.png`
- **Imagem final:** `docs/prints/video/19_sobre_dados_custo.png`
- **Legenda:** A IA acertou 95% na revisão manual
- **Narração (35 palavras):** "Dá para confiar? Numa revisão manual de sessenta casos sorteados, a IA acertou noventa e cinco por cento dos temas, sem nenhum erro. E cada número do painel é calculado direto do banco, nunca digitado."

```text
Vídeo de 15 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGENS: o primeiro quadro é exatamente a imagem inicial (18_sobre_dados.png); o último quadro é exatamente a imagem final (19_sobre_dados_custo.png), parada.
CENA: Tela Sobre os dados: manchete "Dá para confiar? A IA acertou 95% dos temas na revisão manual, e cada número vem direto da Câmara" e três cartões (95,0%; 92,6%; US$ 0).
CÂMERA E TEMPO:
- 0–1 s: imagem inicial parada.
- 1–7 s: push-in lento na manchete; "95%" ganha brilho roxo.
- 7–10 s: a câmera desce até os três cartões; "95,0%" recebe contorno roxo.
- 10–15 s: rolagem vertical suave para baixo até enquadrar exatamente a revisão manual e o quadro "Quanto custa a IA" da imagem final; o último meio segundo é a imagem final, parada.
DESTAQUE: o 95% da revisão manual. O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 14,5 s): "Dá para confiar? Numa revisão manual de sessenta casos sorteados, a IA acertou noventa e cinco por cento dos temas, sem nenhum erro. E cada número do painel é calculado direto do banco, nunca digitado."
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```

### Cena 19: Painel 7: quanto custa a IA (15 s)

- **Imagem inicial:** `docs/prints/video/19_sobre_dados_custo.png`
- **Imagem final:** `docs/prints/video/20_n8n.png`
- **Legenda:** Custo real: US$ 0
- **Narração (34 palavras):** "O custo foi zero, no plano gratuito do Gemini. No plano pago, os dois anos custariam seis dólares e cinquenta e sete centavos; e manter tudo em dia, menos de trinta centavos por mês."

```text
Vídeo de 15 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGENS: o primeiro quadro é exatamente a imagem inicial (19_sobre_dados_custo.png); o último quadro é exatamente a imagem final (20_n8n.png), parada.
CENA: Quadros "Revisão manual" (barra verde 57 certos, 95%) e "Quanto custa a IA": cartões US$ 6,57; US$ 0,26; 7,21 mi; US$ 0,29 e as barras de entrada e saída.
CÂMERA E TEMPO:
- 0–1 s: imagem inicial parada.
- 1–4 s: leve zoom na barra verde "57 (95%)" da revisão manual.
- 4–11 s: a câmera desce até os quatro cartões de custo e passa por eles da esquerda para a direita; "US$ 6,57" e "US$ 0,29" recebem contorno roxo.
- 11–15 s: transição de deslize horizontal suave: a imagem atual sai para a esquerda e a imagem final entra pela direita, sem desfoque, ocupando a tela inteira (o slide do n8n); o último meio segundo é a imagem final, parada.
DESTAQUE: o custo total (US$ 6,57) e o custo mensal (US$ 0,29). O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 14,5 s): "O custo foi zero, no plano gratuito do Gemini. No plano pago, os dois anos custariam seis dólares e cinquenta e sete centavos; e manter tudo em dia, menos de trinta centavos por mês."
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```

### Cena 20: A rotina no n8n (15 s)

- **Imagem inicial:** `docs/prints/video/20_n8n.png`
- **Imagem final:** `docs/prints/video/21_telegram.png`
- **Legenda:** Todo dia às 6h, sem ninguém apertar um botão
- **Narração (34 palavras):** "Tudo isso roda sozinho. Esta é a execução das seis da manhã no n8n: cada etapa marcada em verde, do disparo do GitHub Actions até o envio da mensagem, em quarenta e cinco minutos."

```text
Vídeo de 15 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGENS: o primeiro quadro é exatamente a imagem inicial (20_n8n.png); o último quadro é exatamente a imagem final (21_telegram.png), parada.
CENA: Slide claro com texto à esquerda ("Todo dia às 6h, sem ninguém apertar um botão") e, à direita, uma captura escura do n8n mostrando o fluxo com nós ligados por linhas verdes, cada nó com um ✓ verde, e "Succeeded in 45m" no topo.
CÂMERA E TEMPO:
- 0–1 s: imagem inicial parada.
- 1–4 s: push-in suave na captura do n8n, no nó "Todo dia às 6h (Brasília)".
- 4–11 s: travelling lento da esquerda para a direita ao longo dos nós (Disparar GitHub Actions, Esperar a rotina, Status no GitHub, Etapas no GitHub, Resumo no banco, Montar mensagem, Enviar no Telegram); as linhas verdes entre os nós pulsam levemente, como dados passando.
- 11–13 s: pull-back ao slide inteiro.
- 13–15 s: transição de deslize horizontal suave: a imagem atual sai para a esquerda e a imagem final entra pela direita, sem desfoque, ocupando a tela inteira (o slide do Telegram); o último meio segundo é a imagem final, parada.
DESTAQUE: o caminho dos nós com ✓, do gatilho das 6h ao envio no Telegram. O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 14,5 s): "Tudo isso roda sozinho. Esta é a execução das seis da manhã no n8n: cada etapa marcada em verde, do disparo do GitHub Actions até o envio da mensagem, em quarenta e cinco minutos."
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```

### Cena 21: Alerta no Telegram (15 s)

- **Imagem inicial:** `docs/prints/video/21_telegram.png`
- **Imagem final:** `docs/prints/video/22_encerramento.png`
- **Legenda:** O resumo do dia chega no celular
- **Narração (34 palavras):** "No fim, o resumo do dia chega no Telegram: proposições e votações novas, temas mais frequentes e qualquer etapa que falhou. Neste dia, a IA caiu, o alerta avisou e ela foi retomada depois."

```text
Vídeo de 15 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGENS: o primeiro quadro é exatamente a imagem inicial (21_telegram.png); o último quadro é exatamente a imagem final (22_encerramento.png), parada.
CENA: Slide claro com texto à esquerda ("O resumo do dia chega no celular") e, à direita, a captura escura de uma mensagem do bot no Telegram: Radar Legislativo — 10/12/2026, proposições novas 148, temas mais frequentes, votações novas 322, avisos e link da execução.
CÂMERA E TEMPO:
- 0–1 s: imagem inicial parada.
- 1–5 s: push-in suave na mensagem do Telegram, de cima para baixo: título e "Proposições novas: 148".
- 5–9 s: a câmera desce pelos temas mais frequentes e por "Votações novas: 322".
- 9–12 s: a câmera chega aos "Avisos"; a linha "a classificação da IA terminou com status 'falha'" recebe um contorno âmbar suave.
- 12–15 s: transição de deslize horizontal suave: a imagem atual sai para a esquerda e a imagem final entra pela direita, sem desfoque, ocupando a tela inteira (o slide de encerramento); o último meio segundo é a imagem final, parada.
DESTAQUE: o conteúdo da mensagem e o aviso de falha. O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 14,5 s): "No fim, o resumo do dia chega no Telegram: proposições e votações novas, temas mais frequentes e qualquer etapa que falhou. Neste dia, a IA caiu, o alerta avisou e ela foi retomada depois."
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```

### Cena 22: Encerramento (10 s)

- **Imagem inicial:** `docs/prints/video/22_encerramento.png`
- **Imagem final:** nenhuma (último clipe)
- **Legenda:** Radar Legislativo
- **Narração (15 palavras):** "Radar Legislativo: dados abertos, tratados todos os dias, transformados em respostas que qualquer eleitor entende."

```text
Vídeo de 10 segundos, formato 16:9 (1920x1080), todo em português do Brasil.
IMAGEM: o primeiro quadro é exatamente a imagem inicial (22_encerramento.png).
CENA: Slide de encerramento: "Dados abertos, respostas que qualquer eleitor entende.", a frase "Roda sozinho todo dia, com testes, conferência com a fonte e alerta no Telegram." e a fileira das nove caixas do fluxo, todas com contorno roxo.
CÂMERA E TEMPO:
- 0–2 s: imagem inicial parada.
- 2–7 s: push-in muito lento (até 104%) no título; as nove caixas do fluxo acendem em roxo, uma após a outra, da esquerda para a direita.
- 7–10 s: a câmera para; nos últimos 0,8 s, fade suave para branco.
DESTAQUE: o título final e o fluxo completo aceso. O destaque é sempre um contorno ou brilho roxo (#7445C9) suave sobre o elemento existente, sem mudar o texto.
ESTILO: Gravação de tela de um painel de dados, interface plana e limpa, tema claro: fundo cinza muito claro (#F9F9F9), cartões brancos com cantos arredondados e bordas finas, cor de destaque roxa (#7445C9), tipografia sem serifa (estilo Segoe UI). Luz uniforme de tela, sem reflexos, sem vinheta, sem granulação; nitidez máxima, texto sempre legível. Movimentos de câmera lentos e suaves, como zoom digital sobre uma captura de tela; nada se move dentro da interface além do que for pedido.
VOZ: Narradora brasileira, voz feminina adulta (30 a 40 anos), sotaque neutro do Sudeste, timbre médio e caloroso, tom de documentário explicativo e confiante, ritmo calmo e claro (cerca de 150 palavras por minuto), dicção precisa nos números, sem sotaque estrangeiro, sem eco. A MESMA voz em todas as cenas.
NARRAÇÃO (falar exatamente este texto, sem acrescentar nem trocar palavras, começando em 0,5 s e terminando antes de 9,5 s): "Radar Legislativo: dados abertos, tratados todos os dias, transformados em respostas que qualquer eleitor entende."
ÁUDIO: Trilha instrumental leve e contínua (piano suave e sintetizador ambiente, cerca de 90 bpm, tom otimista e sério), volume baixo, sempre abaixo da voz; sem efeitos sonoros, sem cliques, sem ruído de fundo.
RESTRIÇÕES: Manter todos os textos, números, gráficos, cores e o layout EXATAMENTE como nas imagens de referência; não criar, apagar, traduzir nem reescrever nenhum texto; não inventar telas novas; sem pessoas, rostos, mãos, cursor do mouse, personagens ou objetos 3D; sem legendas ou letreiros adicionados ao vídeo; sem distorção, ondulação, derretimento ou morphing das letras e dos números.
EVITAR: letras embaralhadas, números trocados, texto em inglês, tremor de câmera, zoom rápido, rotação, efeito de lente olho de peixe, desfoque de movimento forte, brilho piscando, mudança das cores das imagens de referência, marca d'água.
```
