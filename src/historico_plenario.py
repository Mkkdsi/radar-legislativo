"""
HISTÓRICO DO PLENÁRIO (extração extra, SEPARADA da rotina diária)

Por quê: nos 180 dias da análise principal houve só 62 votações nominais (2026 é ano
eleitoral), pouco para conclusões sobre partidos e blocos. Aqui buscamos as votações do
PLENÁRIO de um período maior (padrão: 2 anos) para a tela "Quem decide" do dashboard.

O que NÃO muda: a rotina diária, a silver, a gold e os 180 dias do resto do projeto.
Tudo daqui vai para um schema próprio, `historico`:
    historico.votacoes_plenario   uma linha por votação do Plenário (nominal ou não)
    historico.votos_plenario      um voto por deputado nas votações nominais
    historico.orientacoes_plenario  como cada partido/bloco e o GOVERNO orientaram cada nominal
                                    (base do "governismo": quanto cada partido vota com o governo)

Reaproveita o que já é testado: a extração por janelas e dos votos (extracao.py), o
tratamento de votações e votos (tratamento.py) e o upsert (carga.py). Rodar de novo
retoma de onde parou (progresso em .jsonl) e o upsert não duplica nada.

Uso:
    python -m src.historico_plenario                  # últimos 730 dias (2 anos)
    python -m src.historico_plenario --dias 30        # teste rápido
    python -m src.historico_plenario --schema-teste   # grava em historico_teste
    python -m src.historico_plenario --pasta data/bronze/historico_plenario/2024-12-09_a_2026-12-08
        # reprocessa uma extração já concluída (baixa só o que faltar e recarrega)
"""
import argparse
from datetime import date, timedelta

import pandas as pd

from src import config
from src.utils import (configurar_log, dividir_em_janelas, ler_json, ler_jsonl, salvar_json)

ID_PLENARIO = 180          # /orgaos/180 = Plenário da Câmara
DIAS_PADRAO = 730          # 2 anos
SCHEMA = config.SCHEMA_HISTORICO
PASTA = config.PASTA_BRONZE / "historico_plenario"
TABELAS = {"votacoes_plenario": ["id"], "votos_plenario": ["id_votacao", "deputado_id"],
           "orientacoes_plenario": ["id_votacao", "sigla_orientacao"]}
# Marcações da silver que não fazem sentido aqui (dependem das tabelas dos 180 dias)
COLUNAS_FORA = {"votacoes_plenario": ["proposicao_na_base"],
                "votos_plenario": ["deputado_na_tabela_deputados"]}


def nome_schema(teste=False):
    return SCHEMA + (config.SUFIXO_SCHEMA_TESTE if teste else "")


def periodo(dias, hoje=None):
    """(início, fim): os `dias` dias que terminam hoje."""
    fim = hoje or date.today()
    return fim - timedelta(days=dias - 1), fim


def params_votacoes_plenario(inicio, fim):
    # dataFim + 1 dia: a API quase não inclui o próprio dataFim (ver extracao.params_votacoes)
    return {"idOrgao": ID_PLENARIO, "dataInicio": inicio.isoformat(),
            "dataFim": (fim + timedelta(days=1)).isoformat(), "ordem": "ASC",
            "ordenarPor": "dataHoraRegistro"}


def preparar_pasta(dias, log):
    """Pasta de progresso. O período fica gravado: ao retomar, continua o MESMO período."""
    pasta = PASTA / f"_em_andamento_{dias}d"
    pasta.mkdir(parents=True, exist_ok=True)
    arquivo = pasta / "_periodo.json"
    if arquivo.exists():
        p = ler_json(arquivo)
        log.info("Retomando a extração de %s a %s.", p["data_inicio"], p["data_fim"])
    else:
        inicio, fim = periodo(dias)
        p = {"dias": dias, "data_inicio": inicio.isoformat(), "data_fim": fim.isoformat()}
        salvar_json(p, arquivo)
    return pasta, date.fromisoformat(p["data_inicio"]), date.fromisoformat(p["data_fim"])


