import json
from datetime import date
from decimal import Decimal

import pytest

from src.dashboard import (MARCADOR, TEMPLATE, blocos, consultas, consultas_historico, dados_ia,
                           dados_quem_decide, fabrica_bloco, grupos_divididos,
                           indicador_pauta, ordem_blocos, perfil_partidos,
                           indicador_transparencia, juntar_votos_partido, lado_vencedor_partidos,
                           montar_html, para_json, pct, resumo_revisao)


def test_para_json_converte_decimal_e_data():
    j = para_json({"a": Decimal("99.6"), "b": Decimal("12"), "c": date(2026, 12, 4), "d": "Saúde"})
    assert json.loads(j) == {"a": 99.6, "b": 12, "c": "2026-12-04", "d": "Saúde"}
    assert "Saúde" in j  # sem \\u escapes: o arquivo fica legível


def test_para_json_nao_fecha_a_tag_script():
    j = para_json({"x": "</script><script>alert(1)</script>"})
    assert "</script>" not in j
    assert json.loads(j)["x"] == "</script><script>alert(1)</script>"


def test_juntar_votos_partido_ordena_por_tamanho():
    nominais = [{"id_votacao": "A"}, {"id_votacao": "B"}]
    por_partido = [
        {"id_votacao": "A", "sigla": "PSOL", "sim": 5, "nao": 0, "abstencao": 0, "obstrucao": 0},
        {"id_votacao": "A", "sigla": "PL", "sim": 80, "nao": 3, "abstencao": 1, "obstrucao": 0},
        {"id_votacao": "X", "sigla": "PT", "sim": 1, "nao": 0, "abstencao": 0, "obstrucao": 0},
    ]
    r = juntar_votos_partido(nominais, por_partido)
    assert [p["sigla"] for p in r[0]["partidos"]] == ["PL", "PSOL"]
    assert r[1]["partidos"] == []  # votação sem votos por partido continua na lista


def test_pct():
    assert pct(1, 3) == 33.3
    assert pct(1, 0) is None


def test_resumo_revisao():
    assert resumo_revisao(None) is None
    assert resumo_revisao({"revisadas": 0}) is None
    r = resumo_revisao({"revisadas": 60, "certo": 57, "parcial": 3, "errado": 0})
    assert r["acerto_estrito"] == 95.0 and r["acerto_amplo"] == 100.0


def test_dados_ia():
    resumo = {"por_confianca": {"alta": 9, "media": 1, "baixa": 0},
              "ampla": {"sim": 9, "comparadas": 10}, "estrita": {"sim": 7, "comparadas": 10}}
    d = dados_ia(resumo, (3, 5, 1000, 200, Decimal("1.519")), {"ia": 10, "heranca": 2}, None)
    assert d["classificadas"] == 12
    assert d["concordancia_ampla"] == 90.0 and d["concordancia_estrita"] == 70.0
    assert d["tokens"] == 1200 and d["chamadas"] == 5
    assert d["custo_pago_usd"] == 1.52 and d["custo_real_usd"] == 0


def test_montar_html_troca_o_marcador():
    html = montar_html({"a": 1}, f"<script>const D = {MARCADOR};</script>")
    assert html == '<script>const D = {"a":1};</script>'


@pytest.mark.parametrize("template", ["sem marcador", MARCADOR * 2])
def test_montar_html_exige_um_marcador(template):
    with pytest.raises(ValueError):
        montar_html({}, template)


def test_template_real_tem_o_marcador_uma_vez():
    assert TEMPLATE.read_text(encoding="utf-8").count(MARCADOR) == 1


def test_consultas_usam_o_schema_informado():
    for nome, sql in consultas("gold_teste").items():
        assert "gold_teste." in sql, nome
        assert " gold." not in sql, nome


def _pauta(tema, apresentadas, votadas, plenario=0, ambos=0):
    return {"tema": tema, "apresentadas": apresentadas, "votadas": votadas,
            "no_plenario": plenario, "apresentadas_e_votadas": ambos}


