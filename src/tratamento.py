"""
ETAPA 3 - TRATAMENTO  ->  data/silver

Lê a bronze (dados crus), aplica os tratamentos aprovados no relatório de
qualidade e grava uma tabela por arquivo em data/silver/, em Parquet e CSV.
No fim, confere se os problemas sumiram e grava reports/resumo_tratamento.md.

Como rodar:
    python -m src.tratamento             # extração de 180 dias
    python -m src.tratamento --dias 7    # extração de teste

Organização deste arquivo:
  1. funções pequenas e reutilizáveis (testadas em tests/test_tratamento.py)
  2. uma função por tabela, que combina as funções pequenas
  3. gravação e conferência de antes/depois
"""
import argparse
import re
import unicodedata

import pandas as pd

from src import config
from src import verificacoes as v
from src.utils import carregar_bronze, configurar_log

# =============================================================================
# 1. FUNÇÕES PEQUENAS E REUTILIZÁVEIS
# =============================================================================

def remover_acentos(texto):
    """'Votação' -> 'Votacao'.

    NFKD separa a letra do acento ('ç' vira 'c' + '¸'); depois descartamos
    os acentos soltos (unicodedata.combining diz se o caractere é um acento).
    """
    decomposto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in decomposto if not unicodedata.combining(c))


def padronizar_nome_coluna(nome):
    """Nome de coluna em minúsculas, sem acento, separado por _.

    'dataApresentacao' -> 'data_apresentacao'
    'deputado_.siglaUf' -> 'deputado_sigla_uf'
    'idVotacao' -> 'id_votacao'
    """
    nome = remover_acentos(nome)
    nome = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", nome)     # camelCase -> camel_Case
    nome = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", nome)  # 'URLFoto' -> 'URL_Foto'
    nome = re.sub(r"[^A-Za-z0-9]+", "_", nome)              # pontos, espaços, '__' -> '_'
    return nome.strip("_").lower()


def padronizar_colunas(df):
    """Aplica padronizar_nome_coluna a todas as colunas de um DataFrame."""
    return df.rename(columns=padronizar_nome_coluna)


# Caracteres de largura zero: invisíveis, simplesmente removemos
_INVISIVEIS = re.compile(r"[​-‍﻿]")
# Qualquer sequência de "espaço em branco": espaço, \xa0, \t, \r, \n...
_BRANCOS = re.compile(r"\s+")
# Outros caracteres de controle (que não são espaço em branco)
_CONTROLE = re.compile(r"[\x00-\x08\x0e-\x1f\x7f]")


def limpar_texto(valor):
    """Limpa UM texto: tira invisíveis, junta espaços e corta as pontas.

    '  Altera  a\xa0Lei\r\n ' -> 'Altera a Lei'
    ''  ou '   '            -> None (texto vazio vira ausente)
    Valores que não são texto (números, nulos) voltam sem mudança.
    """
    if not isinstance(valor, str):
        return valor
    valor = _INVISIVEIS.sub("", valor)
    valor = _CONTROLE.sub(" ", valor)
    valor = _BRANCOS.sub(" ", valor).strip()
    return valor or None


def limpar_textos(df):
    """Aplica limpar_texto em todas as colunas de texto de um DataFrame."""
    df = df.copy()
    for coluna in v.colunas_de_texto(df):
        df[coluna] = df[coluna].map(limpar_texto)
    return df


def padronizar_sigla_partido(sigla):
    """Limpa a sigla; 'S.PART.' (sem partido) vira None, porque não é partido."""
    sigla = limpar_texto(sigla)
    if isinstance(sigla, str) and sigla.upper() == config.SIGLA_SEM_PARTIDO:
        return None
    return sigla


def e_sem_partido(sigla):
    """True se a sigla é o 'S.PART.' da API."""
    return isinstance(sigla, str) and sigla.strip().upper() == config.SIGLA_SEM_PARTIDO


def padronizar_tipo_voto(tipo):
    """'Não' -> 'nao', 'Artigo 17' -> 'artigo_17', 'Abstenção' -> 'abstencao'."""
    tipo = limpar_texto(tipo)
    if not isinstance(tipo, str):
        return None
    return re.sub(r"[^a-z0-9]+", "_", remover_acentos(tipo).lower()).strip("_")


