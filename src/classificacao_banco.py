"""
CAMADA DE IA no banco: classificação completa, temas oficiais, rotina diária e resumo.

A parte de IA (prompt, chamada ao Gemini, validação) fica em src/classificacao.py.
Este arquivo decide O QUE classificar, grava o resultado e registra tokens e custo.

Regras principais:
  - Só é classificado o que ainda não tem linha na versão atual do prompt + modelo
    (ou cuja ementa mudou). Rodar de novo não gasta nada.
  - Cada lote é gravado assim que volta: se parar no meio, continua de onde parou.
  - Respeita os limites do free tier: pausa entre chamadas e para quando a cota
    do dia acaba (status "limite_diario"); a próxima execução continua.
  - Projetos (PL, PLP, MPV, PEC) vão primeiro para a IA; depois REQ e SLD.
  - HERANÇA: um requerimento (REQ) que cita um projeto da base ("Requer urgência para
    o PL nº 849/2025") não vai para a IA: copia o tema do projeto (origem_tema =
    'heranca'). Assim o pedido de urgência fica com o mesmo tema do projeto.
"""
import json
import re
import time

from sqlalchemy import text

from src import config
from src.banco import executar_script_sql
from src.classificacao import (ErroConfiguracaoIA, LimiteDiarioAtingido, buscar_temas_oficiais,
                               carregar_prompt, classificar_lote, criar_cliente, hash_ementa,
                               ler_chave_gemini)
from src.temas import TEMAS, concordancia

TABELA_CLASSIFICACAO = "proposicoes_classificacao_ia"
TABELA_TEMAS_OFICIAIS = "proposicoes_temas_oficiais"


# =============================================================================
# FUNÇÕES PURAS (sem banco e sem API: testadas em tests/test_classificacao_banco.py)
# =============================================================================

def selecionar_pendentes(proposicoes, hashes_classificados):
    """Quais proposições precisam ser classificadas.

    `proposicoes`: lista de dicionários (id, sigla_tipo, ementa).
    `hashes_classificados`: {id: hash_ementa} já gravados na versão atual.
    Pendente = nunca classificada nesta versão OU a ementa mudou desde então.
    """
    return [p for p in proposicoes
            if hashes_classificados.get(int(p["id"])) != hash_ementa(p["ementa"])]


# "PL nº 849/2025", "Projeto de Lei 2898 de 2025", "PL n.º 4.921/2026", "PL nº 957, de 2024"
PADRAO_PROJETO_CITADO = re.compile(
    r"\b(Projeto de Lei Complementar|Projeto de Lei|Proposta de Emenda (?:à|a) Constitui[çc][ãa]o"
    r"|Medida Provis[óo]ria|PLP|PEC|MPV|PL)\b\s*(?:n\.?\s*[º°o]?\s*\.?\s*)?"
    r"(\d{1,3}(?:\.\d{3})+|\d+)\s*(?:/|,?\s+de\s+)(\d{4})\b",
    re.IGNORECASE)
SIGLA_POR_NOME = {"projeto de lei complementar": "PLP", "projeto de lei": "PL",
                  "medida provisória": "MPV", "medida provisoria": "MPV"}


def projeto_citado(ementa):
    """Primeiro projeto citado na ementa -> (sigla, numero, ano), ou None.

    "Requer urgência para o PL nº 4.921/2026" -> ("PL", 4921, 2026)
    """
    achado = PADRAO_PROJETO_CITADO.search(ementa or "")
    if not achado:
        return None
    nome = achado.group(1).lower()
    sigla = "PEC" if nome.startswith("proposta") else SIGLA_POR_NOME.get(nome, nome.upper())
    return sigla, int(achado.group(2).replace(".", "")), int(achado.group(3))


def separar_herdeiros(proposicoes, projetos):
    """Separa quem herda o tema de um projeto e quem vai para a IA.

    `proposicoes`: lista de dicionários (id, sigla_tipo, ementa).
    `projetos`: {(sigla, numero, ano): id} dos projetos da base.
    Devolve (para_ia, herdeiros), onde herdeiros = {id: id_do_projeto}.
    Só os tipos de config.TIPOS_HERDAM_TEMA herdam; ninguém herda de si mesmo.
    """
    para_ia, herdeiros = [], {}
    for p in proposicoes:
        citado = (projeto_citado(p["ementa"])
                  if p["sigla_tipo"] in config.TIPOS_HERDAM_TEMA else None)
        id_projeto = projetos.get(citado) if citado else None
        if id_projeto is not None and int(id_projeto) != int(p["id"]):
            herdeiros[int(p["id"])] = int(id_projeto)
        else:
            para_ia.append(p)
    return para_ia, herdeiros


