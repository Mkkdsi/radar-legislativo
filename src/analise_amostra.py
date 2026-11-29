"""
ETAPA 2 - ANÁLISE DA AMOSTRA  ->  reports/relatorio_qualidade.md

Pega os PRIMEIROS 30 dias do período extraído (a "amostra"), procura problemas
de qualidade e escreve um relatório com: o problema, quantos registros afeta
e o tratamento proposto. Nada é alterado: só lemos a bronze.

Como rodar:
    python -m src.analise_amostra            # usa a extração de 180 dias
    python -m src.analise_amostra --dias 7   # usa a extração de teste
"""
import argparse
from datetime import date, timedelta

import pandas as pd

from src import config
from src import verificacoes as v
from src.utils import carregar_bronze, configurar_log

# Chave única de cada tabela: o que identifica um registro
CHAVES = {
    "deputados": ["id"],
    "partidos": ["id"],
    "proposicoes": ["id"],
    "votacoes": ["id"],
    "votos": ["idVotacao", "deputado_id"],
}

# Colunas de data/hora de cada tabela
COLUNAS_DATA = {
    "proposicoes": ["dataApresentacao"],
    "votacoes": ["data", "dataHoraRegistro"],
    "votos": ["dataRegistroVoto"],
}

# Tratamento proposto para cada tipo de problema genérico
TRATAMENTOS = {
    "nulos": "Manter como nulo (ausência real de informação); não inventar valor.",
    "vazios": "Converter texto vazio ('' ou só espaços) em nulo, para contar como ausente.",
    "espacos": "Remover espaços do início/fim e trocar espaços duplos por um só.",
    "estranhos": "Trocar espaço não separável (\\xa0) e quebras de linha/tabs por espaço "
                 "comum; remover caracteres invisíveis.",
    "mojibake": "Corrigir acentuação (recodificar latin-1 -> utf-8).",
    "numero_texto": "Converter para número inteiro.",
    "tipos_misturados": "Converter a coluna para um único tipo.",
    "inteiro_decimal": "Converter para inteiro que aceita nulo (Int64) ou booleano, "
                       "conforme o significado.",
    "dup_exato": "Remover as cópias, mantendo 1 linha.",
    "dup_chave": "Manter 1 linha por chave (a mais recente), registrando quantas saíram.",
    "data_texto": "Converter para data/hora de verdade (datetime), com formato explícito.",
    "data_formatos": "Converter cada formato explicitamente para datetime e "
                     "padronizar (AAAA-MM-DD HH:MM:SS).",
}


# =============================================================================
# AMOSTRA
# =============================================================================

def periodo_da_amostra(manifesto):
    """Primeiros DIAS_AMOSTRA dias do período extraído: (inicio, fim)."""
    inicio = date.fromisoformat(manifesto["data_inicio"])
    fim = inicio + timedelta(days=config.DIAS_AMOSTRA - 1)
    return inicio, min(fim, date.fromisoformat(manifesto["data_fim"]))


def dia_do_texto(serie):
    """Pega só a parte AAAA-MM-DD de um texto de data (primeiros 10 caracteres)."""
    return serie.astype(str).str[:10]


def recortar_amostra(tabelas, inicio, fim):
    """Filtra proposições, votações e votos para o período da amostra.

    Deputados e partidos são cadastros (não têm data): entram inteiros.
    Comparamos datas como texto AAAA-MM-DD, que funciona em ordem alfabética.
    """
    ini, fi = inicio.isoformat(), fim.isoformat()
    amostra = {"deputados": tabelas["deputados"], "partidos": tabelas["partidos"]}

    dia_prop = dia_do_texto(tabelas["proposicoes"]["dataApresentacao"])
    amostra["proposicoes"] = tabelas["proposicoes"][dia_prop.between(ini, fi)]

    dia_vot = dia_do_texto(tabelas["votacoes"]["data"])
    amostra["votacoes"] = tabelas["votacoes"][dia_vot.between(ini, fi)]

    ids = set(amostra["votacoes"]["id"])
    amostra["votos"] = tabelas["votos"][tabelas["votos"]["idVotacao"].isin(ids)]

    # reset_index: renumera as linhas 0, 1, 2... depois do filtro
    return {nome: df.reset_index(drop=True) for nome, df in amostra.items()}


