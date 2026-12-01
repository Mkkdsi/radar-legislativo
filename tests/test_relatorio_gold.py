"""Testes do relatório da gold SEM banco: formatação e consultas."""
from datetime import date

from src import relatorio_gold as r


def test_numero_no_formato_brasileiro():
    assert r.numero(16180) == "16.180"
    assert r.numero(99.5) == "99,5"
    assert r.numero(1234.5) == "1.234,5"
    assert r.numero(96.0) == "96"
    assert r.numero(None) == "–"
    assert r.numero(True) == "sim"


def test_tabela_md_e_pivotar():
    linhas = [{"tema": "Saúde", "sigla": "PT", "pct": 81},
              {"tema": "Saúde", "sigla": "PL", "pct": 19},
              {"tema": "Tributação", "sigla": "PT", "pct": 51}]
    cruzada = r.pivotar(linhas, "tema", "sigla", "pct", ["PL", "PT"])
    assert cruzada == [{"tema": "Saúde", "PL": 19, "PT": 81},
                       {"tema": "Tributação", "PL": None, "PT": 51}]
    md = r.tabela_md(cruzada, [("tema", "Tema"), ("PL", "PL"), ("PT", "PT")])
    assert md.splitlines()[0] == "| Tema | PL | PT |"
    assert "| Tributação | – | 51 |" in md
    assert r.tabela_md([], [("a", "A")]) == "_(sem dados)_"
    assert "a/b" in r.tabela_md([{"a": "a|b"}], [("a", "A")])  # '|' quebraria a tabela


def test_consultas_usam_o_schema_informado():
    for sql in r.consultas("gold_x").values():
        assert "gold_x." in sql and " gold." not in sql and "silver" not in sql


def test_texto_relatorio_monta_com_dados_minimos():
    d = {"schema": "gold", "linhas": [{"tabela": "fato_voto", "linhas": 10}],
         "ligacao": [{"ligacao_proposicao": "api", "votacoes": 3, "nominais": 1},
                     {"ligacao_proposicao": "sem_proposicao_na_base", "votacoes": 1,
                      "nominais": 0}],
         "nominais_tema": [{"nominais": 1, "com_tema": 1}],
         "p1_votacao": [], "p2_partidos": [], "p2_deputados": [], "p3_meses": [],
         "p3_tipos": [], "p4": [], "p4_proposicoes": []}
    texto = r.texto_relatorio(d, hoje=date(2026, 12, 1))
    assert "Gerado em 01/12/2026" in texto
    assert "3 de 4" in texto  # votações ligadas
    for n in range(1, 5):
        assert f"## {n}." in texto