def test_indicador_pauta_fatias_e_manchete():
    linhas = [_pauta("Homenagens", 40, 110, ambos=2), _pauta("Economia", 100, 50, ambos=1),
              _pauta("Saúde", 860, 840), _pauta("Pequeno", 10, 0)]
    r = indicador_pauta(linhas, minimo=30)
    assert r["total_apresentadas"] == 1010 and r["total_votadas"] == 1000
    assert r["apresentadas_e_votadas"] == 3
    h = next(t for t in r["temas"] if t["tema"] == "Homenagens")
    assert (h["pct_apresentadas"], h["pct_votadas"]) == (4.0, 11.0)
    # ordem: do tema que mais ganha espaço na votação ao que mais perde
    assert [t["tema"] for t in r["temas"]] == ["Homenagens", "Saúde", "Economia", "Pequeno"]
    assert r["mais"]["tema"] == "Homenagens" and r["menos"]["tema"] == "Economia"


def test_indicador_pauta_ignora_temas_pequenos_na_manchete():
    r = indicador_pauta([_pauta("Raro", 2, 50), _pauta("A", 100, 50), _pauta("B", 100, 20)], minimo=50)
    assert r["temas"][0]["tema"] == "Raro"   # aparece no gráfico...
    assert r["mais"]["tema"] == "A"           # ...mas não vira manchete
    assert r["menos"]["tema"] == "B"


def test_indicador_pauta_vazio():
    r = indicador_pauta([])
    assert r["mais"] is None and r["menos"] is None and r["temas"] == []


def test_indicador_transparencia():
    t = indicador_transparencia({"votacoes": 4706, "nominais": 62, "plenario": 866,
                                 "plenario_nominais": 45, "aprovadas_simbolicas": 4552,
                                 "proposicoes_votadas": 3919, "proposicoes_com_nominal": 42})
    assert t["pct_nominais"] == 1.3
    assert t["pct_aprovadas_simbolicas"] == 96.7
    assert t["pct_plenario_nominais"] == 5.2
    assert t["pct_proposicoes_com_nominal"] == 1.1


def _nominal(aprovada, **partidos):
    return {"aprovada": aprovada, "partidos": [
        {"sigla": s, "sim": sim, "nao": nao, "abstencao": 0, "obstrucao": 0}
        for s, (sim, nao) in partidos.items()]}


def test_lado_vencedor_partidos():
    nominais = [_nominal(True, PT=(10, 0), PL=(0, 10)),
                _nominal(False, PT=(10, 0), PL=(0, 10)),
                _nominal(True, PT=(5, 5), PL=(1, 1)),     # empate e poucos votos: não contam
                _nominal(None, PT=(10, 0), PL=(0, 10))]   # sem resultado: não conta
    r = {x["sigla"]: x for x in lado_vencedor_partidos(nominais, minimo=1)}
    assert r["PT"]["votacoes"] == 2 and r["PT"]["pct"] == 50.0
    assert r["PL"]["pct"] == 50.0 and r["PL"]["grupo"] == "Direita"
    assert lado_vencedor_partidos(nominais, minimo=3) == []