def chave_partido(sigla, sem_partido):
    """Valor que identifica o partido no histórico, NUNCA vazio.

    A chave primária do histórico é id_deputado + chave_partido, e chave
    primária não aceita nulo. Por isso, quando não há sigla:
      'PT', False  -> 'PT'
      None, True   -> 'SEM_PARTIDO'    (a API mandou 'S.PART.')
      None, False  -> 'NAO_INFORMADO'  (a API mandou a sigla vazia)
    """
    if isinstance(sigla, str) and sigla:
        return sigla
    return config.CHAVE_SEM_PARTIDO if sem_partido else config.CHAVE_PARTIDO_NAO_INFORMADO


def id_da_uri(serie):
    """Pega o número no fim de uma URI como inteiro.

    '.../api/v2/orgaos/539385' -> 539385. Sem URI -> nulo (<NA>).
    """
    ultimo_pedaco = serie.astype("string").str.rstrip("/").str.split("/").str[-1]
    return pd.to_numeric(ultimo_pedaco, errors="coerce").astype("Int64")


def para_booleano(serie):
    """1 -> True, 0 -> False, nulo -> <NA> (tipo 'boolean' aceita nulo)."""
    return serie.map({1: True, 0: False, 1.0: True, 0.0: False}).astype("boolean")


def converter_datas(df, colunas, log=None):
    """Converte colunas de texto ISO 8601 ('2026-11-02T15:50') em datetime.

    errors='coerce' transforma valores impossíveis em nulo (NaT) em vez de
    travar; por isso contamos e avisamos se isso acontecer.
    """
    df = df.copy()
    for coluna in colunas:
        antes = df[coluna].notna().sum()
        df[coluna] = pd.to_datetime(df[coluna], format="ISO8601", errors="coerce")
        perdidos = antes - df[coluna].notna().sum()
        if perdidos and log:
            log.warning("%s: %d datas não puderam ser convertidas (viraram nulo).",
                        coluna, perdidos)
    return df


def remover_duplicados(df, chave=None):
    """Remove linhas repetidas e devolve (df_sem_repetidos, quantas_saíram).

    chave=None: só remove cópias idênticas (todas as colunas iguais).
    chave=['id']: mantém a PRIMEIRA linha de cada id.
    """
    antes = len(df)
    df = df.drop_duplicates(subset=chave).reset_index(drop=True)
    return df, antes - len(df)


def para_inteiro(df, colunas):
    """Converte colunas para inteiro que aceita nulo (Int64)."""
    df = df.copy()
    for coluna in colunas:
        df[coluna] = pd.to_numeric(df[coluna], errors="coerce").astype("Int64")
    return df


# =============================================================================
# 2. UMA FUNÇÃO POR TABELA
# =============================================================================
# Cada uma devolve (tabela_tratada, info), onde info diz quantas linhas saíram e
# por quê. Os nomes de coluna são padronizados no fim de cada função.

def tratar_partidos(bruto):
    df = limpar_textos(bruto)
    df, duplicados = remover_duplicados(df)
    df = para_inteiro(df, ["id"])
    df = df.drop(columns=["uri"])  # a URI é só URL_BASE + /partidos/ + id
    return padronizar_colunas(df), {"duplicados_removidos": duplicados}


