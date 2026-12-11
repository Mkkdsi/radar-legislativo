# Radar Legislativo

**Pipeline de dados que acompanha a Câmara dos Deputados todo dia: extrai a API pública, trata,
classifica cada proposição por tema com IA, monta um modelo estrela e publica um painel que
responde "o que a Câmara prioriza, quando vota, quem vence e quanto cada deputado gasta".**

Projeto do Data Challenge da pós em Engenharia de Dados. Python, PostgreSQL (Supabase), Gemini,
GitHub Actions e n8n. Janela móvel de **2 anos** (os números abaixo são de 11/12/2026: de
09/12/2024 a 10/12/2026).

**Para ver o resultado:** abra [dashboard/radar_legislativo.html](dashboard/radar_legislativo.html)
no navegador. É um arquivo só, sem internet nem instalação, e tem modo apresentação (▶ Apresentar, teclas ← →).

## Em 2 minutos

### O problema

Os dados da Câmara são abertos, mas não respondem sozinhos a perguntas simples:

- **De que tratam os projetos?** O tema oficial é administrativo e, em 40% das proposições, não
  aponta um tema principal. Cada analista classifica do seu jeito.
- **Como meu deputado votou?** Na maioria das votações não há registro do voto de cada deputado.
- **Quem manda no resultado?** Rótulos de "esquerda, centro e direita" costumam ser opinião, não dado.
- **Quanto meu deputado gasta?** A cota parlamentar é pública, mas nota por nota, sem comparação.

### A solução

Uma rotina diária automática que junta, limpa e organiza esses dados, classifica todas as
proposições com **o mesmo critério escrito** (um prompt versionado) e mostra o resultado num painel
em que **todo número é calculado a partir do banco**, nunca digitado.

### Pipeline

```mermaid
flowchart LR
    N[n8n<br/>6h, todo dia] -->|API do GitHub| GA[GitHub Actions<br/>testes + rotina]
    API[(API da Câmara)] --> B[Bronze<br/>JSON cru<br/>Supabase Storage]
    GA --> B
    B --> S[Silver<br/>tabelas limpas<br/>PostgreSQL]
    S --> IA[Camada de IA<br/>Gemini: tema de<br/>cada proposição]
    IA --> G[Gold<br/>modelo estrela]
    G --> D[Dashboard<br/>HTML]
    G --> T[Alerta diário<br/>Telegram via n8n]
    API --> C[Cota parlamentar<br/>despesas dos deputados]
    C --> D
```

- **Incremental e à prova de falhas:** cada execução continua da última que deu certo. A carga é
  uma transação única, então uma falha não deixa o banco pela metade.
- **Cada camada é independente:** se a IA ou a gold falharem, os dados do dia continuam salvos e
  o que faltou é refeito na próxima execução.
