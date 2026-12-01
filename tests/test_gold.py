"""
Testes da camada gold SEM banco: peças do SQL, conferências e ligação votação -> proposição.
(A montagem de verdade é conferida pelo próprio construir_gold, dentro da transação.)
"""
import logging
import re

import pytest

from src import config
from src import gold
from src.extracao import id_proposicao_da_votacao, ids_proposicoes_referenciadas, \
    sql_ids_proposicoes_faltando
from src.temas import TEMAS


def montar_script(tem_ia=True):
    script = gold.ARQUIVO_SQL_GOLD.read_text(encoding="utf-8")
    return script.format(silver="silver", gold="gold",
                         fonte_ia=gold.fonte_ia("silver", tem_ia),
                         valores_temas=gold.valores_temas())


def test_sql_da_gold_monta_sem_sobrar_marcador():
    script = montar_script()
    assert not re.search(r"\{[a-z_]+\}", script)
    for tabela in gold.TABELAS_GOLD:
        assert f"CREATE TABLE gold.{tabela}" in script


def test_sql_da_gold_nunca_le_nem_apaga_a_silver():
    script = montar_script()
    assert "DROP TABLE IF EXISTS silver" not in script
    assert not re.search(r"(INSERT INTO|UPDATE|DELETE FROM|DROP TABLE[^;]*)\s+silver\.", script)


def test_textos_do_sql_nao_tem_ponto_e_virgula():
    # O script é dividido no ';' (banco.executar_script_sql): um ';' dentro de texto quebraria
    for texto in re.findall(r"'[^']*'", montar_script()):
        assert ";" not in texto


def test_valores_temas_tem_todos_os_temas_e_escapa_aspas():
    valores = gold.valores_temas()
    assert valores.count("(") == len(TEMAS) and "'Tributação'" in valores
    assert gold.valores_temas({"x": "D'Ávila"}) == "('x', 'D''Ávila')"
    with pytest.raises(ValueError):
        gold.valores_temas({"x": "a;b"})


def test_fonte_ia_usa_versao_e_modelo_atuais_ou_fica_vazia():
    com = gold.fonte_ia("silver", True)
    assert f"versao_prompt = '{config.VERSAO_PROMPT}'" in com
    assert f"modelo = '{config.MODELO_IA}'" in com
    assert "WHERE false" in gold.fonte_ia("silver", False)


def test_conferencias_apontam_para_os_schemas_certos():
    for esperado, obtido in gold.conferencias("silver_x", "gold_x").values():
        assert "silver." not in esperado + obtido and "gold." not in esperado + obtido
    for consulta in gold.alertas("silver_x", "gold_x").values():
        assert "silver." not in consulta and "gold." not in consulta


def test_problemas_nas_conferencias():
    assert gold.problemas_nas_conferencias({"a": (10, 10), "b": (5, 5)}) == []
    problemas = gold.problemas_nas_conferencias({"a": (10, 9), "b": (5, 5)})
    assert problemas == ["a: esperado 10, obtido 9"]


def test_ensaio_le_a_silver_de_verdade_e_grava_em_gold_teste():
    assert gold.nomes_para(False)["gold"] == "gold"
    ensaio = gold.nomes_para(True)
    assert ensaio["silver"] == "silver" and ensaio["gold"] == "gold_teste"


def test_gold_que_nao_passa_na_conferencia_e_desfeita(monkeypatch):
    """Se uma conferência falha, construir_gold levanta ErroGold DENTRO do 'with begin()'."""
    eventos = []

    class Conexao:
        def execute(self, *a, **k):
            class R:
                def scalar(self_inner):
                    return 0
            return R()

    class Transacao:
        def __enter__(self):
            return Conexao()

        def __exit__(self, tipo, valor, tb):
            eventos.append("rollback" if tipo else "commit")
            return False

    class Engine:
        def begin(self):
            return Transacao()

    monkeypatch.setattr(gold, "tabela_ia_existe", lambda c, s: True)
    monkeypatch.setattr("src.banco.executar_script_sql", lambda *a, **k: None)
    monkeypatch.setattr(gold, "rodar_conferencias", lambda c, s, g: {"votos": (10, 9)})
    with pytest.raises(gold.ErroGold):
        gold.construir_gold(Engine(), config.schemas(), logging.getLogger("teste"))
    assert eventos == ["rollback"]


# ---------------------------------------------------------------------------
# Ligação votação -> proposição (opção A)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("votacao, esperado", [
    ({"id": "2655570-39", "uriProposicaoObjeto": None}, "2655570"),
    ({"id": "2629954-8",
      "uriProposicaoObjeto": "https://dadosabertos.camara.leg.br/api/v2/proposicoes/2629954"},
     "2629954"),
    ({"id": "abc", "uriProposicaoObjeto": None}, None),
    ({"id": "12-3-4", "uriProposicaoObjeto": ""}, None),
    ({}, None),
])
def test_id_proposicao_da_votacao(votacao, esperado):
    assert id_proposicao_da_votacao(votacao) == esperado


def test_referenciadas_usa_o_id_da_votacao_e_ignora_as_da_base():
    votacoes = [{"id": "111-1"}, {"id": "111-2"}, {"id": "222-5"},
                {"id": "333-1", "uriProposicaoObjeto": "https://x/proposicoes/333"}]
    assert ids_proposicoes_referenciadas(votacoes, [{"id": 222}]) == ["111", "333"]


def test_sql_complemento_usa_a_mesma_regra():
    sql = sql_ids_proposicoes_faltando("silver")
    assert "split_part(id, '-', 1)" in sql and "COALESCE(id_proposicao::text" in sql
    assert "silver.proposicoes" in sql and "silver.votacoes" in sql