def ordenar_para_ia(pendentes):
    """Projetos primeiro (se a cota do dia acabar, o mais importante já foi), depois o resto."""
    return sorted(pendentes, key=lambda p: (p["sigla_tipo"] not in config.TIPOS_PROJETO,
                                            int(p["id"])))


def dividir_em_lotes(itens, tamanho):
    """[1..45] com tamanho 20 -> [1..20], [21..40], [41..45]."""
    return [itens[i:i + tamanho] for i in range(0, len(itens), tamanho)]


def espera_ate_proxima_chamada(segundos_desde_ultima, por_minuto):
    """Quanto esperar para não passar de `por_minuto` chamadas por minuto."""
    intervalo = 60.0 / por_minuto
    return max(0.0, intervalo - segundos_desde_ultima)


def cabe_na_cota(chamadas_hoje, limite_diario, reserva=2):
    """Ainda dá para fazer um lote hoje? Um lote pode usar 2 chamadas (nova tentativa)."""
    return chamadas_hoje + reserva <= limite_diario


def status_final(total_lotes, lotes_feitos, com_erro, parou_por_limite):
    """Status da execução a partir do que aconteceu."""
    if parou_por_limite:
        return "limite_diario"
    if com_erro or lotes_feitos < total_lotes:
        return "parcial"
    return "sucesso"


def resumir(classificacoes, temas_oficiais):
    """Números do resumo: por tema, por confiança e concordância com a Câmara.

    `classificacoes`: lista de dicionários (id_proposicao, tema_principal, confianca).
    `temas_oficiais`: {id_proposicao: [temas oficiais]}.
    """
    por_tema = {codigo: 0 for codigo in TEMAS}
    por_confianca = {"alta": 0, "media": 0, "baixa": 0}
    ampla = {"sim": 0, "comparadas": 0}
    estrita = {"sim": 0, "comparadas": 0}
    sem_tema_oficial = empate = 0
    for c in classificacoes:
        por_tema[c["tema_principal"]] += 1
        por_confianca[c["confianca"]] += 1
        resultado = concordancia(c["tema_principal"],
                                 temas_oficiais.get(c["id_proposicao"], []))
        if resultado is None:
            sem_tema_oficial += 1
            continue
        ampla["comparadas"] += 1
        ampla["sim"] += resultado["ampla"]
        if resultado["estrita"] is None:
            empate += 1
        else:
            estrita["comparadas"] += 1
            estrita["sim"] += resultado["estrita"]
    return {"total": len(classificacoes), "por_tema": por_tema,
            "por_confianca": por_confianca, "ampla": ampla, "estrita": estrita,
            "sem_tema_oficial": sem_tema_oficial, "empate_relevancia": empate}


# =============================================================================
# BANCO
# =============================================================================

def preparar_banco_ia(engine, nomes, log):
    """Cria as tabelas da Camada de IA (sql/classificacao_ia.sql). Idempotente."""
    with engine.begin() as conexao:
        executar_script_sql(conexao, config.PASTA_SQL / "controle.sql",
                            controle=nomes["controle"])
        executar_script_sql(conexao, config.PASTA_SQL / "classificacao_ia.sql",
                            silver=nomes["silver"], controle=nomes["controle"])
    log.info("Tabelas da Camada de IA prontas em %s e %s.", nomes["silver"], nomes["controle"])


def _tipos_sql(tipos=None):
    """('PL', 'PLP', ...) para o SQL. Vem do config (texto fixo, não de quem usa)."""
    tipos = config.TIPOS_CLASSIFICAR if tipos is None else tipos
    return "(" + ", ".join(f"'{t}'" for t in tipos) + ")"


def ler_projetos(conexao, schema_silver):
    """{(sigla, numero, ano): id} dos projetos da base (para a herança dos REQ)."""
    linhas = conexao.execute(text(
        f"SELECT sigla_tipo, numero::int, ano::int, id FROM {schema_silver}.proposicoes "
        f"WHERE sigla_tipo IN {_tipos_sql(config.TIPOS_PROJETO)} "
        "AND numero IS NOT NULL AND ano IS NOT NULL"))
    return {(s, int(n), int(a)): int(i) for s, n, a, i in linhas}


