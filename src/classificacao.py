"""
CAMADA DE IA - classificação temática das proposições (Gemini, free tier)

Cada proposição (PL, PLP, MPV, PEC) recebe, sempre com a mesma lista de temas
(src/temas.py) e o mesmo critério (prompts/classificacao_vN.md):
  tema_principal, temas_secundarios, resumo em linguagem simples e confiança.

Como rodar (a partir da raiz do projeto, com o venv ativado):
    python -m src.classificacao                    # classifica o que falta + resumo
    python -m src.classificacao --temas-oficiais   # busca os temas oficiais da Câmara
    python -m src.classificacao --resumo           # só o resumo (por tema, concordância, custo)
    python -m src.classificacao --limite 40        # no máximo 40 proposições (teste)
    python -m src.classificacao --piloto 2630724 2637474 ...   # piloto: só mostra, não grava
A rotina diária (python -m src.extracao --incremental) classifica as novas no fim.

A chave da API fica no .env (GEMINI_API_KEY) e NUNCA é impressa.
"""
import argparse
import hashlib
import json
import math
import os
import re
import time

from dotenv import load_dotenv

from src import config
from src.temas import CODIGOS_TEMAS, NIVEIS_CONFIANCA, TEMAS, concordancia
from src.utils import buscar_json, configurar_log


class ErroConfiguracaoIA(Exception):
    """Problema na configuração da IA (chave ausente, prompt inconsistente...)."""


class ErroIA(Exception):
    """A API do Gemini falhou mesmo depois das novas tentativas."""


class LimiteDiarioAtingido(Exception):
    """A cota DIÁRIA do free tier acabou: parar e continuar amanhã."""


# =============================================================================
# CHAVE DA API (lida do .env ou do ambiente, nunca mostrada)
# =============================================================================

def ler_chave_gemini():
    """Lê a chave do Gemini do .env (no PC) ou do ambiente (GitHub Actions)."""
    if config.ARQUIVO_ENV.exists():
        load_dotenv(config.ARQUIVO_ENV)
    chave = os.getenv(config.VARIAVEL_GEMINI, "").strip()
    if not chave:
        raise ErroConfiguracaoIA(
            f"A variável {config.VARIAVEL_GEMINI} não existe ou está vazia. Crie a chave em "
            "aistudio.google.com (Get API key), cole no .env e salve (Ctrl+S).")
    if "COLE_AQUI" in chave:
        raise ErroConfiguracaoIA(f"{config.VARIAVEL_GEMINI} ainda tem o texto modelo do "
                                 ".env.example. Cole a chave e salve o arquivo.")
    return chave


def criar_cliente(chave):
    """Cria o cliente do Gemini (importado aqui para os testes não dependerem dele)."""
    from google import genai
    return genai.Client(api_key=chave)


# =============================================================================
# PROMPT
# =============================================================================

def caminho_prompt(versao=None):
    return config.PASTA_PROMPTS / f"classificacao_{versao or config.VERSAO_PROMPT}.md"


def codigos_no_prompt(texto):
    """Códigos de tema listados no prompt (linhas no formato "- `codigo` — ...").

    O travessão (—) diferencia os temas das outras listas do prompt, como
    "- `alta`: ..." (confiança) e "- `ementa`: ..." (entrada), que usam dois-pontos.
    """
    return re.findall(r"^- `([a-z_]+)` — ", texto, flags=re.MULTILINE)


def carregar_prompt(versao=None):
    """Lê o prompt versionado e confere se ele traz exatamente os temas de src/temas.py.

    Se alguém editar a lista num lugar e esquecer o outro, a IA poderia responder
    um tema que a validação recusa (ou nunca usar um tema que existe). Melhor parar antes.
    """
    texto = caminho_prompt(versao).read_text(encoding="utf-8")
    codigos = codigos_no_prompt(texto)
    if sorted(codigos) != sorted(CODIGOS_TEMAS):
        raise ErroConfiguracaoIA(
            "Os temas do prompt não batem com src/temas.py. "
            f"Só no prompt: {sorted(set(codigos) - set(CODIGOS_TEMAS))}; "
            f"só em temas.py: {sorted(set(CODIGOS_TEMAS) - set(codigos))}.")
    return texto