# =============================================================================
# ACHADOS
# =============================================================================

def achado(tabela, coluna, problema, afetados, total, tratamento, exemplo=""):
    """Monta um 'achado' (um problema encontrado) como dicionário."""
    return {"tabela": tabela, "coluna": coluna, "problema": problema,
            "afetados": int(afetados), "total": int(total),
            "exemplo": exemplo, "tratamento": tratamento}


def exemplos(serie, condicao, n=2):
    """Até n exemplos de valores de texto que satisfazem a condição (para o relatório)."""
    achados = [x for x in serie if isinstance(x, str) and condicao(x)]
    return " · ".join(repr(x[:60]) for x in achados[:n])


def inteiros_como_decimal(df):
    """Colunas float cujos valores são todos inteiros (ex.: 1.0, 0.0).

    Isso acontece quando a coluna tem nulos: o pandas transforma int em float.
    """
    resultado = {}
    for c in df.select_dtypes("float").columns:
        valores = df[c].dropna()
        if len(valores) and (valores % 1 == 0).all():
            resultado[c] = int(df[c].isna().sum())
    return resultado


def analisar_generico(nome, df):
    """Roda todas as verificações genéricas numa tabela e devolve a lista de achados."""
    total = len(df)
    lista = []

    for c, n in v.contar_nulos(df).items():
        if n:
            lista.append(achado(nome, c, "Valores nulos", n, total, TRATAMENTOS["nulos"]))
    for c, n in v.contar_vazios(df).items():
        if n:
            lista.append(achado(nome, c, "Texto vazio", n, total, TRATAMENTOS["vazios"]))
    for c, n in v.contar_espacos_extras(df).items():
        if n:
            ex = exemplos(df[c], lambda t: t != t.strip() or "  " in t)
            lista.append(achado(nome, c, "Espaços sobrando", n, total,
                                TRATAMENTOS["espacos"], ex))
    for c, n in v.contar_caracteres_estranhos(df).items():
        if n:
            ex = exemplos(df[c], v.PADRAO_CARACTERES_ESTRANHOS.search)
            lista.append(achado(nome, c, "Caracteres estranhos/invisíveis", n, total,
                                TRATAMENTOS["estranhos"], ex))
    for c, n in v.contar_mojibake(df).items():
        if n:
            ex = exemplos(df[c], v.PADRAO_MOJIBAKE.search)
            lista.append(achado(nome, c, "Acentuação corrompida", n, total,
                                TRATAMENTOS["mojibake"], ex))
    for c, n in v.colunas_numero_como_texto(df).items():
        lista.append(achado(nome, c, "Número guardado como texto", n, total,
                            TRATAMENTOS["numero_texto"]))
    for c, tipos in v.tipos_misturados(df).items():
        lista.append(achado(nome, c, f"Tipos misturados {tipos}", min(tipos.values()), total,
                            TRATAMENTOS["tipos_misturados"]))
    for c, nulos in inteiros_como_decimal(df).items():
        lista.append(achado(nome, c, "Inteiro virou decimal (1.0) por causa de nulos",
                            total - nulos, total, TRATAMENTOS["inteiro_decimal"]))

    n = v.contar_duplicados_exatos(df)
    if n:
        lista.append(achado(nome, "(linha inteira)", "Linhas duplicadas idênticas", n, total,
                            TRATAMENTOS["dup_exato"]))
    chave = CHAVES[nome]
    n = v.contar_duplicados_por_chave(df, chave) - v.contar_duplicados_exatos(df)
    if n > 0:
        if nome == "deputados":
            # Investigado: /deputados?idLegislatura=N devolve 1 linha por partido
            # pelo qual o deputado passou (histórico), sem dizer qual é o atual.
            problema = ("Mesmo id repetido: 1 linha por partido pelo qual o deputado passou "
                        "na legislatura (histórico de filiação)")
            tratamento = ("Manter 1 linha por deputado. Partido atual = o de `uriPartido` "
                          "(igual em todas as linhas do mesmo id). Guardar o histórico na "
                          "coluna `partidos_na_legislatura` (ex.: 'PP|UNIÃO').")
        else:
            problema, tratamento = "Chave repetida com dados diferentes", TRATAMENTOS["dup_chave"]
        lista.append(achado(nome, "+".join(chave), problema, n, total, tratamento))

    for c in COLUNAS_DATA.get(nome, []):
        formatos = v.formatos_de_data(df[c])
        texto = ", ".join(f"`{f}` ({q})" for f, q in formatos.items())
        if len(formatos) > 1:
            menor = min(formatos.values())
            lista.append(achado(nome, c, f"Datas em formatos diferentes: {texto}", menor, total,
                                TRATAMENTOS["data_formatos"]))
        else:
            lista.append(achado(nome, c, f"Data guardada como texto: {texto}", total, total,
                                TRATAMENTOS["data_texto"]))
    return lista


