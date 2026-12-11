"""
Testes da Camada de IA, SEM internet e SEM chave de verdade.

Um "Gemini falso" faz o papel da API: devolve as respostas (ou erros) que
cada teste escolher e anota o que recebeu.
"""
import json
import logging

import pytest
from google.genai import errors

from src import classificacao as c
from src import config
from src.temas import CODIGOS_TEMAS, MAPA_TEMAS_OFICIAIS, TEMAS, concordancia

LOG = logging.getLogger("teste")


def item_valido(id_prop, **mudancas):
    item = {"id_proposicao": id_prop, "tema_principal": "saude",
            "temas_secundarios": ["direitos_assistencia_social"],
            "resumo": "Cria um programa de exames no SUS.", "confianca": "alta"}
    item.update(mudancas)
    return item


def resposta_json(*itens):
    return json.dumps({"classificacoes": list(itens)}, ensure_ascii=False)


# =============================================================================
# Gemini falso
# =============================================================================

class Uso:
    def __init__(self, entrada, resposta, raciocinio=0):
        self.prompt_token_count = entrada
        self.candidates_token_count = resposta
        self.thoughts_token_count = raciocinio


class Resposta:
    def __init__(self, texto, uso):
        self.text, self.usage_metadata = texto, uso


class Modelos:
    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.entradas = []

    def generate_content(self, model, contents, config):
        self.entradas.append(contents)
        proxima = self.respostas.pop(0)
        if isinstance(proxima, Exception):
            raise proxima
        return proxima


class ClienteFalso:
    def __init__(self, respostas):
        self.models = Modelos(respostas)


def erro_429(quota_id, espera="7s"):
    corpo = {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "message": "quota",
                       "details": [
                           {"@type": "type.googleapis.com/google.rpc.QuotaFailure",
                            "violations": [{"quotaId": quota_id}]},
                           {"@type": "type.googleapis.com/google.rpc.RetryInfo",
                            "retryDelay": espera}]}}
    return errors.ClientError(429, corpo)


def proposicoes(*ids):
    return [{"id": i, "sigla_tipo": "PL", "ementa": f"Ementa {i}"} for i in ids]


# =============================================================================
# Temas e prompt
# =============================================================================

def test_prompt_traz_exatamente_os_temas_da_lista():
    texto = c.carregar_prompt("v1")  # levantaria erro se não batesse
    assert sorted(c.codigos_no_prompt(texto)) == sorted(CODIGOS_TEMAS)


def test_temas_exigidos_existem():
    for codigo in ["tributacao", "tecnologia_ia_comunicacoes", "saneamento", "outros"]:
        assert codigo in TEMAS


def test_prompt_inconsistente_e_recusado(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "PASTA_PROMPTS", tmp_path)
    (tmp_path / "classificacao_vx.md").write_text("- `saude` — só um tema\n", encoding="utf-8")
    with pytest.raises(c.ErroConfiguracaoIA, match="não batem"):
        c.carregar_prompt("vx")


def test_exemplos_do_prompt_passam_na_validacao():
    """Os exemplos ensinam a IA: eles próprios precisam seguir as regras."""
    texto = c.carregar_prompt("v1")
    saida = texto.split("Saída:")[-1].strip()
    validas, erros = c.validar_resposta(saida, [101, 102, 103])
    assert erros == {} and len(validas) == 3


def test_mapa_oficial_so_aponta_para_temas_validos():
    assert len(MAPA_TEMAS_OFICIAIS) == 32
    for destinos in MAPA_TEMAS_OFICIAIS.values():
        assert destinos and all(d in TEMAS for d in destinos)


def test_montar_entrada_mantem_acentos_e_limpa_espacos():
    entrada = c.montar_entrada([{"id": 7, "sigla_tipo": "PEC", "ementa": "Altera  a\nção"}])
    assert json.loads(entrada) == [{"id_proposicao": 7, "tipo": "PEC", "ementa": "Altera a ção"}]
    assert "ção" in entrada  # sem ç


def test_esquema_limita_temas_e_confianca():
    item = c.esquema_resposta()["properties"]["classificacoes"]["items"]["properties"]
    assert item["tema_principal"]["enum"] == CODIGOS_TEMAS
    assert item["confianca"]["enum"] == ["alta", "media", "baixa"]
    assert item["temas_secundarios"]["maxItems"] == config.MAX_TEMAS_SECUNDARIOS


# =============================================================================
# Validação da resposta
# =============================================================================

def test_resposta_valida():
    validas, erros = c.validar_resposta(resposta_json(item_valido(1), item_valido(2)), [1, 2])
    assert erros == {} and set(validas) == {1, 2}
    assert validas[1]["tema_principal"] == "saude"