def test_blocos_soma_os_partidos_do_grupo():
    nominais = [_nominal(True, PT=(10, 0), PSOL=(5, 0), MDB=(6, 2), PL=(1, 20)),
                _nominal(True, PT=(10, 0), PSOL=(0, 5), MDB=(8, 0), PL=(2, 18))]
    deps = [{"sigla": "PT", "deputados": 10}, {"sigla": "PSOL", "deputados": 5},
            {"sigla": "MDB", "deputados": 8}, {"sigla": "PL", "deputados": 20},
            {"sigla": "MISSÃO", "deputados": 1}]
    b = {x["grupo"]: x for x in blocos(nominais, deps)}
    assert b["Esquerda"]["deputados"] == 15 and b["Esquerda"]["partidos"] == ["PT", "PSOL"]
    assert b["Esquerda"]["pct_lado_vencedor"] == 100.0
    assert b["Esquerda"]["uniao"] == round(100 * (15 / 15 + 10 / 15) / 2, 1)
    assert b["Centro-direita"]["partidos"] == ["MDB"]
    assert b["Direita"]["pct_lado_vencedor"] == 0.0
    assert b["Fora da pesquisa"]["deputados"] == 1 and b["Fora da pesquisa"]["votacoes"] == 0
    assert list(b) == ["Esquerda", "Centro-direita", "Direita", "Fora da pesquisa"]  # ordem
    assert sum(x["pct_deputados"] for x in b.values()) == pytest.approx(100, abs=0.2)


def _gov(**pcts):
    return [{"sigla": s, "votos": 1000, "seguiu": round(10 * p)} for s, p in pcts.items()]


def test_perfil_e_divisao_pelo_comportamento():
    perfis = perfil_partidos(_gov(PT=98, PSB=91, MDB=71, UNIÃO=63, PL=30, NOVO=17))
    assert perfis["PT"]["comportamento"] == "Base do governo"
    assert perfis["UNIÃO"]["comportamento"] == "Independente"
    assert perfis["PL"]["comportamento"] == "Oposição" and perfis["PL"]["grupo"] == "Direita"
    assert perfis["UNIÃO"]["federacao"] == "União Progressista"
    assert perfis["DC"]["comportamento"] == "Dados insuficientes"   # sem votos medidos
    assert perfis["MISSÃO"]["fora_da_pesquisa"]
    # só a direita tem partidos com comportamentos diferentes: só ela é dividida
    divididos = grupos_divididos(perfis, {"PT", "PSB", "MDB", "UNIÃO", "PL", "NOVO"})
    assert divididos == {"Direita"}
    bloco_de = fabrica_bloco(perfis, divididos)
    assert bloco_de("PL") == "Direita · oposição" and bloco_de("UNIÃO") == "Direita · independente"
    assert bloco_de("MDB") == "Centro-direita" and bloco_de("PT") == "Esquerda"


def test_ordem_dos_blocos():
    assert ordem_blocos(["Direita · oposição", "Esquerda", "Direita · independente",
                         "Fora da pesquisa", "Centro-esquerda"]) == [
        "Esquerda", "Centro-esquerda", "Direita · independente", "Direita · oposição",
        "Fora da pesquisa"]


def test_quem_decide_prefere_o_historico():
    v180 = [{**_nominal(True, PT=(10, 0)), "data": date(2026, 6, 2)}]
    hist = [_nominal(True, PT=(10, 0), UNIÃO=(9, 1), PL=(0, 10)), _nominal(None, PT=(5, 0))]
    deps = [{"sigla": "PT", "deputados": 10}, {"sigla": "UNIÃO", "deputados": 9},
            {"sigla": "PL", "deputados": 20}]
    periodo = {"inicio": date(2024, 12, 9), "fim": date(2026, 12, 4)}
    r = dados_quem_decide(v180, deps, (periodo, hist, _gov(PT=98, UNIÃO=63, PL=30), 458))
    assert r["base"]["fonte"] == "historico" and r["base"]["nominais"] == 2
    assert r["base"]["com_resultado"] == 1 and r["base"]["votacoes_orientadas"] == 458
    assert {b["grupo"] for b in r["blocos"]} == {"Esquerda", "Direita · independente",
                                                 "Direita · oposição"}
    pl = next(x for x in r["partidos"] if x["sigla"] == "PL")
    assert pl["bloco"] == "Direita · oposição" and pl["governismo"] == 30.0
    sem = dados_quem_decide(v180, deps, None)  # sem histórico: usa os 180 dias, sem divisão
    assert sem["base"]["fonte"] == "180d" and sem["base"]["inicio"] == date(2026, 6, 2)
    assert {b["grupo"] for b in sem["blocos"]} == {"Esquerda", "Direita"}