def normalizar_sigla(sigla):
    """Versão 'comparável' de uma sigla: sem espaços e em maiúsculas."""
    return sigla.strip().upper() if isinstance(sigla, str) else sigla


def analisar_siglas(amostra):
    """Siglas de partido: inconsistências de escrita e siglas fora da tabela de partidos."""
    lista = []
    oficiais = set(amostra["partidos"]["sigla"].dropna())
    oficiais_norm = {normalizar_sigla(s) for s in oficiais}

    fontes = [("deputados", "siglaPartido"), ("votos", "deputado_siglaPartido")]
    for tabela, coluna in fontes:
        df = amostra[tabela]
        siglas = df[coluna]

        # Variações de escrita: mesma sigla normalizada, mas escrita diferente
        grupos = siglas.dropna().groupby(siglas.dropna().map(normalizar_sigla)).unique()
        variantes = {k: list(vs) for k, vs in grupos.items() if len(vs) > 1}
        if variantes:
            afetados = siglas.map(normalizar_sigla).isin(variantes).sum()
            lista.append(achado(tabela, coluna, "Mesma sigla escrita de jeitos diferentes",
                                afetados, len(df), "Padronizar em maiúsculas e sem espaços.",
                                str(variantes)))

        # Escrita diferente da tabela oficial só por maiúsculas/minúsculas
        so_caixa = sorted({s for s in siglas.dropna()
                           if s not in oficiais and normalizar_sigla(s) in oficiais_norm})
        if so_caixa:
            afetados = siglas.isin(so_caixa).sum()
            lista.append(achado(tabela, coluna,
                                "Sigla difere da tabela de partidos só em maiúsculas/minúsculas",
                                afetados, len(df), "Padronizar em maiúsculas.", ", ".join(so_caixa)))

        # "S.PART." = sem partido: não é sigla de partido, é ausência de partido
        sem_partido = (siglas.map(normalizar_sigla) == "S.PART.").sum()
        if sem_partido:
            lista.append(achado(tabela, coluna, "Valor 'S.PART.' (sem partido) usado como sigla",
                                sem_partido, len(df),
                                "Trocar por nulo e marcar `sem_partido` = verdadeiro."))

        # Siglas que não existem na tabela de partidos
        fora = siglas[siglas.notna() & ~siglas.map(normalizar_sigla).isin(oficiais_norm)
                      & (siglas.map(normalizar_sigla) != "S.PART.")]
        if len(fora):
            contagem = fora.value_counts()
            ex = ", ".join(f"{s} ({q})" for s, q in contagem.head(12).items())
            lista.append(achado(tabela, coluna, "Sigla não existe na tabela de partidos",
                                len(fora), len(df),
                                "Manter a sigla (é histórica: partido extinto/fundido ou "
                                "sem bancada hoje) e marcar com a coluna "
                                "`partido_na_tabela_partidos` = falso.", ex))
    return lista


def id_da_uri(serie):
    """Extrai o id do fim de uma URI: '.../proposicoes/2654724' -> '2654724'."""
    return serie.astype("string").str.rstrip("/").str.split("/").str[-1]


