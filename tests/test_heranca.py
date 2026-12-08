"""Testes da herança de tema (REQ que cita um projeto) e dos novos tipos na Camada de IA."""
import pytest

from src import classificacao_banco as cb
from src import config
from src import gold


@pytest.mark.parametrize("ementa, esperado", [
    ("Requer urgência para apreciação do Projeto de Lei nº 849/2025, que Reduz a Área",
     ("PL", 849, 2025)),
    ("Requer a urgência para a apreciação do Projeto de Lei 2898 de 2025 que altera",
     ("PL", 2898, 2025)),
    ("Requerimento de Urgência - PL nº 957, de 2024.", ("PL", 957, 2024)),
    ("Requer a urgência para a apreciação do PL n.º 4.921/2026, que dispõe", ("PL", 4921, 2026)),
    ("Requer urgência para o Projeto de Lei Complementar nº 299, de 2026", ("PLP", 299, 2026)),
    ("Requer urgência para a PEC 32/2015", ("PEC", 32, 2015)),
    ("Requer urgência para a Proposta de Emenda à Constituição nº 8/2021", ("PEC", 8, 2021)),
    ("Requer a votação da Medida Provisória nº 1.343, de 2026", ("MPV", 1343, 2026)),
    # Não é projeto classificável: PDL, requerimento citando requerimento, sem número
    ("Requer urgência para o Projeto de Decreto Legislativo nº 171/2026", None),
    ("Requer o aditamento do Requerimento nº 52/2026", None),
    ("Requer audiência pública sobre o PLEN da Câmara em 2026", None),
    ("Moção de Aplausos à Escola Estadual", None),
    (None, None),
])
def test_projeto_citado(ementa, esperado):
    assert cb.projeto_citado(ementa) == esperado


def test_separar_herdeiros():
    projetos = {("PL", 849, 2025): 10, ("PLP", 299, 2026): 20}
    proposicoes = [
        {"id": 1, "sigla_tipo": "REQ", "ementa": "Requer urgência para o PL nº 849/2025"},
        {"id": 2, "sigla_tipo": "REQ", "ementa": "Requer urgência para o PL nº 1/1999"},  # fora
        {"id": 3, "sigla_tipo": "REQ", "ementa": "Requer audiência sobre telessaúde"},
        {"id": 4, "sigla_tipo": "SLD", "ementa": "Requer meta no PLP 299/2026"},  # SLD não herda
        {"id": 10, "sigla_tipo": "PL", "ementa": "Altera o PL 849/2025"},  # projeto não herda
    ]
    para_ia, herdeiros = cb.separar_herdeiros(proposicoes, projetos)
    assert herdeiros == {1: 10}
    assert [p["id"] for p in para_ia] == [2, 3, 4, 10]


def test_projetos_vao_primeiro_para_a_ia():
    pendentes = [{"id": 5, "sigla_tipo": "REQ"}, {"id": 9, "sigla_tipo": "PL"},
                 {"id": 1, "sigla_tipo": "SLD"}, {"id": 7, "sigla_tipo": "PEC"}]
    assert [p["id"] for p in cb.ordenar_para_ia(pendentes)] == [7, 9, 1, 5]


def test_tipos_da_ia():
    assert config.TIPOS_PROJETO == ["PL", "PLP", "MPV", "PEC"]
    assert set(config.TIPOS_CLASSIFICAR) == set(config.TIPOS_PROJETO) | {"REQ", "SLD"}
    assert cb._tipos_sql(config.TIPOS_PROJETO) == "('PL', 'PLP', 'MPV', 'PEC')"


def test_heranca_so_copia_tema_da_ia_e_so_atualiza_o_que_mudou():
    sql = cb.sql_gravar_herancas("silver_x")
    assert "c.origem_tema = 'ia'" in sql          # não herda de outra herança
    assert "IS DISTINCT FROM" in sql              # não regrava o que já está igual
    assert "silver." not in sql and "silver_x." in sql


def test_resumo_de_req_e_sld():
    classificacoes = [
        {"sigla_tipo": "REQ", "tema_principal": "saude", "origem_tema": "ia"},
        {"sigla_tipo": "REQ", "tema_principal": "saude", "origem_tema": "heranca"},
        {"sigla_tipo": "SLD", "tema_principal": "orcamento_contas_publicas", "origem_tema": "ia"},
        {"sigla_tipo": "PL", "tema_principal": "saude", "origem_tema": "ia"},
    ]
    linhas = cb.resumir_outros_tipos(classificacoes, {"REQ": 5, "SLD": 1, "PL": 1})
    req = next(l for l in linhas if l["tipo"] == "REQ")
    assert (req["total"], req["com_tema"], req["ia"], req["heranca"]) == (5, 2, 1, 1)
    assert "| REQ | 5 | 2 | 1 | 1 | Saúde (2) |" in cb.texto_outros_tipos(linhas)


def test_gold_le_a_origem_do_tema_ou_assume_ia():
    assert "origem_tema" in gold.fonte_ia("silver", True)
    assert "'ia'::text AS origem_tema" in gold.fonte_ia("silver", True, tem_origem=False)
    assert "origem_tema" in gold.fonte_ia("silver", False)
