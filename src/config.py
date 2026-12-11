"""
Configurações do projeto Radar Legislativo.

TUDO que pode mudar (período, URL, caminhos, pausas) fica aqui.
Assim, nenhum valor fica "escondido" no meio do código: se algo precisar
mudar, você mexe só neste arquivo.
"""
from datetime import date, timedelta
from pathlib import Path

# -----------------------------------------------------------------------------
# PERÍODO
# -----------------------------------------------------------------------------
DIAS_PADRAO = 730     # tamanho do período completo: 2 anos (era 180 dias até 08/12/2026)
DIAS_TESTE = 7        # tamanho do teste rápido
DIAS_AMOSTRA = 30     # a análise de qualidade usa os primeiros 30 dias do período
TAMANHO_JANELA = 30   # a API não gosta de intervalos longos: dividimos em janelas de 30 dias


def calcular_periodo(dias, data_fim=None):
    """Devolve (data_inicio, data_fim) para os últimos `dias` dias.

    O "- 1" é porque hoje já conta como um dos dias:
    com dias=7 e hoje=27, o período vai de 21 a 27 (7 dias).
    """
    data_fim = data_fim or date.today()
    data_inicio = data_fim - timedelta(days=dias - 1)
    return data_inicio, data_fim


# -----------------------------------------------------------------------------
# API DA CÂMARA
# -----------------------------------------------------------------------------
URL_BASE = "https://dadosabertos.camara.leg.br/api/v2"
TIPOS_PROPOSICAO = ["PL", "PEC", "PLP", "MPV"]
# Na API, "sem partido" é um "partido" com sigla S.PART. e este id
# (descoberto na análise: não aparece na lista de /partidos).
SIGLA_SEM_PARTIDO = "S.PART."
ID_SEM_PARTIDO = 36852
# Valores de `chave_partido` no histórico quando não há sigla (chave primária não aceita nulo)
CHAVE_SEM_PARTIDO = "SEM_PARTIDO"
CHAVE_PARTIDO_NAO_INFORMADO = "NAO_INFORMADO"
ITENS_POR_PAGINA = 100   # o máximo que a API aceita por página
PAUSA_SEGUNDOS = 0.3     # espera depois de cada requisição (para não sobrecarregar a API)
TENTATIVAS = 5           # quantas vezes tentar de novo se der erro temporário
TIMEOUT_SEGUNDOS = 60    # tempo máximo esperando uma resposta

# -----------------------------------------------------------------------------
# CAMINHOS DAS PASTAS
# -----------------------------------------------------------------------------
# Path(__file__) = este arquivo (src/config.py)
# .parent = pasta src/ ; .parent.parent = raiz do projeto
RAIZ = Path(__file__).resolve().parent.parent

PASTA_BRONZE = RAIZ / "data" / "bronze"
PASTA_SILVER = RAIZ / "data" / "silver"
PASTA_GOLD = RAIZ / "data" / "gold"
PASTA_REPORTS = RAIZ / "reports"
PASTA_LOGS = RAIZ / "logs"

# -----------------------------------------------------------------------------
# BANCO DE DADOS (Supabase / PostgreSQL)
# -----------------------------------------------------------------------------
# A connection string NÃO fica aqui: fica no arquivo .env (fora do Git).
# Aqui só guardamos o NOME da variável que o .env define.
ARQUIVO_ENV = RAIZ / ".env"
VARIAVEL_BANCO = "DATABASE_URL"
# Schema próprio (e não "public"): no Supabase, tabelas do "public" ficam expostas
# na API automática do projeto. "silver" também segue a arquitetura medalhão.
SCHEMA_BANCO = "silver"
# Schema da tabela de controle das execuções (separado dos dados)
SCHEMA_CONTROLE = "controle"
# Schema da camada gold (modelo estrela, montado a partir da silver)
SCHEMA_GOLD = "gold"
# Votações do Plenário de 2 anos (src/historico_plenario.py), separadas da rotina diária
SCHEMA_HISTORICO = "historico"
# Ensaio: com --schema-teste tudo vai para silver_teste / controle_teste,
# sem tocar nas tabelas de verdade
SUFIXO_SCHEMA_TESTE = "_teste"


def schemas(teste=False):
    """Nomes dos schemas usados: os de verdade ou os de ensaio (--schema-teste)."""
    sufixo = SUFIXO_SCHEMA_TESTE if teste else ""
    return {"silver": SCHEMA_BANCO + sufixo, "controle": SCHEMA_CONTROLE + sufixo,
            "gold": SCHEMA_GOLD + sufixo}


# Tabelas da silver (na ordem de carga) e a chave primária de cada uma.
# No histórico a chave usa chave_partido (e não sigla_partido), porque a sigla é
# nula para "sem partido" e chave primária não aceita nulo.
CHAVES_SILVER = {
    "partidos": ["id"],
    "deputados": ["id"],
    "deputados_partidos_historico": ["id_deputado", "chave_partido"],
    "proposicoes": ["id"],
    "votacoes": ["id"],
    "votos": ["id_votacao", "deputado_id"],
}

# Arquivos .sql do projeto (ex.: criação da tabela de controle)
PASTA_SQL = RAIZ / "sql"

# -----------------------------------------------------------------------------
# ROTINA DIÁRIA (extração incremental)
# -----------------------------------------------------------------------------
# A janela começa MARGEM_DIAS antes da última carga com sucesso, para pegar
# votações e votos que a Câmara publica com atraso.
MARGEM_DIAS = 7
# Cota parlamentar (src/despesas_deputados.py): a rotina diária revisita os últimos N meses,
# incluindo o atual, porque as notas entram no sistema com atraso.
MESES_DESPESAS_ROTINA = 3
# Uma execução "em_andamento" mais nova que isso impede outra de começar
# (evita duas rotinas gravando ao mesmo tempo). Mais velha = abandonada.
HORAS_EXECUCAO_ABANDONADA = 6

