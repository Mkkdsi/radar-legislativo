"""
RELATÓRIO DA GOLD  ->  reports/gold_respostas.md

Responde, com os números atuais do banco, às perguntas que motivaram o modelo estrela:
  1. Como cada partido votou (na votação nominal mais votada do último mês com votação nominal)?
  2. Quão unidos votam os partidos, e quais deputados mais votaram contra o próprio partido?
  3. Quantas votações houve e quantas foram aprovadas, por mês e por tipo de proposição?
  4. Como cada partido votou em cada tema (Camada de IA)?

Uso:
    python -m src.relatorio_gold                  # lê o schema gold
    python -m src.relatorio_gold --schema-teste   # lê o schema gold_teste
"""
import argparse
from datetime import date

from sqlalchemy import text

from src import config
from src.utils import configurar_log

ARQUIVO_RELATORIO = config.PASTA_REPORTS / "gold_respostas.md"
PARTIDOS_P4 = ["PL", "PT", "UNIÃO", "PP", "PSD", "MDB", "REPUBLICANOS", "PSOL"]
MIN_VOTOS_DEPUTADO = 20  # P2: só deputados com pelo menos 20 votos sim/não
MIN_VOTACOES_MES_TIPO = 30  # P3: só combinações mês + tipo com pelo menos 30 votações


# =============================================================================
# CONSULTAS (o schema entra como parâmetro: gold ou gold_teste)
# =============================================================================