def montar_entrada(proposicoes):
    """Monta o texto enviado à IA: uma lista JSON com id, tipo e ementa.

    `proposicoes`: lista de dicionários com as chaves id, sigla_tipo e ementa.
    ensure_ascii=False mantém os acentos legíveis (e gasta menos tokens que \\u00e7).
    """
    itens = [{"id_proposicao": int(p["id"]), "tipo": p["sigla_tipo"],
              "ementa": " ".join(str(p["ementa"]).split())}  # tira quebras de linha e espaços duplos
             for p in proposicoes]
    return json.dumps(itens, ensure_ascii=False)


def esquema_resposta():
    """Formato JSON que a API OBRIGA a IA a seguir (saída estruturada).

    Os "enum" fazem a própria API recusar qualquer tema fora da lista. Mesmo assim
    validamos de novo aqui (validar_resposta): nunca confiamos cegamente na resposta.
    """
    item = {
        "type": "object",
        "properties": {
            "id_proposicao": {"type": "integer"},
            "tema_principal": {"type": "string", "enum": CODIGOS_TEMAS},
            "temas_secundarios": {"type": "array", "maxItems": config.MAX_TEMAS_SECUNDARIOS,
                                  "items": {"type": "string", "enum": CODIGOS_TEMAS}},
            "resumo": {"type": "string"},
            "confianca": {"type": "string", "enum": NIVEIS_CONFIANCA},
        },
        "required": ["id_proposicao", "tema_principal", "temas_secundarios", "resumo",
                     "confianca"],
    }
    return {"type": "object",
            "properties": {"classificacoes": {"type": "array", "items": item}},
            "required": ["classificacoes"]}


# =============================================================================
# VALIDAÇÃO DA RESPOSTA
# =============================================================================

def validar_item(item):
    """Confere UMA classificação. Devolve a lista de problemas (vazia = válida)."""
    if not isinstance(item, dict):
        return ["o item não é um objeto JSON"]
    erros = []
    principal = item.get("tema_principal")
    if principal not in TEMAS:
        erros.append(f"tema_principal inválido: {principal!r}")

    secundarios = item.get("temas_secundarios")
    if not isinstance(secundarios, list):
        erros.append("temas_secundarios não é uma lista")
    else:
        if len(secundarios) > config.MAX_TEMAS_SECUNDARIOS:
            erros.append(f"mais de {config.MAX_TEMAS_SECUNDARIOS} temas secundários")
        invalidos = [t for t in secundarios if t not in TEMAS]
        if invalidos:
            erros.append(f"tema secundário inválido: {invalidos}")
        if len(set(secundarios)) != len(secundarios):
            erros.append("tema secundário repetido")
        if principal in secundarios:
            erros.append("tema secundário igual ao principal")

    resumo = item.get("resumo")
    if not isinstance(resumo, str) or not resumo.strip():
        erros.append("resumo vazio")
    elif len(resumo.strip()) > config.TAMANHO_MAX_RESUMO:
        erros.append(f"resumo com mais de {config.TAMANHO_MAX_RESUMO} caracteres")

    if item.get("confianca") not in NIVEIS_CONFIANCA:
        erros.append(f"confianca inválida: {item.get('confianca')!r}")
    return erros