def tratar_deputados(bruto, partidos):
    """Devolve (deputados, historico, info).

    A API devolve 1 linha por deputado × partido pelo qual ele passou.
      - deputados: 1 linha por deputado, com o partido ATUAL (vindo de uriPartido)
      - historico: 1 linha por deputado × partido (a API não informa as datas)
    """
    df = limpar_textos(bruto)
    df, duplicados = remover_duplicados(df)
    df = para_inteiro(df, ["id", "idLegislatura"])

    siglas_por_id = dict(zip(partidos["id"], partidos["sigla"]))
    siglas_oficiais = set(partidos["sigla"])

    df["id_partido_atual"] = id_da_uri(df["uriPartido"])
    df["sem_partido"] = df["id_partido_atual"] == config.ID_SEM_PARTIDO
    df["sigla_partido_atual"] = df["id_partido_atual"].map(siglas_por_id).astype("string")

    # --- histórico: 1 linha por deputado × partido -------------------------------
    historico = pd.DataFrame({
        "id_deputado": df["id"],
        "nome_deputado": df["nome"],
        "sigla_partido": df["siglaPartido"].map(padronizar_sigla_partido).astype("string"),
        "sem_partido": df["siglaPartido"].map(e_sem_partido),
        "id_legislatura": df["idLegislatura"],
    })
    historico["partido_atual"] = (
        (historico["sigla_partido"] == df["sigla_partido_atual"]).fillna(False)
        | (historico["sem_partido"] & df["sem_partido"])
    )
    historico["partido_na_tabela_partidos"] = historico["sigla_partido"].isin(siglas_oficiais)
    # Chave do histórico (para o upsert): sigla, ou SEM_PARTIDO, nunca vazia
    historico["chave_partido"] = [chave_partido(s, sp) for s, sp in
                                  zip(historico["sigla_partido"], historico["sem_partido"])]
    historico["chave_partido"] = historico["chave_partido"].astype("string")
    # Mesmo deputado + mesmo partido com nomes diferentes ('Zucco'/'Tenente Coronel
    # Zucco') vira 1 linha: o histórico é por deputado × partido, não por nome.
    historico, agrupadas_hist = remover_duplicados(historico, ["id_deputado", "chave_partido"])

    # --- deputados: 1 linha por deputado ----------------------------------------
    # Fica a linha do partido atual (o nome pode variar entre linhas: ex.
    # 'Zucco' / 'Tenente Coronel Zucco'). Se nenhuma linha bater, fica a primeira.
    df["_linha_atual"] = (
        (df["siglaPartido"].map(padronizar_sigla_partido) == df["sigla_partido_atual"])
        .fillna(False) | (df["siglaPartido"].map(e_sem_partido) & df["sem_partido"])
    )
    linhas_antes = len(df)
    df = (df.sort_values(["id", "_linha_atual"], ascending=[True, False])
            .drop_duplicates("id").reset_index(drop=True))

    deputados = pd.DataFrame({
        "id": df["id"],
        "nome": df["nome"],
        "sigla_uf": df["siglaUf"],
        "id_partido_atual": df["id_partido_atual"],
        "sigla_partido_atual": df["sigla_partido_atual"],
        "sem_partido": df["sem_partido"],
        "partido_na_tabela_partidos": df["sigla_partido_atual"].notna(),
        "id_legislatura": df["idLegislatura"],
        "email": df["email"],
        "url_foto": df["urlFoto"],
    })
    info = {"duplicados_removidos": duplicados,
            "linhas_de_historico_agrupadas": linhas_antes - len(deputados),
            "historico_mesmo_partido_outro_nome": agrupadas_hist}
    return deputados, historico, info


COLUNAS_PROPOSICAO = ["id", "uri", "siglaTipo", "codTipo", "numero", "ano",
                      "ementa", "dataApresentacao"]


def tratar_proposicoes(bruto, referenciadas, log=None):
    """Junta as proposições do filtro de data com as buscadas por referência de votação.

    A coluna `origem` diz de onde cada uma veio:
      - 'filtro_data_apresentacao': apresentadas no período (PL, PEC, PLP, MPV)
      - 'referencia_votacao': votadas no período, buscadas em /proposicoes/{id}
    """
    # reindex (e não [colunas]): funciona mesmo se a janela não trouxe nenhuma proposição
    partes = [bruto.reindex(columns=COLUNAS_PROPOSICAO).assign(origem="filtro_data_apresentacao")]
    if len(referenciadas):
        # O detalhe (/proposicoes/{id}) tem muitas colunas a mais; ficamos com as
        # mesmas da listagem, para a tabela ter um formato só.
        partes.append(referenciadas.reindex(columns=COLUNAS_PROPOSICAO)
                      .assign(origem="referencia_votacao"))
    df = pd.concat(partes, ignore_index=True)

    df = limpar_textos(df)
    df, duplicados = remover_duplicados(df)
    # Se a mesma proposição vier pelos dois caminhos, fica a do filtro de data (1ª parte)
    df, duplicados_id = remover_duplicados(df, ["id"])
    df = para_inteiro(df, ["id", "codTipo", "numero", "ano"])
    df = converter_datas(df, ["dataApresentacao"], log)
    df = df.drop(columns=["uri"])
    return padronizar_colunas(df), {"duplicados_removidos": duplicados + duplicados_id}


