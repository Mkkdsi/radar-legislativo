from datetime import date

import pandas as pd

from src.historico_plenario import (ID_PLENARIO, ler_progresso, params_votacoes_plenario,
                                    periodo, tratar, tratar_orientacoes)
from src.utils import acrescentar_linha_jsonl

API = "https://dadosabertos.camara.leg.br/api/v2"


def _votacao(id_, aprovacao):
    return {"id": id_, "uri": f"{API}/votacoes/{id_}", "data": "2025-05-05",
            "dataHoraRegistro": "2025-05-05T21:10:41", "siglaOrgao": "PLEN",
            "uriOrgao": f"{API}/orgaos/180", "uriEvento": f"{API}/eventos/7",
            "proposicaoObjeto": None, "uriProposicaoObjeto": f"{API}/proposicoes/99",
            "descricao": "Aprovado o projeto.", "aprovacao": aprovacao}


def _voto(id_dep, partido, tipo):
    return {"dataRegistroVoto": "2025-05-05T21:00:00", "tipoVoto": tipo,
            "deputado_": {"id": id_dep, "uri": f"{API}/deputados/{id_dep}", "nome": f"Dep {id_dep}",
                          "siglaPartido": partido, "uriPartido": f"{API}/partidos/1",
                          "siglaUf": "SP", "idLegislatura": 57, "urlFoto": None, "email": None}}


def test_periodo_de_dois_anos():
    assert periodo(730, hoje=date(2026, 12, 8)) == (date(2024, 12, 9), date(2026, 12, 8))


def test_filtra_so_o_plenario():
    p = params_votacoes_plenario(date(2025, 1, 1), date(2025, 1, 30))
    assert p["idOrgao"] == ID_PLENARIO == 180
    # dataFim com 1 dia a mais: a API quase não inclui o próprio dataFim
    assert p["dataInicio"] == "2025-01-01" and p["dataFim"] == "2025-01-31"


def test_progresso_vira_tabelas_tratadas(tmp_path):
    acrescentar_linha_jsonl({"janela": "x", "registros": [_votacao("1-1", 1), _votacao("2-1", 0),
                                                           _votacao("3-1", None)]},
                            tmp_path / "votacoes.jsonl")
    for linha in [{"idVotacao": "1-1", "dados": [_voto(10, "PT", "Sim"), _voto(11, "PL", "Não")]},
                  {"idVotacao": "2-1", "dados": []},                    # simbólica
                  {"idVotacao": "3-1", "dados": [], "erro_http": 404}]:  # votos indisponíveis
        acrescentar_linha_jsonl(linha, tmp_path / "votos.jsonl")

    tabelas = tratar(*ler_progresso(tmp_path))
    v = tabelas["votacoes_plenario"].set_index("id")
    assert bool(v.loc["1-1", "nominal"]) and not bool(v.loc["2-1", "nominal"])
    assert bool(v.loc["3-1", "votos_indisponiveis"])
    assert bool(v.loc["1-1", "aprovacao"]) and not bool(v.loc["2-1", "aprovacao"])
    assert "proposicao_na_base" not in v.columns          # marcação dos 180 dias: fora
    votos = tabelas["votos_plenario"]
    assert sorted(votos["tipo_voto_padronizado"]) == ["nao", "sim"]
    assert set(votos["deputado_sigla_partido"]) == {"PT", "PL"}
    assert "deputado_na_tabela_deputados" not in votos.columns


def test_tratar_orientacoes():
    linhas = [{"idVotacao": "1-1", "dados": [
                  {"siglaPartidoBloco": "Governo", "orientacaoVoto": "Sim", "codTipoLideranca": "B"},
                  {"siglaPartidoBloco": "PL", "orientacaoVoto": "Não", "codTipoLideranca": "P"},
                  {"siglaPartidoBloco": "PRD", "orientacaoVoto": "", "codTipoLideranca": "P"},
                  {"siglaPartidoBloco": "Fdr PSOL-REDE", "orientacaoVoto": "Obstrução",
                   "codTipoLideranca": "B"}]},
              {"idVotacao": "2-1", "dados": [], "erro_http": 404}]
    df = tratar_orientacoes(linhas).set_index("sigla_orientacao")
    assert df.loc["Governo", "orientacao"] == "sim" and df.loc["PL", "orientacao"] == "nao"
    assert pd.isna(df.loc["PRD", "orientacao"])                # sem orientação: fica vazio
    assert df.loc["Fdr PSOL-REDE", "orientacao"] == "obstrucao"
    assert set(df["id_votacao"]) == {"1-1"}


def test_votacoes_pedem_um_dia_a_mais_no_fim():
    from src.extracao import params_votacoes
    p = params_votacoes(date(2025, 4, 8), date(2025, 5, 7))
    assert p["dataInicio"] == "2025-04-08" and p["dataFim"] == "2025-05-08"