def test_consultas_historico_usam_o_schema_informado():
    for nome, sql in consultas_historico("historico_teste").items():
        assert "historico_teste." in sql, nome


# ---------------------------------------------------------------- cota parlamentar
def test_nome_categoria():
    from src.dashboard import nome_categoria
    assert nome_categoria("PASSAGEM AÉREA - SIGEPA") == nome_categoria("PASSAGEM AÉREA - RPA") == "Passagens aéreas"
    assert nome_categoria("ASSINATURA DE PUBLICAÇÕES") == "Assinatura de publicações"


def test_perfil_cota_compara_com_a_mediana_do_estado():
    from src.dashboard import perfil_cota
    deps = [{"id_deputado": 1, "nome": "A", "uf": "SP", "meses": 24, "total": 24 * 40000},
            {"id_deputado": 2, "nome": "B", "uf": "SP", "meses": 24, "total": 24 * 50000},
            {"id_deputado": 3, "nome": "C", "uf": "SP", "meses": 12, "total": 12 * 30000},
            {"id_deputado": 4, "nome": "D", "uf": "SP", "meses": 2, "total": 2 * 90000},   # suplente
            {"id_deputado": 5, "nome": "E", "uf": "RR", "meses": 24, "total": 24 * 50000}]
    lista, estados = perfil_cota(deps, minimo=6)
    por = {d["nome"]: d for d in lista}
    assert estados[0] == {"uf": "RR", "mediana": 50000, "deputados": 1}
    assert {"uf": "SP", "mediana": 40000, "deputados": 3} in estados        # D fora da mediana
    assert por["B"]["dif_uf"] == 25.0 and por["C"]["dif_uf"] == -25.0
    assert por["D"]["mensal"] == 90000 and not por["D"]["comparavel"] and por["D"]["dif_uf"] is None


def test_dados_cota_junta_categorias_e_fornecedores():
    from src.dashboard import dados_cota
    mensal = [{"ano_mes": "2026-01", "valor": 300, "deputados": 1}]
    deps = [{"id_deputado": 1, "nome": "A", "uf": "SP", "meses": 6, "total": 300}]
    cats = [{"id_deputado": 1, "tipo_despesa": "PASSAGEM AÉREA - SIGEPA", "valor": 100},
            {"id_deputado": 1, "tipo_despesa": "PASSAGEM AÉREA - RPA", "valor": 50},
            {"id_deputado": 1, "tipo_despesa": "TELEFONIA", "valor": 150}]
    forn = [{"id_deputado": 1, "nome": "X", "valor": 10}, {"id_deputado": 1, "nome": "Y", "valor": 90}]
    c = dados_cota(mensal, deps, cats, forn)
    assert c["total"] == 300 and {x["categoria"] for x in c["categorias"]} == {"Passagens aéreas", "Telefonia"}
    assert c["deputados"][0]["fornecedores"][0]["nome"] == "Y"
    assert sorted(c["deputados"][0]["categorias"]) == [["Passagens aéreas", 150], ["Telefonia", 150]]


def test_custo_tokens():
    from src.dashboard import custo_tokens
    # 1 mi de entrada (US$ 0,30) + 0,4 mi de saída (US$ 1,00) = US$ 1,30 para 1.000 proposições
    c = custo_tokens(50, 1_000_000, 400_000, Decimal("1.30"), 1000, classificaveis=7300, dias_janela=730)
    assert c["custo_entrada_usd"] == 0.3 and c["custo_saida_usd"] == 1.0
    assert c["custo_por_mil_usd"] == 1.3 and c["tokens_por_proposicao"] == 1400
    assert c["proposicoes_por_mes"] == 304  # 7.300 em 730 dias ≈ 10 por dia
    assert c["custo_mes_usd"] == round(7300 / (730 / 30.44) * 0.0013, 2)
    assert c["chamadas"] == 50