def tratar_votacoes(bruto, ids_com_votos, ids_404, ids_proposicoes, log=None):
    if bruto.empty:  # janela sem votações (ex.: recesso): nada a tratar
        return pd.DataFrame(), {"duplicados_removidos": 0}
    df = limpar_textos(bruto)
    df, duplicados = remover_duplicados(df)
    df, duplicados_id = remover_duplicados(df, ["id"])

    # Ids que estavam "escondidos" dentro das URIs
    df["id_orgao"] = id_da_uri(df["uriOrgao"])
    df["id_evento"] = id_da_uri(df["uriEvento"])
    df["id_proposicao"] = id_da_uri(df["uriProposicaoObjeto"])

    df["aprovacao"] = para_booleano(df["aprovacao"])
    df = converter_datas(df, ["data", "dataHoraRegistro"], log)

    # Colunas de marcação (decisões C e D do relatório)
    df["nominal"] = df["id"].isin(set(ids_com_votos))
    df["votos_indisponiveis"] = df["id"].isin(set(ids_404))
    # Verdadeiro/falso quando a votação tem proposição; nulo quando não tem nenhuma
    na_base = df["id_proposicao"].isin(set(ids_proposicoes)).astype("boolean")
    df["proposicao_na_base"] = na_base.where(df["id_proposicao"].notna(), pd.NA)

    df = df.drop(columns=["uri", "uriOrgao", "uriEvento", "uriProposicaoObjeto"])
    return padronizar_colunas(df), {"duplicados_removidos": duplicados + duplicados_id}


def tratar_votos(bruto, ids_votacoes, ids_deputados):
    """Votos: o partido mantido é o do deputado NO MOMENTO DO VOTO (vem no próprio voto)."""
    if bruto.empty:  # janela sem votação nominal: nada a tratar
        return pd.DataFrame(), {"duplicados_removidos": 0, "votos_sem_votacao_removidos": 0}
    df = limpar_textos(bruto)
    df, duplicados = remover_duplicados(df)
    df, duplicados_chave = remover_duplicados(df, ["idVotacao", "deputado_id"])

    # Voto sem votação correspondente não pode ser analisado: sai (aprovado no relatório)
    sem_votacao = ~df["idVotacao"].isin(set(ids_votacoes))
    df = df[~sem_votacao].reset_index(drop=True)

    df = para_inteiro(df, ["deputado_id", "deputado_idLegislatura"])
    df["deputado_sem_partido"] = df["deputado_siglaPartido"].map(e_sem_partido)
    df["deputado_siglaPartido"] = (df["deputado_siglaPartido"]
                                   .map(padronizar_sigla_partido).astype("string"))
    df["deputado_id_partido"] = id_da_uri(df["deputado_uriPartido"])
    df["tipo_voto_padronizado"] = df["tipoVoto"].map(padronizar_tipo_voto)
    # Mesmo padrão da decisão D: a linha fica, e a coluna avisa que o voto não veio
    # da API (ex.: votação 2645346-18, em que a API devolve "tipoVoto": null).
    df["tipo_voto_indisponivel"] = df["tipoVoto"].isna()
    df["deputado_na_tabela_deputados"] = df["deputado_id"].isin(set(ids_deputados))
    df = converter_datas(df, ["dataRegistroVoto"])

    df = df.drop(columns=["deputado_uri", "deputado_uriPartido"])
    info = {"duplicados_removidos": duplicados + duplicados_chave,
            "votos_sem_votacao_removidos": int(sem_votacao.sum())}
    return padronizar_colunas(df), info


# =============================================================================
# 3. GRAVAÇÃO E CONFERÊNCIA
# =============================================================================

def salvar_silver(df, nome, sufixo, log):
    """Grava a tabela em Parquet (para análise) e CSV (para o Excel).

    Parquet guarda os tipos (data é data, inteiro é inteiro) e é compacto.
    CSV com ';' e utf-8-sig: é o que o Excel em português abre direto,
    com acentos corretos e cada campo na sua coluna.
    """
    config.PASTA_SILVER.mkdir(parents=True, exist_ok=True)
    base = config.PASTA_SILVER / f"{nome}_{sufixo}"
    df.to_parquet(base.with_suffix(".parquet"), index=False)
    df.to_csv(base.with_suffix(".csv"), index=False, sep=";", encoding="utf-8-sig",
              date_format="%Y-%m-%d %H:%M:%S")
    log.info("Silver | %-30s %8d linhas -> %s.parquet/.csv", nome, len(df), base.name)


