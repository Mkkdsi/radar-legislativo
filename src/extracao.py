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
import sys
import time
from datetime import date, timedelta

import requests
from sqlalchemy import text

from src import config
from src.banco import (ErroConfiguracao, criar_engine, diagnosticar, ler_url_banco, mascarar,
                       tabela_existe)
from src.utils import (acrescentar_linha_jsonl, buscar_json, buscar_todas_paginas,
                       carregar_bronze, configurar_log, dividir_em_janelas, ler_json,
                       ler_jsonl, salvar_json)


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
    """Filtros para VOTAÇÕES realizadas no período (plenário e comissões).

    Atenção (conferido em 08/12/2026): em /votacoes, o dataFim quase não inclui o próprio
    dia (com dataFim=2025-05-07 vieram 3 votações desse dia; com dataFim=2025-05-08, 228).
    Por isso pedimos UM DIA A MAIS: o dia extra repete na janela seguinte, e as repetições
    são removidas pelo id (ids_votacoes_baixadas e o tratamento).
    """
    return {
        "dataInicio": inicio.isoformat(),
        "dataFim": (fim + timedelta(days=1)).isoformat(),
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

def consolidar_bronze(pasta, periodo, log, destino=None):
    """Gera os arquivos finais da bronze, um por tabela, na pasta `destino`.

    Nome: <tabela>_<data da extração>_<N>d.json  (ex.: votacoes_2026-11-27_180d.json)
    Não removemos duplicados nem mudamos nada: a bronze é o retrato fiel da API.
    `destino`: data/bronze (padrão) ou a pasta própria de cada execução da rotina diária.
    """
    destino = destino or config.PASTA_BRONZE
    sufixo = f"{periodo['data_extracao']}_{periodo['dias']}d"
    contagens = {}

    for tabela in ["deputados", "partidos"]:
        dados = ler_json(pasta / f"{tabela}.json")
        salvar_json(dados, destino / f"{tabela}_{sufixo}.json")
        contagens[tabela] = len(dados)

    for tabela in ["proposicoes", "votacoes"]:
        dados = []
        for linha in ler_jsonl(pasta / f"{tabela}.jsonl"):
            dados.extend(linha["registros"])
        salvar_json(dados, destino / f"{tabela}_{sufixo}.json")
        contagens[tabela] = len(dados)

    # Votos: guardamos um item por votação, com os votos crus dentro de "dados".
    votos = ler_jsonl(pasta / "votos.jsonl")
    salvar_json(votos, destino / f"votos_{sufixo}.json")
    contagens["votos"] = sum(len(v["dados"]) for v in votos)
    contagens["votacoes_com_votos_nominais"] = sum(1 for v in votos if v["dados"])
    contagens["votacoes_com_erro_404"] = sum(1 for v in votos if v.get("erro_http") == 404)

    # Manifesto: um "recibo" da extração (quando, qual período, quantos registros).
    manifesto = {**periodo, "contagens": contagens}
    salvar_json(manifesto, destino / f"_manifesto_{sufixo}.json")

    for tabela, qtd in contagens.items():
        log.info("Bronze | %-28s %8d", tabela, qtd)
    return sufixo


# =============================================================================
# PASSO EXTRA: proposições referenciadas pelas votações
# =============================================================================

def id_proposicao_da_votacao(votacao):
    """Id (texto) da proposição em que a votação aconteceu, ou None.

    1º) `uriProposicaoObjeto`: o id é o número no fim da URI. A API só preenche
        esse campo em cerca de 30% das votações.
    2º) Se vier vazio, o próprio id da votação: "2655570-39" = votação nº 39 da
        proposição 2655570. Conferido na base: sempre que a URI existe, o número
        antes do traço é igual ao id dela.
    """
    uri = votacao.get("uriProposicaoObjeto")
    if uri:
        return uri.rstrip("/").split("/")[-1]
    partes = str(votacao.get("id") or "").split("-")
    if len(partes) == 2 and partes[0].isdigit() and partes[1].isdigit():
        return partes[0]
    return None


def ids_proposicoes_referenciadas(votacoes, proposicoes):
    """Ids de proposições votadas no período que NÃO estão na base de proposições.

    Devolve os ids sem repetir, como texto (ver id_proposicao_da_votacao).
    """
    ids_base = {str(p["id"]) for p in proposicoes}
    ids = []
    for votacao in votacoes:
        id_prop = id_proposicao_da_votacao(votacao)
        if id_prop and id_prop not in ids_base:
            ids.append(id_prop)
    return list(dict.fromkeys(ids))


def buscar_proposicoes_por_id(ids, progresso, log):
    """Busca cada id em /proposicoes/{id}, gravando linha a linha em `progresso` (.jsonl).

    Continua de onde parou: ids que já estão no arquivo de progresso não são buscados
    de novo. Um 404 fica registrado (dados = None) e não interrompe a busca.
    """
    feitas = {linha["id"] for linha in ler_jsonl(progresso)}
    faltam = [i for i in ids if i not in feitas]
    log.info("[extra] Proposições a buscar: %d no total, %d já buscadas, %d faltando.",
             len(ids), len(feitas & set(ids)), len(faltam))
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


def extrair_proposicoes_referenciadas(dias, log, pasta=None, ids_ja_na_base=()):
    """Busca em /proposicoes/{id} as proposições votadas que não vieram pelo filtro de data.

    Roda sobre a extração completa mais recente de `dias` dias (em `pasta`,
    padrão data/bronze) e grava proposicoes_referenciadas_<data>_<N>d.json.
    `ids_ja_na_base`: na rotina diária, as proposições que JÁ estão no banco não
    são buscadas de novo (decisão C: só as que faltam).
    Também continua de onde parou, com o mesmo esquema de progresso em .jsonl.
    """
    pasta = pasta or config.PASTA_BRONZE
    manifestos = sorted(pasta.glob(f"_manifesto_*_{dias}d.json"))
    if not manifestos:
        raise FileNotFoundError(f"Nenhuma extração completa de {dias} dias. Rode a extração antes.")
    manifesto = ler_json(manifestos[-1])
    sufixo = f"{manifesto['data_extracao']}_{dias}d"

    votacoes = ler_json(pasta / f"votacoes_{sufixo}.json")
    proposicoes = ler_json(pasta / f"proposicoes_{sufixo}.json")
    ja_na_base = {str(i) for i in ids_ja_na_base}
    ids = [i for i in ids_proposicoes_referenciadas(votacoes, proposicoes) if i not in ja_na_base]

    progresso = pasta / f"_em_andamento_referenciadas_{sufixo}.jsonl"
    buscar_proposicoes_por_id(ids, progresso, log)

    resultado = ler_jsonl(progresso)
    salvar_json(resultado, pasta / f"proposicoes_referenciadas_{sufixo}.json")

    recuperadas = sum(1 for r in resultado if r.get("dados"))
    manifesto["contagens"]["proposicoes_referenciadas_recuperadas"] = recuperadas
    manifesto["contagens"]["proposicoes_referenciadas_404"] = len(resultado) - recuperadas
    salvar_json(manifesto, manifestos[-1])
    # Apaga o arquivo de progresso: terminou. missing_ok=True porque, se não havia
    # nenhuma proposição para buscar (todas já estavam no banco), ele nem foi criado.
    progresso.unlink(missing_ok=True)
    log.info("[extra] Recuperadas: %d | sem correspondência (404): %d",
             recuperadas, len(resultado) - recuperadas)


# =============================================================================
# ROTINA DIÁRIA (extração incremental): API -> bronze -> silver -> Supabase
# =============================================================================

def preparar_pasta_janela(inicio, fim, log):
    """Pasta de progresso da rotina. Retoma só se for a MESMA janela; senão recomeça."""
    pasta = config.PASTA_BRONZE / "_em_andamento_incremental"
    periodo = {"dias": (fim - inicio).days + 1, "data_inicio": inicio.isoformat(),
               "data_fim": fim.isoformat(), "data_extracao": date.today().isoformat()}
    arquivo_periodo = pasta / "periodo.json"
    if arquivo_periodo.exists():
        anterior = ler_json(arquivo_periodo)
        if (anterior["data_inicio"], anterior["data_fim"]) == (periodo["data_inicio"],
                                                              periodo["data_fim"]):
            log.info("Extração inacabada da mesma janela encontrada: RETOMANDO.")
            return pasta, anterior
        log.info("Extração inacabada de OUTRA janela encontrada: descartada.")
        shutil.rmtree(pasta)
    salvar_json(periodo, arquivo_periodo)
    return pasta, periodo


def extrair_janela(inicio, fim, destino, ids_proposicoes_na_base, log):
    """Extrai da API só a janela [inicio, fim] e grava a bronze em `destino`.

    O que é buscado:
      - deputados e partidos: TUDO, sempre (são pequenas; pega trocas de partido)
      - proposições apresentadas na janela + as citadas por votações da janela
        que ainda não estão no banco (decisão C)
      - votações da janela e os votos de cada uma
    Devolve o tamanho da janela em dias (faz parte do nome dos arquivos).
    """
    pasta, periodo = preparar_pasta_janela(inicio, fim, log)
    janelas = dividir_em_janelas(inicio, fim, config.TAMANHO_JANELA)
    extrair_deputados(pasta, log)
    extrair_partidos(pasta, log)
    extrair_por_janelas("proposicoes", "/proposicoes", params_proposicoes,
                        janelas, pasta, log, "3/5")
    extrair_por_janelas("votacoes", "/votacoes", params_votacoes, janelas, pasta, log, "4/5")
    extrair_votos(pasta, log)
    consolidar_bronze(pasta, periodo, log, destino=destino)
    shutil.rmtree(pasta)
    extrair_proposicoes_referenciadas(periodo["dias"], log, pasta=destino,
                                      ids_ja_na_base=ids_proposicoes_na_base)
    return periodo["dias"]


def ids_no_banco(engine, schema, tabela):
    """Ids que já estão numa tabela do banco (vazio se a tabela ainda não existe)."""
    with engine.connect() as conexao:
        if not tabela_existe(conexao, schema, tabela):
            return set()
        return {linha[0] for linha in conexao.execute(text(f'SELECT id FROM {schema}."{tabela}"'))}


def descrever_plano(tipo, ultima, inicio, fim, log):
    """Mostra, em português, o que a execução vai buscar (usado também no --simular)."""
    janelas = dividir_em_janelas(inicio, fim, config.TAMANHO_JANELA)
    if tipo == "completa":
        log.info("Nenhuma carga com sucesso na tabela de controle: carga COMPLETA de %d dias.",
                 config.DIAS_PADRAO)
    else:
        log.info("Última carga com sucesso até: %s | margem de segurança: %d dias",
                 ultima, config.MARGEM_DIAS)
    log.info("Janela: %s a %s (%d dias, %d pedaço(s) de até %d dias)", inicio, fim,
             (fim - inicio).days + 1, len(janelas), config.TAMANHO_JANELA)
    log.info("Será buscado na API:")
    log.info("  - deputados da legislatura atual e partidos: tudo")
    log.info("  - proposições (%s) apresentadas de %s a %s",
             "/".join(config.TIPOS_PROPOSICAO), inicio, fim)
    log.info("  - votações de %s a %s e os votos de cada uma", inicio, fim)
    log.info("  - proposições citadas por essas votações que ainda não estão no banco")


def rodar_rotina(simular, schema_teste, log):
    """Lê o controle, calcula a janela, extrai, trata, faz o upsert e registra o resultado.

    Importados aqui dentro: só a rotina precisa de banco e de tratamento; a extração
    comum (python -m src.extracao) continua funcionando sem eles.
    """
    from src import carga, controle, storage
    from src.tratamento import conferir_silver, tratar_bronze

    nomes = config.schemas(teste=schema_teste)
    try:
        url = ler_url_banco()
    except ErroConfiguracao as erro:
        log.error("Configuração: %s", erro)  # nenhuma dessas mensagens contém o valor
        sys.exit(1)
    engine = criar_engine(url)
    id_execucao = None
    try:
        controle.preparar_banco(engine, nomes, log)
        with engine.connect() as conexao:
            execucoes = controle.ler_execucoes(conexao, nomes["controle"])
        ultima = controle.ultima_janela_com_sucesso(execucoes)
        tipo, inicio, fim = controle.calcular_janela(ultima, date.today())
        descrever_plano(tipo, ultima, inicio, fim, log)

        if simular:
            with engine.connect() as conexao:
                agora = conexao.execute(text("SELECT now()")).scalar()
                linhas = controle.contar_linhas(conexao, nomes["silver"])
            ativas = controle.execucoes_ativas(execucoes, agora)
            log.info("Outra execução em andamento agora? %s", "SIM" if ativas else "não")
            log.info("Cópia da bronze no Supabase Storage: %s",
                     "configurada" if storage.ler_config_storage() else
                     "NÃO configurada (no GitHub Actions isso seria erro)")
            log.info("Linhas hoje em %s: %s", nomes["silver"], linhas)
            log.info("SIMULAÇÃO: nada foi buscado na API nem gravado no banco.")
            return

        id_execucao = controle.iniciar_execucao(engine, nomes, tipo, inicio, fim, log)
        destino = (config.PASTA_BRONZE / "incremental"
                   / f"{date.today().isoformat()}_execucao_{id_execucao}")
        dias = extrair_janela(inicio, fim, destino,
                              ids_no_banco(engine, nomes["silver"], "proposicoes"), log)
        # Cópia da bronze no Supabase Storage ANTES do upsert: se o envio falhar,
        # a execução vira "falha" e o banco não muda (amanhã a janela cobre de novo).
        no_storage = storage.enviar_bronze(destino, log)

        bronze, manifesto = carregar_bronze(dias, pasta=destino)
        silver, _ = tratar_bronze(bronze, manifesto, log)
        problemas = conferir_silver(silver)
        for problema in problemas:
            log.warning("Verificação: %s", problema)
        log.info("Verificações da silver da janela: %d problema(s).", len(problemas))

        inseridas, atualizadas, recalculadas = carga.carregar_silver(
            engine, nomes["silver"], silver, log)
        observacao = (f"bronze em {destino.relative_to(config.RAIZ).as_posix()}; "
                      f"storage: {no_storage or 'não enviado'}; "
                      f"recalculadas {recalculadas}; problemas de verificação: {len(problemas)}")
        controle.finalizar_execucao(engine, nomes, id_execucao, "sucesso", inseridas,
                                    atualizadas, observacao=observacao)
        log.info("Execução #%d: SUCESSO. Novas: %d | atualizadas: %d", id_execucao,
                 sum(inseridas.values()), sum(atualizadas.values()))
    except Exception as erro:
        mensagem = mascarar(f"{type(erro).__name__}: {erro}", url)
        if id_execucao is not None:
            try:
                controle.finalizar_execucao(engine, nomes, id_execucao, "falha",
                                            erro=mensagem[:2000])
            except Exception:  # se nem o registro da falha funcionar, o log ainda avisa
                log.error("Não consegui registrar a falha na tabela de controle.")
        log.error("Falhou: %s", mensagem)
        log.error("Diagnóstico: %s", diagnosticar(erro))
        sys.exit(1)

    # Camada de IA: SÓ depois da carga confirmada. Se a IA falhar, vira aviso no log
    # e a carga de dados continua valendo (o que faltou é classificado amanhã).
    try:
        from src.classificacao_banco import classificar_na_rotina
        classificar_na_rotina(engine, nomes, id_execucao, log)
    except Exception as erro:  # proteção extra: a IA nunca derruba a rotina
        log.warning("Camada de IA não rodou: %s",
                    mascarar(f"{type(erro).__name__}: {erro}", url)[:500])

    # Camada gold: por último, para já incluir os temas novos da IA. É recriada numa
    # transação "tudo ou nada": se falhar, vira aviso, a carga continua valendo e a
    # gold do dia anterior continua de pé.
    try:
        from src.gold import construir_gold
        construir_gold(engine, nomes, log)
    except Exception as erro:  # a gold nunca derruba a rotina
        log.warning("Camada gold não foi atualizada (a carga está mantida e a gold anterior "
                    "continua valendo): %s",
                    mascarar(f"{type(erro).__name__}: {erro}", url)[:500])

    # Cota parlamentar: revisita os últimos meses de despesas dos deputados em exercício
    # (schema historico). Independente das outras camadas: se falhar, vira aviso.
    try:
        from src.despesas_deputados import nome_schema, rotina_despesas
        rotina_despesas(engine, nome_schema(teste=schema_teste), log)
    except Exception as erro:  # as despesas nunca derrubam a rotina
        log.warning("Despesas da cota parlamentar não foram atualizadas: %s",
                    mascarar(f"{type(erro).__name__}: {erro}", url)[:500])


# =============================================================================
# COMPLEMENTO: proposições votadas que ainda faltam no banco (rodar uma vez)
# =============================================================================

def sql_ids_proposicoes_faltando(silver):
    """Proposições citadas pelas votações do banco (campo da API ou número do id da
    votação) que NÃO estão em silver.proposicoes. Mesma regra de id_proposicao_da_votacao."""
    return (f"SELECT DISTINCT x.id_prop FROM ("
            f"  SELECT COALESCE(id_proposicao::text, "
            f"         CASE WHEN id ~ '^[0-9]+-[0-9]+$' THEN split_part(id, '-', 1) END) AS id_prop"
            f"  FROM {silver}.votacoes) x "
            f"WHERE x.id_prop IS NOT NULL AND NOT EXISTS "
            f"  (SELECT 1 FROM {silver}.proposicoes p WHERE p.id::text = x.id_prop) "
            f"ORDER BY 1")


def complementar_proposicoes(schema_teste, log):
    """Busca na API as proposições votadas que faltam no banco e faz o upsert na silver.

    Para que serve: até 01/12/2026 a extração só reconhecia a proposição pela URI
    (preenchida em ~30% das votações). Este comando completa o passado, uma vez.
    Daqui para a frente, a rotina diária já reconhece pelo id da votação.
    Bronze: data/bronze/complemento/<data>_proposicoes_votadas/ (e cópia no Storage).
    Pode rodar de novo: continua de onde parou e, se nada faltar, não busca nada.
    """
    import pandas as pd
    from src import carga, storage
    from src.tratamento import tratar_proposicoes

    nomes = config.schemas(teste=schema_teste)
    try:
        url = ler_url_banco()
    except ErroConfiguracao as erro:
        log.error("Configuração: %s", erro)
        sys.exit(1)
    engine = criar_engine(url)
    try:
        with engine.connect() as conexao:
            ids = list(conexao.execute(text(sql_ids_proposicoes_faltando(nomes["silver"])))
                       .scalars())
        log.info("Proposições votadas que faltam em %s.proposicoes: %d", nomes["silver"], len(ids))
        destino = (config.PASTA_BRONZE / "complemento"
                   / f"{date.today().isoformat()}_proposicoes_votadas")
        destino.mkdir(parents=True, exist_ok=True)
        progresso = destino / "_em_andamento.jsonl"
        buscar_proposicoes_por_id(ids, progresso, log)
        resultado = ler_jsonl(progresso)
        if not resultado:
            log.info("Nada a complementar.")
            return
        salvar_json(resultado, destino / "proposicoes_referenciadas.json")
        storage.enviar_bronze(destino, log)

        dados = [r["dados"] for r in resultado if r.get("dados")]
        log.info("Recuperadas: %d | sem correspondência (404): %d",
                 len(dados), len(resultado) - len(dados))
        proposicoes, _ = tratar_proposicoes(pd.DataFrame(), pd.DataFrame(dados), log)
        carga.carregar_silver(engine, nomes["silver"], {"proposicoes": proposicoes}, log)
        progresso.unlink(missing_ok=True)  # só depois da carga confirmada
        log.info("Complemento concluído. Próximos passos: python -m src.classificacao "
                 "(tema pela IA) e python -m src.gold.")
    except Exception as erro:
        log.error("Falhou: %s", mascarar(f"{type(erro).__name__}: {erro}", url))
        log.error("Diagnóstico: %s", diagnosticar(erro))
        sys.exit(1)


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
    parser.add_argument("--incremental", action="store_true",
                        help="rotina diária: busca desde a última carga com sucesso "
                             f"(- {config.MARGEM_DIAS} dias), trata e faz o upsert no Supabase")
    parser.add_argument("--simular", action="store_true",
                        help="mostra a janela e o que a rotina buscaria, sem buscar nem gravar")
    parser.add_argument("--complementar-proposicoes", action="store_true",
                        help="busca as proposições votadas que faltam no banco "
                             "(rodar uma vez) e faz o upsert na silver")
    parser.add_argument("--schema-teste", action="store_true",
                        help="rotina nos schemas de ensaio (silver_teste / controle_teste)")
    return parser.parse_args()


def main():
    args = ler_argumentos()
    if args.complementar_proposicoes:
        log = configurar_log("complemento_proposicoes")
        complementar_proposicoes(schema_teste=args.schema_teste, log=log)
        return
    if args.incremental or args.simular:
        log = configurar_log("rotina_diaria" if args.incremental else "rotina_simulacao")
        rodar_rotina(simular=args.simular and not args.incremental,
                     schema_teste=args.schema_teste, log=log)
        return

    dias = config.DIAS_TESTE if args.teste else args.dias
    log = configurar_log(f"extracao_{dias}d")
    if args.referenciadas:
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