# -----------------------------------------------------------------------------
# SUPABASE STORAGE (cópia da bronze de cada execução)
# -----------------------------------------------------------------------------
# No GitHub Actions o computador é apagado no fim de cada execução, então a bronze
# vai para um bucket PRIVADO do Supabase Storage. Os VALORES ficam no .env / Secrets;
# aqui só os NOMES das variáveis.
VARIAVEL_SUPABASE_URL = "SUPABASE_URL"            # ex.: https://xxxx.supabase.co
VARIAVEL_SUPABASE_CHAVE = "SUPABASE_SECRET_KEY"   # chave secreta (nunca no código!)
BUCKET_BRONZE = "bronze"
# Certificado da autoridade (CA) do Supabase: baixado no painel do projeto
# (Database Settings > SSL Configuration > Download certificate). É PÚBLICO (não é senha).
# Com ele, o Python consegue confirmar que está falando mesmo com o servidor do Supabase.
ARQUIVO_CA_BANCO = RAIZ / "certs" / "prod-ca-2021.crt"

# Nomes das 5 tabelas, na ordem em que são extraídas
TABELAS = ["deputados", "partidos", "proposicoes", "votacoes", "votos"]

# -----------------------------------------------------------------------------
# CAMADA DE IA (classificação temática das proposições, com o Gemini)
# -----------------------------------------------------------------------------
# A chave fica no .env / Secrets; aqui só o NOME da variável.
VARIAVEL_GEMINI = "GEMINI_API_KEY"
PASTA_PROMPTS = RAIZ / "prompts"
# Trocar o prompt = criar prompts/classificacao_v2.md e mudar esta linha.
# As classificações da v1 continuam no banco; a v2 entra ao lado (dá para comparar).
VERSAO_PROMPT = "v1"
# Flash-Lite estável mais novo (aistudio.google.com/docs/models, consultado em 01/12/2026)
MODELO_IA = "gemini-3.5-flash-lite"
# Projetos: classificados pela IA e comparados com os temas oficiais da Câmara
TIPOS_PROJETO = ["PL", "PLP", "MPV", "PEC"]
# Tudo o que recebe tema. REQ (requerimentos) e SLD (sugestões de emenda à LDO) entram
# depois dos projetos. Um REQ que cita um projeto da base HERDA o tema dele (sem IA);
# os demais REQ e os SLD são classificados pela IA pela própria ementa.
TIPOS_CLASSIFICAR = TIPOS_PROJETO + ["REQ", "SLD"]
TIPOS_HERDAM_TEMA = ["REQ"]
# Temperatura 0 = a IA escolhe sempre a resposta mais provável (menos variação)
TEMPERATURA_IA = 0
# Quanto a IA "pensa" antes de responder: minimal / low / medium / high.
# Classificar ementa curta é tarefa simples; pensar mais só gasta tokens.
NIVEL_RACIOCINIO_IA = "minimal"
# Várias proposições por chamada: o free tier limita CHAMADAS por minuto e por dia,
# e as instruções (o prompt) são enviadas uma vez por chamada, não uma por proposição.
PROPOSICOES_POR_CHAMADA = 20
# Limites do free tier. O Google NÃO publica os números na documentação: veja os seus
# em aistudio.google.com > Usage / Rate limit e ajuste aqui. Valores conservadores.
# O limite diário zera à meia-noite do horário do Pacífico (5h ou 6h de Brasília).
LIMITE_CHAMADAS_POR_MINUTO = 10
LIMITE_CHAMADAS_POR_DIA = 500
# Quantas vezes esperar e tentar de novo quando a API pede para ir mais devagar (429)
# ou quando o Google está instável (5xx)
TENTATIVAS_IA = 5
# Erro 5xx: primeira espera em segundos; dobra a cada tentativa (30 s, 1, 2 e 4 min)
ESPERA_5XX_IA = 30.0
MAX_TEMAS_SECUNDARIOS = 2
TAMANHO_MAX_RESUMO = 200
# Preço do plano PAGO (Standard), em dólares por 1 milhão de tokens, para estimar
# quanto a classificação custaria fora do free tier (aistudio.google.com/docs/pricing,
# consultado em 01/12/2026). O preço de saída já inclui os tokens de raciocínio.
PRECOS_IA_USD = {
    "gemini-3.5-flash-lite": {"entrada": 0.30, "saida": 2.50},
}
PRECOS_IA_CONSULTADOS_EM = "01/12/2026"
# Temas oficiais da Câmara: na rotina diária, no máximo esta quantidade por execução
# (a primeira busca completa, ~3.300 proposições, é feita à mão com --temas-oficiais).
LIMITE_TEMAS_OFICIAIS_ROTINA = 300
# Teto de proposições que a ROTINA DIÁRIA manda para a IA (50 lotes de 20). Um dia normal tem
# ~40 novas; o teto só vale em dias de acúmulo (ex.: depois da carga de 2 anos), para a rotina
# não passar do tempo máximo do GitHub Actions. O acúmulo é classificado com
# `python -m src.classificacao` (sem teto) ou nos dias seguintes.
LIMITE_CLASSIFICACOES_ROTINA = 1000
# A cada quantas proposições o progresso da busca dos temas oficiais é gravado
LOTE_TEMAS_OFICIAIS = 50
# Fuso em que o Google zera a cota diária do free tier
FUSO_COTA_GEMINI = "America/Los_Angeles"
