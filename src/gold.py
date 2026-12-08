"""
CAMADA GOLD  ->  modelo estrela no Supabase (schema "gold"), montado a partir da silver.

Como funciona:
  1. Roda sql/gold.sql dentro de UMA transação: apaga e recria as 6 tabelas
     (fato_votacao, fato_voto, dim_data, dim_deputado, dim_partido, dim_proposicao).
  2. Ainda dentro da transação, faz as CONFERÊNCIAS (contagens e somas batem com a silver).
  3. Só se tudo estiver certo, confirma (commit). Se algo falhar, desfaz tudo
     (rollback) e a gold anterior continua de pé: ninguém vê uma gold pela metade.

Uso:
    python -m src.gold                  # recria a gold (lê silver, grava gold)
    python -m src.gold --schema-teste   # ensaio: lê a silver de verdade (só leitura)
                                        # e grava em gold_teste
"""
import argparse

from sqlalchemy import text

from src import config
from src.temas import TEMAS
from src.utils import configurar_log

ARQUIVO_SQL_GOLD = config.PASTA_SQL / "gold.sql"
TABELAS_GOLD = ["dim_data", "dim_partido", "dim_deputado", "dim_proposicao",
                "fato_votacao", "fato_voto"]


class ErroGold(Exception):
    """A gold montada não passou nas conferências (a recarga foi desfeita)."""


# =============================================================================
# PEÇAS DO SQL (funções puras, testadas sem banco)
# =============================================================================

def texto_sql(valor):
    """Texto entre aspas simples para o SQL (aspas internas viram '')."""
    return "'" + str(valor).replace("'", "''") + "'"


def valores_temas(temas=None):
    """Lista "(codigo, nome), ..." para o VALUES do SQL, a partir de src/temas.py."""
    temas = TEMAS if temas is None else temas
    for codigo, nome in temas.items():
        if ";" in codigo + nome:  # o script é dividido no ';'
            raise ValueError(f"Tema com ';' não é aceito no SQL: {codigo}")
    return ", ".join(f"({texto_sql(c)}, {texto_sql(n)})" for c, n in temas.items())


def fonte_ia(silver, tem_tabela_ia, versao=None, modelo=None, tem_origem=True):
    """Subconsulta com o tema da IA de cada proposição.

    Usa só a versão do prompt e o modelo atuais (config.py), para nunca misturar
    classificações feitas com critérios diferentes. Se a tabela da IA não existir
    (ex.: schema de ensaio), devolve uma subconsulta vazia: a gold sai com todas
    as proposições "Não classificado", em vez de quebrar. Se a tabela ainda não tiver a
    coluna origem_tema (criada pela Camada de IA), considera tudo 'ia'.
    """
    if not tem_tabela_ia:
        return ("(SELECT NULL::bigint AS id_proposicao, NULL::text AS tema_principal, "
                "NULL::text AS resumo, NULL::text AS confianca, NULL::text AS origem_tema "
                "WHERE false)")
    versao = versao or config.VERSAO_PROMPT
    modelo = modelo or config.MODELO_IA
    origem = "origem_tema" if tem_origem else "'ia'::text AS origem_tema"
    return (f"(SELECT id_proposicao, tema_principal, resumo, confianca, {origem} "
            f"FROM {silver}.proposicoes_classificacao_ia "
            f"WHERE versao_prompt = {texto_sql(versao)} AND modelo = {texto_sql(modelo)})")


def conferencias(silver, gold):
    """Consultas que devolvem (esperado, obtido). Se forem diferentes, a gold está errada."""
    return {
        "votações: fato_votacao = silver.votacoes": (
            f"SELECT count(*) FROM {silver}.votacoes",
            f"SELECT count(*) FROM {gold}.fato_votacao"),
        "votos: fato_voto = silver.votos": (
            f"SELECT count(*) FROM {silver}.votos",
            f"SELECT count(*) FROM {gold}.fato_voto"),
        "proposições: dim_proposicao = silver.proposicoes + 1 (Sem proposição)": (
            f"SELECT count(*) + 1 FROM {silver}.proposicoes",
            f"SELECT count(*) FROM {gold}.dim_proposicao"),
        "soma de votos: qtd_votos (fato_votacao) = linhas do fato_voto": (
            f"SELECT count(*) FROM {gold}.fato_voto",
            f"SELECT COALESCE(sum(qtd_votos), 0) FROM {gold}.fato_votacao"),
        "votos sim: qtd_sim (fato_votacao) = voto_sim (fato_voto)": (
            f"SELECT COALESCE(sum(voto_sim), 0) FROM {gold}.fato_voto",
            f"SELECT COALESCE(sum(qtd_sim), 0) FROM {gold}.fato_votacao"),
        "votos não: qtd_nao (fato_votacao) = voto_nao (fato_voto)": (
            f"SELECT COALESCE(sum(voto_nao), 0) FROM {gold}.fato_voto",
            f"SELECT COALESCE(sum(qtd_nao), 0) FROM {gold}.fato_votacao"),
    }