def validar_resposta(texto, ids_esperados):
    """Lê o texto da IA e separa as classificações válidas das problemáticas.

    Devolve (validas, erros):
      - validas: {id_proposicao: item} das que passaram em todas as regras;
      - erros: {id_proposicao: "motivo"} das que faltaram ou vieram inválidas.
    Itens com id que não pedimos são ignorados (a IA não pode inventar proposição).
    """
    esperados = set(ids_esperados)
    try:
        dados = json.loads(texto)
    except (json.JSONDecodeError, TypeError):
        return {}, {i: "a resposta não é um JSON válido" for i in esperados}
    if not isinstance(dados, dict) or not isinstance(dados.get("classificacoes"), list):
        return {}, {i: "o JSON não tem a lista 'classificacoes'" for i in esperados}

    validas, erros = {}, {}
    for item in dados["classificacoes"]:
        id_prop = item.get("id_proposicao") if isinstance(item, dict) else None
        if not isinstance(id_prop, int) or id_prop not in esperados:
            continue
        if id_prop in validas or id_prop in erros:
            erros[id_prop] = "a proposição veio repetida na resposta"
            validas.pop(id_prop, None)
            continue
        problemas = validar_item(item)
        if problemas:
            erros[id_prop] = "; ".join(problemas)
        else:
            validas[id_prop] = {
                "tema_principal": item["tema_principal"],
                "temas_secundarios": list(item["temas_secundarios"]),
                "resumo": item["resumo"].strip(),
                "confianca": item["confianca"],
            }
    for id_prop in esperados - set(validas) - set(erros):
        erros[id_prop] = "a proposição não veio na resposta"
    return validas, erros


# =============================================================================
# TOKENS E CUSTO
# =============================================================================

def tokens_da_resposta(uso):
    """Extrai os tokens do `usage_metadata` do Gemini.

    "saida" soma a resposta e o raciocínio interno (thoughts), porque o Google
    cobra os dois pelo preço de saída.
    """
    entrada = getattr(uso, "prompt_token_count", None) or 0
    resposta = getattr(uso, "candidates_token_count", None) or 0
    raciocinio = getattr(uso, "thoughts_token_count", None) or 0
    return {"entrada": entrada, "saida": resposta + raciocinio, "raciocinio": raciocinio}


def calcular_custo(tokens_entrada, tokens_saida, modelo=None):
    """Quanto essas chamadas custariam no plano PAGO, em dólares."""
    preco = config.PRECOS_IA_USD[modelo or config.MODELO_IA]
    return (tokens_entrada * preco["entrada"] + tokens_saida * preco["saida"]) / 1_000_000


def estimar_tokens(n_proposicoes, tokens_fixos, entrada_por_prop, saida_por_prop,
                   por_chamada=None):
    """Estima tokens para classificar `n_proposicoes`, agrupadas em chamadas.

    As instruções (tokens_fixos) vão uma vez por CHAMADA; ementa e resposta, uma vez
    por PROPOSIÇÃO. Devolve {"chamadas", "entrada", "saida"}.
    """
    por_chamada = por_chamada or config.PROPOSICOES_POR_CHAMADA
    chamadas = math.ceil(n_proposicoes / por_chamada)
    return {"chamadas": chamadas,
            "entrada": round(chamadas * tokens_fixos + n_proposicoes * entrada_por_prop),
            "saida": round(n_proposicoes * saida_por_prop)}


def hash_ementa(ementa):
    """"Impressão digital" curta da ementa: se a Câmara corrigir o texto, muda."""
    return hashlib.sha256(" ".join(str(ementa).split()).encode("utf-8")).hexdigest()[:16]


# =============================================================================
# CHAMADA À API (com respeito aos limites do free tier)
# =============================================================================

def _segundos(texto):
    """Converte "53s" ou "1.5s" (formato do Google) em número. Inválido = None."""
    achado = re.fullmatch(r"\s*([\d.]+)s\s*", str(texto or ""))
    return float(achado.group(1)) if achado else None


