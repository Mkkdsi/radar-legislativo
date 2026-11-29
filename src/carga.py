"""
CARGA  ->  Supabase (PostgreSQL), schema "silver"

Lê as tabelas da camada silver (arquivos .parquet) e grava cada uma numa
tabela do banco. A connection string vem do arquivo .env (variável DATABASE_URL),
que NÃO vai para o GitHub.

Como rodar:
    python -m src.carga --teste     # só testa a conexão (SELECT version())
    python -m src.carga             # testa a conexão e carrega as tabelas (180 dias)
    python -m src.carga --dias 7    # carrega a silver de teste

SEGURANÇA: a connection string e a senha nunca são impressas. Toda mensagem
de erro passa por mascarar() antes de ir para a tela ou para o log.
"""
import argparse
import os
import re
import ssl
import sys
from urllib.parse import unquote

import pandas as pd
from dotenv import load_dotenv
# O Windows deste computador (Controle Inteligente de Aplicativos) bloqueia as partes
# compiladas (.pyd) do SQLAlchemy. Por isso ele foi instalado em Python puro
# (ver "Carga no Supabase" no README). O driver pg8000 também é Python puro.
from sqlalchemy import create_engine, text

from src import config
from src.utils import configurar_log

# Tabelas da silver e a chave primária de cada uma.
# No histórico a chave usa chave_partido (e não sigla_partido), porque a sigla é
# nula para "sem partido" e chave primária não aceita nulo.
TABELAS = {
    "partidos": ["id"],
    "deputados": ["id"],
    "deputados_partidos_historico": ["id_deputado", "chave_partido"],
    "proposicoes": ["id"],
    "votacoes": ["id"],
    "votos": ["id_votacao", "deputado_id"],
}


class ErroConfiguracao(Exception):
    """Problema no .env (variável ausente, vazia ou em formato inesperado)."""


# =============================================================================
# CONNECTION STRING (lida do .env, nunca mostrada)
# =============================================================================

def ler_url_banco():
    """Lê a connection string do .env com python-dotenv e faz checagens básicas.

    As mensagens de erro descrevem o problema SEM mostrar o valor.
    """
    if not config.ARQUIVO_ENV.exists():
        raise ErroConfiguracao(f"Arquivo .env não encontrado em {config.ARQUIVO_ENV}.")
    load_dotenv(config.ARQUIVO_ENV)  # coloca as variáveis do .env no ambiente
    url = os.getenv(config.VARIAVEL_BANCO, "").strip()

    if not url:
        raise ErroConfiguracao(f"A variável {config.VARIAVEL_BANCO} não existe ou está vazia "
                               "no .env.")
    if "COLE_AQUI" in url:
        raise ErroConfiguracao(f"{config.VARIAVEL_BANCO} ainda tem o texto modelo. Cole a "
                               "connection string e SALVE o arquivo (Ctrl+S).")
    if not url.startswith(("postgresql://", "postgres://", "postgresql+psycopg://")):
        raise ErroConfiguracao(f"{config.VARIAVEL_BANCO} não começa com postgresql://. "
                               "No Supabase, copie a connection string do tipo URI.")
    if "[" in url or "]" in url:
        raise ErroConfiguracao("A connection string tem colchetes [ ]. O modelo do Supabase "
                               "mostra [YOUR-PASSWORD]: troque TUDO, inclusive os colchetes, "
                               "pela senha.")
    return url


def senha_da_url(url):
    """Pega a senha de dentro da URL (entre 'usuario:' e o último '@').

    Só serve para mascarar() saber o que esconder; nunca é impressa.
    """
    achado = re.search(r"://[^:/@]+:(.*)@[^@]*$", url)
    return achado.group(1) if achado else None


def mascarar(texto, url):
    """Troca a URL inteira e a senha (pura e decodificada) por *** num texto."""
    texto = str(texto)
    senha = senha_da_url(url)
    for segredo in [url, senha, unquote(senha) if senha else None]:
        if segredo:
            texto = texto.replace(segredo, "***")
    return texto


