"""
COTA PARLAMENTAR (CEAP): despesas dos deputados (extração extra, SEPARADA da rotina diária)

Fonte: /deputados/{id}/despesas. Cada linha é um gasto reembolsado pela Cota para o Exercício
da Atividade Parlamentar: tipo de despesa, fornecedor, valor, nota fiscal.

Período: os últimos N MESES FECHADOS (padrão 12), pelo mês da despesa (ano/mes da API).
Deputados: todos os que exerceram mandato na legislatura atual (inclui suplentes).

O que NÃO muda: a rotina diária, a silver e a gold. A tabela vai para o schema `historico`
(o mesmo do Plenário, já liberado para os usuários só leitura):
    historico.despesas_deputados   uma linha por despesa

Regras de tratamento (conferidas na API em 08/12/2026):
  - SINAL: a API devolve `valorLiquido` NEGATIVO na maioria das despesas (ex.: nota de 120,61,
    líquido -120,61), mesmo sem estorno. O valor reembolsado é |valorLiquido| = valorDocumento
    - valorGlosa. Guardamos o valor original (`valor_liquido_api`) e o corrigido
    (`valor_liquido`, com o sinal do documento: estorno de verdade, com documento negativo,
    continua negativo) e marcamos `sinal_corrigido`.
  - CPF: quando o fornecedor é pessoa física, o campo traz um CPF. Ele fica só na bronze;
    a tabela guarda `fornecedor_pessoa_fisica` = verdadeiro e o CPF vazio. CNPJ é mantido.
  - CHAVE: a API não tem um id único de despesa (codDocumento vem 0 em alguns tipos). A chave
    `id_despesa` é uma impressão digital do registro + a ordem entre registros idênticos.

Uso:
    python -m src.despesas_deputados                     # últimos 12 meses fechados
    python -m src.despesas_deputados --meses 1 --limite-deputados 5 --schema-teste   # ensaio
    python -m src.despesas_deputados --pasta data/bronze/despesas_deputados/2025-12_a_2026-11
        # reprocessa uma extração já concluída
"""
import argparse
import hashlib
import json
from datetime import date

import pandas as pd

from src import config
from src.utils import configurar_log, ler_json, ler_jsonl, salvar_json

MESES_PADRAO = 12
SCHEMA = config.SCHEMA_HISTORICO
PASTA = config.PASTA_BRONZE / "despesas_deputados"
TABELA = "despesas_deputados"
CHAVE = ["id_despesa"]


def nome_schema(teste=False):
    return SCHEMA + (config.SUFIXO_SCHEMA_TESTE if teste else "")


def meses_fechados(n, hoje=None):
    """Os n meses completos antes do mês de hoje, do mais antigo ao mais recente: [(ano, mes)]."""
    hoje = hoje or date.today()
    ano, mes = hoje.year, hoje.month
    meses = []
    for _ in range(n):
        mes -= 1
        if mes == 0:
            ano, mes = ano - 1, 12
        meses.append((ano, mes))
    return meses[::-1]


def consultas_por_ano(meses):
    """Agrupa os meses por ano: uma consulta por (deputado, ano) com a lista de meses."""
    por_ano = {}
    for ano, mes in meses:
        por_ano.setdefault(ano, []).append(mes)
    return [{"ano": ano, "mes": ms} for ano, ms in sorted(por_ano.items())]


def ids_deputados(deputados):
    """Ids únicos (a API devolve 1 linha por deputado para cada partido pelo qual passou)."""
    return sorted({d["id"] for d in deputados})


def preparar_pasta(meses_n, log):
    """Pasta de progresso. O período fica gravado: ao retomar, continua o MESMO período."""
    pasta = PASTA / f"_em_andamento_{meses_n}m"
    pasta.mkdir(parents=True, exist_ok=True)
    arquivo = pasta / "_periodo.json"
    if arquivo.exists():
        p = ler_json(arquivo)
        log.info("Retomando a extração de %s a %s.", p["inicio"], p["fim"])
    else:
        meses = meses_fechados(meses_n)
        p = {"meses": [list(m) for m in meses],
             "inicio": f"{meses[0][0]}-{meses[0][1]:02d}", "fim": f"{meses[-1][0]}-{meses[-1][1]:02d}"}
        salvar_json(p, arquivo)
    return pasta, [tuple(m) for m in p["meses"]], p["inicio"], p["fim"]


