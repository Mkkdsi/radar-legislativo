from datetime import date

import pytest

from src.despesas_deputados import (conferencia, consultas_por_ano, ids_deputados, meses_fechados,
                                    tratar_despesas, valor_liquido_corrigido)


def _despesa(ano=2026, mes=1, doc=120.61, liq=-120.61, glosa=0.0, cnpj="37063328001058", num="1"):
    return {"ano": ano, "mes": mes, "tipoDespesa": " COMBUSTÍVEIS E LUBRIFICANTES. ",
            "codDocumento": "8037736", "tipoDocumento": "DANFE/DACTE", "codTipoDocumento": 4,
            "dataDocumento": "2026-01-02T13:58:55", "numDocumento": num, "valorDocumento": doc,
            "urlDocumento": "http://www.camara.leg.br/x", "nomeFornecedor": "POSTO X",
            "cnpjCpfFornecedor": cnpj, "valorLiquido": liq, "valorGlosa": glosa,
            "numRessarcimento": "", "codLote": 1, "parcela": 0}


DEPUTADOS = [{"id": 10, "nome": "Dep A", "siglaUf": "SP", "siglaPartido": "PT"},
             {"id": 10, "nome": "Dep A", "siglaUf": "SP", "siglaPartido": "PSB"},  # trocou de partido
             {"id": 11, "nome": "Dep B", "siglaUf": "RJ", "siglaPartido": "PL"}]


def test_doze_meses_fechados_antes_do_mes_atual():
    m = meses_fechados(12, hoje=date(2026, 12, 8))
    assert m[0] == (2025, 12) and m[-1] == (2026, 11) and len(m) == 12


def test_uma_consulta_por_ano_com_os_meses():
    c = consultas_por_ano(meses_fechados(12, hoje=date(2026, 12, 8)))
    assert c == [{"ano": 2025, "mes": [12]}, {"ano": 2026, "mes": list(range(1, 12))}]


def test_ids_unicos_mesmo_com_varios_partidos():
    assert ids_deputados(DEPUTADOS) == [10, 11]


@pytest.mark.parametrize("doc,liq,esperado", [
    (120.61, -120.61, 120.61),   # sinal trocado pela API: corrige
    (185.81, -175.81, 175.81),   # com glosa de 10
    (50.0, 50.0, 50.0),          # já positivo: mantém
    (-80.0, -80.0, -80.0),       # estorno de verdade (documento negativo): continua negativo
    (10.0, None, None),
])
def test_valor_liquido_corrigido(doc, liq, esperado):
    assert valor_liquido_corrigido(doc, liq) == esperado


def test_tratar_despesas():
    linhas = [{"idDeputado": 10, "ano": 2026, "dados": [
                  _despesa(), _despesa(),                                   # 2 idênticas: as duas ficam
                  _despesa(mes=12),                                         # fora do período
                  _despesa(doc=185.81, liq=-175.81, glosa=10, num="2"),
                  _despesa(doc=300, liq=-300, cnpj="123.456.789-01", num="3")]},  # CPF
              {"idDeputado": 11, "ano": 2026, "dados": [], "erro_http": 404}]
    df = tratar_despesas(linhas, DEPUTADOS, meses_fechados(12, hoje=date(2026, 12, 8))[:3])
    assert len(df) == 4 and df["id_despesa"].is_unique
    assert set(df["nome_deputado"]) == {"Dep A"} and set(df["ano_mes"]) == {"2026-01"}
    assert df["tipo_despesa"].iloc[0] == "COMBUSTÍVEIS E LUBRIFICANTES."
    assert df["valor_liquido"].tolist() == [120.61, 120.61, 175.81, 300.0]
    assert df["sinal_corrigido"].all()
    cpf = df[df["fornecedor_pessoa_fisica"]]
    assert len(cpf) == 1 and cpf["cnpj_fornecedor"].isna().all()           # CPF não vai para a tabela
    assert df.loc[~df["fornecedor_pessoa_fisica"], "cnpj_fornecedor"].iloc[0] == "37063328001058"
    c = conferencia(df)
    assert c["despesas"] == 4 and c["total_reembolsado"] == 717.03
    assert c["pct_liquido_igual_doc_menos_glosa"] == 100.0


def test_id_estavel_entre_execucoes():
    linhas = [{"idDeputado": 10, "ano": 2026, "dados": [_despesa(), _despesa(num="9")]}]
    meses = [(2026, 1)]
    assert tratar_despesas(linhas, DEPUTADOS, meses)["id_despesa"].tolist() == \
        tratar_despesas(linhas, DEPUTADOS, meses)["id_despesa"].tolist()


def test_rotina_revisita_os_ultimos_meses_incluindo_o_atual():
    from src.despesas_deputados import meses_recentes
    assert meses_recentes(3, hoje=date(2026, 12, 8)) == [(2026, 10), (2026, 11), (2026, 12)]
    assert meses_recentes(3, hoje=date(2027, 1, 5)) == [(2026, 11), (2026, 12), (2027, 1)]


def test_partes_para_o_storage(tmp_path):
    import json
    from src.despesas_deputados import partes_para_storage
    linhas = [{"idDeputado": i, "ano": 2026, "dados": [_despesa()]} for i in range(5)]
    arquivos = partes_para_storage(linhas, tmp_path, por_parte=2)
    assert [a.name for a in arquivos] == ["despesas_parte_01.json", "despesas_parte_02.json",
                                          "despesas_parte_03.json"]
    juntas = [l for a in arquivos for l in json.loads(a.read_text(encoding="utf-8"))]
    assert sorted(l["idDeputado"] for l in juntas) == list(range(5))
