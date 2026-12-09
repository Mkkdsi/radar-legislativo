import base64
import hashlib
import hmac

import pytest

from src.usuario_leitura import (ARQUIVO_SQL, dados_conexao, gerar_senha, validar_nome,
                                 verificador_scram)


@pytest.mark.parametrize("nome", ["leitor_professores", "leitor_n8n"])
def test_nomes_validos(nome):
    assert validar_nome(nome) == nome


@pytest.mark.parametrize("nome", ["", "Leitor", "x; DROP TABLE y", "a-b", "postgres",
                                  "pg_leitor", "1abc", "ab"])
def test_nomes_invalidos(nome):
    with pytest.raises(ValueError):
        validar_nome(nome)


def test_senha_forte_e_diferente():
    a, b = gerar_senha(), gerar_senha()
    assert a != b and len(a) >= 30


def test_verificador_scram_formato_e_conta():
    sal = b"0123456789abcdef"
    v = verificador_scram("senha", sal=sal, iteracoes=4096)
    assert v.startswith("SCRAM-SHA-256$4096:")
    assert "senha" not in v
    cab, chaves = v.split("$")[1:]
    assert base64.b64decode(cab.split(":")[1]) == sal
    guardada, servidor = (base64.b64decode(x) for x in chaves.split(":"))
    salgada = hashlib.pbkdf2_hmac("sha256", b"senha", sal, 4096)
    cliente = hmac.new(salgada, b"Client Key", hashlib.sha256).digest()
    assert guardada == hashlib.sha256(cliente).digest()
    assert servidor == hmac.new(salgada, b"Server Key", hashlib.sha256).digest()
    # sal aleatório: duas chamadas para a mesma senha dão verificadores diferentes
    assert verificador_scram("senha") != verificador_scram("senha")


def test_dados_conexao_pooler_do_supabase():
    d = dados_conexao("postgresql://postgres.abcd:SEGREDO@aws-0-sa.pooler.supabase.com:6543"
                      "/postgres?sslmode=require", "leitor_n8n")
    assert d == {"host": "aws-0-sa.pooler.supabase.com", "porta": 6543, "banco": "postgres",
                 "usuario": "leitor_n8n.abcd"}
    assert "SEGREDO" not in str(d)


def test_dados_conexao_direta():
    d = dados_conexao("postgresql://postgres:x@db.abcd.supabase.co/postgres", "leitor_n8n")
    assert d["usuario"] == "leitor_n8n" and d["porta"] == 5432


def test_sql_so_concede_leitura():
    sql = ARQUIVO_SQL.read_text(encoding="utf-8").upper()
    assert "GRANT SELECT" in sql and "{USUARIO}" in sql
    for proibido in ("INSERT", "UPDATE", "DELETE", "TRUNCATE", "GRANT ALL", "SUPERUSER"):
        assert proibido not in sql, proibido


class _ConexaoFalsa:
    """Guarda os comandos e devolve um ALTER ROLE como o format() do Postgres devolveria."""

    def __init__(self, verificador):
        self.verificador, self.comandos = verificador, []

    def execute(self, clausula, parametros=None):
        self.comandos.append((clausula, parametros))
        sql = str(clausula)
        valor = (None if "pg_roles" in sql
                 else f"ALTER ROLE leitor_n8n WITH LOGIN PASSWORD '{self.verificador}'")
        return type("R", (), {"scalar": lambda _self: valor})()


def test_criar_ou_atualizar_tipa_parametros_e_nao_confunde_dois_pontos():
    from src.usuario_leitura import criar_ou_atualizar
    verificador = verificador_scram("senha-de-teste", sal=b"0" * 16)
    assert ":" in verificador  # o caso que quebrava: '4096:sal' e 'chave:chave'
    conexao = _ConexaoFalsa(verificador)
    assert criar_ou_atualizar(conexao, "leitor_n8n", verificador) is True
    format_sql = str(conexao.comandos[2][0])
    assert "CAST(:u AS text)" in format_sql and "CAST(:v AS text)" in format_sql
    alter = conexao.comandos[3][0]
    assert alter.compile().params == {}  # nenhum ':' virou parâmetro
    assert verificador in str(alter.compile())
