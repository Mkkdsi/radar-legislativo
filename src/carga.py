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
import sys

import pandas as pd
from sqlalchemy import text

from src import config
from src.banco import (ErroConfiguracao, criar_engine, diagnosticar, ler_url_banco,
                       mascarar, testar_conexao)
from src.utils import configurar_log

# Tabelas da silver e a chave primária de cada uma (definidas em config.py)
TABELAS = config.CHAVES_SILVER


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
