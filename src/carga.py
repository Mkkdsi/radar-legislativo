"""
CARGA  ->  Supabase (PostgreSQL), schema "silver"

Grava as tabelas da silver no banco com UPSERT: insere as linhas novas e
atualiza as que mudaram, pela chave primária. Nada é duplicado e nada é apagado.

Como rodar:
    python -m src.carga --teste           # só testa a conexão (SELECT version())
    python -m src.carga                   # upsert da silver de 180 dias (arquivos .parquet)
    python -m src.carga --dias 7          # upsert da silver de teste
    python -m src.carga --schema-teste    # ensaio: grava em silver_teste, não na silver

A rotina diária (python -m src.extracao --incremental) usa a mesma função
carregar_silver(), com as tabelas da janela já tratadas em memória.

SEGURANÇA: a connection string e a senha nunca são impressas. Toda mensagem
de erro passa por mascarar() antes de ir para a tela ou para o log.
"""
import argparse
import sys

import pandas as pd
from sqlalchemy import text

from src import config
from src.banco import (ErroConfiguracao, criar_engine, diagnosticar, ler_url_banco,
                       mascarar, tabela_existe, testar_conexao)
from src.controle import contar_linhas, garantir_colunas_de_carga
from src.utils import configurar_log

# Tabelas da silver e a chave primária de cada uma (definidas em config.py)
TABELAS = config.CHAVES_SILVER

# Colunas verdadeiro/falso que dependem da base INTEIRA, e não só da janela.
# Ex.: uma votação de hoje pode citar uma proposição carregada há meses; olhando
# só a janela, proposicao_na_base daria falso por engano. Por isso o upsert NÃO
# mexe nelas (nem conta como mudança) e recalcular_marcacoes() as refaz por SQL.
COLUNAS_RECALCULADAS = {
    "votacoes": ["proposicao_na_base"],
    "votos": ["deputado_na_tabela_deputados"],
}


def aspas(nome):
    """"nome" entre aspas duplas: é assim que o SQL aceita qualquer nome de coluna."""
    return f'"{nome}"'


# =============================================================================
# UPSERT DE UMA TABELA
# =============================================================================

def montar_sql_upsert(schema, nome, colunas, chave, tipos, nao_atualizar=()):
    """Monta o comando que leva as linhas da staging para a tabela final.

    INSERT ... ON CONFLICT (chave) DO UPDATE:
      - chave nova      -> a linha é INSERIDA
      - chave já existe -> a linha é ATUALIZADA, mas SÓ se algum valor mudou
        (WHERE ... IS DISTINCT FROM: "é diferente de", tratando nulo = nulo)
    Ao atualizar, atualizado_em recebe o horário atual; carregado_em não muda.
    RETURNING (xmax = 0): truque do PostgreSQL que diz se a linha foi inserida
    (verdadeiro) ou atualizada (falso). Assim contamos as duas coisas.
    `::tipo` converte cada coluna da staging para o tipo da tabela final.
    """
    lista = ", ".join(aspas(c) for c in colunas)
    selecao = ", ".join(f"{aspas(c)}::{tipos[c]}" for c in colunas)
    lista_chave = ", ".join(aspas(c) for c in chave)
    atualizar = [c for c in colunas if c not in chave and c not in nao_atualizar]

    if atualizar:
        sets = ", ".join(f"{aspas(c)} = EXCLUDED.{aspas(c)}" for c in atualizar)
        antes = ", ".join(f"t.{aspas(c)}" for c in atualizar)
        depois = ", ".join(f"EXCLUDED.{aspas(c)}" for c in atualizar)
        acao = (f"DO UPDATE SET {sets}, atualizado_em = now() "
                f"WHERE ({antes}) IS DISTINCT FROM ({depois})")
    else:
        acao = "DO NOTHING"  # tabela só com a chave: não há o que atualizar

    return (f"WITH r AS ("
            f"INSERT INTO {schema}.{aspas(nome)} AS t ({lista}) "
            f"SELECT {selecao} FROM {schema}.{aspas('_stg_' + nome)} "
            f"ON CONFLICT ({lista_chave}) {acao} "
            f"RETURNING (xmax = 0) AS inserida) "
            f"SELECT count(*) FILTER (WHERE inserida), count(*) FILTER (WHERE NOT inserida) "
            f"FROM r")