def alertas(silver, gold):
    """Consultas que devem dar 0, mas que, se não derem, só geram AVISO (não desfazem a
    gold): são casos raros da API que não tornam o resto do modelo errado."""
    return {
        "votações que citam uma proposição fora da base (ficaram em 'Sem proposição')":
            f"SELECT count(*) FROM {silver}.votacoes t JOIN {gold}.fato_votacao f "
            f"ON f.id_votacao = t.id WHERE t.id_proposicao IS NOT NULL "
            f"AND f.sk_proposicao = -1",
        "votos sem partido informado (ficaram em 'Não informado')":
            f"SELECT count(*) FROM {gold}.fato_voto WHERE sk_partido = -1",
    }


def problemas_nas_conferencias(resultados):
    """Recebe {nome: (esperado, obtido)} e devolve a lista do que não bateu."""
    return [f"{nome}: esperado {esperado}, obtido {obtido}"
            for nome, (esperado, obtido) in resultados.items() if esperado != obtido]


# =============================================================================
# BANCO
# =============================================================================

def tabela_ia_existe(conexao, silver):
    from src.banco import tabela_existe
    return tabela_existe(conexao, silver, "proposicoes_classificacao_ia")


def coluna_origem_existe(conexao, silver):
    return bool(conexao.execute(text(
        "SELECT 1 FROM information_schema.columns WHERE table_schema = :s "
        "AND table_name = 'proposicoes_classificacao_ia' AND column_name = 'origem_tema'"),
        {"s": silver}).scalar())


def rodar_conferencias(conexao, silver, gold):
    return {nome: (conexao.execute(text(esperado)).scalar(),
                   conexao.execute(text(obtido)).scalar())
            for nome, (esperado, obtido) in conferencias(silver, gold).items()}


def contar_linhas_gold(conexao, gold):
    return {t: conexao.execute(text(f"SELECT count(*) FROM {gold}.{t}")).scalar()
            for t in TABELAS_GOLD}


def construir_gold(engine, nomes, log):
    """Recria a gold inteira numa transação. Devolve {tabela: linhas}.

    Se uma conferência falhar, levanta ErroGold e a transação é desfeita.
    """
    from src.banco import executar_script_sql

    silver, gold = nomes["silver"], nomes["gold"]
    log.info("Gold: montando %s a partir de %s...", gold, silver)
    with engine.begin() as conexao:   # begin = tudo ou nada
        tem_ia = tabela_ia_existe(conexao, silver)
        if not tem_ia:
            log.warning("Gold: %s.proposicoes_classificacao_ia não existe. As proposições "
                        "ficam como 'Não classificado'.", silver)
        executar_script_sql(conexao, ARQUIVO_SQL_GOLD, silver=silver, gold=gold,
                            fonte_ia=fonte_ia(silver, tem_ia, tem_origem=tem_ia and
                                              coluna_origem_existe(conexao, silver)),
                            valores_temas=valores_temas())
        resultados = rodar_conferencias(conexao, silver, gold)
        for nome, (esperado, obtido) in resultados.items():
            log.info("Gold: conferência %s %s (esperado %s, obtido %s)",
                     "OK  " if esperado == obtido else "FALHOU", nome, esperado, obtido)
        problemas = problemas_nas_conferencias(resultados)
        if problemas:
            # A exceção sai do "with": o SQLAlchemy desfaz a transação inteira
            raise ErroGold("A gold não passou nas conferências (nada foi alterado): "
                           + " | ".join(problemas))
        for nome, consulta in alertas(silver, gold).items():
            quantidade = conexao.execute(text(consulta)).scalar()
            if quantidade:
                log.warning("Gold: %s: %s", nome, quantidade)
        linhas = contar_linhas_gold(conexao, gold)
    log.info("Gold pronta em %s: %s", gold, linhas)
    return linhas


# =============================================================================
# LINHA DE COMANDO
# =============================================================================

def nomes_para(schema_teste):
    """Schemas de origem e destino. No ensaio, lê a silver de verdade (só leitura)
    e grava em gold_teste: assim o ensaio usa os dados reais sem tocar na gold."""
    nomes = config.schemas()
    if schema_teste:
        nomes = {**nomes, "gold": config.schemas(teste=True)["gold"]}
    return nomes


def main():
    from src.banco import (ErroConfiguracao, criar_engine, diagnosticar, ler_url_banco,
                           mascarar)

    parser = argparse.ArgumentParser(description="Recria a camada gold (modelo estrela).")
    parser.add_argument("--schema-teste", action="store_true",
                        help="ensaio: lê a silver e grava em gold_teste")
    args = parser.parse_args()
    log = configurar_log("gold")
    try:
        url = ler_url_banco()
    except ErroConfiguracao as erro:
        log.error("%s", erro)
        raise SystemExit(1)
    try:
        construir_gold(criar_engine(url), nomes_para(args.schema_teste), log)
    except ErroGold as erro:
        log.error("%s", erro)
        raise SystemExit(1)
    except Exception as erro:
        log.error("Falhou: %s", mascarar(f"{type(erro).__name__}: {erro}", url))
        log.error("Diagnóstico: %s", diagnosticar(erro))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