def sql_gravar_herancas(schema_silver):
    """Copia o tema do projeto (classificado PELA IA) para o requerimento herdeiro.
    Só atualiza o que mudou (o WHERE do ON CONFLICT)."""
    tabela = f"{schema_silver}.{TABELA_CLASSIFICACAO}"
    return (
        f"INSERT INTO {tabela} (id_proposicao, versao_prompt, modelo, tema_principal, "
        "temas_secundarios, resumo, confianca, hash_ementa, tokens_entrada, tokens_saida, "
        "custo_usd, origem_tema, id_proposicao_origem) "
        "SELECT h.id_proposicao, c.versao_prompt, c.modelo, c.tema_principal, "
        "c.temas_secundarios, 'Requerimento sobre o ' || p.sigla_tipo || ' ' || p.numero "
        "|| '/' || p.ano || ' - ' || c.resumo, c.confianca, h.hash_ementa, 0, 0, 0, "
        "'heranca', h.id_origem "
        "FROM json_to_recordset(CAST(:dados AS json)) "
        "AS h(id_proposicao bigint, id_origem bigint, hash_ementa text) "
        f"JOIN {tabela} c ON c.id_proposicao = h.id_origem AND c.versao_prompt = :v "
        "AND c.modelo = :m AND c.origem_tema = 'ia' "
        f"JOIN {schema_silver}.proposicoes p ON p.id = h.id_origem "
        "ON CONFLICT (id_proposicao, versao_prompt, modelo) DO UPDATE SET "
        "tema_principal = EXCLUDED.tema_principal, "
        "temas_secundarios = EXCLUDED.temas_secundarios, resumo = EXCLUDED.resumo, "
        "confianca = EXCLUDED.confianca, hash_ementa = EXCLUDED.hash_ementa, "
        "tokens_entrada = 0, tokens_saida = 0, custo_usd = 0, origem_tema = 'heranca', "
        "id_proposicao_origem = EXCLUDED.id_proposicao_origem, classificado_em = now(), "
        "id_execucao_ia = NULL "
        f"WHERE ({tabela}.tema_principal, {tabela}.temas_secundarios, {tabela}.resumo, "
        f"{tabela}.confianca, {tabela}.origem_tema, {tabela}.id_proposicao_origem) "
        "IS DISTINCT FROM (EXCLUDED.tema_principal, EXCLUDED.temas_secundarios, "
        "EXCLUDED.resumo, EXCLUDED.confianca, EXCLUDED.origem_tema, "
        "EXCLUDED.id_proposicao_origem)")


def herdar_temas(engine, nomes, herdeiros, proposicoes, log):
    """Grava as heranças. Roda DEPOIS da IA, para já pegar os projetos classificados hoje.
    Herdeiro cujo projeto ainda não tem tema fica para a próxima execução."""
    if not herdeiros:
        return 0
    hashes = {int(p["id"]): hash_ementa(p["ementa"]) for p in proposicoes
              if int(p["id"]) in herdeiros}
    dados = [{"id_proposicao": i, "id_origem": o, "hash_ementa": hashes[i]}
             for i, o in herdeiros.items()]
    with engine.begin() as conexao:
        mudaram = conexao.execute(text(sql_gravar_herancas(nomes["silver"])),
                                  {"dados": json.dumps(dados), "v": config.VERSAO_PROMPT,
                                   "m": config.MODELO_IA}).rowcount
    log.info("Herança de tema: %d requerimento(s) citam um projeto da base; %d gravado(s) "
             "ou atualizado(s) agora (custo zero).", len(herdeiros), mudaram)
    return mudaram


def ler_proposicoes_classificaveis(conexao, schema_silver):
    linhas = conexao.execute(text(
        f"SELECT id, sigla_tipo, ementa FROM {schema_silver}.proposicoes "
        f"WHERE sigla_tipo IN {_tipos_sql()} AND ementa IS NOT NULL ORDER BY id")).mappings()
    return [dict(l) for l in linhas]