def extrair_deputados_legislatura(pasta, log):
    from src.utils import buscar_json, buscar_todas_paginas

    arquivo = pasta / "deputados.json"
    if arquivo.exists():
        return ler_json(arquivo)
    resposta = buscar_json(config.URL_BASE + "/legislaturas",
                           {"ordem": "DESC", "ordenarPor": "id", "itens": 1}, log)
    id_legislatura = resposta["dados"][0]["id"]
    deputados = buscar_todas_paginas("/deputados", {"idLegislatura": id_legislatura}, log)
    salvar_json(deputados, arquivo)
    log.info("[1/2] Deputados da legislatura %s: %d registros, %d deputados.", id_legislatura,
             len(deputados), len(ids_deputados(deputados)))
    return deputados


def extrair_despesas(pasta, deputados, consultas, log, limite=None):
    """Progresso em despesas.jsonl: uma linha por (deputado, ano). Retoma de onde parou."""
    import requests

    from src.utils import acrescentar_linha_jsonl, buscar_todas_paginas

    arquivo = pasta / "despesas.jsonl"
    feitas = {(l["idDeputado"], l["ano"]) for l in ler_jsonl(arquivo)}
    ids = ids_deputados(deputados)[:limite] if limite else ids_deputados(deputados)
    faltam = [(i, c) for i in ids for c in consultas if (i, c["ano"]) not in feitas]
    log.info("[2/2] Despesas: %d deputados x %d anos; %d consultas faltando.", len(ids),
             len(consultas), len(faltam))
    for n, (id_dep, c) in enumerate(faltam, start=1):
        try:
            dados = buscar_todas_paginas(f"/deputados/{id_dep}/despesas", c, log)
            linha = {"idDeputado": id_dep, "ano": c["ano"], "dados": dados}
        except requests.HTTPError as erro:
            if erro.response is None or erro.response.status_code != 404:
                raise
            linha = {"idDeputado": id_dep, "ano": c["ano"], "dados": [], "erro_http": 404}
        acrescentar_linha_jsonl(linha, arquivo)
        if n % 50 == 0 or n == len(faltam):
            log.info("[2/2] Despesas: %d/%d consultas.", n, len(faltam))


# ----------------------------------------------------------------------------- tratamento

def so_digitos(valor):
    if valor is None:
        return None
    d = "".join(ch for ch in str(valor) if ch.isdigit())
    return d or None


def valor_liquido_corrigido(documento, liquido):
    """Reembolso com o sinal do documento: |líquido|, negativo só se o documento for negativo."""
    if liquido is None or pd.isna(liquido):
        return None
    sinal = -1 if (documento is not None and not pd.isna(documento) and documento < 0) else 1
    return round(sinal * abs(float(liquido)), 2)


def impressao_digital(id_deputado, registro):
    texto = json.dumps({"idDeputado": id_deputado, **registro}, sort_keys=True, ensure_ascii=False)
    return hashlib.md5(texto.encode("utf-8")).hexdigest()


