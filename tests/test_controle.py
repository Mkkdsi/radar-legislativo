"""
Testes da tabela de controle e da preparação do banco, SEM conectar no banco.

Uma "conexão falsa" anota os comandos SQL que receberia; o teste confere o texto.
"""
from datetime import date, datetime, timedelta, timezone

import pandas as pd

from src import config
from src.banco import executar_script_sql, mascarar, senha_da_url
from src.controle import (calcular_janela, execucoes_ativas, garantir_colunas_de_carga,
                          ultima_janela_com_sucesso)
from src.tratamento import tratar_proposicoes, tratar_votacoes, tratar_votos


class ConexaoFalsa:
    """Finge ser uma conexão: só guarda o texto de cada comando executado."""

    def __init__(self):
        self.comandos = []

    def execute(self, comando, parametros=None):
        self.comandos.append(str(comando))


def test_script_controle_usa_o_schema_informado():
    conexao = ConexaoFalsa()
    executar_script_sql(conexao, config.PASTA_SQL / "controle.sql", controle="controle_teste")

    assert len(conexao.comandos) == 2                    # CREATE SCHEMA + CREATE TABLE
    assert "CREATE SCHEMA IF NOT EXISTS controle_teste" in conexao.comandos[0]
    tabela = conexao.comandos[1]
    assert "controle_teste.execucoes" in tabela
    assert "timestamptz" in tabela                       # horário da carga COM fuso
    assert "'em_andamento', 'sucesso', 'falha'" in tabela


def test_colunas_de_carga_com_fuso_e_sem_duplicar():
    conexao = ConexaoFalsa()
    garantir_colunas_de_carga(conexao, "silver", "votos")
    comando = conexao.comandos[0]
    assert 'ALTER TABLE silver."votos"' in comando
    # IF NOT EXISTS: rodar de novo não dá erro nem cria coluna repetida
    assert comando.count("ADD COLUMN IF NOT EXISTS") == 2
    assert "carregado_em  timestamptz" in comando and "atualizado_em timestamptz" in comando


def test_schemas_de_teste_nunca_sao_os_de_verdade():
    assert config.schemas() == {"silver": "silver", "controle": "controle", "gold": "gold"}
    assert config.schemas(teste=True) == {"silver": "silver_teste",
                                          "controle": "controle_teste",
                                          "gold": "gold_teste"}


def test_mascarar_esconde_senha_pura_e_codificada():
    url = "postgresql://usuario:s%40nha@servidor:5432/banco"
    assert senha_da_url(url) == "s%40nha"
    texto = f"erro em {url} com senha s@nha"
    assert "s@nha" not in mascarar(texto, url) and "s%40nha" not in mascarar(texto, url)


# ---------------------------------------------------------------- regras da rotina diária

def _execucao(status, fim, horas_atras=1):
    agora = datetime(2026, 11, 29, 9, 0, tzinfo=timezone.utc)
    return {"id_execucao": 1, "status": status, "janela_fim": fim,
            "iniciada_em": agora - timedelta(hours=horas_atras)}


def test_ultima_carga_so_conta_execucoes_com_sucesso():
    execucoes = [_execucao("sucesso", date(2026, 11, 27)),
                 _execucao("falha", date(2026, 11, 28)),         # falhou: não conta
                 _execucao("em_andamento", date(2026, 11, 29)),  # não terminou: não conta
                 _execucao("sucesso", date(2026, 11, 20))]
    assert ultima_janela_com_sucesso(execucoes) == date(2026, 11, 27)
    assert ultima_janela_com_sucesso([]) is None
    assert ultima_janela_com_sucesso([_execucao("falha", date(2026, 11, 28))]) is None


def test_janela_incremental_volta_a_margem():
    tipo, inicio, fim = calcular_janela(date(2026, 11, 27), date(2026, 11, 29), margem=7)
    assert (tipo, inicio, fim) == ("incremental", date(2026, 11, 20), date(2026, 11, 29))


def test_dia_perdido_e_recuperado_sozinho():
    # a execução de 28/11 falhou: em 29/11 a janela ainda parte da última com SUCESSO (27/11)
    ultima = ultima_janela_com_sucesso([_execucao("sucesso", date(2026, 11, 27)),
                                        _execucao("falha", date(2026, 11, 28))])
    assert calcular_janela(ultima, date(2026, 11, 29), margem=7)[1] == date(2026, 11, 20)


def test_sem_nenhum_sucesso_faz_carga_completa():
    tipo, inicio, fim = calcular_janela(None, date(2026, 11, 29), dias_completa=180)
    assert tipo == "completa" and fim == date(2026, 11, 29)
    assert (fim - inicio).days + 1 == 180


def test_execucao_recente_em_andamento_bloqueia_e_abandonada_nao():
    agora = datetime(2026, 11, 29, 9, 0, tzinfo=timezone.utc)
    recente = _execucao("em_andamento", date(2026, 11, 29), horas_atras=1)
    abandonada = _execucao("em_andamento", date(2026, 11, 28), horas_atras=30)
    assert execucoes_ativas([recente], agora, horas=6) == [recente]
    assert execucoes_ativas([abandonada], agora, horas=6) == []
    assert execucoes_ativas([_execucao("sucesso", date(2026, 11, 29))], agora) == []


# ---------------------------------------------------------------- janela sem dados (recesso)

def test_tratamento_aceita_janela_sem_votacoes_nem_proposicoes():
    vazio = pd.DataFrame()
    votacoes, _ = tratar_votacoes(vazio, [], [], [])
    votos, info = tratar_votos(vazio, [], [])
    proposicoes, _ = tratar_proposicoes(vazio, vazio)
    assert votacoes.empty and votos.empty and proposicoes.empty
    assert info["votos_sem_votacao_removidos"] == 0