def ler_progresso(pasta):
    """Monta os DataFrames 'crus' a partir do progresso, no formato que o tratamento espera."""
    votacoes = [v for linha in ler_jsonl(pasta / "votacoes.jsonl") for v in linha["registros"]]
    linhas_votos, ids_404 = [], []
    for item in ler_jsonl(pasta / "votos.jsonl"):
        if item.get("erro_http") == 404:
            ids_404.append(item["idVotacao"])
        for voto in item["dados"]:
            linhas_votos.append({"idVotacao": item["idVotacao"], **voto})
    votos = pd.json_normalize(linhas_votos)
    votos.columns = [c.replace("deputado_.", "deputado_") for c in votos.columns]
    return pd.DataFrame(votacoes), votos, ids_404


def ids_nominais(pasta):
    """Votações que devolveram votos (as nominais), na ordem em que foram consultadas."""
    return [l["idVotacao"] for l in ler_jsonl(pasta / "votos.jsonl") if l["dados"]]


def extrair_orientacoes(pasta, log):
    """Orientação de cada partido/bloco (e do Governo) nas votações nominais.

    Progresso em orientacoes.jsonl: uma linha por votação consultada (retoma de onde parou).
    """
    import requests

    from src.utils import acrescentar_linha_jsonl, buscar_json

    arquivo = pasta / "orientacoes.jsonl"
    feitas = {l["idVotacao"] for l in ler_jsonl(arquivo)}
    faltam = [i for i in ids_nominais(pasta) if i not in feitas]
    log.info("[2/2] Orientações: %d votações nominais, %d faltando.", len(feitas) + len(faltam),
             len(faltam))
    for n, id_votacao in enumerate(faltam, start=1):
        try:
            dados = buscar_json(f"{config.URL_BASE}/votacoes/{id_votacao}/orientacoes",
                                logger=log).get("dados", [])
            linha = {"idVotacao": id_votacao, "dados": dados}
        except requests.HTTPError as erro:
            if erro.response is None or erro.response.status_code != 404:
                raise
            linha = {"idVotacao": id_votacao, "dados": [], "erro_http": 404}
        acrescentar_linha_jsonl(linha, arquivo)
        if n % 100 == 0 or n == len(faltam):
            log.info("[2/2] Orientações: %d/%d.", n, len(faltam))


def tratar_orientacoes(linhas):
    """Uma linha por (votação, partido/bloco). 'Sim' -> 'sim', 'Não' -> 'nao', '' -> nulo."""
    from src.tratamento import limpar_texto, padronizar_tipo_voto

    registros = [{"id_votacao": l["idVotacao"],
                  "sigla_orientacao": limpar_texto(o.get("siglaPartidoBloco")),
                  "orientacao": padronizar_tipo_voto(o.get("orientacaoVoto")),
                  "cod_tipo_lideranca": limpar_texto(o.get("codTipoLideranca"))}
                 for l in linhas for o in l["dados"]]
    df = pd.DataFrame(registros, columns=["id_votacao", "sigla_orientacao", "orientacao",
                                          "cod_tipo_lideranca"])
    df = df[df["sigla_orientacao"].notna()]
    return df.drop_duplicates(["id_votacao", "sigla_orientacao"], keep="last").reset_index(drop=True)


def tratar(votacoes_brutas, votos_brutos, ids_404):
    """Mesmo tratamento da silver, sem as marcações que dependem dos 180 dias."""
    from src.tratamento import tratar_votacoes, tratar_votos

    ids_com_votos = votos_brutos["idVotacao"].unique() if not votos_brutos.empty else []
    votacoes, _ = tratar_votacoes(votacoes_brutas, ids_com_votos, ids_404, ids_proposicoes=[])
    votos, _ = tratar_votos(votos_brutos, votacoes.get("id", []), ids_deputados=[])
    tabelas = {"votacoes_plenario": votacoes, "votos_plenario": votos}
    for nome, colunas in COLUNAS_FORA.items():
        tabelas[nome] = tabelas[nome].drop(columns=colunas, errors="ignore")
    return tabelas


