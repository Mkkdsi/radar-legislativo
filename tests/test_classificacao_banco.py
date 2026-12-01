"""
Testes das regras da classificação completa (o que classificar, lotes, pausas,
cota diária e resumo), SEM banco e SEM API.
"""
import logging

from src import classificacao_banco as cb
from src import config
from src.classificacao import hash_ementa


def prop(i, ementa="Ementa"):
    return {"id": i, "sigla_tipo": "PL", "ementa": ementa}


def test_pendentes_sao_as_nunca_classificadas_ou_com_ementa_mudada():
    todas = [prop(1), prop(2), prop(3, "Ementa corrigida")]
    hashes = {1: hash_ementa("Ementa"), 3: hash_ementa("Ementa antiga")}
    assert [p["id"] for p in cb.selecionar_pendentes(todas, hashes)] == [2, 3]


def test_rodar_de_novo_nao_gasta_nada():
    todas = [prop(1), prop(2)]
    hashes = {1: hash_ementa("Ementa"), 2: hash_ementa("Ementa")}
    assert cb.selecionar_pendentes(todas, hashes) == []


def test_dividir_em_lotes():
    assert cb.dividir_em_lotes(list(range(45)), 20) == [list(range(20)), list(range(20, 40)),
                                                        list(range(40, 45))]
    assert cb.dividir_em_lotes([], 20) == []


def test_espera_respeita_chamadas_por_minuto():
    assert cb.espera_ate_proxima_chamada(2.0, por_minuto=10) == 4.0   # intervalo de 6 s
    assert cb.espera_ate_proxima_chamada(9.0, por_minuto=10) == 0.0


def test_cota_diaria_reserva_espaco_para_a_nova_tentativa():
    assert cb.cabe_na_cota(498, 500)
    assert not cb.cabe_na_cota(499, 500)


def test_status_final():
    assert cb.status_final(3, 3, 0, False) == "sucesso"
    assert cb.status_final(3, 3, 2, False) == "parcial"
    assert cb.status_final(3, 1, 0, True) == "limite_diario"


def test_resumir_conta_temas_confianca_e_concordancia():
    classificacoes = [
        {"id_proposicao": 1, "tema_principal": "saude", "confianca": "alta"},
        {"id_proposicao": 2, "tema_principal": "tributacao", "confianca": "media"},
        {"id_proposicao": 3, "tema_principal": "saude", "confianca": "alta"},
        {"id_proposicao": 4, "tema_principal": "outros", "confianca": "baixa"},
    ]
    oficiais = {
        1: [{"tema": "Saúde", "relevancia": 0}],                               # sim, estrita sim
        2: [{"tema": "Saúde", "relevancia": 0}, {"tema": "Economia", "relevancia": 0}],  # empate
        3: [{"tema": "Educação", "relevancia": 0}],                            # não
    }
    r = cb.resumir(classificacoes, oficiais)
    assert r["total"] == 4 and r["por_tema"]["saude"] == 2 and r["por_tema"]["agropecuaria"] == 0
    assert r["por_confianca"] == {"alta": 2, "media": 1, "baixa": 1}
    assert r["ampla"] == {"sim": 2, "comparadas": 3}
    assert r["estrita"] == {"sim": 1, "comparadas": 2}
    assert r["empate_relevancia"] == 1 and r["sem_tema_oficial"] == 1


def test_texto_resumo_mostra_custo_e_as_duas_concordancias():
    r = cb.resumir([{"id_proposicao": 1, "tema_principal": "saude", "confianca": "alta"}],
                   {1: [{"tema": "Saúde", "relevancia": 0}]})
    texto = cb.texto_resumo(r, (1, 2, 5000, 800, 0.0035), 10)
    assert "US$ 0.0035" in texto and "Ampla" in texto and "Estrita" in texto
    assert "**1** de 10" in texto


def test_rotina_sem_chave_so_avisa(tmp_path, monkeypatch, caplog):
    monkeypatch.setattr(config, "ARQUIVO_ENV", tmp_path / "nao_existe.env")
    monkeypatch.delenv(config.VARIAVEL_GEMINI, raising=False)
    with caplog.at_level(logging.WARNING):
        resultado = cb.classificar_na_rotina(engine=None, nomes={}, id_execucao=1,
                                             log=logging.getLogger("teste"))
    assert resultado is None and "Camada de IA pulada" in caplog.text


def test_rotina_com_falha_da_ia_so_avisa_e_esconde_a_chave(monkeypatch, caplog):
    monkeypatch.setenv(config.VARIAVEL_GEMINI, "chave-secreta-de-teste")
    monkeypatch.setattr(config, "ARQUIVO_ENV", config.RAIZ / "nao_existe.env")

    def quebra(*args, **kwargs):
        raise RuntimeError("erro com chave-secreta-de-teste no meio")
    monkeypatch.setattr(cb, "preparar_banco_ia", quebra)
    with caplog.at_level(logging.WARNING):
        resultado = cb.classificar_na_rotina(None, {}, 1, logging.getLogger("teste"))
    assert resultado is None
    assert "carga de dados está mantida" in caplog.text
    assert "chave-secreta-de-teste" not in caplog.text