def ler_hashes_classificados(conexao, schema_silver):
    linhas = conexao.execute(text(
        f"SELECT id_proposicao, hash_ementa FROM {schema_silver}.{TABELA_CLASSIFICACAO} "
        "WHERE versao_prompt = :v AND modelo = :m"),
        {"v": config.VERSAO_PROMPT, "m": config.MODELO_IA}).all()
    return {int(i): h for i, h in linhas}


def chamadas_hoje(conexao, schema_controle):
    """Chamadas ao Gemini já feitas no "dia" da cota (meia-noite no horário do Pacífico)."""
    return conexao.execute(text(
        f"SELECT coalesce(sum(chamadas), 0) FROM {schema_controle}.execucoes_ia "
        "WHERE modelo = :m AND (iniciada_em AT TIME ZONE :fuso)::date = "
        "(now() AT TIME ZONE :fuso)::date"),
        {"m": config.MODELO_IA, "fuso": config.FUSO_COTA_GEMINI}).scalar()


def iniciar_execucao_ia(engine, nomes, id_execucao=None):
    with engine.begin() as conexao:
        return conexao.execute(text(
            f"INSERT INTO {nomes['controle']}.execucoes_ia (id_execucao, modelo, versao_prompt) "
            "VALUES (:e, :m, :v) RETURNING id_execucao_ia"),
            {"e": id_execucao, "m": config.MODELO_IA, "v": config.VERSAO_PROMPT}).scalar()


def atualizar_execucao_ia(conexao, schema_controle, id_ia, totais, status=None, mensagem=None):
    """Grava os totais da execução (a cada lote, para o progresso não se perder)."""
    terminou = status not in (None, "em_andamento")
    conexao.execute(text(
        f"UPDATE {schema_controle}.execucoes_ia SET chamadas = :ch, "
        "proposicoes_classificadas = :ok, proposicoes_com_erro = :er, tokens_entrada = :te, "
        "tokens_saida = :ts, custo_usd = :cu, status = coalesce(:st, status), "
        "mensagem = coalesce(:msg, mensagem), "
        "terminada_em = CASE WHEN :fim THEN now() ELSE terminada_em END "
        "WHERE id_execucao_ia = :id"),
        {"ch": totais["chamadas"], "ok": totais["classificadas"], "er": totais["com_erro"],
         "te": totais["entrada"], "ts": totais["saida"], "cu": round(totais["custo_usd"], 6),
         "st": status, "msg": mensagem, "fim": terminou, "id": id_ia})


def gravar_classificacoes(conexao, schema_silver, resultados, id_ia):
    """Upsert das classificações (a mesma proposição + versão + modelo é substituída)."""
    sql = text(
        f"INSERT INTO {schema_silver}.{TABELA_CLASSIFICACAO} (id_proposicao, versao_prompt, "
        "modelo, tema_principal, temas_secundarios, resumo, confianca, hash_ementa, "
        "tokens_entrada, tokens_saida, custo_usd, id_execucao_ia) VALUES (:id_proposicao, "
        ":versao_prompt, :modelo, :tema_principal, CAST(:temas_secundarios AS text[]), :resumo, "
        ":confianca, :hash_ementa, :tokens_entrada, :tokens_saida, :custo_usd, :id_ia) "
        "ON CONFLICT (id_proposicao, versao_prompt, modelo) DO UPDATE SET "
        "tema_principal = EXCLUDED.tema_principal, "
        "temas_secundarios = EXCLUDED.temas_secundarios, resumo = EXCLUDED.resumo, "
        "confianca = EXCLUDED.confianca, hash_ementa = EXCLUDED.hash_ementa, "
        "tokens_entrada = EXCLUDED.tokens_entrada, tokens_saida = EXCLUDED.tokens_saida, "
        "custo_usd = EXCLUDED.custo_usd, classificado_em = now(), "
        "id_execucao_ia = EXCLUDED.id_execucao_ia")
    for r in resultados:
        conexao.execute(sql, {**r, "temas_secundarios": "{" + ",".join(r["temas_secundarios"])
                              + "}", "custo_usd": round(r["custo_usd"], 8), "id_ia": id_ia})


# =============================================================================
# CLASSIFICAÇÃO DAS PENDENTES
# =============================================================================

