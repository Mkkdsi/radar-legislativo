"""
Testes da tabela de controle e da preparação do banco, SEM conectar no banco.

Uma "conexão falsa" anota os comandos SQL que receberia; o teste confere o texto.
"""
from src import config
from src.banco import executar_script_sql, mascarar, senha_da_url
from src.controle import garantir_colunas_de_carga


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
    assert config.schemas() == {"silver": "silver", "controle": "controle"}
    assert config.schemas(teste=True) == {"silver": "silver_teste",
                                          "controle": "controle_teste"}


def test_mascarar_esconde_senha_pura_e_codificada():
    url = "postgresql://usuario:s%40nha@servidor:5432/banco"
    assert senha_da_url(url) == "s%40nha"
    texto = f"erro em {url} com senha s@nha"
    assert "s@nha" not in mascarar(texto, url) and "s%40nha" not in mascarar(texto, url)
