"""
Testes das funções de tratamento.

Rodar (na raiz do projeto, com o venv ativado):
    python -m pytest -v

Cada teste monta um exemplo pequeno, feito à mão, com o problema que a função
deve resolver, e confere o resultado com `assert` ("garanta que...").
Se alguém mudar uma função e quebrar o comportamento, o teste avisa.
"""
import pandas as pd

from src import config
from src.tratamento import (
    id_da_uri, limpar_texto, padronizar_nome_coluna, padronizar_sigla_partido,
    padronizar_tipo_voto, para_booleano, converter_datas, remover_duplicados, chave_partido,
    tratar_deputados, tratar_proposicoes, tratar_votos,
)

URL = "https://dadosabertos.camara.leg.br/api/v2"


# ---------------------------------------------------------------- funções pequenas

def test_padronizar_nome_coluna():
    assert padronizar_nome_coluna("dataApresentacao") == "data_apresentacao"
    assert padronizar_nome_coluna("deputado_.siglaUf") == "deputado_sigla_uf"
    assert padronizar_nome_coluna("idVotacao") == "id_votacao"
    assert padronizar_nome_coluna("Descrição Tipo") == "descricao_tipo"
    assert padronizar_nome_coluna("id") == "id"


def test_limpar_texto_espacos_e_invisiveis():
    assert limpar_texto("  Altera  a\xa0Lei\r\n ") == "Altera a Lei"
    assert limpar_texto("Lei​nº 1") == "Leinº 1"     # largura zero é removida
    assert limpar_texto("Aprovado.\tFim") == "Aprovado. Fim"


def test_limpar_texto_vazio_vira_nulo_e_nao_texto_passa_igual():
    assert limpar_texto("") is None
    assert limpar_texto("   ") is None
    assert limpar_texto(2026) == 2026
    assert limpar_texto(None) is None


def test_padronizar_sigla_partido():
    assert padronizar_sigla_partido(" PT ") == "PT"
    assert padronizar_sigla_partido("PCdoB") == "PCdoB"     # mantém a grafia oficial
    assert padronizar_sigla_partido("S.PART.") is None
    assert padronizar_sigla_partido("s.part. ") is None


def test_padronizar_tipo_voto():
    assert padronizar_tipo_voto("Não") == "nao"
    assert padronizar_tipo_voto("Abstenção") == "abstencao"
    assert padronizar_tipo_voto("Artigo 17") == "artigo_17"
    assert padronizar_tipo_voto(None) is None


def test_chave_partido_nunca_vazia():
    assert chave_partido("PT", False) == "PT"
    assert chave_partido(None, True) == "SEM_PARTIDO"
    assert chave_partido(None, False) == "NAO_INFORMADO"
    assert chave_partido(pd.NA, True) == "SEM_PARTIDO"


def test_id_da_uri():
    serie = pd.Series([f"{URL}/orgaos/539385", f"{URL}/orgaos/180/", None])
    assert id_da_uri(serie).tolist() == [539385, 180, pd.NA]


def test_para_booleano():
    assert para_booleano(pd.Series([1, 0, None])).tolist() == [True, False, pd.NA]


def test_converter_datas_formatos_iso():
    df = pd.DataFrame({"d": ["2026-11-02T15:50", "2026-11-02", "2026-11-02T15:50:07", None]})
    resultado = converter_datas(df, ["d"])["d"]
    assert pd.api.types.is_datetime64_any_dtype(resultado)
    assert resultado.iloc[0] == pd.Timestamp("2026-11-02 15:50")
    assert resultado.isna().sum() == 1


def test_remover_duplicados_conta_o_que_saiu():
    df = pd.DataFrame({"id": [1, 1, 2, 2], "x": ["a", "a", "b", "c"]})
    exatos, n = remover_duplicados(df)
    assert (len(exatos), n) == (3, 1)
    por_id, n = remover_duplicados(df, ["id"])
    assert (len(por_id), n) == (2, 2)


# ---------------------------------------------------------------- funções de tabela

def _partidos():
    return pd.DataFrame({"id": [37903, 38009], "sigla": ["PP", "UNIÃO"]})


def _linha_deputado(id_, nome, sigla, id_partido_atual):
    return {"id": id_, "uri": f"{URL}/deputados/{id_}", "nome": nome, "siglaPartido": sigla,
            "uriPartido": f"{URL}/partidos/{id_partido_atual}", "siglaUf": "CE",
            "idLegislatura": 57, "urlFoto": "foto.jpg", "email": None}