def analisar_erro_limite(detalhes):
    """Lê o corpo de um erro 429 e diz que limite foi atingido.

    Devolve (tipo, espera_segundos), onde tipo é "diario" (a cota do dia acabou:
    não adianta esperar minutos) ou "minuto" (basta esperar um pouco).
    O Google informa o limite em "quotaId" (ex.: ...PerDay...) e a espera em "retryDelay".
    """
    erro = detalhes.get("error", detalhes) if isinstance(detalhes, dict) else {}
    tipo, espera = "minuto", None
    for parte in erro.get("details", []) or []:
        for violacao in parte.get("violations", []) or []:
            if "perday" in str(violacao.get("quotaId", "")).lower():
                tipo = "diario"
        if parte.get("retryDelay"):
            espera = _segundos(parte["retryDelay"])
    return tipo, (espera if espera is not None else 60.0)


def configuracao_chamada(prompt):
    """Parâmetros da chamada: instruções, temperatura, raciocínio e formato JSON."""
    from google.genai import types
    return types.GenerateContentConfig(
        system_instruction=prompt,
        temperature=config.TEMPERATURA_IA,
        response_mime_type="application/json",
        response_json_schema=esquema_resposta(),
        thinking_config=types.ThinkingConfig(
            thinking_level=config.NIVEL_RACIOCINIO_IA.upper()),
    )


def chamar_modelo(cliente, prompt, entrada, log, esperar=time.sleep, parametros=None):
    """Faz UMA chamada ao Gemini e devolve (texto, tokens).

    - 429 por minuto: espera o tempo que o Google pedir e tenta de novo;
    - 429 diário: levanta LimiteDiarioAtingido (a rotina para e continua amanhã);
    - 5xx (instabilidade do Google): espera e tenta de novo;
    - outros erros (ex.: 400 = pedido inválido, 403 = chave errada): param na hora.
    `esperar` e `parametros` existem para os testes rodarem sem esperar e sem a biblioteca.
    """
    from google.genai import errors

    parametros = parametros if parametros is not None else configuracao_chamada(prompt)
    for tentativa in range(1, config.TENTATIVAS_IA + 1):
        try:
            resposta = cliente.models.generate_content(
                model=config.MODELO_IA, contents=entrada, config=parametros)
            return resposta.text or "", tokens_da_resposta(resposta.usage_metadata)
        except errors.APIError as erro:
            if erro.code == 429:
                tipo, espera = analisar_erro_limite(erro.details)
                if tipo == "diario":
                    raise LimiteDiarioAtingido(
                        "A cota diária do free tier do Gemini acabou. Ela zera à meia-noite "
                        "do horário do Pacífico; rode de novo depois disso.") from erro
                motivo = "limite por minuto"
            elif erro.code >= 500:
                # O Google costuma ficar instável por alguns minutos (visto às 6h em 10 e
                # 11/12/2026): esperas que dobram (30 s, 1, 2 e 4 min, cerca de 7,5 min no
                # total) aguentam a instabilidade sem atrasar muito a rotina.
                espera, motivo = config.ESPERA_5XX_IA * 2 ** (tentativa - 1), f"erro {erro.code} do Google"
            else:
                raise ErroIA(f"O Gemini recusou o pedido ({erro.code} {erro.status}): "
                             f"{erro.message}") from erro
            if tentativa == config.TENTATIVAS_IA:
                raise ErroIA(f"{motivo}: esgotei as {config.TENTATIVAS_IA} tentativas.") from erro
            log.warning("%s. Tentativa %d/%d; esperando %.0f s...", motivo, tentativa,
                        config.TENTATIVAS_IA, espera)
            esperar(espera)


