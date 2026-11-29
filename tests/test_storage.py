"""
Testes do envio da bronze ao Supabase Storage, SEM internet e SEM chave de verdade.

Uma "sessão falsa" faz o papel do requests: anota cada envio e devolve a
resposta que o teste escolher.
"""
import logging

import pytest

from src import config, storage
from src.banco import ErroConfiguracao

CHAVE = "sb_secret_FALSA_SO_PARA_TESTE"


class RespostaFalsa:
    def __init__(self, status, texto=""):
        self.status_code, self.text = status, texto


class SessaoFalsa:
    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.envios = []

    def post(self, endereco, data, headers, timeout):
        self.envios.append({"endereco": endereco, "headers": headers, "tamanho": len(data)})
        return self.respostas.pop(0)


def _sem_variaveis(monkeypatch, tmp_path):
    """Garante que nem o .env de verdade nem o ambiente interfiram no teste."""
    monkeypatch.setattr(config, "ARQUIVO_ENV", tmp_path / "nao_existe.env")
    for nome in (config.VARIAVEL_SUPABASE_URL, config.VARIAVEL_SUPABASE_CHAVE, "GITHUB_ACTIONS"):
        monkeypatch.delenv(nome, raising=False)


def test_envia_cada_arquivo_no_caminho_certo(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "PASTA_BRONZE", tmp_path)
    pasta = tmp_path / "incremental" / "2026-11-29_execucao_3"
    pasta.mkdir(parents=True)
    (pasta / "votos_2026-11-29_10d.json").write_text("[]", encoding="utf-8")
    (pasta / "_manifesto_2026-11-29_10d.json").write_text("{}", encoding="utf-8")
    sessao = SessaoFalsa([RespostaFalsa(200), RespostaFalsa(200)])

    enviados = storage.enviar_pasta(pasta, logging.getLogger("t"),
                                    ("https://abc.supabase.co", CHAVE), sessao)

    assert enviados == ["incremental/2026-11-29_execucao_3/_manifesto_2026-11-29_10d.json",
                        "incremental/2026-11-29_execucao_3/votos_2026-11-29_10d.json"]
    assert sessao.envios[1]["endereco"] == ("https://abc.supabase.co/storage/v1/object/bronze/"
                                            "incremental/2026-11-29_execucao_3/votos_2026-11-29_10d.json")
    assert sessao.envios[0]["headers"]["x-upsert"] == "true"   # reenviar substitui, não duplica


def test_chave_nova_so_no_apikey_e_antiga_tambem_no_bearer():
    assert "Authorization" not in storage.cabecalhos("sb_secret_abc")
    assert storage.cabecalhos("eyJabc.def.ghi")["Authorization"] == "Bearer eyJabc.def.ghi"


def test_erro_explica_a_causa_e_nao_mostra_a_chave():
    sessao = SessaoFalsa([RespostaFalsa(404, f"Bucket not found ({CHAVE})")])
    with pytest.raises(storage.ErroStorage) as erro:
        storage.enviar_arquivo(sessao, "https://abc.supabase.co", CHAVE, "x.json", b"[]")
    assert "404" in str(erro.value) and "bucket 'bronze' existe?" in str(erro.value)
    assert CHAVE not in str(erro.value)


def test_erro_temporario_tenta_de_novo(monkeypatch):
    monkeypatch.setattr(storage.time, "sleep", lambda s: None)   # não espera de verdade
    sessao = SessaoFalsa([RespostaFalsa(503), RespostaFalsa(200)])
    storage.enviar_arquivo(sessao, "https://abc.supabase.co", CHAVE, "x.json", b"[]")
    assert len(sessao.envios) == 2


def test_sem_configuracao_avisa_no_pc_e_falha_no_github(tmp_path, monkeypatch):
    _sem_variaveis(monkeypatch, tmp_path)
    log = logging.getLogger("t")
    monkeypatch.setattr(config, "RAIZ", tmp_path)
    assert storage.enviar_bronze(tmp_path / "pasta", log) is None      # no PC: só avisa

    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    with pytest.raises(ErroConfiguracao):                               # no Actions: erro
        storage.enviar_bronze(tmp_path / "pasta", log)


def test_configuracao_pela_metade_ou_modelo_e_erro(tmp_path, monkeypatch):
    _sem_variaveis(monkeypatch, tmp_path)
    monkeypatch.setenv(config.VARIAVEL_SUPABASE_URL, "https://abc.supabase.co")
    with pytest.raises(ErroConfiguracao, match="falta SUPABASE_SECRET_KEY"):
        storage.ler_config_storage()
    monkeypatch.setenv(config.VARIAVEL_SUPABASE_CHAVE, "COLE_AQUI_A_CHAVE_SECRETA")
    with pytest.raises(ErroConfiguracao, match="texto modelo"):
        storage.ler_config_storage()