def classificar_pendentes(engine, nomes, log, limite=None, id_execucao=None,
                          esperar=time.sleep, relogio=time.monotonic):
    """Classifica tudo o que falta na versão atual. Devolve os totais (ou None se nada).

    `limite`: no máximo esta quantidade de proposições (útil para testar).
    `id_execucao`: execução da rotina diária que chamou (fica registrada).
    """
    with engine.connect() as conexao:
        todas = ler_proposicoes_classificaveis(conexao, nomes["silver"])
        hashes = ler_hashes_classificados(conexao, nomes["silver"])
        projetos = ler_projetos(conexao, nomes["silver"])
    para_ia, herdeiros = separar_herdeiros(todas, projetos)
    pendentes = ordenar_para_ia(selecionar_pendentes(para_ia, hashes))
    log.info("Proposições %s: %d | herdam o tema de um projeto: %d | já classificadas na "
             "versão %s (%s): %d | pendentes para a IA: %d",
             "/".join(config.TIPOS_CLASSIFICAR), len(todas), len(herdeiros),
             config.VERSAO_PROMPT, config.MODELO_IA, len(hashes), len(pendentes))
    if limite is not None:
        pendentes = pendentes[:limite]
    if not pendentes:
        log.info("Nada a classificar: nenhuma chamada à IA, nenhum token gasto.")
        herdar_temas(engine, nomes, herdeiros, todas, log)
        return None

    prompt = carregar_prompt()
    cliente = criar_cliente(ler_chave_gemini())
    lotes = dividir_em_lotes(pendentes, config.PROPOSICOES_POR_CHAMADA)
    id_ia = iniciar_execucao_ia(engine, nomes, id_execucao)
    totais = {"chamadas": 0, "classificadas": 0, "com_erro": 0, "entrada": 0, "saida": 0,
              "custo_usd": 0.0}
    with engine.connect() as conexao:
        ja_hoje = chamadas_hoje(conexao, nomes["controle"])  # inclui esta (ainda 0)
    log.info("Execução IA #%d: %d lote(s) de até %d. Chamadas hoje (cota): %d de %d.",
             id_ia, len(lotes), config.PROPOSICOES_POR_CHAMADA, ja_hoje,
             config.LIMITE_CHAMADAS_POR_DIA)

    parou_por_limite, lotes_feitos, ultima = False, 0, None
    try:
        for numero, lote in enumerate(lotes, start=1):
            if not cabe_na_cota(ja_hoje + totais["chamadas"], config.LIMITE_CHAMADAS_POR_DIA):
                log.warning("Cota diária configurada (%d chamadas) atingida: paro aqui e "
                            "continuo na próxima execução.", config.LIMITE_CHAMADAS_POR_DIA)
                parou_por_limite = True
                break
            if ultima is not None:
                esperar(espera_ate_proxima_chamada(relogio() - ultima,
                                                   config.LIMITE_CHAMADAS_POR_MINUTO))
            ultima = relogio()
            try:
                resultados, tokens, erros = classificar_lote(cliente, prompt, lote, log, esperar)
            except LimiteDiarioAtingido as erro:
                log.warning("%s", erro)
                parou_por_limite = True
                break

            totais["chamadas"] += tokens["chamadas"]
            totais["entrada"] += tokens["entrada"]
            totais["saida"] += tokens["saida"]
            totais["custo_usd"] += sum(r["custo_usd"] for r in resultados)
            totais["classificadas"] += len(resultados)
            totais["com_erro"] += len(erros)
            with engine.begin() as conexao:   # grava o lote JÁ: se parar, não se perde
                gravar_classificacoes(conexao, nomes["silver"], resultados, id_ia)
                atualizar_execucao_ia(conexao, nomes["controle"], id_ia, totais)
            lotes_feitos += 1
            log.info("[lote %d/%d] classificadas: %d de %d | erros: %d | tokens: %d entrada, "
                     "%d saída | custo no plano pago até aqui: US$ %.4f", numero, len(lotes),
                     totais["classificadas"], len(pendentes), totais["com_erro"],
                     totais["entrada"], totais["saida"], totais["custo_usd"])
    except Exception as erro:
        with engine.begin() as conexao:
            atualizar_execucao_ia(conexao, nomes["controle"], id_ia, totais, status="falha",
                                  mensagem=f"{type(erro).__name__}: {erro}"[:2000])
        raise

    status = status_final(len(lotes), lotes_feitos, totais["com_erro"], parou_por_limite)
    with engine.begin() as conexao:
        atualizar_execucao_ia(conexao, nomes["controle"], id_ia, totais, status=status)
    herdar_temas(engine, nomes, herdeiros, todas, log)
    log.info("Execução IA #%d: %s. Classificadas %d, sem classificação %d, %d chamada(s), "
             "custo no plano pago US$ %.4f.", id_ia, status.upper(), totais["classificadas"],
             totais["com_erro"], totais["chamadas"], totais["custo_usd"])
    return {**totais, "status": status, "id_execucao_ia": id_ia}


