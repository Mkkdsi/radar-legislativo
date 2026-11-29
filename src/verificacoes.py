"""
Verificações de qualidade de dados.

Funções pequenas que CONTAM problemas, sem alterar nada.
São usadas em dois momentos:
  - na Etapa 2 (analise_amostra.py), para descobrir os problemas na bronze;
  - na Etapa 3 (tratamento.py), para conferir que eles sumiram na silver.
"""
import re

import pandas as pd

# Caracteres "invisíveis" ou problemáticos:
#   \x00-\x1f e \x7f = caracteres de controle (quebra de linha, tab, etc.)
#   \xa0             = espaço "não separável" (parece espaço, mas não é)
#   ​-‍, ﻿ = caracteres de largura zero (invisíveis)
#   �           = "�", sinal de que algum acento se perdeu
PADRAO_CARACTERES_ESTRANHOS = re.compile(r"[\x00-\x1f\x7f\xa0​-‍﻿�]")

# "Mojibake": acento salvo numa codificação e lido em outra (ex.: "Ã§" no lugar de "ç").
PADRAO_MOJIBAKE = re.compile(r"Ã[\x80-\xbf§£¡©ª³µ­º]|Â[\xa0-\xbf]")

# Texto que é só um número inteiro ou decimal (ex.: "2026", "-3", "1.5")
PADRAO_NUMERO = re.compile(r"^-?\d+(\.\d+)?$")


def colunas_de_texto(df):
    """Colunas onde pelo menos um valor é texto (str)."""
    return [c for c in df.columns if df[c].map(lambda v: isinstance(v, str)).any()]


def _conta_texto(serie, condicao):
    """Conta quantos valores de texto da série satisfazem `condicao(texto)`."""
    return int(serie.map(lambda v: isinstance(v, str) and bool(condicao(v))).sum())


def contar_nulos(df):
    """{coluna: quantidade de valores ausentes (None/NaN)}."""
    return {c: int(n) for c, n in df.isna().sum().items()}


def contar_vazios(df):
    """{coluna: quantidade de textos vazios ou só com espaços}."""
    return {c: _conta_texto(df[c], lambda t: t.strip() == "") for c in colunas_de_texto(df)}


def contar_espacos_extras(df):
    """{coluna: textos com espaço no início/fim ou espaços duplos no meio}."""
    return {c: _conta_texto(df[c], lambda t: t.strip() != "" and (t != t.strip() or "  " in t))
            for c in colunas_de_texto(df)}


def contar_caracteres_estranhos(df):
    """{coluna: textos com caracteres de controle/invisíveis/�}."""
    return {c: _conta_texto(df[c], PADRAO_CARACTERES_ESTRANHOS.search)
            for c in colunas_de_texto(df)}


def contar_mojibake(df):
    """{coluna: textos com acentuação corrompida, tipo 'SÃ£o Paulo'}."""
    return {c: _conta_texto(df[c], PADRAO_MOJIBAKE.search) for c in colunas_de_texto(df)}


def colunas_numero_como_texto(df):
    """{coluna: quantos valores são números guardados como texto}.

    Só entra a coluna se TODOS os textos não vazios dela parecem número
    (ex.: "2026"); assim não marcamos colunas como 'nome' por engano.
    """
    resultado = {}
    for c in colunas_de_texto(df):
        textos = [v for v in df[c] if isinstance(v, str) and v.strip() != ""]
        if textos and all(PADRAO_NUMERO.match(t.strip()) for t in textos):
            resultado[c] = len(textos)
    return resultado


def tipos_misturados(df):
    """{coluna: {tipo_python: quantidade}} para colunas com mais de um tipo de valor.

    Ex.: uma coluna com alguns valores int e outros str.
    """
    resultado = {}
    for c in df.columns:
        tipos = df[c].dropna().map(lambda v: type(v).__name__).value_counts()
        if len(tipos) > 1:
            resultado[c] = tipos.to_dict()
    return resultado


def contar_duplicados_exatos(df):
    """Quantas linhas são cópia idêntica de outra linha (todas as colunas iguais)."""
    # astype(str) para que listas/dicionários dentro das células não quebrem a comparação
    return int(df.astype(str).duplicated().sum())


def contar_duplicados_por_chave(df, chave):
    """Quantas linhas repetem a chave (ex.: mesmo id), mesmo que outras colunas mudem."""
    return int(df.duplicated(subset=chave).sum())


def formato_do_valor(valor):
    """Transforma um valor num 'molde': dígitos viram 9.

    Ex.: "2026-11-02T15:50" -> "9999-99-99T99:99". Assim dá para ver
    quantos formatos de data diferentes existem numa coluna.
    """
    if not isinstance(valor, str):
        return "<vazio>" if pd.isna(valor) else f"<{type(valor).__name__}>"
    return re.sub(r"\d", "9", valor)


def formatos_de_data(serie):
    """{molde: quantidade}, ex.: {"9999-99-99T99:99": 600, "9999-99-99": 5}."""
    return serie.map(formato_do_valor).value_counts().to_dict()


def sem_correspondencia(valores, referencia):
    """Quantos valores (não nulos) NÃO existem na referência. Ex.: votos de deputados
    que não estão na tabela de deputados."""
    referencia = set(referencia)
    valores = pd.Series(valores).dropna()
    return int((~valores.isin(referencia)).sum())