def tipos_das_colunas(conexao, schema, nome):
    """{coluna: tipo} de uma tabela do banco (ex.: {'id': 'bigint', 'data': 'timestamp ...'})."""
    return dict(conexao.execute(text(
        "SELECT a.attname, format_type(a.atttypid, a.atttypmod) FROM pg_attribute a "
        "WHERE a.attrelid = to_regclass(:t) AND a.attnum > 0 AND NOT a.attisdropped"),
        {"t": f'{schema}."{nome}"'}).all())


def upsert_tabela(conexao, schema, nome, df, chave, log):
    """Upsert de UM DataFrame numa tabela. Devolve (inseridas, atualizadas).

    1. grava o DataFrame numa tabela temporária de passagem (staging)
    2. se a tabela final não existe, cria igual à staging + chave + colunas de carga
       se existe e a API trouxe uma coluna nova, acrescenta a coluna (com aviso)
    3. INSERT ... ON CONFLICT da staging para a final
    4. apaga a staging
    Tudo dentro da transação de `conexao`: se algo falhar, nada fica gravado.
    """
    staging = "_stg_" + nome
    df.to_sql(staging, conexao, schema=schema, if_exists="replace", index=False,
              chunksize=1000, method="multi")

    if not tabela_existe(conexao, schema, nome):
        conexao.execute(text(f"CREATE TABLE {schema}.{aspas(nome)} "
                             f"(LIKE {schema}.{aspas(staging)})"))
        conexao.execute(text(f"ALTER TABLE {schema}.{aspas(nome)} ADD PRIMARY KEY "
                             f"({', '.join(aspas(c) for c in chave)})"))
        garantir_colunas_de_carga(conexao, schema, nome)
        log.info("Tabela nova criada: %s.%s", schema, nome)
    else:
        tipos_final = tipos_das_colunas(conexao, schema, nome)
        tipos_staging = tipos_das_colunas(conexao, schema, staging)
        for coluna in df.columns:
            if coluna not in tipos_final:
                log.warning("%s: coluna nova '%s' (%s) acrescentada à tabela.",
                            nome, coluna, tipos_staging[coluna])
                conexao.execute(text(f"ALTER TABLE {schema}.{aspas(nome)} "
                                     f"ADD COLUMN {aspas(coluna)} {tipos_staging[coluna]}"))

    tipos = tipos_das_colunas(conexao, schema, nome)
    sql = montar_sql_upsert(schema, nome, list(df.columns), chave, tipos,
                            COLUNAS_RECALCULADAS.get(nome, ()))
    inseridas, atualizadas = conexao.execute(text(sql)).one()
    conexao.execute(text(f"DROP TABLE {schema}.{aspas(staging)}"))
    return inseridas, atualizadas


# =============================================================================
# MARCAÇÕES QUE DEPENDEM DA BASE INTEIRA
# =============================================================================

def sql_recalculos(s):
    """{tabela.coluna: UPDATE} que refaz cada coluna de COLUNAS_RECALCULADAS.

    Só mexe nas linhas em que o valor muda (IS DISTINCT FROM); nelas,
    atualizado_em recebe o horário atual (é uma mudança de verdade).
    """
    return {
        # nulo quando a votação não cita proposição (mesma regra do tratamento)
        "votacoes.proposicao_na_base": (
            f"UPDATE {s}.votacoes v SET proposicao_na_base = n.valor, atualizado_em = now() "
            f"FROM (SELECT vv.id, CASE WHEN vv.id_proposicao IS NULL THEN NULL "
            f"             ELSE p.id IS NOT NULL END AS valor "
            f"      FROM {s}.votacoes vv LEFT JOIN {s}.proposicoes p "
            f"      ON p.id = vv.id_proposicao) n "
            f"WHERE v.id = n.id AND v.proposicao_na_base IS DISTINCT FROM n.valor"),
        "votos.deputado_na_tabela_deputados": (
            f"UPDATE {s}.votos v SET deputado_na_tabela_deputados = n.valor, "
            f"atualizado_em = now() "
            f"FROM (SELECT vv.id_votacao, vv.deputado_id, d.id IS NOT NULL AS valor "
            f"      FROM {s}.votos vv LEFT JOIN {s}.deputados d ON d.id = vv.deputado_id) n "
            f"WHERE v.id_votacao = n.id_votacao AND v.deputado_id = n.deputado_id "
            f"AND v.deputado_na_tabela_deputados IS DISTINCT FROM n.valor"),
    }


