import pytest

from src.posicao_partidos import (FATOR_PONDERADA, NOTAS, ROTULO_FORA, SEM_DADOS, comportamento,
                                  grupo, grupo_da_nota)


@pytest.mark.parametrize("sigla,esperado", [
    ("PT", "Esquerda"), ("PSOL", "Esquerda"), ("PCdoB", "Esquerda"),
    ("PSB", "Centro-esquerda"), ("PDT", "Centro-esquerda"), ("PV", "Centro-esquerda"),
    ("MDB", "Centro-direita"), ("PSDB", "Centro-direita"), ("PSD", "Centro-direita"),
    ("PL", "Direita"), ("UNIÃO", "Direita"), ("PP", "Direita"), ("PRD", "Direita"),
    ("MISSÃO", ROTULO_FORA), ("XYZ", ROTULO_FORA),
])
def test_grupos(sigla, esperado):
    assert grupo(sigla) == esperado


def test_faixas_do_artigo_nas_bordas():
    assert grupo_da_nota(3.00) == "Esquerda" and grupo_da_nota(3.01) == "Centro-esquerda"
    assert grupo_da_nota(4.49) == "Centro-esquerda" and grupo_da_nota(4.5) == "Centro"
    assert grupo_da_nota(5.5) == "Centro" and grupo_da_nota(5.51) == "Centro-direita"
    assert grupo_da_nota(7.00) == "Centro-direita" and grupo_da_nota(7.01) == "Direita"
    assert grupo_da_nota(None) == ROTULO_FORA


def test_centro_puro_vazio():
    # o achado do próprio artigo: nenhum partido entre 4,5 e 5,5
    assert not [s for s, n in NOTAS.items() if grupo_da_nota(n) == "Centro"]


@pytest.mark.parametrize("sigla,ponderada", [("PSD", 7.151), ("REPUBLICANOS", 8.584),
                                             ("UNIÃO", 8.749), ("PT", 2.761), ("PL", 9.068)])
def test_ponderada_do_artigo_e_a_nota_de_2022_vezes_um_fator_fixo(sigla, ponderada):
    # documenta por que usamos a nota de 2022: a ponderada publicada é 2022 x 1,0304
    assert NOTAS[sigla] * FATOR_PONDERADA == pytest.approx(ponderada, abs=0.005)


def test_prd_e_a_media_de_ptb_e_patriota():
    assert NOTAS["PRD"] == round((NOTAS["PTB"] + NOTAS["PATRIOTA"]) / 2, 2) == 8.16


@pytest.mark.parametrize("pct,votos,esperado", [
    (98.0, 500, "Base do governo"), (85.0, 500, "Base do governo"),
    (84.9, 500, "Independente"), (40.0, 500, "Independente"),
    (39.9, 500, "Oposição"), (17.0, 500, "Oposição"),
    (90.0, 49, SEM_DADOS), (None, 500, SEM_DADOS),
])
def test_comportamento(pct, votos, esperado):
    assert comportamento(pct, votos) == esperado