def consultas(g):
    """SQL de cada parte do relatório, no schema gold informado."""
    # Base de "votos válidos": sim ou não, de deputado com partido
    base_sim_nao = (f"SELECT f.id_votacao, f.sk_partido, f.sk_deputado, f.tipo_voto "
                    f"FROM {g}.fato_voto f WHERE NOT f.tipo_voto_indisponivel "
                    f"AND f.tipo_voto IN ('sim', 'nao') AND f.sk_partido > 0")
    return {
        "linhas": " UNION ALL ".join(
            f"SELECT '{t}' AS tabela, count(*) AS linhas FROM {g}.{t}"
            for t in ["dim_data", "dim_partido", "dim_deputado", "dim_proposicao",
                      "fato_votacao", "fato_voto"]),
        "ligacao": (f"SELECT ligacao_proposicao, count(*) AS votacoes, "
                    f"count(*) FILTER (WHERE nominal) AS nominais "
                    f"FROM {g}.fato_votacao GROUP BY 1 ORDER BY 2 DESC"),
        "nominais_tema": (f"SELECT count(*) AS nominais, count(*) FILTER (WHERE pr.tema_ia NOT IN "
                          f"('nao_classificado', 'sem_proposicao')) AS com_tema "
                          f"FROM {g}.fato_votacao f JOIN {g}.dim_proposicao pr USING (sk_proposicao) "
                          f"WHERE f.nominal"),
        # P1: a votação nominal com mais votos, no último mês que teve votação nominal
        "p1_votacao": (f"SELECT f.id_votacao, d.data, d.ano_mes, pr.identificacao, pr.tema_ia_nome, "
                       f"f.descricao, f.aprovada, f.qtd_votos "
                       f"FROM {g}.fato_votacao f JOIN {g}.dim_data d USING (sk_data) "
                       f"JOIN {g}.dim_proposicao pr USING (sk_proposicao) "
                       f"WHERE f.nominal AND NOT f.votos_indisponiveis AND d.ano_mes = "
                       f"(SELECT max(d2.ano_mes) FROM {g}.fato_votacao f2 "
                       f"JOIN {g}.dim_data d2 USING (sk_data) "
                       f"WHERE f2.nominal AND NOT f2.votos_indisponiveis) "
                       f"ORDER BY f.qtd_votos DESC, f.id_votacao LIMIT 1"),
        "p1_partidos": (f"SELECT p.sigla, sum(f.voto_sim) AS sim, sum(f.voto_nao) AS nao, "
                        f"sum(f.voto_abstencao) AS abstencao, sum(f.voto_obstrucao) AS obstrucao, "
                        f"round(100.0 * sum(f.voto_sim) / nullif(sum(f.voto_sim + f.voto_nao), 0)) "
                        f"AS pct_sim FROM {g}.fato_voto f JOIN {g}.dim_partido p USING (sk_partido) "
                        f"WHERE f.id_votacao = :id_votacao AND NOT f.tipo_voto_indisponivel "
                        f"GROUP BY 1 ORDER BY count(*) DESC, 1"),
        "p1_mes": (f"SELECT d.data, pr.identificacao, f.descricao, f.aprovada, f.qtd_sim, f.qtd_nao "
                   f"FROM {g}.fato_votacao f JOIN {g}.dim_data d USING (sk_data) "
                   f"JOIN {g}.dim_proposicao pr USING (sk_proposicao) "
                   f"WHERE f.nominal AND d.ano_mes = :ano_mes ORDER BY d.data, f.id_votacao"),
        # P2: coesão = % dos votos iguais ao voto mais comum do partido naquela votação
        "p2_partidos": (f"WITH base AS ({base_sim_nao}), "
                        f"maioria AS (SELECT id_votacao, sk_partido, "
                        f"mode() WITHIN GROUP (ORDER BY tipo_voto) AS voto_maioria "
                        f"FROM base GROUP BY 1, 2) "
                        f"SELECT p.sigla, count(*) AS votos, "
                        f"round(100.0 * avg((b.tipo_voto = m.voto_maioria)::int), 1) AS pct_com_maioria "
                        f"FROM base b JOIN maioria m USING (id_votacao, sk_partido) "
                        f"JOIN {g}.dim_partido p USING (sk_partido) "
                        f"GROUP BY 1 HAVING count(*) >= 200 ORDER BY 3 DESC, 1"),
        "p2_deputados": (f"WITH base AS ({base_sim_nao}), "
                         f"maioria AS (SELECT id_votacao, sk_partido, "
                         f"mode() WITHIN GROUP (ORDER BY tipo_voto) AS voto_maioria "
                         f"FROM base GROUP BY 1, 2 HAVING count(*) >= 5) "
                         f"SELECT d.nome, p.sigla, count(*) AS votos, "
                         f"sum((b.tipo_voto <> m.voto_maioria)::int) AS contra_partido, "
                         f"round(100.0 * avg((b.tipo_voto <> m.voto_maioria)::int), 1) AS pct_contra "
                         f"FROM base b JOIN maioria m USING (id_votacao, sk_partido) "
                         f"JOIN {g}.dim_deputado d USING (sk_deputado) "
                         f"JOIN {g}.dim_partido p USING (sk_partido) "
                         f"GROUP BY 1, 2 HAVING count(*) >= {MIN_VOTOS_DEPUTADO} "
                         f"ORDER BY 5 DESC, 4 DESC, 1 LIMIT 10"),
        # P3
        "p3_meses": (f"SELECT d.ano_mes, count(*) AS votacoes, "
                     f"count(*) FILTER (WHERE f.aprovada) AS aprovadas, "
                     f"count(*) FILTER (WHERE f.aprovada = false) AS rejeitadas, "
                     f"count(*) FILTER (WHERE f.nominal) AS nominais "
                     f"FROM {g}.fato_votacao f JOIN {g}.dim_data d USING (sk_data) "
                     f"GROUP BY 1 ORDER BY 1"),
        "p3_tipos": (f"SELECT d.ano_mes, pr.sigla_tipo AS tipo, count(*) AS votacoes, "
                     f"count(*) FILTER (WHERE f.aprovada) AS aprovadas "
                     f"FROM {g}.fato_votacao f JOIN {g}.dim_data d USING (sk_data) "
                     f"JOIN {g}.dim_proposicao pr USING (sk_proposicao) "
                     f"GROUP BY 1, 2 HAVING count(*) >= {MIN_VOTACOES_MES_TIPO} ORDER BY 1, 3 DESC"),
        # P4: % de "sim" por tema da IA e partido, nas votações nominais
        "p4": (f"SELECT pr.tema_ia_nome AS tema, p.sigla, count(DISTINCT f.id_votacao) AS votacoes, "
               f"round(100.0 * sum(f.voto_sim) / nullif(sum(f.voto_sim + f.voto_nao), 0)) AS pct_sim "
               f"FROM {g}.fato_voto f JOIN {g}.dim_proposicao pr USING (sk_proposicao) "
               f"JOIN {g}.dim_partido p USING (sk_partido) "
               f"WHERE pr.tema_ia NOT IN ('nao_classificado', 'sem_proposicao') "
               f"AND NOT f.tipo_voto_indisponivel AND p.sigla = ANY(:partidos) "
               f"GROUP BY 1, 2 ORDER BY 1, 2"),
        "p4_proposicoes": (f"SELECT pr.tema_ia_nome AS tema, pr.identificacao, count(*) AS votacoes, "
                           f"pr.resumo_ia FROM {g}.fato_votacao f "
                           f"JOIN {g}.dim_proposicao pr USING (sk_proposicao) "
                           f"WHERE f.nominal AND pr.tema_ia NOT IN ('nao_classificado', 'sem_proposicao') "
                           f"GROUP BY 1, 2, 4 ORDER BY 1, 3 DESC, 2"),
    }