def classificar_lote(cliente, prompt, proposicoes, log, esperar=time.sleep, parametros=None):
    """Classifica um grupo de proposições numa chamada (com UMA nova tentativa).

    Se algumas vierem inválidas, tentamos de novo só com elas. Se continuarem
    inválidas, o erro vai para o log e elas ficam sem classificação (a próxima
    execução tenta de novo). Os tokens de cada chamada são divididos igualmente
    entre as proposições daquela chamada.

    Devolve (resultados, tokens, erros):
      - resultados: lista de dicionários prontos para gravar;
      - tokens: {"chamadas", "entrada", "saida"} somando todas as chamadas;
      - erros: {id_proposicao: motivo} das que não foram classificadas.
    """
    por_id = {int(p["id"]): p for p in proposicoes}
    pendentes = list(por_id)
    resultados, erros = [], {}
    tokens = {"chamadas": 0, "entrada": 0, "saida": 0}

    for tentativa in (1, 2):
        entrada = montar_entrada([por_id[i] for i in pendentes])
        texto, uso = chamar_modelo(cliente, prompt, entrada, log, esperar, parametros)
        tokens["chamadas"] += 1
        tokens["entrada"] += uso["entrada"]
        tokens["saida"] += uso["saida"]

        validas, erros = validar_resposta(texto, pendentes)
        parte_entrada = uso["entrada"] / len(pendentes)
        parte_saida = uso["saida"] / len(pendentes)
        for id_prop, item in validas.items():
            resultados.append({
                "id_proposicao": id_prop, **item,
                "modelo": config.MODELO_IA, "versao_prompt": config.VERSAO_PROMPT,
                "hash_ementa": hash_ementa(por_id[id_prop]["ementa"]),
                "tokens_entrada": round(parte_entrada), "tokens_saida": round(parte_saida),
                "custo_usd": calcular_custo(parte_entrada, parte_saida),
            })
        pendentes = sorted(erros)
        if not pendentes:
            break
        if tentativa == 1:
            log.warning("%d classificação(ões) inválida(s); tentando de novo só com elas: %s",
                        len(pendentes), erros)

    for id_prop, motivo in erros.items():
        log.error("Proposição %s ficou sem classificação: %s", id_prop, motivo)
    return resultados, tokens, erros


# =============================================================================
# TEMAS OFICIAIS DA CÂMARA
# =============================================================================

def buscar_temas_oficiais(id_proposicao, log=None):
    """Temas que a própria Câmara atribuiu (lista vazia quando não há)."""
    resposta = buscar_json(f"{config.URL_BASE}/proposicoes/{id_proposicao}/temas", logger=log)
    return resposta.get("dados", [])


# =============================================================================
# PILOTO
# =============================================================================

def ler_proposicoes_silver():
    """Lê a silver de proposições mais recente (arquivo Parquet local)."""
    import pandas as pd
    arquivos = sorted(config.PASTA_SILVER.glob("proposicoes_*.parquet"))
    if not arquivos:
        raise FileNotFoundError("Nenhum arquivo proposicoes_*.parquet em data/silver.")
    return pd.read_parquet(arquivos[-1])


def contar_tokens_prompt(cliente, prompt):
    """Tokens das instruções sozinhas (a parte fixa de cada chamada)."""
    return cliente.models.count_tokens(model=config.MODELO_IA, contents=prompt).total_tokens