# =============================================================================
# TEMAS OFICIAIS DA CÂMARA
# =============================================================================

def gravar_temas_oficiais(conexao, nomes, buscados):
    """`buscados`: {id_proposicao: [temas]}. Substitui os temas dessas proposições.

    Cada comando ao banco é uma "viagem" pela internet até o Supabase. Mandar uma linha
    por vez (centenas de viagens por lote) deixava a busca lenta. Por isso o lote inteiro
    vai num único texto JSON, e o próprio banco o transforma em linhas
    (json_to_recordset): 3 viagens por lote, seja qual for o tamanho.
    """
    ids = list(buscados)
    linhas = [{"id_proposicao": i, "cod_tema": t["codTema"], "tema": t["tema"],
               "relevancia": t.get("relevancia")}
              for i, temas in buscados.items() for t in temas]
    contagens = [{"id_proposicao": i, "qtd_temas": len(t)} for i, t in buscados.items()]
    conexao.execute(text(f"DELETE FROM {nomes['silver']}.{TABELA_TEMAS_OFICIAIS} "
                         "WHERE id_proposicao IN (SELECT (json_array_elements_text("
                         "CAST(:ids AS json)))::bigint)"), {"ids": json.dumps(ids)})
    conexao.execute(text(
        f"INSERT INTO {nomes['silver']}.{TABELA_TEMAS_OFICIAIS} "
        "(id_proposicao, cod_tema, tema, relevancia) SELECT * FROM json_to_recordset("
        "CAST(:dados AS json)) AS x(id_proposicao bigint, cod_tema integer, tema text, "
        "relevancia integer) ON CONFLICT DO NOTHING"),
        {"dados": json.dumps(linhas, ensure_ascii=False)})
    conexao.execute(text(
        f"INSERT INTO {nomes['controle']}.temas_oficiais_buscados (id_proposicao, qtd_temas) "
        "SELECT * FROM json_to_recordset(CAST(:dados AS json)) "
        "AS x(id_proposicao bigint, qtd_temas integer) "
        "ON CONFLICT (id_proposicao) DO UPDATE SET qtd_temas = EXCLUDED.qtd_temas, "
        "buscado_em = now()"), {"dados": json.dumps(contagens)})


def buscar_temas_oficiais_pendentes(engine, nomes, log, limite=None):
    """Busca na API da Câmara os temas das proposições que ainda não foram consultadas.

    Grava a cada config.LOTE_TEMAS_OFICIAIS proposições: se parar, continua de onde parou.
    """
    with engine.connect() as conexao:
        ids = [l[0] for l in conexao.execute(text(
            f"SELECT p.id FROM {nomes['silver']}.proposicoes p "
            f"LEFT JOIN {nomes['controle']}.temas_oficiais_buscados b ON b.id_proposicao = p.id "
            f"WHERE p.sigla_tipo IN {_tipos_sql(config.TIPOS_PROJETO)} "
            "AND b.id_proposicao IS NULL ORDER BY p.id"))]
    total_pendente = len(ids)
    if limite is not None:
        ids = ids[:limite]
    log.info("Temas oficiais: %d proposição(ões) ainda não consultada(s); buscando %d.",
             total_pendente, len(ids))
    for numero, lote in enumerate(dividir_em_lotes(ids, config.LOTE_TEMAS_OFICIAIS), start=1):
        buscados = {id_prop: buscar_temas_oficiais(id_prop, log) for id_prop in lote}
        with engine.begin() as conexao:
            gravar_temas_oficiais(conexao, nomes, buscados)
        feitas = min(numero * config.LOTE_TEMAS_OFICIAIS, len(ids))
        log.info("Temas oficiais: %d de %d consultadas.", feitas, len(ids))
    return len(ids)


# =============================================================================
# ROTINA DIÁRIA
# =============================================================================

