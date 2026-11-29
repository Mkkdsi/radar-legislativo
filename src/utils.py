"""
Funções reaproveitadas por várias etapas: log, requisições à API,
paginação, janelas de datas e leitura/escrita de arquivos.
"""
import json
import logging
import sys
import time
from datetime import datetime, timedelta

import requests

from src import config

# =============================================================================
# LOG
# =============================================================================

def configurar_log(nome_etapa):
    """Cria um logger que escreve ao mesmo tempo na tela e em logs/<etapa>_<data-hora>.log.

    Por que logging e não print?
      - cada linha ganha data/hora e nível (INFO, WARNING, ERROR);
      - fica tudo gravado em arquivo, então dá para ver depois o que aconteceu;
      - dá para mostrar só avisos/erros mudando um único parâmetro.
    """
    config.PASTA_LOGS.mkdir(parents=True, exist_ok=True)
    carimbo = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    arquivo_log = config.PASTA_LOGS / f"{nome_etapa}_{carimbo}.log"

    logger = logging.getLogger(nome_etapa)
    logger.setLevel(logging.INFO)
    logger.handlers.clear()  # evita linhas duplicadas se a função for chamada 2 vezes

    formato = logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s",
                                datefmt="%Y-%m-%d %H:%M:%S")

    tela = logging.StreamHandler(sys.stdout)
    tela.setFormatter(formato)
    arquivo = logging.FileHandler(arquivo_log, encoding="utf-8")
    arquivo.setFormatter(formato)

    logger.addHandler(tela)
    logger.addHandler(arquivo)
    logger.info("Log desta execução: %s", arquivo_log)
    return logger


# =============================================================================
# REQUISIÇÕES À API
# =============================================================================

# Uma "sessão" reaproveita a mesma conexão em todas as requisições (mais rápido).
_sessao = requests.Session()
_sessao.headers.update({"Accept": "application/json"})


class ErroTemporario(Exception):
    """Erro que vale a pena tentar de novo (API ocupada ou fora do ar por instantes)."""


def buscar_json(url, params=None, logger=None):
    """Faz UMA requisição GET e devolve o JSON (como dicionário Python).

    Se a conexão falhar, demorar demais, ou a API responder 429 ("vá mais devagar")
    ou 5xx (erro do servidor), espera um pouco e tenta de novo (até config.TENTATIVAS).
    """
    for tentativa in range(1, config.TENTATIVAS + 1):
        try:
            resposta = _sessao.get(url, params=params, timeout=config.TIMEOUT_SEGUNDOS)
            if resposta.status_code == 429 or resposta.status_code >= 500:
                raise ErroTemporario(f"HTTP {resposta.status_code}")
            # Outros erros (ex.: 400 = pedido inválido) não melhoram tentando de novo.
            resposta.raise_for_status()
            time.sleep(config.PAUSA_SEGUNDOS)  # pausa educada entre requisições
            return resposta.json()

        except (requests.ConnectionError, requests.Timeout, ErroTemporario) as erro:
            if tentativa == config.TENTATIVAS:
                raise  # esgotou as tentativas: desiste e mostra o erro
            espera = 5 * tentativa  # espera cada vez mais: 5 s, 10 s, 15 s...
            if logger:
                logger.warning("Erro (%s) em %s. Tentativa %d/%d; esperando %d s...",
                               erro, url, tentativa, config.TENTATIVAS, espera)
            time.sleep(espera)


def link_proxima_pagina(resposta_json):
    """Procura, nos 'links' da resposta, o de rel='next'. Devolve a URL ou None."""
    for link in resposta_json.get("links", []):
        if link.get("rel") == "next":
            return link.get("href")
    return None


def buscar_todas_paginas(caminho, params=None, logger=None):
    """Busca TODAS as páginas de um endpoint e devolve a lista completa de registros.

    A API devolve no máximo 100 registros por vez. Cada resposta traz:
      - "dados": os registros desta página
      - "links": o link "next" aponta para a próxima página (se houver)
    """
    params = dict(params or {})          # cópia, para não alterar o dicionário original
    params["itens"] = config.ITENS_POR_PAGINA
    url = config.URL_BASE + caminho
    registros = []

    while url:
        resposta = buscar_json(url, params, logger)
        registros.extend(resposta.get("dados", []))
        url = link_proxima_pagina(resposta)
        # O link "next" já traz todos os filtros dentro da própria URL,
        # então não mandamos params de novo (senão eles se repetiriam).
        params = None

    return registros