def recalcular_marcacoes(conexao, schema):
    """Roda os recálculos e devolve {tabela.coluna: linhas alteradas}."""
    tabelas_necessarias = {"votacoes", "proposicoes", "votos", "deputados"}
    if not all(tabela_existe(conexao, schema, t) for t in tabelas_necessarias):
        return {}
    return {marcacao: conexao.execute(text(sql)).rowcount
            for marcacao, sql in sql_recalculos(schema).items()}


# =============================================================================
# CARGA DE TODAS AS TABELAS
# =============================================================================

def carregar_silver(engine, schema, tabelas, log):
    """Upsert de todas as tabelas + recálculo das marcações, numa ÚNICA transação.

    `tabelas` = {nome: DataFrame}. Tabelas vazias (ex.: nenhuma votação nominal
    na janela, comum no recesso) são puladas.
    engine.begin(): se qualquer passo falhar, o banco volta a ser exatamente o que
    era antes (tudo ou nada). Devolve (inseridas, atualizadas, recalculadas).
    """
    inseridas, atualizadas = {}, {}
    with engine.begin() as conexao:
        conexao.execute(text(f"CREATE SCHEMA IF NOT EXISTS {schema}"))
        for nome, chave in TABELAS.items():
            df = tabelas.get(nome)
            if df is None or df.empty:
                log.info("Upsert | %-30s vazia na janela: pulada.", nome)
                inseridas[nome] = atualizadas[nome] = 0
                continue
            inseridas[nome], atualizadas[nome] = upsert_tabela(conexao, schema, nome, df,
                                                               chave, log)
            log.info("Upsert | %-30s %7d linhas lidas | %7d novas | %7d atualizadas",
                     nome, len(df), inseridas[nome], atualizadas[nome])
        recalculadas = recalcular_marcacoes(conexao, schema)
        for marcacao, qtd in recalculadas.items():
            log.info("Recálculo | %-40s %7d linhas mudaram", marcacao, qtd)
    return inseridas, atualizadas, recalculadas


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


def ler_silver_dos_arquivos(dias, log):
    """{nome: DataFrame} lendo os .parquet de data/silver."""
    tabelas = {}
    for nome in TABELAS:
        caminho = arquivo_silver(nome, dias)
        tabelas[nome] = pd.read_parquet(caminho)
        log.info("Lido %-30s %8d linhas (%s)", nome, len(tabelas[nome]), caminho.name)
    return tabelas


# =============================================================================
# PROGRAMA PRINCIPAL
# =============================================================================

def main():
    parser = argparse.ArgumentParser(description="Carrega (upsert) a silver no Supabase.")
    parser.add_argument("--dias", type=int, default=config.DIAS_PADRAO)
    parser.add_argument("--teste", action="store_true", help="só testa a conexão")
    parser.add_argument("--schema-teste", action="store_true",
                        help="ensaio: grava em silver_teste em vez de silver")
    args = parser.parse_args()
    log = configurar_log("carga")
    schema = config.schemas(teste=args.schema_teste)["silver"]

    try:
        url = ler_url_banco()
    except ErroConfiguracao as erro:
        log.error("Configuração: %s", erro)  # nenhuma dessas mensagens contém o valor
        sys.exit(1)

    try:
        engine = criar_engine(url)
        versao = testar_conexao(engine)
        log.info("Conexão OK: %s", versao.split(",")[0])
        if args.teste:
            return
        tabelas = ler_silver_dos_arquivos(args.dias, log)
        carregar_silver(engine, schema, tabelas, log)
        with engine.connect() as conexao:
            no_banco = contar_linhas(conexao, schema)
        log.info("Conferência (linhas no arquivo x no banco; o banco pode ter MAIS, nunca menos):")
        for nome, df in tabelas.items():
            ok = "OK" if no_banco.get(nome, 0) >= len(df) else "FALTANDO!"
            log.info("  %s.%-30s arquivo %8d | banco %8d | %s", schema, nome, len(df),
                     no_banco.get(nome, 0), ok)
    except Exception as erro:  # qualquer erro: mostramos só a versão mascarada
        log.error("Falhou (%s): %s", type(erro).__name__, mascarar(erro, url))
        log.error("Diagnóstico: %s", diagnosticar(erro))
        sys.exit(1)


if __name__ == "__main__":
    main()