# =============================================================================
# FORMATAÇÃO (funções puras, testadas sem banco)
# =============================================================================

def numero(valor):
    """Número no formato brasileiro (1.234 / 98,5). Nulo vira travessão."""
    if valor is None:
        return "–"
    if isinstance(valor, bool):
        return "sim" if valor else "não"
    if isinstance(valor, int):
        return f"{valor:,}".replace(",", ".")
    try:
        v = float(valor)
    except (TypeError, ValueError):
        return str(valor)
    if v.is_integer():
        return f"{int(v):,}".replace(",", ".")
    return f"{v:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")


def resultado(aprovada):
    return {True: "aprovada", False: "rejeitada"}.get(aprovada, "sem resultado")


def tabela_md(linhas, colunas):
    """Lista de dicionários -> tabela Markdown. colunas = [(chave, título)]."""
    if not linhas:
        return "_(sem dados)_"
    def celula(v):
        texto = v if isinstance(v, str) else numero(v)
        return str(texto).replace("|", "/").replace("\n", " ")
    cab = "| " + " | ".join(t for _, t in colunas) + " |"
    sep = "|" + "|".join("---" for _ in colunas) + "|"
    corpo = ["| " + " | ".join(celula(l.get(k)) for k, _ in colunas) + " |" for l in linhas]
    return "\n".join([cab, sep] + corpo)


def pivotar(linhas, linha, coluna, valor, colunas):
    """Transforma [{linha, coluna, valor}] em [{linha, col1: v, col2: v...}] (tabela cruzada)."""
    saida = {}
    for l in linhas:
        saida.setdefault(l[linha], {linha: l[linha]})[l[coluna]] = l[valor]
    return [{c: d.get(c) for c in [linha] + colunas} for d in saida.values()]