def contar_problemas(df):
    """Conta, numa tabela, os problemas que o tratamento deveria eliminar."""
    texto_data = [c for c in df.columns
                  if c.startswith("data") and not pd.api.types.is_datetime64_any_dtype(df[c])]
    s_part = sum(df[c].map(e_sem_partido).sum() for c in v.colunas_de_texto(df)
                 if "sigla" in c.lower())
    return {
        "espaços sobrando": sum(v.contar_espacos_extras(df).values()),
        "caracteres estranhos": sum(v.contar_caracteres_estranhos(df).values()),
        "textos vazios": sum(v.contar_vazios(df).values()),
        "linhas duplicadas": v.contar_duplicados_exatos(df),
        "'S.PART.' usado como sigla": int(s_part),
        "colunas de data guardadas como texto": len(texto_data),
        "colunas fora do padrão de nome": sum(
            1 for c in df.columns if padronizar_nome_coluna(c) != c),
    }


def escrever_resumo(linhas_tabela, conferencia, manifesto, extras, caminho):
    """Grava reports/resumo_tratamento.md com antes/depois e a conferência."""
    texto = [
        "# Resumo do tratamento — bronze → silver",
        "",
        f"- **Extração:** {manifesto['data_extracao']} · período "
        f"{manifesto['data_inicio']} a {manifesto['data_fim']} ({manifesto['dias']} dias)",
        "- **Arquivos:** `data/silver/<tabela>_<data>_<N>d.parquet` e `.csv` (separador `;`)",
        "",
        "## Antes e depois por tabela",
        "",
        "| Tabela silver | Linhas bronze | Linhas silver | Duplicados removidos | "
        "Outras remoções / agrupamentos | Nulos bronze | Nulos silver |",
        "|---|---:|---:|---:|---|---:|---:|",
    ]
    for t in linhas_tabela:
        texto.append(f"| {t['tabela']} | {t['linhas_bronze']:,} | {t['linhas_silver']:,} | "
                     f"{t['duplicados']:,} | {t['outros']} | {t['nulos_bronze']:,} | "
                     f"{t['nulos_silver']:,} |")
    texto += [
        "",
        "Por que os nulos mudam: textos vazios e `S.PART.` viram nulo de propósito; "
        "as colunas novas de ids (`id_evento`, `id_proposicao`...) herdam os nulos "
        "das URIs que substituíram; `proposicao_na_base` fica nulo quando a votação não "
        "tem proposição; e `tipo_voto_padronizado` repete os nulos de `tipo_voto`. "
        "Em deputados, os nulos caem porque as linhas de histórico foram agrupadas.",
        "",
        "## Achados que só apareceram no período completo (fora da amostra)",
        "",
        f"- **{extras['votos_sem_tipo']:,} votos sem `tipo_voto`**, todos da(s) votação(ões) "
        f"{extras['votacoes_votos_sem_tipo']}. A própria API devolve `\"tipoVoto\": null` "
        "(confirmado consultando de novo em 27/11 e 29/11). Tratamento: os votos ficam, com "
        "`tipo_voto` nulo e `tipo_voto_indisponivel` = verdadeiro (mesmo padrão da decisão D). "
        "**Atenção na análise:** nessa votação não dá para contar sim/não.",
        f"- **{extras['votacoes_404']:,} votações com 404** na API: ficam com "
        "`votos_indisponiveis` = verdadeiro (decisão D).",
        "",
        "## Proposições referenciadas por votações (decisão C)",
        "",
        f"- Votações do período que apontam para uma proposição: **{extras['votacoes_com_prop']:,}**",
        f"- Proposições referenciadas que não estavam na base: **{extras['ids_ref']:,}**",
        f"- Recuperadas em `/proposicoes/{{id}}` e incluídas com "
        f"`origem = referencia_votacao`: **{extras['recuperadas']:,}**",
        f"- Continuaram sem correspondência (404 na API): **{extras['sem_corresp']:,}**",
        f"- Votações sem nenhuma proposição vinculada (sem URI na fonte): "
        f"**{extras['votacoes_sem_prop']:,}** — nada a buscar",
        f"- Resultado: votações com `proposicao_na_base` = verdadeiro: "
        f"**{extras['na_base']:,}**; falso: **{extras['fora_base']:,}**",
        "",
        "## Conferência: os problemas sumiram?",
        "",
        "Mesmas funções de `src/verificacoes.py` usadas na análise, rodadas na bronze "
        "(período completo) e na silver.",
        "",
        "| Tabela | Verificação | Bronze | Silver | OK? |",
        "|---|---|---:|---:|:---:|",
    ]
    for linha in conferencia:
        ok = "✅" if linha["silver"] == 0 else "❌"
        texto.append(f"| {linha['tabela']} | {linha['verificacao']} | {linha['bronze']:,} | "
                     f"{linha['silver']:,} | {ok} |")
    texto.append("")
    caminho.write_text("\n".join(texto), encoding="utf-8")