def test_tratar_deputados_separa_atual_e_historico():
    bruto = pd.DataFrame([
        _linha_deputado(1, "Fulano", "UNIÃO", 37903),
        _linha_deputado(1, "Fulano de Tal", "PP", 37903),   # linha do partido atual
        _linha_deputado(1, "Fulano de Tal", "PP", 37903),   # cópia idêntica
        _linha_deputado(2, "Beltrano", "S.PART.", config.ID_SEM_PARTIDO),
        _linha_deputado(2, "Beltrano", "UNIÃO", config.ID_SEM_PARTIDO),
    ])
    deputados, historico, info = tratar_deputados(bruto, _partidos())

    assert len(deputados) == 2 and deputados["id"].is_unique
    fulano = deputados.set_index("id").loc[1]
    assert fulano["sigla_partido_atual"] == "PP"
    assert fulano["nome"] == "Fulano de Tal"           # nome da linha do partido atual
    beltrano = deputados.set_index("id").loc[2]
    assert bool(beltrano["sem_partido"]) and pd.isna(beltrano["sigla_partido_atual"])

    assert len(historico) == 4                          # 2 partidos × 2 deputados
    assert historico.groupby("id_deputado")["partido_atual"].sum().tolist() == [1, 1]
    assert info["duplicados_removidos"] == 1

    # chave_partido: nunca vazia e única por deputado (vira a chave primária)
    assert historico["chave_partido"].notna().all()
    assert not historico.duplicated(["id_deputado", "chave_partido"]).any()
    assert sorted(historico.loc[historico["id_deputado"] == 2, "chave_partido"]) == \
        ["SEM_PARTIDO", "UNIÃO"]


def test_tratar_proposicoes_marca_origem_e_nao_duplica():
    base = {"uri": "u", "siglaTipo": "PL", "codTipo": 139, "numero": 1, "ano": 2026,
            "ementa": " Altera  a Lei ", "dataApresentacao": "2026-06-01T10:00"}
    bruto = pd.DataFrame([{"id": 10, **base}])
    referenciadas = pd.DataFrame([{"id": 10, **base}, {"id": 20, **base, "siglaTipo": "REQ"}])
    df, _ = tratar_proposicoes(bruto, referenciadas)

    assert df["id"].tolist() == [10, 20]
    assert df["origem"].tolist() == ["filtro_data_apresentacao", "referencia_votacao"]
    assert df["ementa"].iloc[0] == "Altera a Lei"
    assert "data_apresentacao" in df.columns and "uri" not in df.columns


def test_tratar_votos_remove_repetido_e_voto_sem_votacao():
    voto = {"tipoVoto": "Não", "dataRegistroVoto": "2026-11-25T17:35:27", "deputado_id": 1,
            "deputado_uri": "u", "deputado_nome": "Fulano", "deputado_siglaPartido": "PODE",
            "deputado_uriPartido": f"{URL}/partidos/36896", "deputado_siglaUf": "RJ",
            "deputado_idLegislatura": 57, "deputado_urlFoto": "f", "deputado_email": None}
    bruto = pd.DataFrame([{"idVotacao": "A", **voto}, {"idVotacao": "A", **voto},
                          {"idVotacao": "X", **voto}])
    df, info = tratar_votos(bruto, ids_votacoes=["A"], ids_deputados=[1])

    assert len(df) == 1
    assert info == {"duplicados_removidos": 1, "votos_sem_votacao_removidos": 1}
    assert df["deputado_sigla_partido"].iloc[0] == "PODE"   # partido no momento do voto
    assert df["tipo_voto_padronizado"].iloc[0] == "nao"
    assert df["deputado_id_partido"].iloc[0] == 36896
    assert not df["tipo_voto_indisponivel"].iloc[0]


def test_tratar_votos_marca_tipo_voto_indisponivel():
    voto = {"dataRegistroVoto": "2026-09-02T12:03:39", "deputado_uri": "u",
            "deputado_nome": "Fulano", "deputado_siglaPartido": "PL",
            "deputado_uriPartido": f"{URL}/partidos/37906", "deputado_siglaUf": "DF",
            "deputado_idLegislatura": 57, "deputado_urlFoto": "f", "deputado_email": None}
    bruto = pd.DataFrame([
        {"idVotacao": "A", "deputado_id": 1, "tipoVoto": None, **voto},   # API mandou null
        {"idVotacao": "A", "deputado_id": 2, "tipoVoto": "  ", **voto},   # vazio vira nulo
        {"idVotacao": "A", "deputado_id": 3, "tipoVoto": "Sim", **voto},
    ])
    df, _ = tratar_votos(bruto, ids_votacoes=["A"], ids_deputados=[1, 2, 3])

    assert len(df) == 3                                   # as linhas são mantidas
    assert df["tipo_voto_indisponivel"].tolist() == [True, True, False]