# =============================================================================
# DATAS
# =============================================================================

def dividir_em_janelas(inicio, fim, tamanho_dias):
    """Divide o período [inicio, fim] em pedaços de no máximo `tamanho_dias` dias.

    Exemplo: 1 a 70 de um mês com janelas de 30 -> (1-30), (31-60), (61-70).
    """
    janelas = []
    atual = inicio
    while atual <= fim:
        fim_janela = min(atual + timedelta(days=tamanho_dias - 1), fim)
        janelas.append((atual, fim_janela))
        atual = fim_janela + timedelta(days=1)
    return janelas


# =============================================================================
# ARQUIVOS
# =============================================================================

def salvar_json(objeto, caminho):
    """Salva um objeto Python em JSON legível (com acentos preservados)."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(objeto, f, ensure_ascii=False, indent=1)


def ler_json(caminho):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def acrescentar_linha_jsonl(objeto, caminho):
    """Acrescenta UMA linha JSON no fim do arquivo (formato JSON Lines).

    Usamos isso para salvar o progresso: cada parte concluída vira uma linha.
    Se o programa parar, as linhas já gravadas continuam lá.
    """
    with open(caminho, "a", encoding="utf-8") as f:
        f.write(json.dumps(objeto, ensure_ascii=False) + "\n")


def ler_jsonl(caminho):
    """Lê um arquivo JSON Lines e devolve uma lista com um objeto por linha."""
    if not caminho.exists():
        return []
    linhas = []
    with open(caminho, encoding="utf-8") as f:
        for linha in f:
            linha = linha.strip()
            if linha:
                try:
                    linhas.append(json.loads(linha))
                except json.JSONDecodeError:
                    # Linha cortada no meio (programa parou enquanto gravava): ignoramos,
                    # e essa parte será baixada de novo.
                    pass
    return linhas


def carregar_bronze(dias, pasta=None):
    """Lê os 5 arquivos bronze mais recentes de um período e devolve DataFrames.

    `pasta`: onde procurar (padrão data/bronze; a rotina diária usa uma pasta por execução).

    Devolve (tabelas, manifesto), onde tabelas é um dicionário
    {"deputados": DataFrame, "partidos": DataFrame, ...}.

    Os votos vêm "aninhados" na bronze (o deputado fica dentro do voto).
    Aqui eles são "achatados": deputado_.id vira a coluna deputado_id, etc.
    Isso só muda o formato da tabela, não os valores.
    """
    import pandas as pd  # importado aqui porque só esta função usa pandas

    pasta = pasta or config.PASTA_BRONZE
    manifestos = sorted(pasta.glob(f"_manifesto_*_{dias}d.json"))
    if not manifestos:
        raise FileNotFoundError(f"Nenhuma extração completa de {dias} dias em {pasta}.")
    manifesto = ler_json(manifestos[-1])
    sufixo = f"{manifesto['data_extracao']}_{dias}d"

    tabelas = {}
    for tabela in ["deputados", "partidos", "proposicoes", "votacoes"]:
        tabelas[tabela] = pd.DataFrame(ler_json(pasta / f"{tabela}_{sufixo}.json"))

    linhas_votos = []
    manifesto["ids_votacoes_404"] = []  # votações cujo endereço de votos deu 404
    for item in ler_json(pasta / f"votos_{sufixo}.json"):
        if item.get("erro_http") == 404:
            manifesto["ids_votacoes_404"].append(item["idVotacao"])
        for voto in item["dados"]:
            linhas_votos.append({"idVotacao": item["idVotacao"], **voto})
    votos = pd.json_normalize(linhas_votos)
    votos.columns = [c.replace("deputado_.", "deputado_") for c in votos.columns]
    tabelas["votos"] = votos

    # Proposições buscadas uma a uma por serem referenciadas em votações (se já baixadas)
    arquivo_ref = pasta / f"proposicoes_referenciadas_{sufixo}.json"
    referenciadas = ler_json(arquivo_ref) if arquivo_ref.exists() else []
    tabelas["proposicoes_referenciadas"] = pd.DataFrame(
        [r["dados"] for r in referenciadas if r.get("dados")])
    manifesto["ids_proposicoes_404"] = [r["id"] for r in referenciadas if not r.get("dados")]

    return tabelas, manifesto