def analisar_relacionamentos(amostra, tabelas_completas, ids_404):
    """Votos e votações sem correspondência com deputados, votações e proposições."""
    lista = []
    votos, votacoes = amostra["votos"], amostra["votacoes"]
    ids_deputados = set(amostra["deputados"]["id"])

    n = v.sem_correspondencia(votos["deputado_id"], ids_deputados)
    lista.append(achado("votos", "deputado_id", "Voto de deputado que não está em deputados",
                        n, len(votos), "Manter o voto e marcar "
                        "`deputado_na_tabela_deputados` = falso."))

    n = v.sem_correspondencia(votos["idVotacao"], votacoes["id"])
    lista.append(achado("votos", "idVotacao", "Voto de votação que não está em votações",
                        n, len(votos), "Remover (voto sem votação não pode ser analisado)."))

    # Votação -> proposição (pelo id no fim de uriProposicaoObjeto)
    id_prop = id_da_uri(votacoes["uriProposicaoObjeto"])
    sem_uri = id_prop.isna().sum() + (id_prop == "").sum()
    lista.append(achado("votacoes", "uriProposicaoObjeto",
                        "Votação sem proposição vinculada (sem URI)", sem_uri, len(votacoes),
                        "Manter; campo `id_proposicao` fica nulo."))

    ids_amostra = set(amostra["proposicoes"]["id"].astype(str))
    ids_180 = set(tabelas_completas["proposicoes"]["id"].astype(str))
    com_uri = id_prop.notna() & (id_prop != "")
    fora_amostra = (com_uri & ~id_prop.isin(ids_amostra)).sum()
    fora_180 = (com_uri & ~id_prop.isin(ids_180)).sum()
    tipos = (votacoes.loc[com_uri & ~id_prop.isin(ids_180), "proposicaoObjeto"]
             .astype("string").str.split(" ").str[0].value_counts().head(8))
    ex = ", ".join(f"{t} ({q})" for t, q in tipos.items())
    lista.append(achado("votacoes", "uriProposicaoObjeto",
                        f"Votação de proposição que não está em proposições "
                        f"(nem no período completo: {fora_180})", fora_amostra, len(votacoes),
                        "Manter e marcar `proposicao_na_base` = falso. É esperado: votam-se "
                        "proposições antigas e de outros tipos (REQ, PDL, PRL...), que não "
                        "extraímos.", "tipos mais comuns: " + ex))

    votacoes_sem_voto = (~votacoes["id"].isin(set(votos["idVotacao"]))
                         & ~votacoes["id"].isin(set(ids_404))).sum()
    lista.append(achado("votacoes", "id", "Votação sem votos individuais (votação simbólica)",
                        votacoes_sem_voto, len(votacoes),
                        "Manter; criar coluna `nominal` (verdadeiro se tem votos). "
                        "Não é erro: votação simbólica não registra voto por deputado."))
    return lista


