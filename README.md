# Radar Legislativo

Projeto do Data Challenge da pós em Engenharia de Dados: extrair e tratar dados da
[API de Dados Abertos da Câmara dos Deputados](https://dadosabertos.camara.leg.br/swagger/api.html)
(pública, sem chave) sobre deputados, partidos, proposições, votações e votos dos últimos 180 dias.

## Objetivo

Montar um pipeline de dados reproduzível que:

1. **extrai** da API da Câmara os dados de deputados, partidos, proposições, votações e votos;
2. **avalia a qualidade** desses dados numa amostra e documenta cada problema encontrado;
3. **trata** os dados com funções testadas, gerando tabelas limpas e padronizadas;
4. **carrega** as tabelas num banco PostgreSQL (Supabase), para análises e dashboards;
5. **classifica** cada proposição por tema com IA (Gemini), sempre com a mesma lista de temas e o
   mesmo critério, medindo tokens e custo (ver [Camada de IA](#camada-de-ia));
6. (próxima etapa) organiza tudo num **modelo estrela** (camada gold) para responder perguntas
   como *"como cada partido votou nas proposições de um período?"*.

## Arquitetura medalhão (bronze → silver → gold)

Os dados passam por "camadas", cada uma mais refinada que a anterior:

| Camada | O que tem | Regra |
|---|---|---|
| **bronze** | dados crus, exatamente como a API devolveu (JSON) | **nunca alterar**. Se o tratamento der errado, refazemos a partir daqui sem chamar a API de novo |
| **silver** | dados limpos e padronizados (Parquet + CSV) | uma tabela por entidade, colunas padronizadas, tipos corretos |
| **gold** | modelo estrela (fatos e dimensões) para análise/dashboards | **em proposta**: ver `reports/proposta_gold.md` |

No Supabase, cada camada fica num **schema** próprio (`silver` agora, `gold` em seguida).

## Estrutura do projeto

```
radar_legislativo/
├── data/
│   ├── bronze/            dados brutos da API (um JSON por tabela + _manifesto com período e contagens)
│   ├── silver/            dados limpos (Parquet para análise, CSV para abrir no Excel)
│   └── gold/              tabelas analíticas (próximas etapas)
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
│   └── classificacao_banco.py  CAMADA DE IA: o que classificar, lotes, cota diária, resumo
├── prompts/               prompts versionados da IA (classificacao_v1.md)
├── sql/                   scripts SQL (tabela de controle e tabelas da Camada de IA)
├── .github/workflows/     rotina diária no GitHub Actions (rotina_diaria.yml)
├── n8n/                   fluxo do n8n que dispara a rotina (sem token: ele fica no n8n)
├── certs/                 certificado PÚBLICO do Supabase (prod-ca-2021.crt), para a conexão segura
├── reports/               relatórios de qualidade, resumo do tratamento e proposta da gold
├── logs/                  um arquivo .log por execução de cada etapa
├── notebooks/             exploração livre (Jupyter), fora do pipeline oficial
├── tests/                 testes automáticos (tratamento, carga, controle, storage e Camada de IA)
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
python -m src.extracao            # completo: últimos 180 dias (~35 min)
```

- Divide o período em janelas de até 30 dias e percorre todas as páginas (100 itens + link `next`).
- Pausa de 0,3 s entre requisições e até 5 novas tentativas em caso de erro (esperando 5 s, 10 s, 15 s...).
- **Se parar no meio** (queda de internet, Ctrl+C), rode o mesmo comando de novo: ele continua
  de onde parou. O progresso fica em `data/bronze/_em_andamento_<N>d/` e é apagado ao final.
- Saída: `data/bronze/<tabela>_<data da extração>_<N>d.json` + `_manifesto_...json`.
- No fim, busca em `/proposicoes/{id}` as proposições **votadas** no período que não vieram
  pelo filtro de data (ex.: requerimentos, PLs antigos) → `proposicoes_referenciadas_...json`.
  Para rodar só esse passo sobre uma extração já feita: `python -m src.extracao --referenciadas`.
- Votações ou proposições que a API lista mas responde **404** são registradas (não travam a extração).

**Atenção às proposições:** na API, `dataInicio/dataFim` de `/proposicoes` trazem proposições que
*tramitaram* no período (inclusive de 2003!). Para as *apresentadas* no período usamos
`dataApresentacaoInicio/dataApresentacaoFim`. Isso foi testado direto na API.

### Etapa 2: análise de qualidade da amostra (primeiros 30 dias)

```powershell
python -m src.analise_amostra             # usa a extração de 180 dias
python -m src.analise_amostra --dias 7    # usa a extração de teste
```

Saída: `reports/relatorio_qualidade.md` (abra no VS Code e use **Ctrl+Shift+V** para visualizar).

### Etapa 3: tratamento (bronze → silver)

```powershell
python -m pytest -v               # 1º: confere se as funções de tratamento estão corretas
python -m src.tratamento          # 2º: trata os 180 dias (use --dias 7 para o teste)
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

**Para ler no pandas:** `pd.read_parquet("data/silver/votos_2026-11-27_180d.parquet")`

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
   carga completa de 180 dias.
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

A bronze de cada execução fica em `data/bronze/incremental/<data>_execucao_<id>/`. Se o `.env` tiver
`SUPABASE_URL` e `SUPABASE_SECRET_KEY`, ela também é copiada para o bucket privado `bronze` do
Supabase Storage, **antes** do upsert. Se essa cópia falhar, a execução vira `falha` e o banco não muda.

### Automação: n8n → GitHub Actions → Supabase

```
n8n (no seu PC, 6h de Brasília) --chama a API do GitHub--> GitHub Actions
    --> python -m src.extracao --incremental --> Supabase (silver + controle + Storage)
```

- `.github/workflows/rotina_diaria.yml`: instala o Python e as bibliotecas, roda os testes e, se
  passarem, roda a rotina incremental. Para rodar à mão: aba **Actions → Rotina diária → Run workflow**.
- Segredos em **Settings → Secrets and variables → Actions**: `DATABASE_URL`, `SUPABASE_URL`,
  `SUPABASE_SECRET_KEY` e `GEMINI_API_KEY` (Camada de IA; sem ele a classificação é pulada com um
  aviso e o resto da rotina roda normalmente). No GitHub Actions a cópia no Storage é **obrigatória**, porque o computador
  do GitHub é apagado no fim de cada execução.
- O cron do GitHub usa **UTC** (9h UTC = 6h de Brasília). O agendamento reserva está no arquivo,
  desligado, porque quem agenda é o n8n.
- `n8n/rotina_diaria_n8n.json`: fluxo para importar no n8n (gatilho às 6h, fuso `America/Sao_Paulo`,
  e chamada à API do GitHub). Não contém o token. O token (fine-grained, só este repositório,
  permissão **Actions: Read and write**) fica só nas **Credentials** do n8n, como cabeçalho
  `Authorization` com o valor `Bearer <token>`.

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
- em 26% das proposições, a Câmara dá a mesma relevância a todos os temas, sem apontar um principal;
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
- **Só PL, PLP, MPV e PEC.** REQ (requerimentos) e SLD (sugestões ao orçamento) ficam de fora.
  **Próxima etapa:** eles podem herdar o tema da proposição a que se referem. A ementa deles
  costuma citar o projeto, e a votação liga o requerimento ao projeto.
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

Resultado da classificação completa (01/12/2026):

| | Valor |
|---|---|
| Proposições classificadas | **3.301** (100% das PL, PLP, MPV e PEC da silver) |
| Chamadas ao Gemini | 169, incluindo o teste e 3 novas tentativas |
| Tokens | 686.925 de entrada e 262.741 de saída |
| Custo real | **US$ 0** |
| Custo equivalente no plano pago | **US$ 0,86** no total, cerca de **US$ 0,00026 por proposição** |
| Rotina diária, estimativa por mês | cerca de 550 proposições novas, **US$ 0,15** no plano pago e 28 chamadas (cabe folgado no free tier) |

Os totais ficam em `controle.execucoes_ia` (uma linha por execução) e o rateio por proposição em
`silver.proposicoes_classificacao_ia`. O resumo atualizado sai em
`reports/classificacao_resumo_v1.md`.

### Resultado e concordância com a Câmara

| Tema principal | Proposições | % |
|---|---|---|
| Segurança pública e justiça criminal | 398 | 12,1% |
| Saúde | 356 | 10,8% |
| Educação, cultura e esporte | 312 | 9,5% |
| Direitos humanos e assistência social | 306 | 9,3% |
| Economia, negócios e consumidor | 304 | 9,2% |
| Estado, política e instituições | 296 | 9,0% |
| Trabalho e previdência | 240 | 7,3% |
| Transporte e cidades | 208 | 6,3% |
| Tecnologia, IA e comunicações | 180 | 5,5% |
| Homenagens e datas comemorativas | 141 | 4,3% |
| Tributação | 140 | 4,2% |
| Meio ambiente e clima | 140 | 4,2% |
| Orçamento e contas públicas | 93 | 2,8% |
| Agropecuária e agronegócio | 92 | 2,8% |
| Energia e mineração | 56 | 1,7% |
| Saneamento | 38 | 1,2% |
| Outros | 1 | 0,0% |

Duas medidas de concordância, calculadas sobre as 3.258 proposições que têm tema oficial:

- **Ampla (métrica principal): 92,4%** (3.012 de 3.258). O tema principal da IA está entre os
  temas oficiais da proposição, já traduzidos para a nossa lista.
- **Estrita: 69,2%** (1.671 de 2.416). O tema principal da IA é **o tema oficial mais relevante**.
  - **Quando ela se aplica:** a Câmara numera a relevância dos temas (0 = mais relevante, depois
    1, 2...), mas em **26%** das proposições (842) põe todos os temas empatados em 0. Com empate
    não existe "o mais relevante", então a estrita só é medida nas outras 2.416.
  - **Correção do piloto:** no piloto, 4 das 5 proposições tinham empate, e isso dava a impressão
    de que quase sempre seria assim. Na base completa, a maioria tem um tema mais relevante.
  - **Por que fica abaixo da ampla:** a Câmara costuma pôr em primeiro lugar a área
    administrativa ("Administração Pública") ou a da lei alterada. A nossa regra escolhe a área
    do efeito. Por exemplo, "proíbe o abate de pintinhos machos" é **Meio ambiente** (proteção
    animal) para a IA e **Agricultura** para a Câmara.

Outras observações:

- **Onde a IA mais discorda (concordância ampla):** saneamento (78%), economia (79%) e
  tecnologia (81%). Esses temas não existem separados na lista oficial e dependem da tabela de
  correspondência.
- **Confiança:** 98% das classificações vieram com confiança `alta`.
  - Ela ajuda a separar os casos: a concordância ampla é de 93% nas de confiança alta e de 76%
    nas de confiança média.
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

## Decisões de tratamento aprovadas (A a F)

Vieram da análise da amostra (`reports/relatorio_qualidade.md`) e foram aprovadas antes do tratamento.

| # | Problema | Decisão |
|---|---|---|
| **A** | A API devolve 1 linha por deputado **para cada partido** pelo qual ele passou | Duas tabelas: `deputados` (1 por deputado, partido **atual** vindo de `uriPartido`) e `deputados_partidos_historico` (1 por deputado + partido). Nos votos vale o partido **no momento do voto** |
| **B** | Siglas de partidos extintos (PSC, PROS, PTB, PATRIOTA) e `S.PART.` usado como sigla | Siglas mantidas, com a coluna `partido_na_tabela_partidos`; `S.PART.` vira nulo + `sem_partido` = verdadeiro |
| **C** | Votações de proposições que não estão na base (requerimentos, PLs antigos) | Votações mantidas com `proposicao_na_base`; as proposições citadas são buscadas em `/proposicoes/{id}` e entram com `origem = referencia_votacao` (1.147 recuperadas, 0 sem correspondência) |
| **D** | Votações que a API lista, mas cujo endereço responde 404 (33) | Mantidas, com `votos_indisponiveis` = verdadeiro. O mesmo padrão vale para os 466 votos que chegam sem tipo: `tipo_voto_indisponivel` |
| **E** | `aprovacao` vem como 1/0 e virou decimal por causa de nulos | Booleano verdadeiro/falso; nulo quando ausente |
| **F** | As datas vêm sem fuso horário | Mantidas sem fuso (horário de Brasília, como a API entrega) |

## Principais decisões técnicas (e por quê)

- **Bronze em JSON, sem alteração**: guarda tudo que a API mandou, inclusive campos aninhados.
- **Nada é apagado por falta de correspondência**: viram colunas verdadeiro/falso; quem analisa decide.
- **Funções pequenas + testes**: cada regra de limpeza é uma função com teste em `tests/`.
- **Mesmas verificações antes e depois** (`src/verificacoes.py`): a conferência usa a mesma régua da análise.
- **IA com critério fixo e custo medido**: prompt versionado, lista de temas única, JSON validado
  e tokens registrados em cada chamada (ver [Camada de IA](#camada-de-ia)).
- Detalhes de cada problema e tratamento: `reports/relatorio_qualidade.md`.