def test_json_invalido_marca_todas_como_erro():
    validas, erros = c.validar_resposta("{isto não é json", [1, 2])
    assert validas == {} and set(erros) == {1, 2}


def test_sem_lista_classificacoes():
    validas, erros = c.validar_resposta('{"outra_coisa": []}', [1])
    assert "classificacoes" in erros[1]


def test_proposicao_faltando_e_id_inventado():
    validas, erros = c.validar_resposta(resposta_json(item_valido(1), item_valido(999)), [1, 2])
    assert set(validas) == {1} and erros == {2: "a proposição não veio na resposta"}


def test_proposicao_repetida_vira_erro():
    validas, erros = c.validar_resposta(resposta_json(item_valido(1), item_valido(1)), [1])
    assert validas == {} and "repetida" in erros[1]


@pytest.mark.parametrize("mudanca, trecho", [
    ({"tema_principal": "futebol"}, "tema_principal inválido"),
    ({"temas_secundarios": ["saude"]}, "igual ao principal"),
    ({"temas_secundarios": ["tributacao", "tributacao"]}, "repetido"),
    ({"temas_secundarios": ["tributacao", "saneamento", "agropecuaria"]}, "mais de 2"),
    ({"temas_secundarios": ["xyz"]}, "secundário inválido"),
    ({"temas_secundarios": "tributacao"}, "não é uma lista"),
    ({"resumo": "   "}, "resumo vazio"),
    ({"resumo": "x" * 201}, "mais de 200"),
    ({"confianca": "média"}, "confianca inválida"),
])
def test_item_invalido(mudanca, trecho):
    _, erros = c.validar_resposta(resposta_json(item_valido(1, **mudanca)), [1])
    assert trecho in erros[1]


# =============================================================================
# Tokens, custo e limites
# =============================================================================

def test_tokens_somam_resposta_e_raciocinio():
    assert c.tokens_da_resposta(Uso(1000, 80, 20)) == {"entrada": 1000, "saida": 100,
                                                       "raciocinio": 20}
    assert c.tokens_da_resposta(Uso(None, None, None))["saida"] == 0


def test_calcular_custo(monkeypatch):
    monkeypatch.setitem(config.PRECOS_IA_USD, "modelo-teste", {"entrada": 0.30, "saida": 2.50})
    assert c.calcular_custo(1_000_000, 0, "modelo-teste") == pytest.approx(0.30)
    assert c.calcular_custo(2000, 400, "modelo-teste") == pytest.approx(0.0016)


def test_estimar_tokens_conta_instrucoes_uma_vez_por_chamada():
    est = c.estimar_tokens(45, tokens_fixos=2000, entrada_por_prop=100, saida_por_prop=60,
                           por_chamada=20)
    assert est == {"chamadas": 3, "entrada": 3 * 2000 + 45 * 100, "saida": 45 * 60}


@pytest.mark.parametrize("quota, tipo", [
    ("GenerateRequestsPerDayPerProjectPerModel-FreeTier", "diario"),
    ("GenerateRequestsPerMinutePerProjectPerModel-FreeTier", "minuto"),
])
def test_analisar_erro_limite(quota, tipo):
    assert c.analisar_erro_limite(erro_429(quota, "12.5s").details) == (tipo, 12.5)


def test_analisar_erro_limite_sem_detalhes_espera_um_minuto():
    assert c.analisar_erro_limite({"error": {"code": 429}}) == ("minuto", 60.0)


def test_hash_ementa_ignora_espacos_mas_nao_o_texto():
    assert c.hash_ementa("A  b") == c.hash_ementa("A b")
    assert c.hash_ementa("A b") != c.hash_ementa("A c")


# =============================================================================
# Chamada e nova tentativa
# =============================================================================

def test_limite_por_minuto_espera_e_tenta_de_novo():
    cliente = ClienteFalso([erro_429("PerMinute", "3s"),
                            Resposta(resposta_json(item_valido(1)), Uso(100, 10))])
    esperas = []
    texto, uso = c.chamar_modelo(cliente, "p", "e", LOG, esperar=esperas.append, parametros={})
    assert esperas == [3.0] and uso["entrada"] == 100


def test_erro_503_espera_cada_vez_mais_e_tenta_de_novo():
    erro_503 = errors.ServerError(503, {"error": {"code": 503, "message": "ocupado"}})
    cliente = ClienteFalso([erro_503, erro_503, erro_503,
                            Resposta(resposta_json(item_valido(1)), Uso(100, 10))])
    esperas = []
    texto, uso = c.chamar_modelo(cliente, "p", "e", LOG, esperar=esperas.append, parametros={})
    assert esperas == [30.0, 60.0, 120.0] and uso["entrada"] == 100


