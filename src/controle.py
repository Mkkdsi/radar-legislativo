"""
CONTROLE DAS EXECUÇÕES  ->  Supabase, schema "controle"

A tabela controle.execucoes guarda uma linha por execução da carga: quando
começou e terminou, se deu certo, que período (janela) foi buscado na API e
quantas linhas entraram/mudaram. Fica no banco (e não num arquivo local) porque
a rotina diária roda fora deste computador.

Como rodar:
    python -m src.controle                            # prepara o banco e mostra as verificações
    python -m src.controle --registrar-carga-inicial  # registra a carga de 180 dias já feita
    python -m src.controle --schema-teste             # o mesmo, nos schemas de ensaio
    python -m src.controle --apagar-schemas-teste     # apaga silver_teste e controle_teste

Preparar o banco (pode rodar quantas vezes quiser, só cria o que falta):
  1. cria o schema "controle" e a tabela "execucoes" (sql/controle.sql);
  2. acrescenta carregado_em e atualizado_em às tabelas da silver que já existem.
"""
import argparse
import json
import sys
from datetime import timedelta

from sqlalchemy import text

from src import config
from src.banco import (ErroConfiguracao, criar_engine, diagnosticar, executar_script_sql,
                       ler_url_banco, mascarar, tabela_existe)
from src.utils import configurar_log, ler_json

# =============================================================================
# PREPARAÇÃO DO BANCO
# =============================================================================

def garantir_colunas_de_carga(conexao, schema, nome):
    """Acrescenta à tabela as colunas de registro da carga (se ainda não existirem).

    carregado_em : quando a linha entrou no banco pela primeira vez
    atualizado_em: a última vez que algum valor dela mudou
    Tipo timestamptz (COM fuso): é o horário da nossa carga, não uma data da API
    (a decisão F, "datas sem fuso", vale só para as datas que vêm da Câmara).
    DEFAULT now(): o próprio banco preenche com o horário atual. Nas linhas que
    já existiam, as duas colunas recebem o horário em que foram criadas.
    """
    conexao.execute(text(
        f'ALTER TABLE {schema}."{nome}" '
        "ADD COLUMN IF NOT EXISTS carregado_em  timestamptz NOT NULL DEFAULT now(), "
        "ADD COLUMN IF NOT EXISTS atualizado_em timestamptz NOT NULL DEFAULT now()"))


def preparar_banco(engine, nomes, log):
    """Cria o controle e as colunas de carga. Idempotente (rodar de novo não muda nada)."""
    with engine.begin() as conexao:
        executar_script_sql(conexao, config.PASTA_SQL / "controle.sql",
                            controle=nomes["controle"])
        for tabela in config.CHAVES_SILVER:
            if tabela_existe(conexao, nomes["silver"], tabela):
                garantir_colunas_de_carga(conexao, nomes["silver"], tabela)
    log.info("Banco preparado: %s.execucoes e colunas de carga em %s.*",
             nomes["controle"], nomes["silver"])


def contar_linhas(conexao, schema):
    """{tabela: linhas} das tabelas da silver que existem no schema."""
    return {t: conexao.execute(text(f'SELECT count(*) FROM {schema}."{t}"')).scalar()
            for t in config.CHAVES_SILVER if tabela_existe(conexao, schema, t)}


def registrar_carga_inicial(engine, nomes, log):
    """Registra como 1ª execução a carga de 180 dias feita antes do controle existir.

    Sem este registro, a tabela de controle estaria vazia e a rotina diária
    refaria a carga completa de 180 dias (~35 min) sem necessidade.
    O período vem do manifesto da bronze de 180 dias (data_inicio a data_fim).
    """
    manifestos = sorted(config.PASTA_BRONZE.glob(f"_manifesto_*_{config.DIAS_PADRAO}d.json"))
    if not manifestos:
        raise FileNotFoundError("Manifesto de 180 dias não encontrado em data/bronze.")
    manifesto = ler_json(manifestos[-1])

    with engine.begin() as conexao:
        ja_tem = conexao.execute(text(
            f"SELECT count(*) FROM {nomes['controle']}.execucoes")).scalar()
        if ja_tem:
            log.info("A tabela de controle já tem %d execução(ões): nada a registrar.", ja_tem)
            return
        conexao.execute(text(
            f"INSERT INTO {nomes['controle']}.execucoes (tipo, terminada_em, status, "
            "janela_inicio, janela_fim, linhas_inseridas, observacao) "
            "VALUES ('carga_inicial', now(), 'sucesso', :inicio, :fim, "
            "CAST(:linhas AS jsonb), :obs)"),
            {"inicio": manifesto["data_inicio"], "fim": manifesto["data_fim"],
             "linhas": json.dumps(contar_linhas(conexao, nomes["silver"])),
             "obs": f"Carga completa de {config.DIAS_PADRAO} dias (extração de "
                    f"{manifesto['data_extracao']}), feita antes da tabela de controle existir"})
    log.info("Carga inicial registrada: janela %s a %s.",
             manifesto["data_inicio"], manifesto["data_fim"])