def tratar_despesas(linhas, deputados, meses):
    """Uma linha por despesa, só dos meses do período, com valores corrigidos e sem CPF."""
    from src.tratamento import limpar_texto

    nomes = {}
    for d in deputados:  # nome e UF (iguais em todas as linhas do deputado)
        nomes.setdefault(d["id"], (limpar_texto(d.get("nome")), limpar_texto(d.get("siglaUf"))))
    validos = set(meses)
    registros, vistos = [], {}
    for l in linhas:
        for r in l["dados"]:
            if (r.get("ano"), r.get("mes")) not in validos:
                continue
            digital = impressao_digital(l["idDeputado"], r)
            ordem = vistos.get(digital, 0)
            vistos[digital] = ordem + 1
            doc = so_digitos(r.get("cnpjCpfFornecedor"))
            pessoa_fisica = doc is not None and len(doc) == 11
            liq = r.get("valorLiquido")
            corrigido = valor_liquido_corrigido(r.get("valorDocumento"), liq)
            nome, uf = nomes.get(l["idDeputado"], (None, None))
            registros.append({
                "id_despesa": f"{digital}-{ordem}",
                "id_deputado": l["idDeputado"], "nome_deputado": nome, "sigla_uf": uf,
                "ano": r.get("ano"), "mes": r.get("mes"),
                "ano_mes": f"{r.get('ano')}-{int(r.get('mes')):02d}",
                "tipo_despesa": limpar_texto(r.get("tipoDespesa")),
                "tipo_documento": limpar_texto(r.get("tipoDocumento")),
                "cod_tipo_documento": r.get("codTipoDocumento"),
                "cod_documento": limpar_texto(str(r["codDocumento"])) if r.get("codDocumento") is not None else None,
                "num_documento": limpar_texto(r.get("numDocumento")),
                "data_documento": pd.to_datetime(r.get("dataDocumento"), errors="coerce"),
                "valor_documento": r.get("valorDocumento"),
                "valor_glosa": r.get("valorGlosa"),
                "valor_liquido_api": liq,
                "valor_liquido": corrigido,
                "sinal_corrigido": liq is not None and corrigido is not None and liq != corrigido,
                "nome_fornecedor": limpar_texto(r.get("nomeFornecedor")),
                "cnpj_fornecedor": None if pessoa_fisica else doc,
                "fornecedor_pessoa_fisica": pessoa_fisica,
                "url_documento": limpar_texto(r.get("urlDocumento")),
                "num_ressarcimento": limpar_texto(r.get("numRessarcimento")),
                "cod_lote": r.get("codLote"), "parcela": r.get("parcela"),
            })
    colunas = ["id_despesa", "id_deputado", "nome_deputado", "sigla_uf", "ano", "mes", "ano_mes",
               "tipo_despesa", "tipo_documento", "cod_tipo_documento", "cod_documento",
               "num_documento", "data_documento", "valor_documento", "valor_glosa",
               "valor_liquido_api", "valor_liquido", "sinal_corrigido", "nome_fornecedor",
               "cnpj_fornecedor", "fornecedor_pessoa_fisica", "url_documento",
               "num_ressarcimento", "cod_lote", "parcela"]
    return pd.DataFrame(registros, columns=colunas)


def conferencia(df):
    """Números para o log: quantas linhas tinham o sinal trocado e se |líquido| = doc - glosa."""
    if df.empty:
        return {"despesas": 0}
    bate = (df["valor_liquido"].abs() - (df["valor_documento"] - df["valor_glosa"]).abs()).abs() < 0.01
    return {"despesas": len(df), "deputados": int(df["id_deputado"].nunique()),
            "total_reembolsado": round(float(df["valor_liquido"].sum()), 2),
            "sinal_corrigido": int(df["sinal_corrigido"].sum()),
            "pct_liquido_igual_doc_menos_glosa": round(100 * float(bate.mean()), 1),
            "fornecedor_pessoa_fisica": int(df["fornecedor_pessoa_fisica"].sum())}


DEPUTADOS_POR_PARTE = 100


def partes_para_storage(linhas, pasta, por_parte=DEPUTADOS_POR_PARTE):
    """O Storage recebe .json, com limite de tamanho por arquivo: grava as despesas em partes
    de até `por_parte` deputados (despesas_parte_01.json, ...). Devolve os arquivos."""
    ids = sorted({l["idDeputado"] for l in linhas})
    arquivos = []
    for n, i in enumerate(range(0, len(ids), por_parte), start=1):
        grupo = set(ids[i:i + por_parte])
        arquivo = pasta / f"despesas_parte_{n:02d}.json"
        arquivo.write_text(json.dumps([l for l in linhas if l["idDeputado"] in grupo],
                                      ensure_ascii=False), encoding="utf-8")
        arquivos.append(arquivo)
    return arquivos


def meses_recentes(n, hoje=None):
    """Os n meses que terminam no mês de hoje (inclui o mês corrente), do mais antigo ao atual."""
    hoje = hoje or date.today()
    proximo = date(hoje.year + (hoje.month == 12), hoje.month % 12 + 1, 1)
    return meses_fechados(n, hoje=proximo)