def rodar_piloto(ids, log):
    """Classifica poucas proposições, compara com a Câmara e estima o custo. NÃO grava."""
    prompt = carregar_prompt()
    silver = ler_proposicoes_silver()
    escolhidas = silver[silver["id"].isin(ids)]
    faltando = set(ids) - set(escolhidas["id"])
    if faltando:
        raise ValueError(f"Ids que não estão na silver: {sorted(faltando)}")
    fora = escolhidas[~escolhidas["sigla_tipo"].isin(config.TIPOS_CLASSIFICAR)]
    if not fora.empty:
        raise ValueError(f"Tipos fora de {config.TIPOS_CLASSIFICAR}: {fora['id'].tolist()}")

    cliente = criar_cliente(ler_chave_gemini())
    log.info("Modelo %s, prompt %s, %d proposições numa única chamada.",
             config.MODELO_IA, config.VERSAO_PROMPT, len(escolhidas))
    resultados, tokens, erros = classificar_lote(cliente, prompt,
                                                 escolhidas.to_dict("records"), log)
    tokens_fixos = contar_tokens_prompt(cliente, prompt)

    ementas = dict(zip(escolhidas["id"], escolhidas["ementa"]))
    tipos = dict(zip(escolhidas["id"], escolhidas["sigla_tipo"]))
    linhas = []
    for r in sorted(resultados, key=lambda r: r["id_proposicao"]):
        oficiais = buscar_temas_oficiais(r["id_proposicao"], log)
        linhas.append({**r, "tipo": tipos[r["id_proposicao"]],
                       "ementa": ementas[r["id_proposicao"]], "temas_oficiais": oficiais,
                       "concordancia": concordancia(r["tema_principal"], oficiais)})

    # Estimativa: parte fixa (instruções) por chamada + parte variável por proposição
    n = len(escolhidas)
    entrada_por_prop = max(tokens["entrada"] - tokens["chamadas"] * tokens_fixos, 0) / n
    saida_por_prop = tokens["saida"] / n
    classificaveis = silver[silver["sigla_tipo"].isin(config.TIPOS_CLASSIFICAR)]
    total_180 = len(classificaveis)
    estimativas = {}
    for rotulo, qtd in [("30 dias", round(total_180 * 30 / 180)), ("180 dias", total_180)]:
        est = estimar_tokens(qtd, tokens_fixos, entrada_por_prop, saida_por_prop)
        est["proposicoes"] = qtd
        est["custo_usd"] = calcular_custo(est["entrada"], est["saida"])
        estimativas[rotulo] = est

    piloto = {"linhas": linhas, "tokens": tokens, "erros": erros,
              "tokens_fixos": tokens_fixos, "entrada_por_prop": entrada_por_prop,
              "saida_por_prop": saida_por_prop, "estimativas": estimativas}
    caminho = config.PASTA_REPORTS / f"piloto_classificacao_{config.VERSAO_PROMPT}.md"
    caminho.write_text(relatorio_piloto(piloto), encoding="utf-8")
    log.info("Relatório do piloto: %s", caminho)
    return piloto


def _sim_nao(valor):
    if valor is None:
        return "não se aplica (a Câmara empata os temas em relevância)"
    return "sim" if valor else "não"


def _nomes(codigos):
    return ", ".join(TEMAS[c] for c in codigos) or "—"


def relatorio_piloto(p):
    """Texto Markdown com o resultado do piloto."""
    t = p["tokens"]
    preco = config.PRECOS_IA_USD[config.MODELO_IA]
    partes = [
        f"# Piloto da classificação temática ({config.VERSAO_PROMPT})\n",
        f"- Modelo: `{config.MODELO_IA}` (free tier), temperatura {config.TEMPERATURA_IA}, "
        f"raciocínio `{config.NIVEL_RACIOCINIO_IA}`",
        f"- Prompt: `prompts/classificacao_{config.VERSAO_PROMPT}.md` "
        f"({p['tokens_fixos']} tokens de instruções por chamada)",
        f"- Chamadas: {t['chamadas']} | tokens de entrada: {t['entrada']} | "
        f"tokens de saída (com raciocínio): {t['saida']}",
        f"- Custo no plano pago: US$ {calcular_custo(t['entrada'], t['saida']):.5f} "
        f"(US$ {preco['entrada']} / {preco['saida']} por 1 milhão de tokens de entrada / saída)",
        f"- Sem classificação: {len(p['erros'])}\n",
        "## Resultados\n",
    ]
    for linha in p["linhas"]:
        oficiais = ", ".join(f"{o['tema']} (relev. {o.get('relevancia')})"
                             for o in linha["temas_oficiais"]) or "nenhum"
        conc = linha["concordancia"]
        texto_conc = ("sem tema oficial" if conc is None else
                      f"ampla {_sim_nao(conc['ampla'])}, estrita {_sim_nao(conc['estrita'])}")
        partes += [
            f"### {linha['tipo']} {linha['id_proposicao']}\n",
            f"> {linha['ementa']}\n",
            f"- **Tema principal (IA):** {TEMAS[linha['tema_principal']]}",
            f"- **Secundários (IA):** {_nomes(linha['temas_secundarios'])}",
            f"- **Resumo (IA):** {linha['resumo']}",
            f"- **Confiança:** {linha['confianca']}",
            f"- **Temas oficiais da Câmara:** {oficiais}",
            f"- **Concordância:** {texto_conc}\n",
        ]
    partes += ["## Estimativa de custo no plano pago\n",
               f"Medida no piloto: {p['entrada_por_prop']:.0f} tokens de entrada e "
               f"{p['saida_por_prop']:.0f} de saída por proposição, além das instruções "
               f"(uma vez por chamada, com {config.PROPOSICOES_POR_CHAMADA} proposições "
               "por chamada).\n",
               "| Período | Proposições | Chamadas | Tokens entrada | Tokens saída | Custo (US$) |",
               "|---|---|---|---|---|---|"]
    for rotulo, e in p["estimativas"].items():
        partes.append(f"| {rotulo} | {e['proposicoes']} | {e['chamadas']} | {e['entrada']} | "
                      f"{e['saida']} | {e['custo_usd']:.4f} |")
    partes.append("\n30 dias = volume médio de 30 dias do período de 180 dias "
                  "(PL, PLP, MPV e PEC da silver).")
    return "\n".join(partes) + "\n"


