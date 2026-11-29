"""
ETAPA 1 - EXTRAÇÃO  ->  data/bronze

Baixa da API da Câmara: deputados, partidos, proposições, votações e votos,
e salva cada um num arquivo JSON separado, EXATAMENTE como veio da API.

Como rodar (a partir da raiz do projeto, com o venv ativado):
    python -m src.extracao --teste        # teste rápido: últimos 7 dias
    python -m src.extracao                # completo: últimos 180 dias
    python -m src.extracao --dias 60      # qualquer outro tamanho

Se a execução parar no meio, é só rodar o MESMO comando de novo:
ela continua de onde parou (o progresso fica em data/bronze/_em_andamento_<N>d/).
"""
import argparse
import shutil
import time
from datetime import date

import requests

from src import config
from src.utils import (acrescentar_linha_jsonl, buscar_json, buscar_todas_paginas,
                       configurar_log, dividir_em_janelas, ler_json, ler_jsonl,
                       salvar_json)


# =============================================================================
# CONTROLE DE PROGRESSO (para continuar de onde parou)
# =============================================================================

def preparar_pasta_progresso(dias, log):
    """Cria (ou reabre) a pasta de progresso desta extração.

    Se já existir uma extração de mesmo tamanho inacabada, reaproveitamos o
    MESMO período dela (mesmo que hoje seja outro dia), para não misturar dados.
    """
    pasta = config.PASTA_BRONZE / f"_em_andamento_{dias}d"
    arquivo_periodo = pasta / "periodo.json"

    if arquivo_periodo.exists():
        periodo = ler_json(arquivo_periodo)
        log.info("Encontrei uma extração inacabada: RETOMANDO de onde parou.")
    else:
        inicio, fim = config.calcular_periodo(dias)
        periodo = {
            "dias": dias,
            "data_inicio": inicio.isoformat(),
            "data_fim": fim.isoformat(),
            "data_extracao": date.today().isoformat(),
        }
        salvar_json(periodo, arquivo_periodo)
        log.info("Nova extração iniciada.")

    return pasta, periodo


# =============================================================================
# EXTRAÇÕES (uma função por tabela)
# =============================================================================

def extrair_deputados(pasta, log):
    """1. Deputados da legislatura atual (inclui suplentes que exerceram mandato)."""
    arquivo = pasta / "deputados.json"
    if arquivo.exists():
        log.info("[1/5] Deputados: já baixados, pulando.")
        return

    # A legislatura atual é a de maior id.
    resposta = buscar_json(config.URL_BASE + "/legislaturas",
                           {"ordem": "DESC", "ordenarPor": "id", "itens": 1}, log)
    id_legislatura = resposta["dados"][0]["id"]
    log.info("[1/5] Deputados da legislatura %s...", id_legislatura)

    deputados = buscar_todas_paginas("/deputados", {"idLegislatura": id_legislatura}, log)
    salvar_json(deputados, arquivo)
    log.info("[1/5] Deputados: %d registros.", len(deputados))


def extrair_partidos(pasta, log):
    """2. Partidos."""
    arquivo = pasta / "partidos.json"
    if arquivo.exists():
        log.info("[2/5] Partidos: já baixados, pulando.")
        return
    partidos = buscar_todas_paginas("/partidos", logger=log)
    salvar_json(partidos, arquivo)
    log.info("[2/5] Partidos: %d registros.", len(partidos))


def extrair_por_janelas(nome, caminho_api, montar_params, janelas, pasta, log, passo):
    """Baixa um endpoint janela por janela, salvando cada janela concluída.

    `montar_params` é uma função que recebe (inicio, fim) e devolve os filtros.
    O progresso fica em <pasta>/<nome>.jsonl: uma linha por janela concluída.
    """
    arquivo_progresso = pasta / f"{nome}.jsonl"
    feitas = {linha["janela"] for linha in ler_jsonl(arquivo_progresso)}

    for inicio, fim in janelas:
        chave = f"{inicio}_{fim}"
        if chave in feitas:
            log.info("[%s] %s: janela %s a %s já baixada, pulando.", passo, nome, inicio, fim)
            continue
        registros = buscar_todas_paginas(caminho_api, montar_params(inicio, fim), log)
        acrescentar_linha_jsonl({"janela": chave, "registros": registros}, arquivo_progresso)
        log.info("[%s] %s: janela %s a %s -> %d registros.",
                 passo, nome, inicio, fim, len(registros))