def diagnosticar(erro):
    """Explica em linguagem simples os erros de conexão mais comuns."""
    msg = str(erro).lower()
    if "password authentication failed" in msg:
        return ("Senha recusada pelo banco. Causas comuns: (1) senha digitada errada; "
                "(2) a senha tem caracteres especiais (@ : / ? # [ ] % & + espaço) que precisam "
                "ser codificados (percent-encode) dentro da URL; (3) usuário errado: no Session "
                "pooler o usuário é 'postgres.<id-do-projeto>', não só 'postgres'.")
    if "could not translate host name" in msg or "name or service not known" in msg \
            or "getaddrinfo failed" in msg:
        return ("Endereço do servidor não encontrado. Confira se a URL foi colada inteira e se "
                "há internet. Se a senha tiver '@', o endereço pode ter sido 'cortado' no lugar "
                "errado: codifique o '@' da senha como %40.")
    if "certificate verify failed" in msg:
        if not config.ARQUIVO_CA_BANCO.exists():
            return ("A conexão criptografada não conseguiu confirmar o certificado do servidor "
                    "(a senha NÃO foi recusada; o problema é antes disso). Baixe o certificado "
                    "no Supabase (Database Settings > SSL Configuration > Download certificate) "
                    f"e salve em {config.ARQUIVO_CA_BANCO}.")
        return ("Mesmo com o certificado do Supabase, o servidor não foi confirmado. "
                "Confira se o arquivo baixado é o do seu projeto.")
    if "timeout" in msg or "timed out" in msg:
        return "O servidor não respondeu a tempo (rede/firewall ou projeto pausado no Supabase)."
    if "tenant or user not found" in msg:
        return ("O pooler não reconheceu o usuário/projeto. No Session pooler o usuário deve "
                "ser 'postgres.<id-do-projeto>'. Copie a URI de novo no painel do Supabase.")
    if "invalid" in msg and ("dsn" in msg or "url" in msg or "port" in msg):
        return ("A connection string está em formato inválido. Se a senha tiver caracteres "
                "especiais (@ : / ? #), codifique-os (percent-encode).")
    return "Erro não identificado automaticamente; veja a mensagem (já mascarada) acima."


# =============================================================================
# BANCO
# =============================================================================

def criar_contexto_ssl():
    """Prepara a criptografia da conexão, conferindo o certificado do servidor.

    O Supabase assina o certificado do banco com uma autoridade própria, que não
    vem instalada no Windows. Se o arquivo dessa autoridade (config.ARQUIVO_CA_BANCO)
    existir, mandamos o Python confiar nela também.
    """
    contexto = ssl.create_default_context()
    if config.ARQUIVO_CA_BANCO.exists():
        contexto.load_verify_locations(cafile=config.ARQUIVO_CA_BANCO)
    return contexto


def criar_engine(url):
    """Cria o 'motor' do SQLAlchemy, que abre as conexões com o banco.

    Driver: pg8000, escrito só em Python (sem .dll, então o Windows não bloqueia).
    Para isso, o prefixo vira 'postgresql+pg8000://'.
    Criptografia: o pg8000 não entende '?sslmode=' na URL; por isso tiramos os
    parâmetros da URL e passamos um 'contexto SSL' do Python, que criptografa a
    conexão e confere o certificado do servidor.
    """
    url_driver = re.sub(r"^postgres(ql)?(\+\w+)?://", "postgresql+pg8000://", url)
    url_driver = re.sub(r"\?[^@]*$", "", url_driver)  # remove ?sslmode=... do fim
    argumentos = {"ssl_context": criar_contexto_ssl(), "timeout": 15}
    # hide_parameters=True: o SQLAlchemy não copia os valores inseridos nas mensagens de erro
    return create_engine(url_driver, connect_args=argumentos, pool_pre_ping=True,
                         hide_parameters=True)


def testar_conexao(engine):
    """SELECT version(): a consulta mais simples possível. Devolve a versão do PostgreSQL."""
    with engine.connect() as conexao:
        return conexao.execute(text("SELECT version()")).scalar()