def test_custo_tokens_sem_classificacoes():
    from src.dashboard import custo_tokens
    c = custo_tokens(0, 0, 0, 0, 0)
    assert c["custo_por_mil_usd"] is None and c["custo_mes_usd"] is None
    assert c["tokens_por_proposicao"] is None


# ---------------------------------------------------------------- filtro por ano civil
def test_anos_do_periodo_so_anos_com_dados_desde_janeiro():
    from src.dashboard import anos_do_periodo
    assert anos_do_periodo(date(2024, 12, 9), date(2026, 12, 9)) == [2025, 2026]
    assert anos_do_periodo("2025-01-20", "2025-06-30") == [2025]
    assert anos_do_periodo(date(2025, 3, 1), date(2025, 12, 1)) == []
    assert anos_do_periodo(None, None) == []


def test_consultas_com_ano_filtram_todas_as_tabelas_fato():
    from src.dashboard import filtro_ano
    assert filtro_ano("gold", None) == ""
    sem_ano, com_ano = consultas("gold_teste"), consultas("gold_teste", 2025)
    assert "ano = 2025" not in " ".join(sem_ano.values())
    for nome, sql in com_ano.items():
        assert "gold_teste." in sql and " gold." not in sql, nome
        if nome != "linhas":  # contagem das tabelas: não depende do período
            assert "ano = 2025" in sql or "= 2025" in sql, nome
    assert "extract(year FROM pr.data_apresentacao) = 2025" in com_ano["pauta"]


def test_consultas_historico_e_despesas_com_ano():
    from src.dashboard import consultas_despesas
    h = consultas_historico("historico_teste", 2026)
    for nome, sql in h.items():
        assert "historico_teste." in sql and "2026" in sql, nome
    assert "2026" not in " ".join(consultas_historico("historico_teste").values())
    d = consultas_despesas("historico_teste", 2025)
    for nome, sql in d.items():
        assert "LIKE '2025-%'" in sql and "ano_mes < to_char(current_date" in sql, nome


def test_resumo_comparacao():
    from src.dashboard import resumo_comparacao
    p = {"transparencia": {"votacoes": 200, "pct_nominais": 4.0},
         "meses": [{"aprovadas": 150}, {"aprovadas": 40}],
         "quem_decide": {"base": {"nominais": 30},
                         "blocos": [{"grupo": "Esquerda", "votacoes": 30, "pct_lado_vencedor": 80.0},
                                    {"grupo": "Fora da pesquisa", "votacoes": 0, "pct_lado_vencedor": None}],
                         "partidos": [{"sigla": "PT", "governismo": 98.0, "votos_governismo": 900},
                                      {"sigla": "NOVO", "governismo": 15.0, "votos_governismo": 10},
                                      {"sigla": "X", "governismo": None, "votos_governismo": 0}]},
         "cota": {"total": 300.0, "mensal": [{}, {}, {}]},
         "pauta": {"temas": [{"tema": "Saúde", "votadas": 5}, {"tema": "Economia", "votadas": 9}]}}
    r = resumo_comparacao(p)
    assert r["votacoes"] == 200 and r["pct_aprovadas"] == 95.0 and r["nominais_plenario"] == 30
    assert r["blocos"] == {"Esquerda": 80.0}
    assert r["governismo"] == {"PT": 98.0}  # NOVO com menos de 50 votos fica de fora
    assert r["cota_mensal"] == 100.0 and r["cota_meses"] == 3
    assert r["mais_votado"] == "Economia"
    p["cota"] = None
    assert resumo_comparacao(p)["cota_mensal"] is None


def test_template_escolhe_o_periodo_pelo_endereco():
    t = TEMPLATE.read_text(encoding="utf-8")
    assert "TODOS.periodos[PERIODO]" in t and 'id="anos"' in t and 'id="comp-card"' in t