def params_proposicoes(inicio, fim):
    """Filtros para PROPOSIÇÕES APRESENTADAS no período.

    Atenção: em /proposicoes, os filtros dataInicio/dataFim trazem proposições
    que TRAMITARAM no período (inclusive de 2003, 2010...). Testamos isso na API.
    Para as APRESENTADAS no período, o filtro certo é dataApresentacaoInicio/Fim.
    """
    return {
        "dataApresentacaoInicio": inicio.isoformat(),
        "dataApresentacaoFim": fim.isoformat(),
        "siglaTipo": config.TIPOS_PROPOSICAO,  # vira siglaTipo=PL&siglaTipo=PEC&...
        "ordem": "ASC",
        "ordenarPor": "id",
    }


def params_votacoes(inicio, fim):
    """Filtros para VOTAÇÕES realizadas no período (plenário e comissões)."""
    return {
        "dataInicio": inicio.isoformat(),
        "dataFim": fim.isoformat(),
        "ordem": "ASC",
        "ordenarPor": "dataHoraRegistro",
    }


def ids_votacoes_baixadas(pasta):
    """Lê o progresso das votações e devolve a lista de ids (sem repetir, na ordem)."""
    ids = []
    for linha in ler_jsonl(pasta / "votacoes.jsonl"):
        for votacao in linha["registros"]:
            ids.append(votacao["id"])
    return list(dict.fromkeys(ids))  # remove repetidos mantendo a ordem


def extrair_votos(pasta, log):
    """5. Votos de cada deputado em cada votação.

    Só votações NOMINAIS (painel eletrônico) têm votos individuais.
    As simbólicas devolvem lista vazia: isso é normal e fica registrado.
    Progresso em votos.jsonl: uma linha por votação consultada.
    """
    arquivo_progresso = pasta / "votos.jsonl"
    feitas = {linha["idVotacao"] for linha in ler_jsonl(arquivo_progresso)}
    ids = ids_votacoes_baixadas(pasta)
    faltam = [i for i in ids if i not in feitas]
    log.info("[5/5] Votos: %d votações no total, %d já consultadas, %d faltando.",
             len(ids), len(feitas), len(faltam))

    inicio = time.time()
    for n, id_votacao in enumerate(faltam, start=1):
        try:
            resposta = buscar_json(f"{config.URL_BASE}/votacoes/{id_votacao}/votos", logger=log)
            linha = {"idVotacao": id_votacao, "dados": resposta.get("dados", [])}
        except requests.HTTPError as erro:
            # Descoberto na prática: algumas votações aparecem na lista de /votacoes,
            # mas o endereço delas responde 404 (não existe). Isso é um problema
            # da fonte, não do nosso código: registramos e seguimos em frente.
            if erro.response is None or erro.response.status_code != 404:
                raise  # outros erros continuam interrompendo
            log.warning("[5/5] Votação %s: API respondeu 404 (não encontrada). Registrado.",
                        id_votacao)
            linha = {"idVotacao": id_votacao, "dados": [], "erro_http": 404}
        acrescentar_linha_jsonl(linha, arquivo_progresso)

        # Progresso a cada 100 votações, com estimativa de tempo restante.
        if n % 100 == 0 or n == len(faltam):
            seg_por_item = (time.time() - inicio) / n
            restante_min = seg_por_item * (len(faltam) - n) / 60
            log.info("[5/5] Votos: %d/%d consultadas (~%.0f min restantes).",
                     n, len(faltam), restante_min)


# =============================================================================
# CONSOLIDAÇÃO: junta o progresso nos arquivos finais da bronze
# =============================================================================