def arquivo_silver(nome, dias):
    """Arquivo parquet mais recente de uma tabela silver (ex.: votos_2026-11-27_180d).

    O padrão exige a data (????-??-??) logo depois do nome. Com só "{nome}_*",
    "deputados_*" também pegaria "deputados_partidos_historico_..." (bug corrigido).
    """
    arquivos = sorted(config.PASTA_SILVER.glob(f"{nome}_????-??-??_{dias}d.parquet"))
    if not arquivos:
        raise FileNotFoundError(f"Silver de '{nome}' ({dias}d) não encontrada. "
                                "Rode python -m src.tratamento antes.")
    return arquivos[-1]


def carregar_tabela(engine, nome, df, chave):
    """Grava um DataFrame como tabela no banco (substituindo, se já existir).

    if_exists='replace': rodar de novo recria a tabela (carga idempotente: o
    resultado é o mesmo não importa quantas vezes você rode).
    chunksize=1000 + method='multi': envia 1000 linhas por comando (bem mais rápido).
    Depois cria a chave primária, que também GARANTE que não há duplicados.
    """
    schema = config.SCHEMA_BANCO
    df.to_sql(nome, engine, schema=schema, if_exists="replace", index=False,
              chunksize=1000, method="multi")
    if chave:
        colunas = ", ".join(f'"{c}"' for c in chave)
        with engine.begin() as conexao:
            conexao.execute(text(f'ALTER TABLE {schema}."{nome}" ADD PRIMARY KEY ({colunas})'))


def contar_linhas(engine, nomes):
    """{tabela: linhas} contando direto no banco (para conferir a carga)."""
    with engine.connect() as conexao:
        return {nome: conexao.execute(
                    text(f'SELECT count(*) FROM {config.SCHEMA_BANCO}."{nome}"')).scalar()
                for nome in nomes}


def carregar_tudo(engine, dias, log):
    """Cria o schema, carrega todas as tabelas silver e confere as contagens."""
    with engine.begin() as conexao:
        conexao.execute(text(f"CREATE SCHEMA IF NOT EXISTS {config.SCHEMA_BANCO}"))

    linhas_arquivo = {}
    for nome, chave in TABELAS.items():
        caminho = arquivo_silver(nome, dias)
        df = pd.read_parquet(caminho)
        log.info("Carregando %-30s %8d linhas (de %s)...", nome, len(df), caminho.name)
        carregar_tabela(engine, nome, df, chave)
        linhas_arquivo[nome] = len(df)

    no_banco = contar_linhas(engine, TABELAS)
    log.info("Conferência (linhas no arquivo silver x linhas no banco):")
    for nome in TABELAS:
        ok = "OK" if no_banco[nome] == linhas_arquivo[nome] else "DIFERENTE!"
        log.info("  %s.%-30s arquivo %8d | banco %8d | %s", config.SCHEMA_BANCO, nome,
                 linhas_arquivo[nome], no_banco[nome], ok)


# =============================================================================
# PROGRAMA PRINCIPAL
# =============================================================================

def main():
    parser = argparse.ArgumentParser(description="Carrega a silver no Supabase.")
    parser.add_argument("--dias", type=int, default=config.DIAS_PADRAO)
    parser.add_argument("--teste", action="store_true", help="só testa a conexão")
    args = parser.parse_args()
    log = configurar_log("carga")

    try:
        url = ler_url_banco()
    except ErroConfiguracao as erro:
        log.error("Configuração: %s", erro)  # nenhuma dessas mensagens contém o valor
        sys.exit(1)

    try:
        engine = criar_engine(url)
        versao = testar_conexao(engine)
        log.info("Conexão OK: %s", versao.split(",")[0])
        if not args.teste:
            carregar_tudo(engine, args.dias, log)
    except Exception as erro:  # qualquer erro: mostramos só a versão mascarada
        log.error("Falhou (%s): %s", type(erro).__name__, mascarar(erro, url))
        log.error("Diagnóstico: %s", diagnosticar(erro))
        sys.exit(1)


if __name__ == "__main__":
    main()
