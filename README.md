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
5. (próxima etapa) organiza tudo num **modelo estrela** (camada gold) para responder perguntas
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
│   └── carga.py           silver → Supabase (PostgreSQL), lendo a connection string do .env
├── sql/                   scripts SQL (ex.: criação da tabela de controle)
├── .github/workflows/     rotina diária no GitHub Actions (rotina_diaria.yml)
├── n8n/                   fluxo do n8n que dispara a rotina (sem token: ele fica no n8n)
├── certs/                 certificado PÚBLICO do Supabase (prod-ca-2021.crt), para a conexão segura
├── reports/               relatórios de qualidade, resumo do tratamento e proposta da gold
├── logs/                  um arquivo .log por execução de cada etapa
├── notebooks/             exploração livre (Jupyter), fora do pipeline oficial
├── tests/                 testes automáticos das funções de tratamento
├── .env                   connection string do banco (SECRETO, fora do Git)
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
- Segredos em **Settings → Secrets and variables → Actions**: `DATABASE_URL`, `SUPABASE_URL` e
  `SUPABASE_SECRET_KEY`. No GitHub Actions a cópia no Storage é **obrigatória**, porque o computador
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
- Detalhes de cada problema e tratamento: `reports/relatorio_qualidade.md`.
