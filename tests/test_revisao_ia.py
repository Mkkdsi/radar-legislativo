import pytest

from src.revisao_ia import (alocar_por_tipo, apurar, gravar_csv, ler_csv, linha_csv,
                            normalizar_veredito, revisao_comecada, sortear, texto_relatorio)


def _linhas(contagens):
    linhas, i = [], 0
    for tipo, n in contagens.items():
        for _ in range(n):
            i += 1
            linhas.append({"id_proposicao": i, "sigla_tipo": tipo, "numero": i, "ano": 2026,
                           "ementa": f"Ementa  {i}\n", "tema_principal": "saude",
                           "temas_secundarios": ["tributacao"], "resumo": "r",
                           "temas_oficiais": None})
    return linhas


def test_alocacao_proporcional_soma_o_total():
    a = alocar_por_tipo({"PL": 4412, "REQ": 758, "SLD": 172, "PLP": 173, "MPV": 56, "PEC": 16}, 60)
    assert sum(a.values()) == 60
    assert a["PL"] > a["REQ"] > a["SLD"]


def test_alocacao_garante_um_por_tipo():
    a = alocar_por_tipo({"PL": 1000, "PEC": 1}, 10)
    assert a == {"PL": 9, "PEC": 1}


def test_alocacao_nao_passa_do_disponivel():
    assert alocar_por_tipo({"PL": 3}, 60) == {"PL": 3}


def test_alocacao_vazia():
    assert alocar_por_tipo({}, 60) == {}
    assert alocar_por_tipo({"PL": 0}, 60) == {}


def test_alocacao_mais_tipos_que_vagas():
    assert alocar_por_tipo({"A": 5, "B": 5, "C": 5}, 2) == {"A": 1, "B": 1, "C": 1}


def test_sorteio_reproduzivel_e_sem_repeticao():
    linhas = _linhas({"PL": 300, "REQ": 50, "PEC": 2})
    a = sortear(linhas, 30)
    b = sortear(list(reversed(linhas)), 30)  # a ordem de leitura não muda o resultado
    assert [l["id_proposicao"] for l in a] == [l["id_proposicao"] for l in b]
    assert len({l["id_proposicao"] for l in a}) == 30
    assert {l["sigla_tipo"] for l in a} == {"PL", "REQ", "PEC"}


def test_linha_csv_formata_para_leitura():
    l = linha_csv(1, _linhas({"PL": 1})[0])
    assert l["proposicao"] == "PL 1/2026"
    assert l["ementa"] == "Ementa 1"
    assert l["tema_ia"] == "Saúde"
    assert l["temas_secundarios_ia"] == "Tributação"
    assert l["link"].endswith("/1")
    assert l["veredito"] == ""


@pytest.mark.parametrize("valor,esperado", [(" Certo ", "certo"), ("ERRADO", "errado"),
                                            ("", None), (None, None)])
def test_normalizar_veredito(valor, esperado):
    assert normalizar_veredito(valor) == esperado


def test_normalizar_veredito_invalido():
    with pytest.raises(ValueError):
        normalizar_veredito("talvez")


def test_apurar_calcula_taxas_e_ignora_vazias():
    linhas = [{"tipo": "PL", "veredito": v, "proposicao": "PL 1/2026", "link": "x",
               "tema_ia": "Saúde", "comentario": ""}
              for v in ["certo", "certo", "parcial", "errado", ""]]
    r = apurar(linhas)
    assert (r["total"], r["revisadas"], r["certo"], r["parcial"], r["errado"]) == (5, 4, 2, 1, 1)
    assert r["acerto_estrito"] == 0.5
    assert r["acerto_amplo"] == 0.75
    assert len(r["erros"]) == 1
    texto = texto_relatorio(r, 5587)
    assert "50,0%" in texto and "75,0%" in texto and "5.587" in texto
    assert "faltam 1" in texto
    assert "uma pessoa leu cada ementa" in texto and "semente 42," in texto
    assert "**Quem revisou:** Claude" in texto_relatorio(r, 5587, revisor="Claude")


def test_apurar_sem_revisao():
    r = apurar([{"tipo": "PL", "veredito": ""}])
    assert r["acerto_estrito"] is None
    assert "—" in texto_relatorio(r, 10)


def test_csv_ida_e_volta_e_protecao(tmp_path):
    caminho = tmp_path / "amostra.csv"
    linhas = [linha_csv(i, l) for i, l in enumerate(_linhas({"PL": 2}), 1)]
    gravar_csv(linhas, caminho)
    assert not revisao_comecada(caminho)
    lidas = ler_csv(caminho)
    assert lidas[0]["tema_ia"] == "Saúde"
    lidas[0]["veredito"] = "certo"
    gravar_csv(lidas, caminho)
    assert revisao_comecada(caminho)