def ler_argumentos():
    parser = argparse.ArgumentParser(
        description="Classificação temática das proposições (IA). Sem opções: classifica "
                    "tudo o que falta na versão atual do prompt e mostra o resumo.")
    parser.add_argument("--piloto", type=int, nargs="+", metavar="ID",
                        help="classifica só estes ids, compara com a Câmara e NÃO grava")
    parser.add_argument("--temas-oficiais", action="store_true",
                        help="busca na API da Câmara os temas oficiais que faltam")
    parser.add_argument("--resumo", action="store_true",
                        help="só mostra o resumo (por tema, concordância e custo)")
    parser.add_argument("--limite", type=int, metavar="N",
                        help="processa no máximo N proposições (para testar)")
    parser.add_argument("--schema-teste", action="store_true",
                        help="usa os schemas de ensaio (silver_teste / controle_teste)")
    return parser.parse_args()


def rodar_no_banco(args, log):
    """Modos que usam o banco: classificação completa, temas oficiais e resumo."""
    from src import classificacao_banco as cb
    from src.banco import criar_engine, diagnosticar, ler_url_banco, mascarar

    nomes = config.schemas(teste=args.schema_teste)
    url = ler_url_banco()
    engine = criar_engine(url)
    try:
        cb.preparar_banco_ia(engine, nomes, log)
        if args.temas_oficiais:
            cb.buscar_temas_oficiais_pendentes(engine, nomes, log, limite=args.limite)
        elif not args.resumo:
            cb.classificar_pendentes(engine, nomes, log, limite=args.limite)
        _, texto = cb.gerar_resumo(engine, nomes, log)
        print("\n" + texto)
    except (ErroConfiguracaoIA, ErroIA, LimiteDiarioAtingido):
        raise
    except Exception as erro:
        log.error("Falhou: %s", mascarar(f"{type(erro).__name__}: {erro}", url))
        log.error("Diagnóstico: %s", diagnosticar(erro))
        raise SystemExit(1)


def main():
    from src.banco import ErroConfiguracao

    args = ler_argumentos()
    log = configurar_log("classificacao")
    try:
        if args.piloto:
            rodar_piloto(args.piloto, log)
        else:
            rodar_no_banco(args, log)
    except (ErroConfiguracao, ErroConfiguracaoIA, ErroIA, LimiteDiarioAtingido) as erro:
        log.error("%s", erro)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