- **241 testes automáticos** rodam no GitHub Actions antes de qualquer carga.
- **Conferido contra a fonte:** na conferência de 08/12/2026, o total de votações do banco bateu
  com o da API, mês a mês (24.605 na época). Foi essa conferência que revelou um defeito da própria API (ver [Decisões](#decisões-e-por-quê)).

### O que os dados mostram

| Tela | Manchete (calculada) |
|---|---|
| Panorama | Em 2 anos, a Câmara fez **24.942 votações e aprovou 96%** delas |
| Prioridades | A Câmara votou **619 projetos de "Homenagens e datas comemorativas" e só 407 de "Estado, política e instituições"**, mesmo com quase o dobro de propostas de Estado (1.198 × 669) |
| Calendário eleitoral | Em **outubro de 2026, mês da eleição, 220 votações, 88% menos que em outubro de 2025** (1.878) |
| Transparência | Em **96,8% das votações não há registro** de como o seu deputado votou |
| Quem decide | A **direita independente vence 99%** das votações; a **direita de oposição (PL e NOVO), só 47%** |
| Cota parlamentar | Em 24 meses, os deputados usaram **R$ 505,3 milhões** da cota; só **divulgação do mandato levou 37%** |
| 2025 × 2026 (Panorama, em "2 anos") | No ano da eleição, **9 partidos votaram mais com o Governo**; os que mais mudaram: **PRD (51% → 70%), Cidadania (54% → 67%) e União (60% → 72%)** |

O painel tem um **seletor de período** no topo (2025, 2026 e 2 anos): a tabela acima é a visão
"2 anos"; em cada ano, as manchetes são recalculadas só com os dados daquele ano.

| | |
|---|---|
| ![Panorama](docs/prints/dashboard_01_panorama.png) | ![Prioridades](docs/prints/dashboard_02_prioridades.png) |
| ![Calendário eleitoral](docs/prints/dashboard_03_calendario.png) | ![Transparência](docs/prints/dashboard_04_transparencia.png) |
| ![Quem decide](docs/prints/dashboard_05_decide.png) | ![Cota parlamentar](docs/prints/dashboard_06_cota.png) |
| ![Sobre os dados](docs/prints/dashboard_07_dados.png) | |

A última tela ("Sobre os dados") separa a parte técnica: qualidade da IA, pipeline e limitações.

### Modelo estrela (gold)

Dois fatos (`fato_votacao` e `fato_voto`) e quatro dimensões (`dim_proposicao` com o tema da IA,
`dim_deputado`, `dim_partido` e `dim_data`). Qualquer pergunta vira "filtre os fatos pelas
dimensões". O voto guarda o **partido no momento do voto**, e não o atual. Diagrama e detalhes em
[Camada gold](#camada-gold).

### Decisões e por quê

| Decisão | Por quê |
|---|---|
| Arquitetura medalhão (bronze → silver → gold) | A bronze guarda o JSON cru: se uma regra de limpeza mudar, refazemos tudo sem chamar a API de novo |
| Nada é apagado por falta de correspondência | Vira uma coluna verdadeiro/falso (`proposicao_na_base`, `votos_indisponiveis`); quem analisa decide |
| Carga por upsert numa transação única | Rodar de novo não duplica nada, e uma falha deixa o banco como estava |
| Gold recriada inteira, com 6 conferências | É pequena; recriar é mais simples que atualizar aos pedaços. Se uma soma não bater, nada muda |
| IA com lista fixa de 16 temas, temperatura 0 e JSON validado | Mesmo critério para tudo, comparável no tempo; o prompt é versionado (v1, v2...) |
| Gemini Flash-Lite no free tier, em lotes de 20 | Custo real US$ 0; tokens medidos mostram que seria US$ 6,57 no plano pago (2 anos inteiros) |
| Requerimento que cita um projeto **herda o tema** dele | São 1.142 requerimentos sem chamar a IA (cerca de 57 chamadas a menos) e dá o mesmo tema ao pedido e ao projeto |
| Votação ligada à proposição pelo **começo do id** (`2655570-39`) | O campo da API vem vazio em 71% das votações; com a regra, 100% ficam ligadas |
| **Janela de 2 anos**, carga inicial + rotina incremental | 180 dias de ano eleitoral tinham só 62 votações nominais; com 2 anos são 802, e dá para comparar outubro de 2026 com outubro de 2025 |
| Votações pedidas com **um dia a mais no `dataFim`** | A API quase ignora o próprio último dia (em 07/05/2025: 3 votações com `dataFim`=07/05 e 228 com 08/05). A conferência mês a mês achou 879 votações perdidas, já recuperadas |
| Cota parlamentar comparada com a **mediana dos deputados do mesmo estado** | O teto da cota muda com a distância até Brasília; comparar em reais puros só mostraria quem mora longe |
| Valor da cota recalculado e **CPF fora da tabela** | A API manda o valor reembolsado com o sinal trocado em 73% das notas; o CPF de fornecedor pessoa física fica só na bronze |
| Posição dos partidos em **duas camadas**: ideologia (pesquisa acadêmica) + comportamento (voto) | A ideologia vem de especialistas, não de opinião nossa; o comportamento é medido, não rotulado |
| Banco com usuário **só leitura** para o n8n e para os professores | Quem só consulta não consegue alterar nada; senha gerada uma vez, nunca salva em arquivo |
| Credenciais só no `.env` (fora do Git) e nos Secrets do GitHub | Nenhuma senha em código, log ou commit; os erros mascaram a connection string |

### IA: prompt e revisão manual

- **Prompt:** [prompts/classificacao_v1.md](prompts/classificacao_v1.md). Ele define os 16 temas
  + "Outros", as regras de desempate (por exemplo, mexer em imposto é sempre `tributacao`), o
  formato do resumo e o grau de confiança. Um teste garante que o prompt e o código usam a mesma lista.
- **Resultado:** 26.326 proposições classificadas, 100% da base (25.184 pela IA e 1.142 por herança), em 1.319 chamadas.
- **Concordância com os temas oficiais da Câmara** (5.272 projetos): **92,6%** no critério amplo e
  73,1% no estrito. A diferença é explicável: a Câmara põe primeiro a área administrativa, e a
  nossa regra escolhe a área do efeito.
- **Revisão manual:** 60 classificações de confiança "alta" sorteadas (semente 42):
  **57 certas, 3 parciais, 0 erradas, ou seja, 95% de acerto estrito** (margem de cerca de ±5,5 pontos).
  Detalhes e método em [reports/revisao_ia.md](reports/revisao_ia.md).
  - **Quem revisou:** o Claude (IA) leu as 60 ementas, e o autor conferiu pessoalmente os 6 casos
    marcados como parciais.

### Posição dos partidos (tela "Quem decide")

Feita em duas camadas, cada uma com uma fonte que pode ser conferida:

1. **Ideologia:** nota de 0 (esquerda) a 10 (direita) dada por cientistas políticos em 2022, de
   Bolognesi, Ribeiro, Codato e Silva (2025), *Opinião Pública* v. 31. As faixas são as do
   próprio artigo, e a faixa do **centro (4,5 a 5,5) fica vazia**, que é o principal achado da pesquisa.
2. **Comportamento:** % dos votos do partido iguais à orientação do Governo nas votações nominais
   do Plenário. A partir de 85% o partido é base, abaixo de 40% é oposição, e no meio é independente.

Um grupo ideológico só é dividido quando os partidos dele votam de formas diferentes. Hoje isso
acontece só na direita: PL e NOVO votam como oposição, e União, PP, Republicanos, PODE e PRD como
independentes. As regras estão em [src/posicao_partidos.py](src/posicao_partidos.py).

### Limitações

- **Poucas votações nominais:** só 802 das 24.942 votações registram o voto de cada deputado; o
  resto é simbólico. A análise de partidos usa as 625 nominais do Plenário.
- **A revisão manual tem só 60 casos:** o acerto de 95% tem margem de cerca de ±5,5 pontos, e 54
  dos 60 julgamentos foram feitos por IA, não por uma pessoa.
- **A API não informa ausências:** ela lista só quem votou. Medir faltas exigiria a lista de presença.
- **Votação não é lei:** cada votação é uma etapa (parecer, requerimento, emenda). Dos 1.415
  projetos votados cuja situação a API informa, **24 já viraram lei** e 149 aguardam o Senado
  (consulta pontual de 08/12/2026, fora do pipeline).
- **Cota parlamentar não é o custo do deputado:** ela não inclui salário, verba de gabinete
  (assessores) nem auxílio-moradia. E os últimos meses ainda estão incompletos, porque as notas
  entram no sistema com atraso.
- **Partidos novos ou sem dados:** o Missão (registrado em 2025) está fora da pesquisa
  ideológica, e o DC teve votos de menos para classificar o comportamento. A presença do Avante
  numa federação não foi confirmada, então ele aparece sem federação.

### Próximos passos

- **17º tema: direito de família e direito civil.** A revisão mostrou que esses projetos caem em
  "Estado, política e instituições". Entraria como prompt v2, comparável com a v1 no banco.
- **Do voto à lei:** guardar na silver a situação de cada proposição (a API já entrega, mas o
  tratamento descarta) e mostrar quantos projetos aprovados viram lei.
- **Atualizar o histórico do Plenário (orientações) na rotina diária** e gerar o dashboard pelo GitHub Actions.
- **Cota parlamentar no período eleitoral:** os gastos caem de julho a setembro de 2026; vale
  investigar se é efeito das regras eleitorais sobre divulgação.
- **Presença em Plenário**, para separar "não votou" de "faltou".

### Como rodar (resumo)

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -r requirements.txt
copy .env.example .env            # preencha DATABASE_URL e GEMINI_API_KEY (nunca vai para o Git)
python -m pytest -q               # 241 testes
python -m src.extracao --incremental   # rotina do dia: API → bronze → silver → IA → gold
python -m src.historico_plenario  # (uma vez) 2 anos de votações nominais do Plenário e orientações
python -m src.despesas_deputados --meses 24   # (uma vez) 24 meses da cota parlamentar
python -m src.dashboard           # gera dashboard/radar_legislativo.html
```

O passo a passo completo de cada etapa está na documentação técnica abaixo.

---

# Documentação técnica

## Objetivo

Montar um pipeline de dados reproduzível que:

1. **extrai** da API da Câmara os dados de deputados, partidos, proposições, votações e votos;
2. **avalia a qualidade** desses dados numa amostra e documenta cada problema encontrado;
3. **trata** os dados com funções testadas, gerando tabelas limpas e padronizadas;
4. **carrega** as tabelas num banco PostgreSQL (Supabase), para análises e dashboards;
5. **classifica** cada proposição por tema com IA (Gemini), sempre com a mesma lista de temas e o
   mesmo critério, medindo tokens e custo (ver [Camada de IA](#camada-de-ia));
6. organiza tudo num **modelo estrela** (camada gold) para responder perguntas como
   *"como cada partido votou nas proposições de um período?"* (ver [Camada gold](#camada-gold)).

## Arquitetura medalhão (bronze → silver → gold)

Os dados passam por "camadas", cada uma mais refinada que a anterior:

| Camada | O que tem | Regra |
|---|---|---|
| **bronze** | dados crus, exatamente como a API devolveu (JSON) | **nunca alterar**. Se o tratamento der errado, refazemos a partir daqui sem chamar a API de novo |
| **silver** | dados limpos e padronizados (Parquet + CSV) | uma tabela por entidade, colunas padronizadas, tipos corretos |
| **gold** | modelo estrela (fatos e dimensões) para análise/dashboards | recriada a partir da silver a cada rotina, só com SQL no banco (ver [Camada gold](#camada-gold)) |

No Supabase, cada camada fica num **schema** próprio: `silver`, `gold` e `controle` (execuções).
A bronze fica no Supabase Storage (bucket `bronze`).

## Estrutura do projeto

```
radar_legislativo/
├── data/
│   ├── bronze/            dados brutos da API (um JSON por tabela + _manifesto com período e contagens)
│   ├── silver/            dados limpos (Parquet para análise, CSV para abrir no Excel)
│   └── gold/              (vazia: a gold fica só no banco, schema "gold")
├── src/                   todo o código do pipeline
│   ├── config.py          período, URL da API, caminhos (nada fixo espalhado no código)
│   ├── utils.py           funções reaproveitadas: log, requisições, paginação, janelas, arquivos
│   ├── extracao.py        ETAPA 1: API → bronze (e a rotina diária incremental)
│   ├── verificacoes.py    funções que contam problemas de qualidade (usadas nas etapas 2 e 3)
│   ├── analise_amostra.py ETAPA 2: análise de qualidade da amostra → reports/
│   ├── tratamento.py      ETAPA 3: bronze → silver
│   ├── banco.py           conexão com o Supabase (lê o .env, mascara a senha nos erros)
│   ├── controle.py        tabela de controle das execuções (schema "controle")
│   ├── storage.py         cópia da bronze no Supabase Storage (bucket privado "bronze")
│   ├── carga.py           silver → Supabase (PostgreSQL), lendo a connection string do .env
│   ├── temas.py           CAMADA DE IA: lista de temas e correspondência com os temas da Câmara
│   ├── classificacao.py   CAMADA DE IA: prompt, chamada ao Gemini, validação do JSON, custo, piloto
│   ├── classificacao_banco.py  CAMADA DE IA: o que classificar, lotes, cota diária, resumo
│   ├── gold.py            CAMADA GOLD: recria o modelo estrela numa transação e confere os números
│   ├── relatorio_gold.py  CAMADA GOLD: responde às perguntas com os dados atuais → reports/
│   ├── revisao_ia.py      sorteia e apura a revisão manual da IA → reports/revisao_ia.md
│   ├── historico_plenario.py  2 anos de votações do Plenário (schema "historico", fora da rotina)
│   ├── despesas_deputados.py  cota parlamentar (CEAP): despesas dos deputados (schema "historico")
│   ├── posicao_partidos.py    ideologia (pesquisa acadêmica) e comportamento (voto) dos partidos
│   ├── dashboard.py       lê a gold e o historico e gera o painel → dashboard/
│   ├── dashboard_template.html  modelo do painel (HTML/CSS/JS puro, sem internet)
│   └── usuario_leitura.py cria os usuários só leitura do banco (n8n e professores)
├── dashboard/             o painel pronto (radar_legislativo.html, um arquivo só)
├── docs/prints/           prints do painel, do n8n e do alerta
├── prompts/               prompts versionados da IA (classificacao_v1.md)
├── sql/                   scripts SQL (controle, IA, gold, resumo do alerta e usuário só leitura)
├── .github/workflows/     rotina diária no GitHub Actions (rotina_diaria.yml)
├── n8n/                   fluxo do n8n: dispara a rotina e manda o alerta (sem tokens)
├── certs/                 certificado PÚBLICO do Supabase (prod-ca-2021.crt), para a conexão segura
├── reports/               relatórios de qualidade, tratamento, IA e respostas da gold
├── logs/                  um arquivo .log por execução de cada etapa
├── notebooks/             exploração livre (Jupyter), fora do pipeline oficial
├── tests/                 testes automáticos (tratamento, carga, controle, storage, IA e gold)
├── .env                   connection string do banco e chaves (SECRETO, fora do Git)
├── .env.example           modelo do .env, sem senha (vai para o Git)
├── requirements.txt       bibliotecas e versões exatas
├── .gitignore             o que o Git não deve versionar (dados, logs, .venv)
└── README.md              este arquivo
```

> Os arquivos `.gitkeep` são vazios: servem só para o Git guardar pastas que ainda não têm conteúdo.

## Preparando o ambiente (uma vez só)

Abra o terminal do VS Code (**Ctrl + '**) na pasta do projeto:

```powershell
# 1. Criar o ambiente virtual (uma "caixa" isolada de bibliotecas só deste projeto)
python -m venv .venv

# 2. Ativar o ambiente (o terminal passa a mostrar "(.venv)" no começo da linha)
.\.venv\Scripts\Activate.ps1

# 3. Instalar as bibliotecas nas versões do requirements.txt
pip install -r requirements.txt
```

Se o Windows bloquear o passo 2 com erro de "execução de scripts", rode uma vez:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` e tente de novo.

No VS Code, escolha também o interpretador do venv: **Ctrl+Shift+P → "Python: Select Interpreter" → .venv**.

## Rodando cada etapa

Sempre a partir da **raiz do projeto**, com o venv ativado. Usamos `python -m src.<arquivo>`
(e não `python src/arquivo.py`) para que os imports `from src import ...` funcionem.

### Etapa 1: extração (API → bronze)

```powershell
python -m src.extracao --teste    # teste rápido: últimos 7 dias (~2 min)
python -m src.extracao            # completo: últimos 730 dias = 2 anos (~5 h; era 180 dias até 08/12/2026)
```

- **Atenção ao `dataFim` das votações:** a API de `/votacoes` quase não inclui o próprio dia do
  `dataFim` (conferido em 08/12/2026: com `dataFim=2025-05-07` vieram 3 votações desse dia; com
  `2025-05-08`, 228). Por isso cada janela pede **um dia a mais** e as repetições são removidas pelo
  id. A carga de 2 anos foi conferida mês a mês contra a API em 08/12/2026: 24.605 votações nos dois.

- Divide o período em janelas de até 30 dias e percorre todas as páginas (100 itens + link `next`).
- Pausa de 0,3 s entre requisições e até 5 novas tentativas em caso de erro (esperando 5 s, 10 s, 15 s...).
- **Se parar no meio** (queda de internet, Ctrl+C), rode o mesmo comando de novo: ele continua
  de onde parou. O progresso fica em `data/bronze/_em_andamento_<N>d/` e é apagado ao final.
- Saída: `data/bronze/<tabela>_<data da extração>_<N>d.json` + `_manifesto_...json`.
- No fim, busca em `/proposicoes/{id}` as proposições **votadas** no período que não vieram
  pelo filtro de data (ex.: requerimentos, PLs antigos) → `proposicoes_referenciadas_...json`.
  A proposição de uma votação vem do campo `uriProposicaoObjeto` ou, quando ele está vazio,
  do **começo do id da votação** (`2655570-39` → proposição `2655570`; ver [Camada gold](#camada-gold)).
  Para rodar só esse passo sobre uma extração já feita: `python -m src.extracao --referenciadas`.
- Votações ou proposições que a API lista mas responde **404** são registradas (não travam a extração).

**Atenção às proposições:** na API, `dataInicio/dataFim` de `/proposicoes` trazem proposições que
*tramitaram* no período (inclusive de 2003!). Para as *apresentadas* no período usamos
`dataApresentacaoInicio/dataApresentacaoFim`. Isso foi testado direto na API.

### Etapa 2: análise de qualidade da amostra (primeiros 30 dias)

```powershell
python -m src.analise_amostra             # usa a extração completa (2 anos)
python -m src.analise_amostra --dias 7    # usa a extração de teste
```

Saída: `reports/relatorio_qualidade.md` (abra no VS Code e use **Ctrl+Shift+V** para visualizar).

### Etapa 3: tratamento (bronze → silver)

```powershell
python -m pytest -v               # 1º: confere se as funções de tratamento estão corretas
python -m src.tratamento          # 2º: trata os 2 anos (use --dias 7 para o teste)
```

Saída em `data/silver/`, cada tabela em `.parquet` (para análise com pandas, tipos preservados)
e `.csv` (separador `;` e UTF-8 com BOM, que o Excel em português abre direto):

| Tabela | 1 linha = | Destaques |
|---|---|---|
| `partidos` | partido | |
| `deputados` | deputado | partido **atual** (`sigla_partido_atual`, vindo de `uriPartido`), `sem_partido` |
| `deputados_partidos_historico` | deputado × partido | `partido_atual` marca o atual; `chave_partido` = sigla ou `SEM_PARTIDO` (nunca vazia, forma a chave primária com `id_deputado`). A API **não** informa datas de filiação |
| `proposicoes` | proposição | `origem`: `filtro_data_apresentacao` ou `referencia_votacao` |
| `votacoes` | votação | `nominal`, `votos_indisponiveis` (404), `proposicao_na_base`, `aprovacao` verdadeiro/falso |
| `votos` | deputado × votação | `deputado_sigla_partido` = partido **no momento do voto**; `tipo_voto_padronizado`; `tipo_voto_indisponivel` |

Também grava `reports/resumo_tratamento.md`: linhas, nulos e duplicados antes/depois, e a conferência
de que os problemas do relatório de qualidade não aparecem mais.

**Para ler no pandas:** `pd.read_parquet("data/silver/votos_<data da extração>_730d.parquet")`

### Carga no Supabase (silver → banco PostgreSQL)

1. Copie `.env.example` para `.env` (se ainda não existir) e troque o texto modelo pela
   connection string do Supabase (**Session pooler**, tipo **URI**), já com a senha. **Salve (Ctrl+S).**
   O `.env` está no `.gitignore`: a senha nunca vai para o GitHub.
2. Baixe o certificado do Supabase em **Project Settings → Database → SSL Configuration →
   Download certificate** e salve como `certs/prod-ca-2021.crt`. É um arquivo público, não é senha.
   Sem ele aparece o erro *"self-signed certificate in certificate chain"*, porque o Supabase
   assina o banco com uma autoridade própria, que o Windows não conhece.
3. Rode:
   ```powershell
   python -m src.carga --teste     # só testa a conexão (SELECT version())
   python -m src.carga             # upsert das 6 tabelas da silver no schema "silver"
   python -m src.carga --schema-teste   # ensaio: grava em "silver_teste"
   ```

- As tabelas ficam no schema `silver`, e não no `public`. No Supabase, o `public` fica exposto
  na API automática do projeto.
- A carga é um **upsert**: pela chave primária, insere as linhas novas e atualiza só as que
  mudaram (e aí `atualizado_em` avança). **Nada é duplicado e nada é apagado**, e rodar de novo
  com os mesmos dados não muda nada (0 novas, 0 atualizadas).
- Tudo numa **única transação**: se qualquer tabela falhar, o banco fica exatamente como estava.
- `proposicao_na_base` e `deputado_na_tabela_deputados` dependem da base inteira, então são
  recalculadas por SQL depois do upsert.
- Apagar os schemas de ensaio: `python -m src.controle --apagar-schemas-teste` (só aceita `*_teste`).
- A connection string e a senha nunca aparecem no terminal nem nos logs: os erros são mascarados (`***`).
- **Senha com caracteres especiais** (`@ : / ? # [ ] % & +` ou espaço): dentro da URL eles precisam
  ser codificados (percent-encode). Ex.: `@` → `%40`, `#` → `%23`, `:` → `%3A`, `/` → `%2F`,
  `?` → `%3F`, `%` → `%25`, `&` → `%26`, `+` → `%2B`, espaço → `%20`. Ou troque a senha no Supabase
  por uma só com letras e números.

### Tabela de controle (`controle.execucoes`)

Guarda uma linha por execução da carga: quando começou e terminou, `status` (`em_andamento`,
`sucesso` ou `falha`), a janela de datas buscada na API e quantas linhas entraram ou mudaram por
tabela. A rotina diária usa a **maior `janela_fim` com `sucesso`** para saber de onde continuar.

```powershell
python -m src.controle                            # cria o que faltar e mostra as verificações
python -m src.controle --registrar-carga-inicial  # registra a carga de 180 dias já feita (1 vez)
```

Todas as tabelas da silver têm `carregado_em` (quando a linha entrou) e `atualizado_em` (quando
mudou pela última vez), do tipo `timestamptz` (com fuso, guardado em UTC). Elas registram o horário
da **nossa carga**. As datas que vêm da API continuam sem fuso (decisão F).

### Rotina diária (extração incremental: API → bronze → silver → Supabase)

```powershell
python -m src.extracao --simular       # mostra a janela e o que seria buscado, sem buscar nem gravar
python -m src.extracao --incremental   # roda de verdade: extrai, trata, faz o upsert e registra
python -m src.extracao --incremental --schema-teste   # ensaio em silver_teste / controle_teste
```

1. Lê a tabela de controle. A janela vai da **última carga com sucesso menos 7 dias** (margem de
   segurança para votos registrados com atraso) **até hoje**. Se não houver nenhum sucesso, faz a
   carga completa de 2 anos.
2. Registra a execução como `em_andamento`. Se outra execução estiver rodando, ela não começa.
   Uma execução `em_andamento` há mais de 6 horas é considerada abandonada e marcada como `falha`.
3. Extrai a janela da API. Deputados e partidos vêm sempre inteiros, para pegar trocas de partido.
   Das proposições citadas pelas votações, só busca as que **ainda não estão no banco**.
4. Trata a bronze da janela com as mesmas regras da etapa 3, confere e faz o **upsert** numa única
   transação.
5. Marca a execução como `sucesso`, com as linhas novas e atualizadas por tabela, ou como `falha`,
   com a mensagem de erro (senha mascarada). Uma falha **não muda a silver**, e a próxima execução
   recomeça da última com sucesso, sem perder nenhum dia.
6. Só depois do `sucesso`: **Camada de IA**. Busca os temas oficiais e classifica as proposições
   novas (ver [Camada de IA](#camada-de-ia)). Se a IA falhar ou a cota do dia acabar, fica só um
   aviso no log: a carga de dados **não é desfeita**, e o que faltou é classificado no dia seguinte.
7. **Camada gold**. Recria o modelo estrela com os dados do dia (ver
   [Camada gold](#camada-gold)). Se falhar, fica só um aviso no log e a gold anterior continua valendo.
8. Por último: **Cota parlamentar**. Revisita os últimos 3 meses de despesas dos deputados em
   exercício, porque as notas entram com atraso (ver [Cota parlamentar](#cota-parlamentar-despesas-dos-deputados)).
   Se falhar, fica só um aviso no log.

A bronze de cada execução fica em `data/bronze/incremental/<data>_execucao_<id>/`. Se o `.env` tiver
`SUPABASE_URL` e `SUPABASE_SECRET_KEY`, ela também é copiada para o bucket privado `bronze` do
Supabase Storage, **antes** do upsert. Se essa cópia falhar, a execução vira `falha` e o banco não muda.

### Automação: n8n → GitHub Actions → Supabase

```
n8n (no seu PC, 6h de Brasília) --chama a API do GitHub--> GitHub Actions
    --> python -m src.extracao --incremental --> Supabase (Storage + silver + controle + IA + gold)
```

- `.github/workflows/rotina_diaria.yml`: instala o Python e as bibliotecas, roda os testes e, se
  passarem, roda a rotina incremental. Para rodar à mão: aba **Actions → Rotina diária → Run workflow**.
- Segredos em **Settings → Secrets and variables → Actions**: `DATABASE_URL`, `SUPABASE_URL`,
  `SUPABASE_SECRET_KEY` e `GEMINI_API_KEY` (Camada de IA; sem ele a classificação é pulada com um
  aviso e o resto da rotina roda normalmente). No GitHub Actions a cópia no Storage é **obrigatória**, porque o computador
  do GitHub é apagado no fim de cada execução.
- O cron do GitHub usa **UTC** (9h UTC = 6h de Brasília). O agendamento reserva está no arquivo,
  desligado, porque quem agenda é o n8n.
- `n8n/workflow_radar_legislativo.json`: fluxo para importar no n8n.
  - **Disparo:** gatilho às 6h (fuso `America/Sao_Paulo`) e chamada à API do GitHub.
  - **Espera pelo fim da rotina:** a cada 10 min o n8n confere no GitHub se a rotina terminou
    (nó **"A rotina terminou?"**) e segue para o alerta assim que ela acaba. Num dia normal a
    rotina leva cerca de 30 min, mas em 11/12/2026, com a API da Câmara lenta, levou 75 min. O
    laço para depois de 13 conferências (130 min), porque o GitHub Actions corta a rotina em 120 min.
  - **Alerta diário no Telegram**, depois que a rotina termina. Ele roda
    [sql/resumo_diario.sql](sql/resumo_diario.sql) (só leitura) e informa a data, as proposições
    novas, os 3 temas mais frequentes, as votações novas e qualquer etapa que falhou.

    ![Alerta no Telegram de 10/12/2026](docs/prints/telegram_alerta_10dez.png)

    *Alerta real de 10/12: a rotina trouxe 148 proposições e 322 votações, e o aviso mostra que a
    IA falhou (o Gemini respondeu 503). A falha não parou a carga, e a classificação foi retomada
    depois, do ponto em que parou.*

    ![Execução das 6h no n8n em 10/12/2026](docs/prints/n8n_execucao.png)

    *A mesma rotina vista no n8n: disparo às 6h, chamada ao GitHub, espera de 45 min, conferência
    do status e das etapas, resumo no banco e envio no Telegram, todos com ✓ (45 min no total).
    Essa era a versão do fluxo em 10/12; hoje a espera fixa de 45 min virou a conferência a cada 10 min.*

  - **Nenhum token no arquivo:** ficam todos nas **Credentials** do n8n.
    - **GitHub:** token fine-grained, só deste repositório, com permissão **Actions: Read and
      write**. Vai como cabeçalho `Authorization` com o valor `Bearer <token>`.
    - **Telegram:** o token do bot.
    - **Banco:** o usuário só leitura `leitor_n8n` (ver [Acesso só leitura](#acesso-só-leitura-ao-banco)).
  - O `chatId` vem como `COLE_AQUI_O_SEU_CHAT_ID` e é preenchido no próprio n8n.
  - **Só um fluxo pode ficar ligado** no n8n: se houver outro com o mesmo disparo, a rotina roda
    duas vezes às 6h.

#### Configurando o alerta no Telegram (passo a passo)

1. **Bot:** no Telegram, fale com o **@BotFather**, mande `/newbot` e guarde o **token** (é
   secreto). Mande um "oi" para o seu bot.
2. **Chat id:** abra `https://api.telegram.org/bot<TOKEN>/getUpdates` no navegador (token colado
   logo depois de `bot`). O número depois de `"chat":{"id":` é o chat id. O número que aparece no
   endereço do Telegram Web é o do bot, não o seu.
3. **Usuário do banco:** `python -m src.usuario_leitura --usuario leitor_n8n` (anote a senha).
4. **No n8n**, importe `n8n/workflow_radar_legislativo.json` e configure:
   - Nós **Disparar GitHub Actions**, **Status no GitHub** e **Etapas no GitHub**: credencial
     *Header Auth* do GitHub.
   - Nó **Resumo no banco**: credencial *Postgres* com os dados que o script mostrou. No pooler do
     Supabase o usuário leva o id do projeto (`leitor_n8n.<id>`). **SSL: Require** e, no campo
     **CA Certificate**, cole o conteúdo de [certs/prod-ca-2021.crt](certs/prod-ca-2021.crt).
     Sem isso o n8n recusa a conexão (*"self-signed certificate in certificate chain"*): o Supabase
     assina o banco com uma autoridade própria, que o Windows não conhece.
   - Nó **Enviar no Telegram**: credencial *Telegram* com o token e o chat id no lugar de
     `COLE_AQUI_O_SEU_CHAT_ID`.
5. **Teste sem disparar a rotina:** rode o gatilho **"Testar só o resumo (sem disparar)"** (o
   ▶ do próprio nó). Ele só lê o GitHub e o banco e manda a mensagem. Não use "Testar agora
   (manual)" para testar: ele dispara a rotina inteira.
6. **Ligue (publique) o fluxo** e desligue o antigo, se existir.

**Cuidados com o n8n local:**
- Ele só dispara se o **computador estiver ligado às 6h** (o atalho na pasta Inicialização do
  Windows abre o n8n no logon).
- O gatilho precisa estar como **a cada 1 dia** (`field: days`). Um gatilho importado sem esse
  campo disparou só uma vez por semana.
- Erros `[Rudder] SELF_SIGNED_CERT_IN_CHAIN` no log do n8n são da telemetria do próprio n8n e não
  afetam o fluxo.

**Windows com "Controle Inteligente de Aplicativos" ativo:** ele bloqueia as partes compiladas
(`.pyd`) do SQLAlchemy (erro *"Uma política de Controle de Aplicativo bloqueou este arquivo"*).
Solução: reinstalar o SQLAlchemy em Python puro (não precisa mexer na segurança do Windows):

```powershell
$env:DISABLE_SQLALCHEMY_CEXT = "1"
pip install --force-reinstall --no-deps --no-binary sqlalchemy sqlalchemy==2.1.9
```

## Camada de IA

### A dor que ela resolve

Na Bússola Política, cada analista classifica as proposições do seu jeito: o mesmo projeto pode
cair em "economia" para um e em "consumidor" para outro. A Camada de IA classifica **todas** as
proposições com **a mesma lista de temas e o mesmo critério escrito**. O critério é um prompt
versionado, e por isso o resultado é comparável entre analistas e ao longo do tempo.

Os temas oficiais da Câmara (`/proposicoes/{id}/temas`) não resolvem essa dor:

- a lista oficial é administrativa (32 temas, sem "tributação", "IA" ou "saneamento" separados);
- em 40% das proposições, a Câmara dá a mesma relevância a todos os temas, sem apontar um principal;
- as proposições mais recentes podem ainda não ter tema oficial.

Para cada proposição, a IA entrega:

- **um tema principal**, escolhido por regras de desempate explícitas;
- **até 2 temas secundários**;
- **um resumo de uma frase** em linguagem simples;
- **um grau de confiança**.

### Como funciona

```
silver.proposicoes (PL, PLP, MPV, PEC)
   └─> o que ainda não foi classificado na versão atual do prompt (ou cuja ementa mudou)
         └─> lotes de 20 → Gemini (prompt + JSON obrigatório) → validação → nova tentativa se inválida
               └─> silver.proposicoes_classificacao_ia      (resultado, tokens e custo por proposição)
                   controle.execucoes_ia                    (chamadas, tokens e custo por execução)
```

- **Entrada:** tipo e ementa. A ementa está preenchida em 100% das linhas e tem cerca de 250
  caracteres. As palavras-chave (`keywords`) não entram, porque não estão na silver e quase só
  existem para PLs.
- **Quais tipos:** PL, PLP, MPV e PEC (os projetos) e também REQ (requerimentos) e SLD
  (sugestões ao orçamento). Os projetos vão primeiro para a IA.
  - **Herança de tema:** um REQ que cita um projeto que está no banco (por exemplo, *"Requer
    urgência para o PL nº 849/2025"*) **herda o tema desse projeto**, sem chamar a IA. A coluna
    `origem_tema` diz `heranca`, e `id_proposicao_origem` aponta o projeto.
  - Os demais REQ e todos os SLD são classificados pela IA pela própria ementa, com o mesmo prompt.
  - A comparação com os temas oficiais da Câmara continua só nos projetos.
- **Rodar de novo não gasta nada.** A chave da tabela é `(id_proposicao, versao_prompt, modelo)`,
  e só é enviado à IA o que não tem linha nessa versão. A ementa também é guardada como uma
  "impressão digital" (`hash_ementa`): se a Câmara corrigir o texto, a proposição é reclassificada.
- **Trocar o prompt:** crie `prompts/classificacao_v2.md` e mude `VERSAO_PROMPT` em `config.py`.
  A v1 continua no banco e a v2 entra ao lado, o que permite comparar as duas.
- **Validação:** a API obriga a IA a responder JSON com os códigos permitidos (saída
  estruturada), e o código confere tudo de novo (tema válido, até 2 secundários, sem repetir o
  principal, resumo de até 200 caracteres, confiança `alta`/`media`/`baixa`).
  - O que vier inválido ou faltando é **tentado de novo uma vez**, sozinho.
  - Se continuar inválido, o erro vai para o log e a proposição é tentada na próxima execução.
- **Progresso salvo a cada lote:** se a execução parar no meio, a próxima continua de onde parou.

### Temas (16 + "Outros")

| Código | Tema |
|---|---|
| `tributacao` | Tributação |
| `orcamento_contas_publicas` | Orçamento e contas públicas |
| `economia_negocios` | Economia, negócios e consumidor |
| `trabalho_previdencia` | Trabalho e previdência |
| `saude` | Saúde |
| `educacao_cultura_esporte` | Educação, cultura e esporte |
| `seguranca_justica_criminal` | Segurança pública e justiça criminal |
| `direitos_assistencia_social` | Direitos humanos e assistência social |
| `meio_ambiente_clima` | Meio ambiente e clima |
| `agropecuaria` | Agropecuária e agronegócio |
| `energia_mineracao` | Energia e mineração |
| `saneamento` | Saneamento |
| `transporte_cidades` | Transporte e cidades |
| `tecnologia_ia_comunicacoes` | Tecnologia, IA e comunicações |
| `estado_politica_instituicoes` | Estado, política e instituições |
| `homenagens_datas` | Homenagens e datas comemorativas |
| `outros` | Outros (só quando nada serve; confiança baixa) |

As regras de uso estão no prompt, [prompts/classificacao_v1.md](prompts/classificacao_v1.md):

- **Tema principal:** a área onde a proposição produz efeito, e não a lei que ela altera.
- **Temas secundários:** de 0 a 2, só quando há efeito real naquela área.
- **Desempates explícitos para cada par que se sobrepõe.** Por exemplo, mexer em imposto é
  `tributacao` mesmo quando beneficia um setor; água, esgoto e lixo urbano são sempre
  `saneamento`; e a tecnologia só é o tema principal quando o objeto é a própria tecnologia.

A lista fica num único lugar ([src/temas.py](src/temas.py)) e um teste confere que o prompt traz
exatamente os mesmos códigos. O mesmo arquivo guarda a correspondência entre os 32 temas oficiais
da Câmara e os nossos.

### Modelo e parâmetros

- **Gemini `gemini-3.5-flash-lite`** (o Flash-Lite estável mais recente), pelo **free tier** do
  Google AI Studio. A biblioteca é a `google-genai`.
- **Temperatura 0:** reduz a variação entre execuções.
- **Raciocínio `minimal`:** a ementa é curta e pensar mais só gastaria tokens.
- **Saída JSON obrigatória.**
- **20 proposições por chamada.** O free tier limita **chamadas** por minuto e por dia, e assim as
  instruções (cerca de 2.300 tokens) vão uma vez a cada 20 proposições, e não uma vez por
  proposição.
- **Limites do free tier:** o Google não publica os números na documentação; eles aparecem no
  AI Studio. Os valores usados estão no [config.py](src/config.py) (10 chamadas por minuto e 500
  por dia, conservadores).
  - Entre uma chamada e outra o código faz uma pausa.
  - Se o Google responder "limite por minuto", ele espera o tempo pedido e tenta de novo.
  - Se o Google estiver instável (erro 503, comum perto das 6h), ele espera 30 s, 1, 2 e 4 min
    entre as tentativas (cerca de 7,5 min). Se ainda falhar, o que faltou fica para a próxima execução.
  - Se a **cota diária** acabar, ele para (status `limite_diario`) e continua na próxima
    execução. A cota zera à meia-noite do horário do Pacífico.
- **Privacidade:** no free tier, o Google pode usar o conteúdo enviado para melhorar os produtos
  dele. Aqui só vão ementas, que são dados públicos.

### Custo medido

**O custo real é US$ 0 (free tier).** Para o pitch, o código registra os tokens de cada chamada e
calcula **quanto custaria no plano pago**. Os preços usados:

| Modelo | Entrada (por 1 milhão de tokens) | Saída (por 1 milhão de tokens, inclui o raciocínio) | Consultado em |
|---|---|---|---|
| `gemini-3.5-flash-lite` (plano pago, Standard) | **US$ 0,30** | **US$ 2,50** | **01/12/2026**, em aistudio.google.com/docs/pricing |

Resultado da classificação dos 2 anos (11/12/2026), incluindo as proposições votadas trazidas pelo
complemento da [Camada gold](#camada-gold):

| | Valor |
|---|---|
| Proposições classificadas | **26.326, ou seja, 100%**: os 17.627 projetos (PL, PLP, MPV e PEC), os 8.116 REQ e os 583 SLD (base completa em 11/12/2026) |
| Pela IA / por herança | 25.184 pela IA e **1.142 REQ por herança** (sem custo) |
| Chamadas ao Gemini | 1.319, incluindo o teste e as novas tentativas |
| Tokens | 5.197.189 de entrada e 2.010.318 de saída (286 por proposição) |
| Custo real | **US$ 0** |
| Custo equivalente no plano pago | **US$ 6,57** no total, cerca de **US$ 0,26 por mil proposições** |
| Rotina diária, estimativa por mês | cerca de 1.100 proposições novas, **US$ 0,29** no plano pago (cabe folgado no free tier) |

Os totais ficam em `controle.execucoes_ia` (uma linha por execução) e o rateio por proposição em
`silver.proposicoes_classificacao_ia`. O resumo atualizado sai em
`reports/classificacao_resumo_v1.md`.

### Resultado e concordância com a Câmara

Base completa em 11/12/2026: **26.326 proposições com tema** (100% de cada tipo).

Projetos (PL, PLP, MPV e PEC), 17.627:

| Tema principal | Proposições | % |
|---|---|---|
| Segurança pública e justiça criminal | 2.586 | 14,7% |
| Saúde | 1.800 | 10,2% |
| Educação, cultura e esporte | 1.690 | 9,6% |
| Economia, negócios e consumidor | 1.494 | 8,5% |
| Estado, política e instituições | 1.469 | 8,3% |
| Trabalho e previdência | 1.406 | 8,0% |
| Direitos humanos e assistência social | 1.349 | 7,7% |
| Transporte e cidades | 1.065 | 6,0% |
| Homenagens e datas comemorativas | 1.050 | 6,0% |
| Tributação | 881 | 5,0% |
| Tecnologia, IA e comunicações | 814 | 4,6% |
| Meio ambiente e clima | 694 | 3,9% |
| Agropecuária e agronegócio | 442 | 2,5% |
| Orçamento e contas públicas | 421 | 2,4% |
| Energia e mineração | 299 | 1,7% |
| Saneamento | 156 | 0,9% |
| Outros | 11 | 0,1% |

Requerimentos e sugestões ao orçamento (fora da concordância, porque a Câmara quase não dá tema
oficial a esses tipos):

| Tipo | Na base | Pela IA | Por herança | Temas mais comuns |
|---|---|---|---|---|
| REQ | 8.116 | 6.974 | 1.142 | Saúde (1.033), Homenagens (962), Estado e instituições (947) |
| SLD | 583 | 583 | 0 | Orçamento e contas públicas (397), Estado e instituições (50), Outros (31) |

Duas medidas de concordância, calculadas sobre os 5.272 projetos que têm tema oficial:

- **Ampla (métrica principal): 92,6%** (4.882 de 5.272). O tema principal da IA está entre os
  temas oficiais da proposição, já traduzidos para a nossa lista.
- **Estrita: 73,1%** (2.272 de 3.107). O tema principal da IA é **o tema oficial mais relevante**.
  - **Quando ela se aplica:** a Câmara numera a relevância dos temas (0 = mais relevante, depois
    1, 2...), mas em **41,1%** das proposições (2.165) põe todos os temas empatados em 0. Com
    empate não existe "o mais relevante", então a estrita só é medida nas outras 3.107. As
    proposições mais antigas, trazidas pelas votações, empatam mais.
  - **Correção do piloto:** no piloto, 4 das 5 proposições tinham empate, e isso dava a impressão
    de que quase sempre seria assim. Na base completa, a maioria tem um tema mais relevante.
  - **Por que fica abaixo da ampla:** a Câmara costuma pôr em primeiro lugar a área
    administrativa ("Administração Pública") ou a da lei alterada. A nossa regra escolhe a área
    do efeito. Por exemplo, "proíbe o abate de pintinhos machos" é **Meio ambiente** (proteção
    animal) para a IA e **Agricultura** para a Câmara.

Outras observações:

- **Onde a IA mais discorda (concordância ampla, medida nas primeiras 3.301):** saneamento (78%), economia (79%) e
  tecnologia (81%). Esses temas não existem separados na lista oficial e dependem da tabela de
  correspondência.
- **Confiança:** 97% dos projetos vieram com confiança `alta` (17.115 de 17.627).
  - Ela ajuda a separar os casos: nas primeiras 3.301, a concordância ampla foi de 93% nas de
    confiança alta e de 76% nas de confiança média.
  - Mesmo assim, ela é otimista. Vale revisar por amostragem antes de usá-la como filtro.

### Como rodar

```powershell
python -m src.classificacao --piloto 2630724 2637474   # testa poucas, compara com a Câmara, NÃO grava
python -m src.classificacao --temas-oficiais          # busca os temas oficiais que faltam (1ª vez: ~20 min)
python -m src.classificacao                           # classifica o que falta + resumo (1ª vez: ~50 min)
python -m src.classificacao --resumo                  # só o resumo (por tema, concordância, custo)
python -m src.classificacao --limite 40               # no máximo 40 proposições (teste)
python -m src.classificacao --schema-teste            # nos schemas de ensaio
```

- **Na rotina diária** (`python -m src.extracao --incremental`), a Camada de IA roda **no fim**,
  só para as proposições novas e só **depois** da carga confirmada. Se a IA falhar, fica só um
  aviso no log: a carga de dados não é desfeita.
- **Chave da API:** `GEMINI_API_KEY` no `.env` (modelo em `.env.example`).
- **No GitHub Actions:** cadastre o Secret **`GEMINI_API_KEY`** em **Settings → Secrets and
  variables → Actions → New repository secret**, com a mesma chave do `.env`. Sem ele, a
  classificação é pulada com um aviso e a rotina roda normalmente.

## Camada gold

### O que é

Um **modelo estrela** no schema `gold` do Supabase. Ele separa **o que aconteceu** (os *fatos*:
cada votação e cada voto) de **quem, o quê e quando** (as *dimensões*: deputado, partido,
proposição e data). Assim, qualquer pergunta vira "pegue os fatos e filtre ou agrupe pelas
dimensões", sem precisar conhecer as regras da silver. A proposta aprovada pelo squad está em
[reports/proposta_gold.md](reports/proposta_gold.md).

```
                           ┌────────────────────┐
                           │      dim_data      │
                           │ PK sk_data         │
                           └──┬──────────────┬──┘
                              │              │
┌────────────────────┐   ┌────┴──────────────┴──┐   ┌────────────────────┐
│    dim_deputado    │   │      fato_voto       │   │    dim_partido     │
│ PK sk_deputado     ├───┤ PK id_votacao +      ├───┤ PK sk_partido      │
└────────────────────┘   │    sk_deputado       │   └────────────────────┘
                         │ FK sk_deputado       │     (partido NO MOMENTO
                         │ FK sk_partido        │      do voto)
                         │ FK sk_data           │
                         │ FK sk_proposicao ────┼──┐
                         └──────────┬───────────┘  │
                                    │ id_votacao   │
                         ┌──────────┴───────────┐  │  ┌────────────────────┐
                         │     fato_votacao     │  └──┤   dim_proposicao   │
                         │ PK id_votacao        ├─────┤ PK sk_proposicao   │
                         │ FK sk_data           │     │ + tema da IA       │
                         │ FK sk_proposicao     │     └────────────────────┘
                         └──────────────────────┘
PK = chave primária (identifica a linha)   FK = chave estrangeira (aponta para uma dimensão)
```

| Tabela | 1 linha = | Linhas (11/12/2026) | Destaques |
|---|---|---|---|
| `fato_votacao` | votação | 24.942 | `aprovada`, `nominal`, totais `qtd_sim`, `qtd_nao`... e `ligacao_proposicao` |
| `fato_voto` | deputado × votação | 260.155 | `sk_partido` = partido **no momento do voto**; medidas `voto_sim`, `voto_nao`... (0 ou 1, é só somar) |
| `dim_proposicao` | proposição | 29.580 | `identificacao` (`PLP 299/2026`), ementa e o **tema da Camada de IA** (`tema_ia_nome`, `resumo_ia`, `confianca_ia`) |
| `dim_deputado` | deputado | 649 | partido **atual** (para votos, use o do `fato_voto`) |
| `dim_partido` | partido | 28 | partidos atuais, extintos (`ativo` = falso) e as linhas `0 = Sem partido` e `-1 = Não informado` |
| `dim_data` | dia | 9.131 | `ano_mes`, `nome_mes`, `trimestre`, `dia_semana`, `fim_de_semana`... (`sk_data` = AAAAMMDD) |

As chaves `sk_...` são números próprios do modelo e mudam a cada recarga. Para guardar uma
referência fora do banco, use o id da API (`id_proposicao`, `id_deputado`), que não muda.

### Como ela é montada

- **Só SQL, dentro do banco** ([sql/gold.sql](sql/gold.sql)): lê o schema `silver` e grava no
  `gold`. Nada sai do Supabase, e a silver nunca é alterada.
- **Recriada inteira a cada execução, numa única transação** ([src/gold.py](src/gold.py)). Antes
  de confirmar, o código faz **6 conferências**:
  - votações e votos da gold = os da silver;
  - proposições da gold = as da silver + 1 (a linha "Sem proposição");
  - soma de `qtd_votos`, `qtd_sim` e `qtd_nao` do `fato_votacao` = as linhas do `fato_voto`.
  Se qualquer uma não bater, **tudo é desfeito** e a gold anterior continua de pé: ninguém vê
  uma gold pela metade.
- **Tema da IA:** só entra a classificação da versão do prompt e do modelo atuais (`config.py`),
  para não misturar critérios. Proposições sem classificação aparecem como "Não classificado".
- **Na rotina diária**, a gold é o último passo (carga → IA → gold), e por isso já sai com os
  temas do dia. Se ela falhar, fica só um aviso no log: a carga não é desfeita.

### Ligação votação → proposição

Para responder "como votaram **em quê**", cada votação precisa apontar para a sua proposição.
O campo da API (`uriProposicaoObjeto`) vem vazio em 71% das votações. Mas o **id da votação
começa pelo id da proposição**: `2655570-39` é a 39ª votação da proposição `2655570`.

- Quando o campo da API existe, ele bate com o começo do id em **100%** dos casos (1.238 de 1.238
  na conferência de 01/12/2026).
- A extração passou a usar essa regra para buscar as proposições votadas, e o comando
  `python -m src.extracao --complementar-proposicoes` trouxe as que faltavam no banco
  (**2.422**, a maioria REQ, PL e PDL). As PL, PLP, MPV e PEC entre elas foram classificadas pela IA.
- **Resultado (11/12/2026): 24.942 de 24.942 votações ligadas a uma proposição** (8.924 pela
  API e 16.018 pelo id). A coluna `ligacao_proposicao` do `fato_votacao` diz de onde veio cada ligação.
- Das **802 votações nominais**, **736 têm tema da IA**. As demais são de tipos que a IA não
  classifica, como PDL.

### Perguntas que ela responde

As respostas com os números atuais estão em
**[reports/gold_respostas.md](reports/gold_respostas.md)**:

1. **Como cada partido votou?** Na aprovação do PL 6155/2026 (09/12/2026), por exemplo, o PT
   votou 64 a 0 a favor e o PL 71 a 19 contra.
2. **Os partidos votam unidos?** NOVO, PSOL, PCdoB e PT votam com a maioria do partido em 98% a
   99% das vezes; União e Cidadania, em 80%. A tabela também lista os deputados que mais votaram
   contra o próprio partido.
3. **Quantas votações foram aprovadas, por mês e por tipo?** 96% das votações são aprovadas, a
   maioria simbólica, em comissões. O mês com mais votações foi outubro de 2025 (1.878).
4. **Como cada partido votou em cada tema?** Esta pergunta cruza a gold com a Camada de IA:
   por exemplo, em Saneamento o PT votou "sim" 99% das vezes e o PL 29%.

Exemplo de consulta (pergunta 1, no SQL Editor do Supabase):

```sql
SELECT p.sigla, SUM(f.voto_sim) AS sim, SUM(f.voto_nao) AS nao
FROM gold.fato_voto f
JOIN gold.dim_partido    p  USING (sk_partido)
JOIN gold.dim_proposicao pr USING (sk_proposicao)
WHERE pr.identificacao = 'PLP 299/2026' AND f.id_votacao = '2655570-39'
GROUP BY p.sigla
ORDER BY COUNT(*) DESC;
```

### Limitações

- **Poucas votações nominais:** 802 em 2 anos (de 24.942 votações). As análises de voto
  individual têm uma base menor do que o total sugere.
- **Não votar não é faltar:** a API lista só quem votou. Calcular faltas exigiria extrair a lista
  de presença.
- **% de "sim" por tema é um indicador:** ela soma votações de emendas, destaques e do texto
  principal. Votar "não" numa emenda pode ser apoiar o projeto. Confira votação por votação.
- **Partido:** para analisar votos, use `fato_voto.sk_partido` (partido na data do voto), e não o
  partido atual de `dim_deputado`. O histórico de filiação fica fora do modelo, porque a API não
  informa as datas.
- **887 votos de 2 votações vêm sem tipo:** filtre com `tipo_voto_indisponivel`.

### Como rodar

```powershell
python -m src.gold                    # recria a gold (lê silver, grava gold) e confere
python -m src.gold --schema-teste     # ensaio: lê a silver e grava em gold_teste
python -m src.relatorio_gold          # atualiza reports/gold_respostas.md com os dados atuais
python -m src.extracao --complementar-proposicoes   # busca as proposições votadas que faltam
```

Na rotina diária a gold é recriada sozinha. Os comandos acima servem para recriar à mão, para
ensaiar ou para atualizar o relatório.

## Histórico do Plenário (análise de partidos)

A tela "Quem decide" precisa das **orientações** de cada partido e do Governo em cada votação,
que a silver não guarda. Por isso uma extração **separada da rotina diária** busca 2 anos de
votações do Plenário (órgão 180 da API), com votos e orientações, e grava no schema próprio
`historico`. A silver e a gold não são tocadas. (Ela nasceu quando o projeto ainda tinha 180 dias,
com só 62 votações nominais; hoje a silver também tem 2 anos.)

| Tabela | 1 linha = | Linhas (11/12/2026) |
|---|---|---|
| `historico.votacoes_plenario` | votação do Plenário | 4.446 (625 nominais, 513 delas com resultado) |
| `historico.votos_plenario` | deputado × votação | 252.591 |
| `historico.orientacoes_plenario` | orientação de um partido, bloco ou do Governo numa votação | 6.680 |

```powershell
python -m src.historico_plenario                  # últimos 730 dias (se parar, continua de onde parou)
python -m src.historico_plenario --schema-teste   # ensaio em historico_teste
python -m src.historico_plenario --pasta data/bronze/historico_plenario/<pasta>   # só refaz o tratamento e a carga
```

Ela reaproveita as mesmas funções de extração, tratamento e carga (upsert numa transação). A
regra de cada indicador da tela "Quem decide" está em [src/dashboard.py](src/dashboard.py):

- **Lado vencedor:** a maioria do partido (sim contra não) votou igual ao resultado. Entram só
  votações em que o partido teve pelo menos 3 votos sim ou não, sem empate, e só partidos com
  pelo menos 20 dessas votações.
- **Governismo:** % dos votos sim e não do partido iguais à orientação do Governo, nas 471
  votações em que o Governo orientou Sim ou Não. O partido precisa de pelo menos 50 votos.

## Cota parlamentar (despesas dos deputados)

Gastos reembolsados pela **CEAP** (Cota para o Exercício da Atividade Parlamentar), de
`/deputados/{id}/despesas`: passagens, divulgação, aluguel de veículos, escritório, combustível...
**Não** inclui salário, verba de gabinete (assessores) nem auxílio-moradia.

```powershell
python -m src.despesas_deputados --meses 24        # carga inicial: 24 meses fechados (~40 min)
python -m src.despesas_deputados --meses 1 --limite-deputados 5 --schema-teste   # ensaio
```

| Tabela | 1 linha = | Linhas (11/12/2026) |
|---|---|---|
| `historico.despesas_deputados` | despesa (nota) | 430.189, de 607 deputados, de dez/2024 a dez/2026. Até nov/2026 (24 meses, o período do painel): R$ 505,3 milhões |

Regras de tratamento ([src/despesas_deputados.py](src/despesas_deputados.py), com testes):

- **Sinal do valor:** a API manda `valorLiquido` negativo em 73% das notas, mesmo sem estorno.
  O reembolso é |`valorLiquido`| = nota − glosa (bate em 99,6%). Guardamos o valor da API
  (`valor_liquido_api`) e o corrigido (`valor_liquido`); estorno de verdade (nota negativa)
  continua negativo.
- **CPF:** fornecedor pessoa física fica só na bronze; a tabela guarda `fornecedor_pessoa_fisica`.
- **Chave:** a API não tem id de despesa; `id_despesa` é uma impressão digital do registro.
- **Rotina diária:** revisita os últimos 3 meses (`MESES_DESPESAS_ROTINA`) dos deputados em
  exercício. A bronze vai para o Storage em partes de 100 deputados.

Na tela "Cota parlamentar", cada deputado é medido em **R$ por mês com despesa** e comparado com a
**mediana dos deputados do mesmo estado** (só quem tem 6 meses ou mais com despesa), porque o teto
da cota depende da distância até Brasília.

## Dashboard

```powershell
python -m src.dashboard                 # lê gold + historico e gera dashboard/radar_legislativo.html
python -m src.dashboard --schema-teste  # lê os schemas *_teste
```

- **Um arquivo HTML só**, com os dados embutidos: abre sem internet e sem servidor. São HTML, CSS
  e JavaScript puros, sem bibliotecas externas.
- **Nenhum número digitado:** manchetes, cartões e gráficos são calculados das consultas à gold
  (e ao `historico`). Se os dados mudam, as frases mudam junto.
- **Duas partes:** 6 telas de conteúdo para o leitor (Panorama, Prioridades, Calendário
  eleitoral, Transparência, Quem decide, Cota parlamentar) e "Sobre os dados", com a parte técnica.
- **Seletor de período por ano civil** (no topo): **2025**, **2026** (ano em curso, abre por
  padrão) e **2 anos**. Cada ano mostra só os seus dados em todas as telas; "2 anos" junta tudo e
  ganha, no Panorama, a comparação **2025 × 2026** (votações, aprovação, voto registrado, lado
  vencedor de cada bloco, cota por mês, tema mais votado e os partidos que mais mudaram o
  governismo). Só ganha um ano próprio o ano com dados desde janeiro: as semanas de dez/2024
  entram apenas em "2 anos". O Python calcula os três períodos e o painel troca entre eles pelo
  endereço (`#decide-2025`), sem servidor. "Sobre os dados" é igual nos três.
- **Custo de tokens da IA** (em "Sobre os dados"): custo equivalente no plano pago, custo por mil
  proposições, tokens e chamadas, quanto vem da entrada e da saída, e a estimativa mensal para
  manter a classificação em dia. Vem de `controle.execucoes_ia`, com os preços de
  `config.PRECOS_IA_USD` (data da consulta em `config.PRECOS_IA_CONSULTADOS_EM`).
- **Cores com significado:** vermelho → azul só para o espectro político ("Quem decide"); nos
  outros gráficos tudo é cinza e só o que a manchete cita aparece em roxo.
- **Tema claro e escuro**, teclas 1 a 7 e **modo apresentação** (tela cheia, ← →). Ele também
  funciona no celular.

## Acesso só leitura ao banco

O n8n (para o alerta) e os professores (para conferir os dados) usam usuários que **só leem**:

```powershell
python -m src.usuario_leitura --usuario leitor_n8n
python -m src.usuario_leitura --usuario leitor_professores
```

- **O que o script faz:** cria o usuário (ou troca a senha, se ele já existir) e dá leitura nos
  schemas `silver`, `gold`, `controle` e `historico`, inclusive nas tabelas criadas depois
  ([sql/usuario_leitura.sql](sql/usuario_leitura.sql)). Pode rodar de novo sem problema.
- **Toda transação é só leitura** e cada consulta tem limite de 60 s.
- **A senha** aparece **uma única vez** no terminal e não é salva em lugar nenhum. Ela vai para o
  banco já cifrada (SCRAM-SHA-256), e por isso não aparece nem no log do banco.

## Decisões de tratamento aprovadas (A a F)

Vieram da análise da amostra (`reports/relatorio_qualidade.md`) e foram aprovadas antes do tratamento.

| # | Problema | Decisão |
|---|---|---|
| **A** | A API devolve 1 linha por deputado **para cada partido** pelo qual ele passou | Duas tabelas: `deputados` (1 por deputado, partido **atual** vindo de `uriPartido`) e `deputados_partidos_historico` (1 por deputado + partido). Nos votos vale o partido **no momento do voto** |
| **B** | Siglas de partidos extintos (PSC, PROS, PTB, PATRIOTA) e `S.PART.` usado como sigla | Siglas mantidas, com a coluna `partido_na_tabela_partidos`; `S.PART.` vira nulo + `sem_partido` = verdadeiro |
| **C** | Votações de proposições que não estão na base (requerimentos, PLs antigos) | Votações mantidas com `proposicao_na_base`; as proposições citadas são buscadas em `/proposicoes/{id}` e entram com `origem = referencia_votacao` (1.147 recuperadas, 0 sem correspondência). Depois, a regra do id da votação trouxe mais 2.422 (ver [Camada gold](#camada-gold)) |
| **D** | Votações que a API lista, mas cujo endereço responde 404 (33 na amostra; 102 nos 2 anos) | Mantidas, com `votos_indisponiveis` = verdadeiro. O mesmo padrão vale para os 887 votos que chegam sem tipo: `tipo_voto_indisponivel` |
| **E** | `aprovacao` vem como 1/0 e virou decimal por causa de nulos | Booleano verdadeiro/falso; nulo quando ausente |
| **F** | As datas vêm sem fuso horário | Mantidas sem fuso (horário de Brasília, como a API entrega) |

## Principais decisões técnicas (e por quê)

- **Bronze em JSON, sem alteração**: guarda tudo que a API mandou, inclusive campos aninhados.
- **Nada é apagado por falta de correspondência**: viram colunas verdadeiro/falso; quem analisa decide.
- **Funções pequenas + testes**: cada regra de limpeza é uma função com teste em `tests/`.
- **Mesmas verificações antes e depois** (`src/verificacoes.py`): a conferência usa a mesma régua da análise.
- **Gold recriada inteira, numa transação, com conferências**: ela é pequena para um banco (cerca de
  324 mil linhas), então recriar é mais simples e seguro do que atualizar aos pedaços. Se uma soma não
  bater, nada muda.
- **IA com critério fixo e custo medido**: prompt versionado, lista de temas única, JSON validado
  e tokens registrados em cada chamada (ver [Camada de IA](#camada-de-ia)).
- Detalhes de cada problema e tratamento: `reports/relatorio_qualidade.md`.