def classificar_na_rotina(engine, nomes, id_execucao, log):
    """Etapa final da rotina diária: temas oficiais + classificação das novas.

    NUNCA derruba a rotina: a carga de dados já foi confirmada antes. Qualquer
    problema vira aviso no log, e o que faltou fica para a próxima execução.
    """
    try:
        chave = ler_chave_gemini()
    except ErroConfiguracaoIA as erro:
        log.warning("Camada de IA pulada: %s", erro)
        return None
    try:
        preparar_banco_ia(engine, nomes, log)
        buscar_temas_oficiais_pendentes(engine, nomes, log,
                                        limite=config.LIMITE_TEMAS_OFICIAIS_ROTINA)
        return classificar_pendentes(engine, nomes, log, id_execucao=id_execucao,
                                     limite=config.LIMITE_CLASSIFICACOES_ROTINA)
    except Exception as erro:
        mensagem = f"{type(erro).__name__}: {erro}".replace(chave, "***")
        log.warning("Camada de IA falhou (a carga de dados está mantida; o que faltou será "
                    "classificado na próxima execução): %s", mensagem[:500])
        return None


# =============================================================================
# RESUMO
# =============================================================================

def ler_dados_resumo(engine, nomes):
    """Classificações da versão atual, temas oficiais e custo acumulado."""
    with engine.connect() as conexao:
        classificacoes = [dict(l) for l in conexao.execute(text(
            f"SELECT c.id_proposicao, c.tema_principal, c.confianca, c.origem_tema, "
            f"p.sigla_tipo FROM {nomes['silver']}.{TABELA_CLASSIFICACAO} c "
            f"JOIN {nomes['silver']}.proposicoes p ON p.id = c.id_proposicao "
            "WHERE c.versao_prompt = :v AND c.modelo = :m"),
            {"v": config.VERSAO_PROMPT, "m": config.MODELO_IA}).mappings()]
        oficiais = {}
        for id_prop, tema, relevancia in conexao.execute(text(
                f"SELECT id_proposicao, tema, relevancia "
                f"FROM {nomes['silver']}.{TABELA_TEMAS_OFICIAIS}")):
            oficiais.setdefault(int(id_prop), []).append({"tema": tema, "relevancia": relevancia})
        custo = conexao.execute(text(
            f"SELECT count(*), coalesce(sum(chamadas), 0), coalesce(sum(tokens_entrada), 0), "
            f"coalesce(sum(tokens_saida), 0), coalesce(sum(custo_usd), 0) "
            f"FROM {nomes['controle']}.execucoes_ia WHERE versao_prompt = :v AND modelo = :m"),
            {"v": config.VERSAO_PROMPT, "m": config.MODELO_IA}).one()
        n_classificaveis = dict(conexao.execute(text(
            f"SELECT sigla_tipo, count(*) FROM {nomes['silver']}.proposicoes "
            f"WHERE sigla_tipo IN {_tipos_sql()} GROUP BY 1")).all())
    for c in classificacoes:
        c["id_proposicao"] = int(c["id_proposicao"])
    return classificacoes, oficiais, custo, n_classificaveis


def _pct(parte, todo):
    return f"{100 * parte / todo:.1f}%" if todo else "—"


def resumir_outros_tipos(classificacoes, n_por_tipo):
    """REQ e SLD: quantos têm tema, por origem (IA ou herança), e os temas mais comuns."""
    linhas = []
    for tipo in [t for t in config.TIPOS_CLASSIFICAR if t not in config.TIPOS_PROJETO]:
        do_tipo = [c for c in classificacoes if c["sigla_tipo"] == tipo]
        por_tema = {}
        for c in do_tipo:
            por_tema[c["tema_principal"]] = por_tema.get(c["tema_principal"], 0) + 1
        linhas.append({"tipo": tipo, "total": n_por_tipo.get(tipo, 0), "com_tema": len(do_tipo),
                       "ia": sum(c.get("origem_tema", "ia") == "ia" for c in do_tipo),
                       "heranca": sum(c.get("origem_tema") == "heranca" for c in do_tipo),
                       "top": sorted(por_tema.items(), key=lambda x: (-x[1], x[0]))[:3]})
    return linhas