def consolidar_bronze(pasta, periodo, log):
    """Gera os arquivos finais em data/bronze/, um por tabela.

    Nome: <tabela>_<data da extração>_<N>d.json  (ex.: votacoes_2026-11-27_180d.json)
    Não removemos duplicados nem mudamos nada: a bronze é o retrato fiel da API.
    """
    sufixo = f"{periodo['data_extracao']}_{periodo['dias']}d"
    contagens = {}

    for tabela in ["deputados", "partidos"]:
        dados = ler_json(pasta / f"{tabela}.json")
        salvar_json(dados, config.PASTA_BRONZE / f"{tabela}_{sufixo}.json")
        contagens[tabela] = len(dados)

    for tabela in ["proposicoes", "votacoes"]:
        dados = []
        for linha in ler_jsonl(pasta / f"{tabela}.jsonl"):
            dados.extend(linha["registros"])
        salvar_json(dados, config.PASTA_BRONZE / f"{tabela}_{sufixo}.json")
        contagens[tabela] = len(dados)

    # Votos: guardamos um item por votação, com os votos crus dentro de "dados".
    votos = ler_jsonl(pasta / "votos.jsonl")
    salvar_json(votos, config.PASTA_BRONZE / f"votos_{sufixo}.json")
    contagens["votos"] = sum(len(v["dados"]) for v in votos)
    contagens["votacoes_com_votos_nominais"] = sum(1 for v in votos if v["dados"])
    contagens["votacoes_com_erro_404"] = sum(1 for v in votos if v.get("erro_http") == 404)

    # Manifesto: um "recibo" da extração (quando, qual período, quantos registros).
    manifesto = {**periodo, "contagens": contagens}
    salvar_json(manifesto, config.PASTA_BRONZE / f"_manifesto_{sufixo}.json")

    for tabela, qtd in contagens.items():
        log.info("Bronze | %-28s %8d", tabela, qtd)
    return sufixo


# =============================================================================
# PASSO EXTRA: proposições referenciadas pelas votações
# =============================================================================

def ids_proposicoes_referenciadas(votacoes, proposicoes):
    """Ids de proposições votadas no período que NÃO estão na base de proposições.

    Cada votação aponta para a proposição votada em `uriProposicaoObjeto`
    (o id é o número no fim da URI). Devolve os ids sem repetir, como texto.
    """
    ids_base = {str(p["id"]) for p in proposicoes}
    ids = []
    for votacao in votacoes:
        uri = votacao.get("uriProposicaoObjeto")
        if uri:
            id_prop = uri.rstrip("/").split("/")[-1]
            if id_prop not in ids_base:
                ids.append(id_prop)
    return list(dict.fromkeys(ids))