def carregar(engine, schema, tabelas, log):
    """Upsert das duas tabelas numa transação (tudo ou nada)."""
    from sqlalchemy import text

    from src.carga import upsert_tabela

    with engine.begin() as conexao:
        conexao.execute(text(f"CREATE SCHEMA IF NOT EXISTS {schema}"))
        for nome, chave in TABELAS.items():
            df = tabelas[nome]
            if df.empty:
                log.info("%s: nada para carregar.", nome)
                continue
            novas, atualizadas = upsert_tabela(conexao, schema, nome, df, chave, log)
            log.info("Upsert | %-18s %7d linhas | %7d novas | %7d atualizadas",
                     nome, len(df), novas, atualizadas)


def main():
    from src.banco import ErroConfiguracao, criar_engine, diagnosticar, ler_url_banco, mascarar
    from src.extracao import extrair_por_janelas, extrair_votos

    parser = argparse.ArgumentParser(description="Votações do Plenário de um período maior.")
    parser.add_argument("--dias", type=int, default=DIAS_PADRAO,
                        help=f"tamanho do período (padrão: {DIAS_PADRAO} = 2 anos)")
    parser.add_argument("--schema-teste", action="store_true", help="grava em historico_teste")
    parser.add_argument("--pasta", help="reprocessa uma extração já concluída nesta pasta")
    args = parser.parse_args()
    log = configurar_log(f"historico_plenario_{args.dias}d")
    try:
        url = ler_url_banco()
    except ErroConfiguracao as erro:
        log.error("%s", erro)
        raise SystemExit(1)

    if args.pasta:  # extração já concluída: não baixa votações de novo
        from pathlib import Path
        pasta = Path(args.pasta)
        if not (pasta / "votacoes.jsonl").exists():
            log.error("Pasta sem votacoes.jsonl: %s", pasta)
            raise SystemExit(1)
    else:
        pasta, inicio, fim = preparar_pasta(args.dias, log)
        janelas = dividir_em_janelas(inicio, fim, config.TAMANHO_JANELA)
        log.info("Plenário de %s a %s (%d janelas de até %d dias).", inicio, fim, len(janelas),
                 config.TAMANHO_JANELA)
        extrair_por_janelas("votacoes", "/votacoes", params_votacoes_plenario, janelas, pasta,
                            log, "1/2")
        extrair_votos(pasta, log)  # só as nominais devolvem votos; as simbólicas vêm vazias
    extrair_orientacoes(pasta, log)

    tabelas = tratar(*ler_progresso(pasta))
    tabelas["orientacoes_plenario"] = tratar_orientacoes(ler_jsonl(pasta / "orientacoes.jsonl"))
    v = tabelas["votacoes_plenario"]
    log.info("Tratado: %d votações do Plenário (%d nominais), %d votos.", len(v),
             int(v["nominal"].sum()) if not v.empty else 0, len(tabelas["votos_plenario"]))
    schema = nome_schema(args.schema_teste)
    try:
        carregar(criar_engine(url), schema, tabelas, log)
    except Exception as erro:
        log.error("Falhou (nada foi gravado): %s", mascarar(f"{type(erro).__name__}: {erro}", url))
        log.error("Diagnóstico: %s", diagnosticar(erro))
        raise SystemExit(1)

    if args.pasta:
        log.info("Concluído. Tabelas em %s.", schema)
        return
    # Concluído: a pasta de progresso vira a bronze definitiva deste período
    final = PASTA / f"{inicio.isoformat()}_a_{fim.isoformat()}"
    if final.exists():
        import shutil
        shutil.rmtree(final)
    pasta.rename(final)
    log.info("Concluído. Bronze em %s; tabelas em %s.", final, schema)


if __name__ == "__main__":
    main()