def test_erro_503_desiste_depois_de_cerca_de_7_minutos():
    erro_503 = errors.ServerError(503, {"error": {"code": 503, "message": "ocupado"}})
    cliente = ClienteFalso([erro_503] * config.TENTATIVAS_IA)
    esperas = []
    with pytest.raises(c.ErroIA, match="503"):
        c.chamar_modelo(cliente, "p", "e", LOG, esperar=esperas.append, parametros={})
    assert esperas == [30.0, 60.0, 120.0, 240.0]


def test_limite_diario_para_na_hora():
    cliente = ClienteFalso([erro_429("GenerateRequestsPerDayPerProjectPerModel-FreeTier")])
    with pytest.raises(c.LimiteDiarioAtingido):
        c.chamar_modelo(cliente, "p", "e", LOG, esperar=lambda s: None, parametros={})


def test_erro_400_nao_tenta_de_novo():
    cliente = ClienteFalso([errors.ClientError(400, {"error": {"code": 400,
                                                               "message": "ruim"}})])
    with pytest.raises(c.ErroIA, match="400"):
        c.chamar_modelo(cliente, "p", "e", LOG, esperar=lambda s: None, parametros={})


def test_nova_tentativa_so_com_as_invalidas():
    cliente = ClienteFalso([
        Resposta(resposta_json(item_valido(1), item_valido(2, tema_principal="xyz")),
                 Uso(1000, 200)),
        Resposta(resposta_json(item_valido(2)), Uso(600, 100)),
    ])
    resultados, tokens, erros = c.classificar_lote(cliente, "p", proposicoes(1, 2), LOG,
                                                   parametros={})
    assert erros == {} and sorted(r["id_proposicao"] for r in resultados) == [1, 2]
    assert tokens == {"chamadas": 2, "entrada": 1600, "saida": 300}
    # a 2ª chamada levou só a proposição 2
    assert [i["id_proposicao"] for i in json.loads(cliente.models.entradas[1])] == [2]
    # a proposição 2 fica com a sua parte da 2ª chamada
    r2 = next(r for r in resultados if r["id_proposicao"] == 2)
    assert (r2["tokens_entrada"], r2["tokens_saida"]) == (600, 100)
    assert r2["versao_prompt"] == config.VERSAO_PROMPT and r2["modelo"] == config.MODELO_IA


def test_continua_invalida_fica_sem_classificacao():
    ruim = Resposta("não é json", Uso(500, 50))
    cliente = ClienteFalso([ruim, ruim])
    resultados, tokens, erros = c.classificar_lote(cliente, "p", proposicoes(1), LOG,
                                                   parametros={})
    assert resultados == [] and 1 in erros and tokens["chamadas"] == 2


# =============================================================================
# Chave e concordância
# =============================================================================

def _sem_chave(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "ARQUIVO_ENV", tmp_path / "nao_existe.env")
    monkeypatch.delenv(config.VARIAVEL_GEMINI, raising=False)


def test_chave_ausente(tmp_path, monkeypatch):
    _sem_chave(monkeypatch, tmp_path)
    with pytest.raises(c.ErroConfiguracaoIA, match="GEMINI_API_KEY"):
        c.ler_chave_gemini()


def test_chave_com_texto_modelo(tmp_path, monkeypatch):
    _sem_chave(monkeypatch, tmp_path)
    monkeypatch.setenv(config.VARIAVEL_GEMINI, "COLE_AQUI_A_CHAVE")
    with pytest.raises(c.ErroConfiguracaoIA, match="texto modelo"):
        c.ler_chave_gemini()


def test_concordancia():
    oficiais = [{"tema": "Direito Penal e Processual Penal", "relevancia": 0},
                {"tema": "Direitos Humanos e Minorias", "relevancia": 1}]
    assert concordancia("seguranca_justica_criminal", oficiais) == {"ampla": True,
                                                                     "estrita": True}
    assert concordancia("direitos_assistencia_social", oficiais) == {"ampla": True,
                                                                      "estrita": False}
    assert concordancia("saude", oficiais) == {"ampla": False, "estrita": False}
    assert concordancia("saude", []) is None


def test_concordancia_estrita_nao_existe_com_empate_de_relevancia():
    empatados = [{"tema": "Saúde", "relevancia": 0},
                 {"tema": "Homenagens e Datas Comemorativas", "relevancia": 0}]
    assert concordancia("saude", empatados) == {"ampla": True, "estrita": None}