def extrair_proposicoes_referenciadas(dias, log):
    """Busca em /proposicoes/{id} as proposições votadas que não vieram pelo filtro de data.

    Roda sobre a extração completa mais recente de `dias` dias e grava
    data/bronze/proposicoes_referenciadas_<data>_<N>d.json.
    Também continua de onde parou, com o mesmo esquema de progresso em .jsonl.
    """
    manifestos = sorted(config.PASTA_BRONZE.glob(f"_manifesto_*_{dias}d.json"))
    if not manifestos:
        raise FileNotFoundError(f"Nenhuma extração completa de {dias} dias. Rode a extração antes.")
    manifesto = ler_json(manifestos[-1])
    sufixo = f"{manifesto['data_extracao']}_{dias}d"

    votacoes = ler_json(config.PASTA_BRONZE / f"votacoes_{sufixo}.json")
    proposicoes = ler_json(config.PASTA_BRONZE / f"proposicoes_{sufixo}.json")
    ids = ids_proposicoes_referenciadas(votacoes, proposicoes)

    progresso = config.PASTA_BRONZE / f"_em_andamento_referenciadas_{sufixo}.jsonl"
    feitas = {linha["id"] for linha in ler_jsonl(progresso)}
    faltam = [i for i in ids if i not in feitas]
    log.info("[extra] Proposições referenciadas por votações: %d no total, %d já buscadas, "
             "%d faltando.", len(ids), len(feitas), len(faltam))

    inicio = time.time()
    for n, id_prop in enumerate(faltam, start=1):
        try:
            resposta = buscar_json(f"{config.URL_BASE}/proposicoes/{id_prop}", logger=log)
            linha = {"id": id_prop, "dados": resposta.get("dados")}
        except requests.HTTPError as erro:
            if erro.response is None or erro.response.status_code != 404:
                raise
            log.warning("[extra] Proposição %s: API respondeu 404. Registrado.", id_prop)
            linha = {"id": id_prop, "dados": None, "erro_http": 404}
        acrescentar_linha_jsonl(linha, progresso)
        if n % 100 == 0 or n == len(faltam):
            restante_min = (time.time() - inicio) / n * (len(faltam) - n) / 60
            log.info("[extra] %d/%d buscadas (~%.0f min restantes).", n, len(faltam), restante_min)

    resultado = ler_jsonl(progresso)
    salvar_json(resultado, config.PASTA_BRONZE / f"proposicoes_referenciadas_{sufixo}.json")

    recuperadas = sum(1 for r in resultado if r.get("dados"))
    manifesto["contagens"]["proposicoes_referenciadas_recuperadas"] = recuperadas
    manifesto["contagens"]["proposicoes_referenciadas_404"] = len(resultado) - recuperadas
    salvar_json(manifesto, manifestos[-1])
    progresso.unlink()  # apaga o arquivo de progresso: terminou
    log.info("[extra] Recuperadas: %d | sem correspondência (404): %d",
             recuperadas, len(resultado) - recuperadas)


# =============================================================================
# PROGRAMA PRINCIPAL
# =============================================================================

def ler_argumentos():
    parser = argparse.ArgumentParser(description="Extrai dados da API da Câmara para data/bronze.")
    parser.add_argument("--dias", type=int, default=config.DIAS_PADRAO,
                        help=f"tamanho do período em dias (padrão: {config.DIAS_PADRAO})")
    parser.add_argument("--teste", action="store_true",
                        help=f"atalho para um teste rápido de {config.DIAS_TESTE} dias")
    parser.add_argument("--referenciadas", action="store_true",
                        help="só busca as proposições referenciadas pelas votações "
                             "de uma extração já concluída")
    args = parser.parse_args()
    dias = config.DIAS_TESTE if args.teste else args.dias
    return dias, args.referenciadas


def main():
    dias, so_referenciadas = ler_argumentos()
    log = configurar_log(f"extracao_{dias}d")

    if so_referenciadas:
        extrair_proposicoes_referenciadas(dias, log)
        return
    inicio_execucao = time.time()

    pasta, periodo = preparar_pasta_progresso(dias, log)
    inicio = date.fromisoformat(periodo["data_inicio"])
    fim = date.fromisoformat(periodo["data_fim"])
    janelas = dividir_em_janelas(inicio, fim, config.TAMANHO_JANELA)
    log.info("Período: %s a %s (%d dias, %d janela(s) de até %d dias).",
             inicio, fim, dias, len(janelas), config.TAMANHO_JANELA)

    extrair_deputados(pasta, log)
    extrair_partidos(pasta, log)
    extrair_por_janelas("proposicoes", "/proposicoes", params_proposicoes,
                        janelas, pasta, log, "3/5")
    extrair_por_janelas("votacoes", "/votacoes", params_votacoes,
                        janelas, pasta, log, "4/5")
    extrair_votos(pasta, log)

    sufixo = consolidar_bronze(pasta, periodo, log)

    # Tudo certo: a pasta de progresso não é mais necessária.
    shutil.rmtree(pasta)

    # Passo extra: proposições votadas que não vieram pelo filtro de data.
    extrair_proposicoes_referenciadas(dias, log)
    minutos = (time.time() - inicio_execucao) / 60
    log.info("Extração concluída em %.1f min. Arquivos: data/bronze/*_%s.json", minutos, sufixo)


# Só roda main() quando executado diretamente (python -m src.extracao).
if __name__ == "__main__":
    main()