def texto_relatorio(d, hoje=None):
    """Monta o Markdown a partir dos resultados das consultas (dicionário d)."""
    hoje = hoje or date.today()
    ligacao = {l["ligacao_proposicao"]: l for l in d["ligacao"]}
    total_votacoes = sum(l["votacoes"] for l in d["ligacao"])
    ligadas = total_votacoes - ligacao.get("sem_proposicao_na_base", {}).get("votacoes", 0)
    nt = d["nominais_tema"][0]
    p1 = d["p1_votacao"][0] if d["p1_votacao"] else None
    partes = [
        "# Camada gold: respostas com os dados atuais",
        "",
        f"Gerado em {hoje:%d/%m/%Y} por `python -m src.relatorio_gold`, direto do schema "
        f"`{d['schema']}` no Supabase. Para atualizar, rode o comando de novo.",
        "",
        "## O modelo hoje",
        "",
        tabela_md(d["linhas"], [("tabela", "Tabela"), ("linhas", "Linhas")]),
        "",
        f"- **Votações ligadas a uma proposição da base:** {numero(ligadas)} de "
        f"{numero(total_votacoes)}.",
        f"  - pelo campo da API (`uriProposicaoObjeto`): "
        f"{numero(ligacao.get('api', {}).get('votacoes', 0))}",
        f"  - pelo id da votação (`PROPOSIÇÃO-N`): "
        f"{numero(ligacao.get('id_votacao', {}).get('votacoes', 0))}",
        f"- **Votações nominais** (com voto de cada deputado): {numero(nt['nominais'])}, das quais "
        f"**{numero(nt['com_tema'])}** têm tema da Camada de IA. As demais são de tipos que a "
        f"IA não classifica (como PDL).",
        "",
        "## 1. Como cada partido votou?",
        "",
    ]
    if p1:
        partes += [
            f"Exemplo: a votação nominal com mais votos do último mês com votação nominal "
            f"({p1['ano_mes']}).",
            "",
            f"- **{p1['identificacao']}** ({p1['tema_ia_nome']}), {p1['data']:%d/%m/%Y}, "
            f"votação `{p1['id_votacao']}`: {resultado(p1['aprovada'])}, "
            f"{numero(p1['qtd_votos'])} votos.",
            f"- {p1['descricao']}",
            "",
            tabela_md(d["p1_partidos"], [("sigla", "Partido"), ("sim", "Sim"), ("nao", "Não"),
                                         ("abstencao", "Abstenção"), ("obstrucao", "Obstrução"),
                                         ("pct_sim", "% sim")]),
            "",
            f"Todas as votações nominais de {p1['ano_mes']}:",
            "",
            tabela_md([{**l, "resultado": resultado(l["aprovada"]),
                        "data": f"{l['data']:%d/%m}", "descricao": (l["descricao"] or "")[:90]}
                       for l in d["p1_mes"]],
                      [("data", "Dia"), ("identificacao", "Proposição"), ("descricao", "Descrição"),
                       ("resultado", "Resultado"), ("qtd_sim", "Sim"), ("qtd_nao", "Não")]),
            "",
        ]
    else:
        partes += ["_(nenhuma votação nominal com votos disponíveis)_", ""]
    partes += [
        "## 2. Os partidos votam unidos? Quem mais vota contra o próprio partido?",
        "",
        "**Coesão** é a porcentagem dos votos (sim ou não) iguais ao voto da maioria do partido "
        "naquela votação. A tabela mostra os partidos com pelo menos 200 votos.",
        "",
        tabela_md(d["p2_partidos"], [("sigla", "Partido"), ("votos", "Votos sim/não"),
                                     ("pct_com_maioria", "% com a maioria do partido")]),
        "",
        f"Deputados que mais votaram diferente da maioria do partido (com pelo menos "
        f"{MIN_VOTOS_DEPUTADO} votos, em votações com pelo menos 5 votos do partido):",
        "",
        tabela_md(d["p2_deputados"], [("nome", "Deputado"), ("sigla", "Partido no voto"),
                                      ("votos", "Votos"), ("contra_partido", "Contra a maioria"),
                                      ("pct_contra", "% contra")]),
        "",
        "## 3. Quantas votações foram aprovadas, por mês e por tipo?",
        "",
        tabela_md(d["p3_meses"], [("ano_mes", "Mês"), ("votacoes", "Votações"),
                                  ("aprovadas", "Aprovadas"), ("rejeitadas", "Rejeitadas"),
                                  ("nominais", "Nominais")]),
        "",
        f"Por tipo de proposição (combinações com pelo menos {MIN_VOTACOES_MES_TIPO} votações no "
        f"mês). A maior parte das votações é simbólica, em comissões, sem voto de cada deputado.",
        "",
        tabela_md(d["p3_tipos"], [("ano_mes", "Mês"), ("tipo", "Tipo"), ("votacoes", "Votações"),
                                  ("aprovadas", "Aprovadas")]),
        "",
        "## 4. Como cada partido votou em cada tema? (Camada de IA)",
        "",
        "Porcentagem de votos \"sim\" (entre sim e não) nas votações nominais, pelo tema da IA "
        "da proposição votada. Partidos com as maiores bancadas.",
        "",
        tabela_md(pivotar(d["p4"], "tema", "sigla", "pct_sim", PARTIDOS_P4),
                  [("tema", "Tema")] + [(p, p) for p in PARTIDOS_P4]),
        "",
        "**Leia com cuidado:** cada célula soma todas as votações nominais daquele tema, que "
        "incluem emendas, destaques e requerimentos sobre a proposição, não só o texto "
        "principal. Votar \"não\" numa emenda pode ser apoiar o projeto. Use como indicador e "
        "confira votação por votação (pergunta 1) antes de concluir a posição de um partido.",
        "",
        "Proposições por trás de cada tema:",
        "",
        tabela_md(d["p4_proposicoes"], [("tema", "Tema"), ("identificacao", "Proposição"),
                                        ("votacoes", "Votações nominais"),
                                        ("resumo_ia", "Resumo (IA)")]),
        "",
        "## Limitações",
        "",
        f"- **Poucas votações nominais** ({numero(nt['nominais'])} em 180 dias, num ano "
        f"eleitoral). As perguntas 1, 2 e 4 têm uma base pequena.",
        "- **Não votar não é faltar:** a API lista só quem votou. Faltas exigiriam a lista de "
        "presença, que não foi extraída.",
        "- **Partido do voto:** as análises usam `fato_voto.sk_partido`, o partido no momento do "
        "voto, e não o partido atual do deputado.",
        "- **Coesão pela maioria simples:** abstenção e obstrução ficam de fora da conta.",
        "- **Tema da IA:** PL, PLP, MPV, PEC, REQ e SLD são classificados. Um REQ que cita um "
        "projeto da base herda o tema dele. Votações de outros tipos (como PDL) aparecem como "
        "\"Não classificado\".",
        "",
    ]
    return "\n".join(partes)