def nulos(df):
    return int(df.isna().sum().sum())


def tratar_bronze(bronze, manifesto, log=None):
    """Aplica o tratamento de todas as tabelas. Devolve (silver, infos).

    silver = {nome_da_tabela: DataFrame}; infos = o que cada tratamento removeu.
    Usada aqui (180 dias) e pela rotina diária (só a janela).
    """
    partidos, info_par = tratar_partidos(bronze["partidos"])
    deputados, historico, info_dep = tratar_deputados(bronze["deputados"], partidos)
    proposicoes, info_prop = tratar_proposicoes(bronze["proposicoes"],
                                                bronze["proposicoes_referenciadas"], log)
    votacoes, info_vot = tratar_votacoes(bronze["votacoes"],
                                         ids_com_votos=bronze["votos"].get("idVotacao", []),
                                         ids_404=manifesto["ids_votacoes_404"],
                                         ids_proposicoes=proposicoes["id"], log=log)
    votos, info_votos = tratar_votos(bronze["votos"], votacoes.get("id", []), deputados["id"])

    silver = {"partidos": partidos, "deputados": deputados,
              "deputados_partidos_historico": historico, "proposicoes": proposicoes,
              "votacoes": votacoes, "votos": votos}
    infos = {"partidos": info_par, "deputados": info_dep, "proposicoes": info_prop,
             "votacoes": info_vot, "votos": info_votos}
    return silver, infos


def conferir_silver(silver):
    """Roda as verificações de problema em cada tabela tratada.

    Devolve a lista de problemas encontrados (vazia = tudo certo).
    """
    problemas = []
    for nome, df in silver.items():
        if df.empty:
            continue
        if nome != "deputados_partidos_historico":
            for verificacao, qtd in contar_problemas(df).items():
                if qtd:
                    problemas.append(f"{nome}: {verificacao} = {qtd}")
        repetidas = v.contar_duplicados_por_chave(df, config.CHAVES_SILVER[nome])
        if repetidas:
            problemas.append(f"{nome}: chave repetida = {repetidas}")
    return problemas


# =============================================================================
# PROGRAMA PRINCIPAL
# =============================================================================