# =============================================================================
# REGRAS DA ROTINA DIÁRIA (funções puras: testadas sem banco em tests/test_controle.py)
# =============================================================================

def ultima_janela_com_sucesso(execucoes):
    """Até que dia a base já está carregada: a MAIOR janela_fim entre as execuções
    com status 'sucesso'. Falhas e execuções em andamento não contam.
    Devolve None se nunca houve sucesso (tabela vazia)."""
    fins = [e["janela_fim"] for e in execucoes if e["status"] == "sucesso"]
    return max(fins) if fins else None


def calcular_janela(ultima_fim, hoje, margem=config.MARGEM_DIAS,
                    dias_completa=config.DIAS_PADRAO):
    """Devolve (tipo, inicio, fim) da próxima execução.

    - Nunca houve sucesso -> 'completa': os últimos 180 dias.
    - Senão -> 'incremental': de (última data com sucesso - margem) até hoje.
      A margem pega votações e votos que a Câmara publica com atraso.
    Ex.: última = 27/11, hoje = 29/11, margem 7 -> 20/11 a 29/11.
    """
    if ultima_fim is None:
        inicio, fim = config.calcular_periodo(dias_completa, hoje)
        return "completa", inicio, fim
    inicio = min(ultima_fim - timedelta(days=margem), hoje)
    return "incremental", inicio, hoje


def execucoes_ativas(execucoes, agora, horas=config.HORAS_EXECUCAO_ABANDONADA):
    """Execuções 'em_andamento' começadas há menos de `horas` horas.

    Se houver alguma, outra rotina está gravando agora: a nova não deve começar.
    'em_andamento' mais velha que isso = abandonada (ex.: computador desligado no meio).
    """
    return [e for e in execucoes if e["status"] == "em_andamento"
            and agora - e["iniciada_em"] < timedelta(hours=horas)]


# =============================================================================
# REGISTRO DAS EXECUÇÕES NO BANCO
# =============================================================================

class ExecucaoEmAndamento(Exception):
    """Já existe outra execução rodando: esta não começa (evita gravar em dobro)."""


def ler_execucoes(conexao, schema_controle):
    """Todas as execuções como lista de dicionários (a tabela é pequena: 1 linha por dia)."""
    resultado = conexao.execute(text(
        f"SELECT id_execucao, tipo, status, janela_inicio, janela_fim, iniciada_em "
        f"FROM {schema_controle}.execucoes ORDER BY id_execucao"))
    return [dict(linha._mapping) for linha in resultado]


def iniciar_execucao(engine, nomes, tipo, inicio, fim, log):
    """Registra o começo de uma execução e devolve o id dela.

    LOCK TABLE: enquanto esta transação confere e grava, nenhuma outra rotina
    consegue fazer o mesmo (assim duas nunca começam juntas).
    """
    c = nomes["controle"]
    with engine.begin() as conexao:
        conexao.execute(text(f"LOCK TABLE {c}.execucoes IN EXCLUSIVE MODE"))
        agora = conexao.execute(text("SELECT now()")).scalar()
        ativas = execucoes_ativas(ler_execucoes(conexao, c), agora)
        if ativas:
            raise ExecucaoEmAndamento(
                f"A execução #{ativas[0]['id_execucao']} começou em "
                f"{ativas[0]['iniciada_em']:%d/%m %H:%M} (UTC) e ainda está em andamento.")
        abandonadas = conexao.execute(text(
            f"UPDATE {c}.execucoes SET status = 'falha', terminada_em = now(), "
            "mensagem_erro = 'abandonada: ficou em andamento por mais de "
            f"{config.HORAS_EXECUCAO_ABANDONADA} horas' WHERE status = 'em_andamento'")).rowcount
        if abandonadas:
            log.warning("%d execução(ões) abandonada(s) marcada(s) como falha.", abandonadas)
        id_execucao = conexao.execute(text(
            f"INSERT INTO {c}.execucoes (tipo, janela_inicio, janela_fim) "
            "VALUES (:tipo, :inicio, :fim) RETURNING id_execucao"),
            {"tipo": tipo, "inicio": inicio, "fim": fim}).scalar()
    log.info("Execução #%d registrada (%s, janela %s a %s).", id_execucao, tipo, inicio, fim)
    return id_execucao