# =============================================================================
# BANCO E LINHA DE COMANDO
# =============================================================================

def _linhas(conexao, sql, **params):
    return [dict(l._mapping) for l in conexao.execute(text(sql), params)]


def ler_dados(engine, gold):
    q = consultas(gold)
    with engine.connect() as c:
        d = {nome: _linhas(c, q[nome]) for nome in
             ["linhas", "ligacao", "nominais_tema", "p1_votacao", "p2_partidos",
              "p2_deputados", "p3_meses", "p3_tipos", "p4_proposicoes"]}
        d["p4"] = _linhas(c, q["p4"], partidos=PARTIDOS_P4)
        if d["p1_votacao"]:
            v = d["p1_votacao"][0]
            d["p1_partidos"] = _linhas(c, q["p1_partidos"], id_votacao=v["id_votacao"])
            d["p1_mes"] = _linhas(c, q["p1_mes"], ano_mes=v["ano_mes"])
    d["schema"] = gold
    return d


def gerar_relatorio(engine, gold, log, caminho=ARQUIVO_RELATORIO):
    caminho.write_text(texto_relatorio(ler_dados(engine, gold)), encoding="utf-8")
    log.info("Relatório da gold salvo em %s", caminho)
    return caminho


def main():
    from src.banco import ErroConfiguracao, criar_engine, diagnosticar, ler_url_banco, mascarar

    parser = argparse.ArgumentParser(description="Relatório com as respostas da camada gold.")
    parser.add_argument("--schema-teste", action="store_true", help="lê o schema gold_teste")
    args = parser.parse_args()
    log = configurar_log("relatorio_gold")
    try:
        url = ler_url_banco()
    except ErroConfiguracao as erro:
        log.error("%s", erro)
        raise SystemExit(1)
    gold = config.schemas(teste=args.schema_teste)["gold"]
    try:
        gerar_relatorio(criar_engine(url), gold, log)
    except Exception as erro:
        log.error("Falhou: %s", mascarar(f"{type(erro).__name__}: {erro}", url))
        log.error("Diagnóstico: %s", diagnosticar(erro))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