def rotina_despesas(engine, schema, log, meses_n=None, hoje=None):
    """Etapa da rotina diária: revisita os últimos meses (as notas entram com atraso).

    Deputados EM EXERCÍCIO (/deputados); quem saiu já teve as despesas buscadas na carga
    inicial. Bronze em data/bronze/despesas_deputados/incremental/<data>/ (e no Storage);
    upsert na mesma tabela da carga inicial: nada é duplicado.
    """
    from src import storage
    from src.utils import buscar_todas_paginas

    meses_n = meses_n or config.MESES_DESPESAS_ROTINA
    meses = meses_recentes(meses_n, hoje)
    pasta = PASTA / "incremental" / (hoje or date.today()).isoformat()
    pasta.mkdir(parents=True, exist_ok=True)
    arquivo = pasta / "deputados.json"
    if arquivo.exists():
        deputados = ler_json(arquivo)
    else:
        deputados = buscar_todas_paginas("/deputados", {}, log)
        salvar_json(deputados, arquivo)
    log.info("Despesas (cota parlamentar): %d deputados em exercício, meses %s a %s.",
             len(ids_deputados(deputados)), f"{meses[0][0]}-{meses[0][1]:02d}",
             f"{meses[-1][0]}-{meses[-1][1]:02d}")
    extrair_despesas(pasta, deputados, consultas_por_ano(meses), log)
    linhas = ler_jsonl(pasta / "despesas.jsonl")
    partes_para_storage(linhas, pasta)
    storage.enviar_bronze(pasta, log)
    df = tratar_despesas(linhas, deputados, meses)
    log.info("Despesas: conferência %s", conferencia(df))
    if not df.empty:
        carregar(engine, schema, df, log)
    return len(df)


def carregar(engine, schema, df, log):
    """Upsert numa transação (tudo ou nada)."""
    from sqlalchemy import text

    from src.carga import upsert_tabela

    with engine.begin() as conexao:
        conexao.execute(text(f"CREATE SCHEMA IF NOT EXISTS {schema}"))
        novas, atualizadas = upsert_tabela(conexao, schema, TABELA, df, CHAVE, log)
        log.info("Upsert | %s %d linhas | %d novas | %d atualizadas", TABELA, len(df), novas,
                 atualizadas)


def main():
    from pathlib import Path

    from src.banco import ErroConfiguracao, criar_engine, diagnosticar, ler_url_banco, mascarar

    parser = argparse.ArgumentParser(description="Despesas da cota parlamentar (CEAP).")
    parser.add_argument("--meses", type=int, default=MESES_PADRAO,
                        help=f"meses fechados (padrão: {MESES_PADRAO})")
    parser.add_argument("--limite-deputados", type=int, help="só os N primeiros deputados (teste)")
    parser.add_argument("--schema-teste", action="store_true", help="grava em historico_teste")
    parser.add_argument("--pasta", help="reprocessa uma extração já concluída nesta pasta")
    args = parser.parse_args()
    log = configurar_log(f"despesas_deputados_{args.meses}m")
    try:
        url = ler_url_banco()
    except ErroConfiguracao as erro:
        log.error("%s", erro)
        raise SystemExit(1)

    if args.pasta:
        pasta = Path(args.pasta)
        p = ler_json(pasta / "_periodo.json")
        meses, inicio, fim = [tuple(m) for m in p["meses"]], p["inicio"], p["fim"]
        deputados = ler_json(pasta / "deputados.json")
    else:
        pasta, meses, inicio, fim = preparar_pasta(args.meses, log)
        log.info("Cota parlamentar de %s a %s (%d meses fechados).", inicio, fim, len(meses))
        deputados = extrair_deputados_legislatura(pasta, log)
        extrair_despesas(pasta, deputados, consultas_por_ano(meses), log, args.limite_deputados)

    df = tratar_despesas(ler_jsonl(pasta / "despesas.jsonl"), deputados, meses)
    log.info("Conferência: %s", conferencia(df))
    schema = nome_schema(args.schema_teste)
    if df.empty:
        log.warning("Nenhuma despesa no período: nada a carregar.")
    else:
        try:
            carregar(criar_engine(url), schema, df, log)
        except Exception as erro:
            log.error("Falhou (nada foi gravado): %s", mascarar(f"{type(erro).__name__}: {erro}", url))
            log.error("Diagnóstico: %s", diagnosticar(erro))
            raise SystemExit(1)

    if args.pasta or args.limite_deputados:
        log.info("Concluído. Tabela em %s.%s (pasta de progresso mantida: %s).", schema, TABELA, pasta)
        return
    final = PASTA / f"{inicio}_a_{fim}"
    if final.exists():
        import shutil
        shutil.rmtree(final)
    pasta.rename(final)
    log.info("Concluído. Bronze em %s; tabela em %s.%s.", final, schema, TABELA)


if __name__ == "__main__":
    main()