def analisar_outros(amostra, inicio, fim, legislatura_atual, ids_404):
    """Outras estranhezas específicas destes dados."""
    lista = []
    ini, fi = inicio.isoformat(), fim.isoformat()
    dep, prop, vot, votos = (amostra["deputados"], amostra["proposicoes"],
                             amostra["votacoes"], amostra["votos"])

    # Votações listadas pela API, mas cujo endereço responde 404 (descoberto na extração)
    fantasmas = vot["id"].isin(set(ids_404))
    lista.append(achado("votacoes", "id",
                        "Votação aparece na lista da API, mas o endereço dela dá 404",
                        fantasmas.sum(), len(vot),
                        "Manter a votação (ela existe na listagem) e marcar "
                        "`votos_indisponiveis` = verdadeiro; não contar como simbólica.",
                        ", ".join(vot.loc[fantasmas, "id"].head(3))))

    # Deputados: mesmo id com nomes diferentes (nome parlamentar mudou)
    nomes_por_id = dep.groupby("id")["nome"].nunique()
    ids_varios_nomes = nomes_por_id[nomes_por_id > 1].index
    if len(ids_varios_nomes):
        ex = dep[dep["id"].isin(ids_varios_nomes)].groupby("id")["nome"].unique().head(3)
        lista.append(achado("deputados", "nome", "Mesmo deputado (id) com mais de um nome",
                            len(ids_varios_nomes), dep["id"].nunique(),
                            "Manter o nome da linha do partido atual.",
                            " · ".join("/".join(n) for n in ex)))

    # Deputados: mesmo nome com ids diferentes (contando cada deputado uma vez)
    unicos = dep.drop_duplicates("id")
    nomes_rep = unicos[unicos["nome"].duplicated(keep=False)]
    lista.append(achado("deputados", "nome", "Mesmo nome com ids diferentes (homônimos)",
                        len(nomes_rep), len(unicos), "Manter: o id é a chave, não o nome.",
                        ", ".join(nomes_rep["nome"].unique()[:4])))

    # Deputados: partido de uriPartido fora da tabela de partidos
    ids_partidos = set(amostra["partidos"]["id"].astype(str))
    id_part_uri = id_da_uri(unicos["uriPartido"])
    n = (id_part_uri.notna() & ~id_part_uri.isin(ids_partidos)).sum()
    lista.append(achado("deputados", "uriPartido",
                        "Partido atual (uriPartido) não está na tabela de partidos",
                        n, len(unicos), "Usar a sigla da própria linha como partido atual."))
    partido_atual = dict(zip(unicos["id"], id_part_uri.map(
        amostra["partidos"].assign(id=amostra["partidos"]["id"].astype(str))
        .set_index("id")["sigla"])))

    # Proposições: ano diferente do ano da data de apresentação
    ano_data = pd.to_numeric(prop["dataApresentacao"].astype(str).str[:4], errors="coerce")
    n = (prop["ano"] != ano_data).sum()
    if n:
        lista.append(achado("proposicoes", "ano", "Ano diferente do ano da data de apresentação",
                            n, len(prop), "Manter os dois: `ano` é o da numeração oficial."))

    # Votações: dia de registro diferente do dia da votação
    dia_reg = vot["dataHoraRegistro"].astype(str).str[:10]
    n = (dia_reg != vot["data"].astype(str)).sum()
    lista.append(achado("votacoes", "dataHoraRegistro",
                        "Registrada em dia diferente do campo `data`", n, len(vot),
                        "Manter as duas: `data` é o dia da votação; `dataHoraRegistro` é "
                        "quando foi lançada no sistema. Usar `data` nas análises."))

    # Votações: aprovacao é 0/1 mas tem nulos
    n = vot["aprovacao"].isna().sum()
    lista.append(achado("votacoes", "aprovacao", "Resultado (aprovada?) ausente", n, len(vot),
                        "Converter 1/0 em verdadeiro/falso; manter nulo quando ausente."))

    # Votos: tipos de voto existentes
    tipos = votos["tipoVoto"].value_counts()
    lista.append(achado("votos", "tipoVoto", "Valores de voto existentes (conferência)",
                        0, len(votos),
                        "Manter os valores e criar `tipo_voto_padronizado` em minúsculas "
                        "sem acento (sim, nao, abstencao, obstrucao, artigo_17).",
                        ", ".join(f"{t} ({q})" for t, q in tipos.items())))

    # Votos: deputado de outra legislatura
    n = (votos["deputado_idLegislatura"] != legislatura_atual).sum()
    lista.append(achado("votos", "deputado_idLegislatura",
                        f"Voto de deputado fora da legislatura {legislatura_atual}",
                        n, len(votos), "Investigar caso a caso."))

    # Votos: partido no voto diferente do partido no cadastro
    partido_cad = votos["deputado_id"].map(partido_atual)
    diferente = partido_cad.notna() & (partido_cad != votos["deputado_siglaPartido"])
    lista.append(achado("votos", "deputado_siglaPartido",
                        "Partido no voto diferente do partido atual no cadastro",
                        diferente.sum(), len(votos),
                        "Manter as duas: no voto é o partido NA DATA do voto (troca de "
                        "partido é real). Usar o do voto para análises de votação.",
                        ", ".join(sorted({f"{a}->{b}" for a, b in zip(
                            votos.loc[diferente, "deputado_siglaPartido"],
                            partido_cad[diferente])})[:5])))

    # Datas fora do período da amostra (a API devolveu algo além do pedido?)
    for nome, df, col in [("proposicoes", prop, "dataApresentacao"), ("votacoes", vot, "data")]:
        dia = df[col].astype(str).str[:10]
        n = (~dia.between(ini, fi)).sum()
        lista.append(achado(nome, col, "Registro fora do período pedido", n, len(df),
                            "Remover se houver."))

    # Colunas redundantes (URIs montadas a partir do id)
    lista.append(achado("todas", "uri, uriPartido, uriOrgao, uriEvento...",
                        "Colunas de URL redundantes com os ids", 0, 0,
                        "Extrair os ids que faltam (id_orgao, id_evento, id_proposicao, "
                        "id_partido) e manter as URIs só onde não há outra fonte do id."))
    return lista


# =============================================================================
# RELATÓRIO
# =============================================================================