def main():
    parser = argparse.ArgumentParser(description="Trata a bronze e grava a silver.")
    parser.add_argument("--dias", type=int, default=config.DIAS_PADRAO)
    dias = parser.parse_args().dias

    log = configurar_log("tratamento")
    bronze, manifesto = carregar_bronze(dias)
    sufixo = f"{manifesto['data_extracao']}_{dias}d"
    log.info("Bronze de %s a %s carregada.", manifesto["data_inicio"], manifesto["data_fim"])

    silver, infos = tratar_bronze(bronze, manifesto, log)
    info_par, info_dep, info_prop = infos["partidos"], infos["deputados"], infos["proposicoes"]
    info_vot, info_votos = infos["votacoes"], infos["votos"]
    votacoes, votos = silver["votacoes"], silver["votos"]
    for nome, df in silver.items():
        salvar_silver(df, nome, sufixo, log)

    # ---- antes e depois --------------------------------------------------------
    n_ref = len(bronze["proposicoes_referenciadas"])
    origem_bronze = {
        "partidos": (bronze["partidos"], info_par, ""),
        "deputados": (bronze["deputados"], info_dep,
                      f"{info_dep['linhas_de_historico_agrupadas']} linhas de histórico "
                      "agrupadas (1 por deputado)"),
        "deputados_partidos_historico": (
            bronze["deputados"], info_dep,
            f"{info_dep['duplicados_removidos']} cópias idênticas + "
            f"{info_dep['historico_mesmo_partido_outro_nome']} linhas de mesmo deputado e "
            "partido com outra grafia de nome, agrupadas"),
        "proposicoes": (pd.concat([bronze["proposicoes"][COLUNAS_PROPOSICAO],
                                   bronze["proposicoes_referenciadas"].reindex(
                                       columns=COLUNAS_PROPOSICAO)], ignore_index=True),
                        info_prop, f"+{n_ref:,} vindas por referência de votação"),
        "votacoes": (bronze["votacoes"], info_vot, ""),
        "votos": (bronze["votos"], info_votos,
                  f"{info_votos['votos_sem_votacao_removidos']} votos sem votação removidos"),
    }
    linhas_tabela, conferencia = [], []
    for nome, df_silver in silver.items():
        df_bronze, info, outros = origem_bronze[nome]
        linhas_tabela.append({
            "tabela": nome, "linhas_bronze": len(df_bronze), "linhas_silver": len(df_silver),
            "duplicados": info["duplicados_removidos"] if nome != "deputados_partidos_historico"
            else 0,
            "outros": outros or "-", "nulos_bronze": nulos(df_bronze),
            "nulos_silver": nulos(df_silver)})
        if nome == "deputados_partidos_historico":
            continue  # mesma bronze de deputados: conferência já feita lá
        antes, depois = contar_problemas(df_bronze), contar_problemas(df_silver)
        for verificacao in antes:
            conferencia.append({"tabela": nome, "verificacao": verificacao,
                                "bronze": antes[verificacao], "silver": depois[verificacao]})

    # Chaves únicas na silver (na bronze de deputados havia repetição)
    chaves = {"partidos": ["id"], "deputados": ["id"], "proposicoes": ["id"],
              "votacoes": ["id"], "votos": ["id_votacao", "deputado_id"],
              "deputados_partidos_historico": ["id_deputado", "chave_partido"]}
    chaves_bronze = {"deputados": ["id"], "votacoes": ["id"], "proposicoes": ["id"],
                     "partidos": ["id"], "votos": ["idVotacao", "deputado_id"]}
    for nome, chave in chaves.items():
        bronze_rep = (v.contar_duplicados_por_chave(origem_bronze[nome][0], chaves_bronze[nome])
                      if nome in chaves_bronze else 0)
        conferencia.append({"tabela": nome, "verificacao": f"chave repetida ({'+'.join(chave)})",
                            "bronze": bronze_rep,
                            "silver": v.contar_duplicados_por_chave(silver[nome], chave)})

    com_prop = votacoes["id_proposicao"].notna()
    ids_ref_total = n_ref + len(manifesto["ids_proposicoes_404"])
    extras = {
        "votacoes_com_prop": int(com_prop.sum()),
        "votacoes_sem_prop": int((~com_prop).sum()),
        "ids_ref": ids_ref_total,
        "recuperadas": n_ref,
        "sem_corresp": len(manifesto["ids_proposicoes_404"]),
        "na_base": int(votacoes["proposicao_na_base"].eq(True).sum()),
        "fora_base": int(votacoes["proposicao_na_base"].eq(False).sum()),
        "votos_sem_tipo": int(votos["tipo_voto"].isna().sum()),
        "votacoes_votos_sem_tipo": ", ".join(
            f"`{i}`" for i in votos.loc[votos["tipo_voto"].isna(), "id_votacao"].unique()) or "-",
        "votacoes_404": int(votacoes["votos_indisponiveis"].sum()),
    }
    caminho = config.PASTA_REPORTS / "resumo_tratamento.md"
    escrever_resumo(linhas_tabela, conferencia, manifesto, extras, caminho)
    falhas = [c for c in conferencia if c["silver"]]
    if falhas:
        log.warning("%d verificações ainda com problema na silver: %s", len(falhas), falhas)
    log.info("Conferência: %d verificações, %d com problema. Resumo: %s",
             len(conferencia), len(falhas), caminho)


if __name__ == "__main__":
    main()
