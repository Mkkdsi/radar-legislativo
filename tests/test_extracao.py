"""
Testes da extração que NÃO acessam a API nem o banco (só arquivos numa pasta temporária).
"""
import logging

from src.extracao import extrair_proposicoes_referenciadas
from src.utils import ler_json, salvar_json


def test_referenciadas_sem_nada_para_buscar_nao_quebra(tmp_path):
    # Situação real da rotina diária de 29/11/2026: a votação cita a proposição 123,
    # que JÁ está no banco. Então não há nada para buscar na API, o arquivo de
    # progresso nunca é criado, e o fim da função não pode falhar ao tentar apagá-lo.
    sufixo = "2026-11-29_10d"
    salvar_json({"data_extracao": "2026-11-29", "contagens": {}},
                tmp_path / f"_manifesto_{sufixo}.json")
    salvar_json([{"id": "v1", "uriProposicaoObjeto": "https://x/proposicoes/123"}],
                tmp_path / f"votacoes_{sufixo}.json")
    salvar_json([], tmp_path / f"proposicoes_{sufixo}.json")

    extrair_proposicoes_referenciadas(10, logging.getLogger("teste"), pasta=tmp_path,
                                      ids_ja_na_base={123})

    assert ler_json(tmp_path / f"proposicoes_referenciadas_{sufixo}.json") == []
    contagens = ler_json(tmp_path / f"_manifesto_{sufixo}.json")["contagens"]
    assert contagens["proposicoes_referenciadas_recuperadas"] == 0
    assert not list(tmp_path.glob("_em_andamento_*"))   # nada de lixo de progresso