def verificacoes_sem_problema(amostra):
    """Lista, por tabela, as verificações genéricas que NÃO encontraram nada.

    Tão importante quanto saber o que está errado é registrar o que foi
    conferido e está certo.
    """
    checagens = {
        "nulos": lambda df: sum(v.contar_nulos(df).values()),
        "textos vazios": lambda df: sum(v.contar_vazios(df).values()),
        "espaços sobrando": lambda df: sum(v.contar_espacos_extras(df).values()),
        "caracteres estranhos": lambda df: sum(v.contar_caracteres_estranhos(df).values()),
        "acentuação corrompida": lambda df: sum(v.contar_mojibake(df).values()),
        "números como texto": lambda df: len(v.colunas_numero_como_texto(df)),
        "tipos misturados": lambda df: len(v.tipos_misturados(df)),
        "linhas duplicadas": v.contar_duplicados_exatos,
    }
    linhas = []
    for nome, df in amostra.items():
        ok = [rotulo for rotulo, contar in checagens.items() if contar(df) == 0]
        if nome != "deputados" and v.contar_duplicados_por_chave(df, CHAVES[nome]) == 0:
            ok.append(f"chave repetida ({'+'.join(CHAVES[nome])})")
        for c in COLUNAS_DATA.get(nome, []):
            if len(v.formatos_de_data(df[c])) == 1:
                ok.append(f"formatos de data diferentes em `{c}`")
        linhas.append(f"- **{nome}:** nenhum caso de " + ", ".join(ok) + ".")
    return linhas


def formatar_pct(afetados, total):
    return f"{100 * afetados / total:.1f}%" if total else "-"