def texto_outros_tipos(linhas):
    """Seção do resumo para REQ e SLD (fora da concordância com a Câmara)."""
    if not linhas:
        return ""
    saida = ["\n## Requerimentos (REQ) e sugestões de emenda à LDO (SLD)\n",
             "Ficam fora da concordância: a Câmara quase não dá tema oficial a esses tipos. "
             "Um REQ que cita um projeto da base **herda** o tema dele, sem chamar a IA.\n",
             "| Tipo | Na base | Com tema | Pela IA | Por herança | Temas mais comuns |",
             "|---|---|---|---|---|---|"]
    for l in linhas:
        top = ", ".join(f"{TEMAS[c]} ({q})" for c, q in l["top"]) or "—"
        saida.append(f"| {l['tipo']} | {l['total']} | {l['com_tema']} | {l['ia']} | "
                     f"{l['heranca']} | {top} |")
    return "\n".join(saida) + "\n"


def texto_resumo(r, custo, n_classificaveis, outros_tipos=None):
    """Markdown do resumo. `r` = números dos projetos; `outros_tipos` = REQ e SLD."""
    execucoes, chamadas, entrada, saida, custo_usd = custo
    preco = config.PRECOS_IA_USD[config.MODELO_IA]
    linhas = [
        f"# Resumo da classificação temática ({config.VERSAO_PROMPT}, {config.MODELO_IA})\n",
        f"- Classificadas: **{r['total']}** de {n_classificaveis} proposições "
        f"{'/'.join(config.TIPOS_PROJETO)} ({_pct(r['total'], n_classificaveis)})",
        f"- Execuções: {execucoes} | chamadas ao Gemini (todos os tipos): {chamadas} | "
        f"tokens: {entrada} de "
        f"entrada, {saida} de saída (com raciocínio)",
        f"- Custo real: **US$ 0** (free tier). Custo no plano pago: **US$ {float(custo_usd):.4f}** "
        f"(US$ {preco['entrada']} / {preco['saida']} por 1 milhão de tokens de entrada / saída)\n",
        "## Proposições por tema principal\n",
        "| Tema | Proposições | % |", "|---|---|---|",
    ]
    for codigo, qtd in sorted(r["por_tema"].items(), key=lambda x: -x[1]):
        linhas.append(f"| {TEMAS[codigo]} | {qtd} | {_pct(qtd, r['total'])} |")
    linhas += ["\n## Confiança\n", "| Confiança | Proposições | % |", "|---|---|---|"]
    for nivel, qtd in r["por_confianca"].items():
        linhas.append(f"| {nivel} | {qtd} | {_pct(qtd, r['total'])} |")
    a, e = r["ampla"], r["estrita"]
    linhas += [
        "\n## Concordância com os temas oficiais da Câmara\n",
        f"- **Ampla (métrica principal):** {a['sim']} de {a['comparadas']} "
        f"({_pct(a['sim'], a['comparadas'])}): o tema principal da IA está entre os temas "
        "oficiais (traduzidos para a nossa lista).",
        f"- **Estrita:** {e['sim']} de {e['comparadas']} ({_pct(e['sim'], e['comparadas'])}): "
        "o tema principal da IA é o tema oficial mais relevante. Só dá para medir quando a "
        "Câmara aponta UM tema mais relevante.",
        f"- Proposições com temas oficiais empatados em relevância (estrita não se aplica): "
        f"{r['empate_relevancia']} de {a['comparadas']} "
        f"({_pct(r['empate_relevancia'], a['comparadas'])}).",
        f"- Classificadas sem tema oficial (ou ainda não consultadas): {r['sem_tema_oficial']}.",
    ]
    return "\n".join(linhas) + "\n" + texto_outros_tipos(outros_tipos or [])


def gerar_resumo(engine, nomes, log):
    classificacoes, oficiais, custo, n_por_tipo = ler_dados_resumo(engine, nomes)
    projetos = [c for c in classificacoes if c["sigla_tipo"] in config.TIPOS_PROJETO]
    r = resumir(projetos, oficiais)
    n_projetos = sum(n_por_tipo.get(t, 0) for t in config.TIPOS_PROJETO)
    texto = texto_resumo(r, custo, n_projetos, resumir_outros_tipos(classificacoes, n_por_tipo))
    caminho = config.PASTA_REPORTS / f"classificacao_resumo_{config.VERSAO_PROMPT}.md"
    caminho.write_text(texto, encoding="utf-8")
    log.info("Resumo salvo em %s", caminho)
    return r, texto