def finalizar_execucao(engine, nomes, id_execucao, status, inseridas=None, atualizadas=None,
                       erro=None, observacao=None):
    """Grava o fim da execução: status, linhas por tabela e o erro (JÁ mascarado)."""
    with engine.begin() as conexao:
        conexao.execute(text(
            f"UPDATE {nomes['controle']}.execucoes SET status = :status, terminada_em = now(), "
            "linhas_inseridas = CAST(:ins AS jsonb), linhas_atualizadas = CAST(:atu AS jsonb), "
            "mensagem_erro = :erro, observacao = :obs WHERE id_execucao = :id"),
            {"status": status, "id": id_execucao, "erro": erro, "obs": observacao,
             "ins": json.dumps(inseridas) if inseridas is not None else None,
             "atu": json.dumps(atualizadas) if atualizadas is not None else None})


def apagar_schemas_teste(engine, log):
    """Apaga os schemas de ENSAIO. Por segurança, só aceita nomes terminados em _teste."""
    nomes = config.schemas(teste=True)
    with engine.begin() as conexao:
        for schema in nomes.values():
            if not schema.endswith(config.SUFIXO_SCHEMA_TESTE):
                raise ValueError(f"Recusado: {schema} não é um schema de teste.")
            conexao.execute(text(f"DROP SCHEMA IF EXISTS {schema} CASCADE"))
            log.info("Schema de ensaio apagado: %s", schema)


# =============================================================================
# VERIFICAÇÕES (o que está no banco agora)
# =============================================================================

def verificar_banco(engine, nomes, log):
    """Mostra linhas, chave primária e colunas de carga de cada tabela + últimas execuções."""
    s = nomes["silver"]
    with engine.connect() as conexao:
        linhas = contar_linhas(conexao, s)
        chaves = dict(conexao.execute(text(
            "SELECT tc.table_name, string_agg(k.column_name, '+' ORDER BY k.ordinal_position) "
            "FROM information_schema.table_constraints tc "
            "JOIN information_schema.key_column_usage k "
            "  USING (constraint_schema, constraint_name) "
            "WHERE tc.table_schema = :s AND tc.constraint_type = 'PRIMARY KEY' "
            "GROUP BY tc.table_name"), {"s": s}).all())
        tipos = {}
        for tabela, coluna, tipo in conexao.execute(text(
                "SELECT table_name, column_name, data_type FROM information_schema.columns "
                "WHERE table_schema = :s AND column_name IN ('carregado_em', 'atualizado_em')"),
                {"s": s}):
            tipos.setdefault(tabela, []).append(
                f"{coluna}={'timestamptz' if 'with time zone' in tipo else tipo}")
        execucoes = conexao.execute(text(
            f"SELECT id_execucao, tipo, status, janela_inicio, janela_fim, "
            f"iniciada_em, terminada_em FROM {nomes['controle']}.execucoes "
            "ORDER BY id_execucao DESC LIMIT 5")).all() \
            if tabela_existe(conexao, nomes["controle"], "execucoes") else []

    log.info("Tabelas em %s:", s)
    for tabela in config.CHAVES_SILVER:
        if tabela not in linhas:
            log.info("  %-30s (não existe)", tabela)
            continue
        log.info("  %-30s %7d linhas | PK: %-22s | %s", tabela, linhas[tabela],
                 chaves.get(tabela, "SEM CHAVE!"),
                 ", ".join(sorted(tipos.get(tabela, []))) or "sem colunas de carga")
    log.info("Últimas execuções em %s.execucoes: %d", nomes["controle"], len(execucoes))
    for e in execucoes:
        log.info("  #%s %-13s %-12s janela %s a %s | início %s | fim %s", *e)
    return linhas


# =============================================================================
# PROGRAMA PRINCIPAL
# =============================================================================

def main():
    parser = argparse.ArgumentParser(description="Prepara e confere a tabela de controle.")
    parser.add_argument("--schema-teste", action="store_true",
                        help="usa silver_teste / controle_teste (ensaio)")
    parser.add_argument("--registrar-carga-inicial", action="store_true",
                        help="registra a carga de 180 dias já feita como 1ª execução")
    parser.add_argument("--apagar-schemas-teste", action="store_true",
                        help="apaga silver_teste e controle_teste")
    args = parser.parse_args()
    log = configurar_log("controle")
    nomes = config.schemas(teste=args.schema_teste)

    try:
        url = ler_url_banco()
    except ErroConfiguracao as erro:
        log.error("Configuração: %s", erro)
        sys.exit(1)
    try:
        engine = criar_engine(url)
        if args.apagar_schemas_teste:
            apagar_schemas_teste(engine, log)
            return
        preparar_banco(engine, nomes, log)
        if args.registrar_carga_inicial:
            registrar_carga_inicial(engine, nomes, log)
        verificar_banco(engine, nomes, log)
    except Exception as erro:
        log.error("Falhou (%s): %s", type(erro).__name__, mascarar(erro, url))
        log.error("Diagnóstico: %s", diagnosticar(erro))
        sys.exit(1)


if __name__ == "__main__":
    main()