def escrever_relatorio(achados, amostra, manifesto, inicio, fim, caminho):
    """Gera o relatório em Markdown (texto com formatação simples, abre bem no VS Code)."""
    linhas = [
        "# Relatório de qualidade dos dados — amostra",
        "",
        f"- **Extração:** {manifesto['data_extracao']} · período completo "
        f"{manifesto['data_inicio']} a {manifesto['data_fim']} ({manifesto['dias']} dias)",
        f"- **Amostra analisada:** {inicio} a {fim} (primeiros {config.DIAS_AMOSTRA} dias)",
        "- **Fonte:** arquivos da camada bronze (dados crus da API, sem alteração)",
        "",
        "## Tamanho da amostra",
        "",
        "| Tabela | Linhas | Colunas | Observação |",
        "|---|---:|---:|---|",
    ]
    obs = {"deputados": "cadastro completo da legislatura (sem filtro de data)",
           "partidos": "cadastro completo (sem filtro de data)",
           "proposicoes": "apresentadas na amostra (PL, PEC, PLP, MPV)",
           "votacoes": "realizadas na amostra",
           "votos": "votos individuais das votações da amostra"}
    for nome, df in amostra.items():
        linhas.append(f"| {nome} | {len(df):,} | {df.shape[1]} | {obs[nome]} |")

    linhas += ["", "## Problemas encontrados", "",
               "Afetados = quantos registros têm o problema. "
               "Linhas com 0 afetados foram checadas e estão OK (ficam para registro).", ""]

    for tabela in ["deputados", "partidos", "proposicoes", "votacoes", "votos", "todas"]:
        do_grupo = [a for a in achados if a["tabela"] == tabela]
        if not do_grupo:
            continue
        linhas += [f"### {tabela}", "",
                   "| # | Coluna | Problema | Afetados | % | Tratamento proposto |",
                   "|---|---|---|---:|---:|---|"]
        for i, a in enumerate(do_grupo, start=1):
            problema = a["problema"]
            if a["exemplo"]:
                problema += f"<br><sub>ex.: {a['exemplo'].replace('|', '/')}</sub>"
            linhas.append(f"| {i} | `{a['coluna']}` | {problema} | {a['afetados']:,} | "
                          f"{formatar_pct(a['afetados'], a['total'])} | {a['tratamento']} |")
        linhas.append("")

    contagens = manifesto["contagens"]
    linhas += [
        "## Observações do período completo (fora da amostra)",
        "",
        f"- **{contagens.get('votacoes_com_erro_404', 0)} votações** aparecem na listagem "
        "`/votacoes`, mas o endereço delas (`/votacoes/{id}` e `/votacoes/{id}/votos`) "
        "responde **404**: o erro é da fonte (confirmado repetindo a consulta). "
        "Nenhuma está na amostra de 30 dias. Tratamento: o mesmo do item "
        "\"endereço dá 404\" em votações.",
        f"- Só **{contagens.get('votacoes_com_votos_nominais', 0)} de "
        f"{contagens['votacoes']:,} votações** do período têm votos individuais. "
        "O restante é simbólico (comissões, requerimentos).",
        "",
        "## Verificações sem problema na amostra",
        "",
        *verificacoes_sem_problema(amostra),
        "",
        "## Tratamentos gerais (valem para todas as tabelas)",
        "",
        "1. **Nomes de colunas:** minúsculas, sem acento, separadas por `_` "
        "(ex.: `dataApresentacao` → `data_apresentacao`, `deputado_.siglaUf` → `deputado_sigla_uf`).",
        "2. **Textos:** remover espaços sobrando e caracteres invisíveis; texto vazio vira nulo.",
        "3. **Datas:** converter para datetime de verdade.",
        "4. **Duplicados:** remover, sempre registrando quantos saíram.",
        "5. **Nada é apagado por falta de correspondência** (exceto voto sem votação): "
        "em vez disso, criamos colunas de marcação (verdadeiro/falso), para a análise decidir.",
        "6. **Saída:** um arquivo por tabela em `data/silver/`, em Parquet e CSV.",
        "",
        "## Decisões para aprovar",
        "",
        "| # | Decisão | Proposta | Alternativa |",
        "|---|---|---|---|",
        "| A | Deputados com várias linhas (histórico de partidos) | 1 linha por deputado; "
        "partido atual vindo de `uriPartido`; histórico na coluna `partidos_na_legislatura` | "
        "Criar uma tabela extra `deputados_partidos` (1 linha por deputado × partido) |",
        "| B | Siglas de partidos extintos (PSC, PROS, PTB, PATRIOTA) e `S.PART.` | Manter a "
        "sigla + coluna de marcação; `S.PART.` vira nulo + `sem_partido` | Remover esses "
        "registros (perderíamos deputados que exerceram mandato) |",
        "| C | Votações de proposições fora da base (REQ, PLs antigos) | Manter + coluna "
        "`proposicao_na_base` | Remover (perderíamos ~28% das votações) |",
        "| D | Votações com 404 na API | Manter + coluna `votos_indisponiveis` | Remover |",
        "| E | `aprovacao` (1/0/nulo) | Booleano verdadeiro/falso, nulo quando ausente | "
        "Manter como número |",
        "| F | Fuso horário das datas | Sem fuso (a API não informa; é horário de Brasília) "
        "| Marcar explicitamente como America/Sao_Paulo |",
        "",
    ]
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text("\n".join(linhas), encoding="utf-8")


# =============================================================================
# PROGRAMA PRINCIPAL
# =============================================================================

def main():
    parser = argparse.ArgumentParser(description="Analisa a qualidade da amostra (30 dias).")
    parser.add_argument("--dias", type=int, default=config.DIAS_PADRAO,
                        help="qual extração usar (padrão: 180)")
    dias = parser.parse_args().dias

    log = configurar_log("analise_amostra")
    tabelas, manifesto = carregar_bronze(dias)
    inicio, fim = periodo_da_amostra(manifesto)
    log.info("Amostra: %s a %s", inicio, fim)

    amostra = recortar_amostra(tabelas, inicio, fim)
    for nome, df in amostra.items():
        log.info("Amostra | %-12s %8d linhas", nome, len(df))

    legislatura = int(tabelas["deputados"]["idLegislatura"].max())
    achados = []
    for nome, df in amostra.items():
        achados += analisar_generico(nome, df)
    achados += analisar_siglas(amostra)
    achados += analisar_relacionamentos(amostra, tabelas, manifesto["ids_votacoes_404"])
    achados += analisar_outros(amostra, inicio, fim, legislatura, manifesto["ids_votacoes_404"])

    caminho = config.PASTA_REPORTS / "relatorio_qualidade.md"
    escrever_relatorio(achados, amostra, manifesto, inicio, fim, caminho)
    log.info("%d verificações registradas, %d com problema. Relatório: %s",
             len(achados), sum(1 for a in achados if a["afetados"]), caminho)


if __name__ == "__main__":
    main()
