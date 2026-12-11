"""
DASHBOARD  ->  dashboard/radar_legislativo.html

Lê a camada gold (e os números da Camada de IA) no Supabase e gera UM arquivo HTML interativo,
com os dados dentro dele. Abre com duplo clique no navegador; a senha do banco nunca vai para o
arquivo (só os números já agregados, que são dados públicos da Câmara).

Parte A, o que a Câmara fez (insights para o leitor):
  1. Panorama            3. Calendário eleitoral       5. Quem decide (esquerda/centro/direita)
  2. Prioridades (o que se propõe x o que se vota)     4. Transparência
Parte B, sobre os dados (técnica): qualidade da IA, pipeline e limitações.
Todos os números e manchetes são calculados a partir da gold a cada geração.

O layout fica em src/dashboard_template.html; este script só troca o marcador
/*__DADOS__*/ pelo JSON com os números.

Uso:
    python -m src.dashboard                  # lê gold/silver/controle
    python -m src.dashboard --schema-teste   # lê os schemas *_teste
"""
import argparse
import json
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import text

from src import config
from src import posicao_partidos as pos
from src.posicao_partidos import grupo
from src.temas import TEMAS
from src.utils import configurar_log

PASTA_DASHBOARD = config.RAIZ / "dashboard"
ARQUIVO_DASHBOARD = PASTA_DASHBOARD / "radar_legislativo.html"
TEMPLATE = config.RAIZ / "src" / "dashboard_template.html"
MARCADOR = "/*__DADOS__*/"
MIN_VOTOS_PARTIDO = 200   # coesão: só partidos com pelo menos 200 votos sim/não
MIN_VOTOS_DEPUTADO = 20   # deputados: só quem tem pelo menos 20 votos sim/não
SEM_TEMA = ("nao_classificado", "sem_proposicao")
ORIGEM_NO_PERIODO = "filtro_data_apresentacao"  # proposição apresentada nos 180 dias (tratamento.py)
MES_ELEICAO = "2026-10"  # 1º turno das eleições gerais: 04/10/2026
MIN_VOTOS_LADO = 3       # lado vencedor: o partido/bloco precisa de 3+ votos sim/não na votação
MIN_VOTACOES_LADO = 20   # e de 20+ votações para entrar na lista de partidos
MIN_APRESENTADAS_PAUTA = 50  # manchete da dor 2: só temas com pelo menos 50 propostas no período


# =============================================================================
# CONSULTAS (o schema entra como parâmetro: gold ou gold_teste)
# =============================================================================

def filtro_ano(g, ano, alias="f"):
    """Trecho ' AND ...' que limita as linhas de um fato (alias `alias`) a um ano civil."""
    if ano is None:
        return ""
    return f" AND {alias}.sk_data IN (SELECT sk_data FROM {g}.dim_data WHERE ano = {int(ano)})"


def consultas(g, ano=None):
    """`ano`: None = o período todo (2 anos); 2025, 2026... = só aquele ano civil."""
    fa = filtro_ano(g, ano)
    # proposição apresentada no período (e, com ano, apresentada naquele ano)
    no_periodo = f"pr.origem = '{ORIGEM_NO_PERIODO}'" + (
        f" AND extract(year FROM pr.data_apresentacao) = {int(ano)}" if ano is not None else "")
    base_sim_nao = (f"SELECT f.id_votacao, f.sk_partido, f.sk_deputado, f.tipo_voto "
                    f"FROM {g}.fato_voto f WHERE NOT f.tipo_voto_indisponivel "
                    f"AND f.tipo_voto IN ('sim', 'nao') AND f.sk_partido > 0{fa}")
    maioria = (f"SELECT id_votacao, sk_partido, mode() WITHIN GROUP (ORDER BY tipo_voto) "
               f"AS voto_maioria FROM base GROUP BY 1, 2")
    sem_tema = ", ".join(f"'{t}'" for t in SEM_TEMA)
    tipos_projeto = ", ".join(f"'{t}'" for t in config.TIPOS_PROJETO)
    return {
        "linhas": " UNION ALL ".join(
            f"SELECT '{t}' AS tabela, count(*) AS linhas FROM {g}.{t}"
            for t in ["dim_partido", "dim_deputado", "dim_proposicao", "fato_votacao", "fato_voto"]),
        "resumo": (f"SELECT min(d.data) AS inicio, max(d.data) AS fim, "
                   f"count(*) FILTER (WHERE f.nominal) AS nominais, "
                   f"(SELECT count(DISTINCT f.sk_deputado) FROM {g}.fato_voto f WHERE true{fa}) "
                   f"AS deputados_votaram "
                   f"FROM {g}.fato_votacao f JOIN {g}.dim_data d USING (sk_data) WHERE true{fa}"),
        "nominais": (f"SELECT f.id_votacao, d.data, pr.identificacao, pr.sigla_tipo, "
                     f"pr.tema_ia_nome AS tema, pr.resumo_ia, f.descricao, f.aprovada, "
                     f"f.qtd_votos, f.qtd_sim, f.qtd_nao "
                     f"FROM {g}.fato_votacao f JOIN {g}.dim_data d USING (sk_data) "
                     f"JOIN {g}.dim_proposicao pr USING (sk_proposicao) "
                     f"WHERE f.nominal AND NOT f.votos_indisponiveis AND f.qtd_votos > 0{fa} "
                     f"ORDER BY d.data DESC, f.id_votacao"),
        "nominais_partido": (f"SELECT f.id_votacao, p.sigla, sum(f.voto_sim) AS sim, "
                             f"sum(f.voto_nao) AS nao, sum(f.voto_abstencao) AS abstencao, "
                             f"sum(f.voto_obstrucao) AS obstrucao "
                             f"FROM {g}.fato_voto f JOIN {g}.dim_partido p USING (sk_partido) "
                             f"WHERE NOT f.tipo_voto_indisponivel AND f.sk_partido > 0{fa} "
                             f"GROUP BY 1, 2"),
        "coesao": (f"WITH base AS ({base_sim_nao}), maioria AS ({maioria}) "
                   f"SELECT p.sigla, count(*) AS votos, "
                   f"round(100.0 * avg((b.tipo_voto = m.voto_maioria)::int), 1) AS pct_com_maioria "
                   f"FROM base b JOIN maioria m USING (id_votacao, sk_partido) "
                   f"JOIN {g}.dim_partido p USING (sk_partido) "
                   f"GROUP BY 1 HAVING count(*) >= {MIN_VOTOS_PARTIDO} ORDER BY 3 DESC, 1"),
        "deputados": (f"WITH base AS ({base_sim_nao}), maioria AS ({maioria} HAVING count(*) >= 5) "
                      f"SELECT d.nome, p.sigla, count(*) AS votos, "
                      f"sum((b.tipo_voto <> m.voto_maioria)::int) AS contra_partido, "
                      f"round(100.0 * avg((b.tipo_voto <> m.voto_maioria)::int), 1) AS pct_contra "
                      f"FROM base b JOIN maioria m USING (id_votacao, sk_partido) "
                      f"JOIN {g}.dim_deputado d USING (sk_deputado) "
                      f"JOIN {g}.dim_partido p USING (sk_partido) "
                      f"GROUP BY 1, 2 HAVING count(*) >= {MIN_VOTOS_DEPUTADO} "
                      f"ORDER BY 5 DESC, 4 DESC, 1"),
        "meses": (f"SELECT d.ano_mes, count(*) AS votacoes, "
                  f"count(*) FILTER (WHERE f.aprovada) AS aprovadas, "
                  f"count(*) FILTER (WHERE f.aprovada = false) AS rejeitadas, "
                  f"count(*) FILTER (WHERE f.aprovada IS NULL) AS sem_resultado, "
                  f"count(*) FILTER (WHERE f.nominal) AS nominais "
                  f"FROM {g}.fato_votacao f JOIN {g}.dim_data d USING (sk_data) WHERE true{fa} "
                  f"GROUP BY 1 ORDER BY 1"),
        # Dor 2: por tema, quantos projetos foram APRESENTADOS no período e quantos tiveram
        # alguma VOTAÇÃO no período (em comissão ou no Plenário, apresentados em qualquer data)
        "pauta": (f"SELECT pr.tema_ia_nome AS tema, "
                  f"count(*) FILTER (WHERE {no_periodo}) AS apresentadas, "
                  f"count(v.sk_proposicao) AS votadas, "
                  f"count(*) FILTER (WHERE v.plenario) AS no_plenario, "
                  f"count(v.sk_proposicao) FILTER (WHERE {no_periodo}) "
                  f"AS apresentadas_e_votadas "
                  f"FROM {g}.dim_proposicao pr "
                  f"LEFT JOIN (SELECT sk_proposicao, bool_or(sigla_orgao = 'PLEN') AS plenario "
                  f"FROM {g}.fato_votacao f WHERE true{fa} GROUP BY 1) v USING (sk_proposicao) "
                  f"WHERE pr.sigla_tipo IN ({tipos_projeto}) AND pr.tema_ia NOT IN ({sem_tema}) "
                  f"GROUP BY 1"),
        # Exemplos de projetos votados de cada tema (os de votação mais recente)
        "exemplos": (f"SELECT tema, identificacao, ementa FROM ("
                     f"SELECT pr.tema_ia_nome AS tema, pr.identificacao, pr.ementa, "
                     f"row_number() OVER (PARTITION BY pr.tema_ia_nome "
                     f"ORDER BY max(d.data) DESC, pr.identificacao) AS n "
                     f"FROM {g}.fato_votacao f JOIN {g}.dim_proposicao pr USING (sk_proposicao) "
                     f"JOIN {g}.dim_data d USING (sk_data) "
                     f"WHERE pr.sigla_tipo IN ({tipos_projeto}) AND pr.tema_ia NOT IN ({sem_tema}){fa} "
                     f"GROUP BY pr.sk_proposicao, pr.tema_ia_nome, pr.identificacao, pr.ementa"
                     f") x WHERE n <= 3 ORDER BY tema, n"),
        # Deputados que votaram por partido (para o tamanho de cada bloco)
        "deputados_partido": (f"SELECT p.sigla, count(DISTINCT f.sk_deputado) AS deputados "
                              f"FROM {g}.fato_voto f JOIN {g}.dim_partido p USING (sk_partido) "
                              f"WHERE f.sk_partido > 0{fa} GROUP BY 1"),
        # Dor 3: quantas votações registram o voto de cada deputado (nominais)
        "transparencia": (f"SELECT count(*) AS votacoes, "
                          f"count(*) FILTER (WHERE nominal) AS nominais, "
                          f"count(*) FILTER (WHERE sigla_orgao = 'PLEN') AS plenario, "
                          f"count(*) FILTER (WHERE sigla_orgao = 'PLEN' AND nominal) "
                          f"AS plenario_nominais, "
                          f"count(*) FILTER (WHERE aprovada AND NOT nominal) AS aprovadas_simbolicas, "
                          f"count(DISTINCT sk_proposicao) FILTER (WHERE sk_proposicao > 0) "
                          f"AS proposicoes_votadas, "
                          f"count(DISTINCT sk_proposicao) FILTER (WHERE nominal AND sk_proposicao > 0) "
                          f"AS proposicoes_com_nominal "
                          f"FROM {g}.fato_votacao f WHERE true{fa}"),
        "tema_partido": (f"SELECT pr.tema_ia_nome AS tema, p.sigla, "
                         f"count(DISTINCT f.id_votacao) AS votacoes, "
                         f"sum(f.voto_sim) AS sim, sum(f.voto_nao) AS nao "
                         f"FROM {g}.fato_voto f JOIN {g}.dim_proposicao pr USING (sk_proposicao) "
                         f"JOIN {g}.dim_partido p USING (sk_partido) "
                         f"WHERE pr.tema_ia NOT IN ({sem_tema}) AND NOT f.tipo_voto_indisponivel "
                         f"AND f.sk_partido > 0{fa} GROUP BY 1, 2"),
    }


def consultas_historico(h, ano=None):
    """Tela "Quem decide": votações nominais do Plenário de 2 anos (src/historico_plenario.py).

    `ano`: None = os 2 anos; 2025, 2026... = só as votações daquele ano civil.
    """
    do_ano = f" AND extract(year FROM data) = {int(ano)}" if ano is not None else ""
    ids = (f" AND {{c}} IN (SELECT id FROM {h}.votacoes_plenario WHERE true{do_ano})"
           if ano is not None else "")
    return {
        "periodo": (f"SELECT min(data) AS inicio, max(data) AS fim, count(*) AS votacoes, "
                    f"count(*) FILTER (WHERE nominal AND NOT votos_indisponiveis) AS nominais "
                    f"FROM {h}.votacoes_plenario WHERE true{do_ano}"),
        "nominais": (f"SELECT id AS id_votacao, data, aprovacao AS aprovada "
                     f"FROM {h}.votacoes_plenario WHERE nominal AND NOT votos_indisponiveis{do_ano} "
                     f"ORDER BY data, id"),
        "partidos": (f"SELECT id_votacao, deputado_sigla_partido AS sigla, "
                     f"count(*) FILTER (WHERE tipo_voto_padronizado = 'sim') AS sim, "
                     f"count(*) FILTER (WHERE tipo_voto_padronizado = 'nao') AS nao, "
                     f"count(*) FILTER (WHERE tipo_voto_padronizado = 'abstencao') AS abstencao, "
                     f"count(*) FILTER (WHERE tipo_voto_padronizado = 'obstrucao') AS obstrucao "
                     f"FROM {h}.votos_plenario "
                     f"WHERE deputado_sigla_partido IS NOT NULL AND NOT tipo_voto_indisponivel"
                     f"{ids.format(c='id_votacao')} GROUP BY 1, 2"),
        # Governismo: votos sim/não dos deputados de cada partido iguais à orientação do
        # Governo, só nas votações em que o Governo orientou Sim ou Não
        "governismo": (f"SELECT v.deputado_sigla_partido AS sigla, count(*) AS votos, "
                       f"count(*) FILTER (WHERE v.tipo_voto_padronizado = o.orientacao) AS seguiu, "
                       f"count(DISTINCT v.id_votacao) AS votacoes "
                       f"FROM {h}.votos_plenario v JOIN {h}.orientacoes_plenario o "
                       f"ON o.id_votacao = v.id_votacao AND o.sigla_orientacao = 'Governo' "
                       f"AND o.orientacao IN ('sim', 'nao') "
                       f"WHERE v.tipo_voto_padronizado IN ('sim', 'nao') "
                       f"AND v.deputado_sigla_partido IS NOT NULL AND NOT v.tipo_voto_indisponivel"
                       f"{ids.format(c='v.id_votacao')} GROUP BY 1"),
        "votacoes_orientadas": (f"SELECT count(DISTINCT id_votacao) AS n FROM {h}.orientacoes_plenario "
                                f"WHERE sigla_orientacao = 'Governo' AND orientacao IN ('sim', 'nao')"
                                f"{ids.format(c='id_votacao')}"),
    }


# =============================================================================
# FUNÇÕES PURAS (testadas em tests/test_dashboard.py)
# =============================================================================

def _valor_json(v):
    if isinstance(v, Decimal):
        return int(v) if v == v.to_integral_value() else float(v)
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    raise TypeError(f"tipo não serializável: {type(v).__name__}")


def para_json(dados):
    """JSON seguro para ir dentro de <script>: '</' não pode fechar a tag por engano."""
    return (json.dumps(dados, ensure_ascii=False, default=_valor_json, separators=(",", ":"))
            .replace("</", "<\\/"))


def juntar_votos_partido(nominais, por_partido):
    """Coloca em cada votação nominal a lista de partidos (mais votos primeiro)."""
    partidos = {}
    for l in por_partido:
        partidos.setdefault(l["id_votacao"], []).append(
            {k: l[k] for k in ("sigla", "sim", "nao", "abstencao", "obstrucao")})
    saida = []
    for v in nominais:
        lista = partidos.get(v["id_votacao"], [])
        lista.sort(key=lambda p: (-(p["sim"] + p["nao"] + p["abstencao"] + p["obstrucao"]),
                                  p["sigla"]))
        saida.append({**v, "partidos": lista})
    return saida


def pct(parte, todo):
    return round(100 * parte / todo, 1) if todo else None


def indicador_pauta(linhas, minimo=MIN_APRESENTADAS_PAUTA):
    """Dor 2: a fatia de cada tema no que se PROPÕE e no que se VOTA.

    razao = % das votadas / % das apresentadas. Acima de 1: o tema pesa mais na votação do
    que na proposta (a Câmara prioriza); abaixo de 1: pesa menos (fica para trás).
    `mais` e `menos` (para a manchete) só consideram temas com pelo menos `minimo`
    propostas, para uma fatia pequena não virar manchete por acaso.
    """
    tot_a = sum(l["apresentadas"] for l in linhas)
    tot_v = sum(l["votadas"] for l in linhas)
    temas = []
    for l in linhas:
        pa, pv = pct(l["apresentadas"], tot_a), pct(l["votadas"], tot_v)
        razao = round(pv / pa, 2) if pa and pv is not None else None
        temas.append({**l, "pct_apresentadas": pa, "pct_votadas": pv, "razao": razao})
    temas.sort(key=lambda t: (t["razao"] is None, -(t["razao"] or 0), t["tema"]))
    elegiveis = [t for t in temas if t["razao"] is not None and t["apresentadas"] >= minimo]
    return {"temas": temas, "total_apresentadas": tot_a, "total_votadas": tot_v,
            "apresentadas_e_votadas": sum(l["apresentadas_e_votadas"] for l in linhas),
            "minimo": minimo,
            "mais": elegiveis[0] if elegiveis else None,
            "menos": elegiveis[-1] if len(elegiveis) > 1 else None}


def indicador_transparencia(t):
    """Dor 3: as porcentagens a partir das contagens da consulta 'transparencia'."""
    return {**t,
            "pct_nominais": pct(t["nominais"], t["votacoes"]),
            "pct_aprovadas_simbolicas": pct(t["aprovadas_simbolicas"], t["votacoes"]),
            "pct_plenario_nominais": pct(t["plenario_nominais"], t["plenario"]),
            "pct_proposicoes_com_nominal": pct(t["proposicoes_com_nominal"],
                                               t["proposicoes_votadas"])}


def _venceu(sim, nao, aprovada):
    """O lado (sim/não) da maioria venceu? None quando não dá para dizer (empate ou poucos votos)."""
    if aprovada is None or sim + nao < MIN_VOTOS_LADO or sim == nao:
        return None
    return (sim > nao) == aprovada


def perfil_partidos(governismo):
    """Duas camadas de cada partido: ideologia (especialistas) e comportamento (voto).

    `governismo`: linhas {sigla, votos, seguiu} da consulta do histórico (pode ser vazia).
    """
    gov = {l["sigla"]: l for l in governismo}
    siglas = set(gov) | set(pos.NOTAS) | set(pos.FORA_DA_PESQUISA)
    perfis = {}
    for s in siglas:
        g = gov.get(s)
        pct_gov = pct(g["seguiu"], g["votos"]) if g else None
        votos = g["votos"] if g else 0
        perfis[s] = {"sigla": s, "nota": pos.NOTAS.get(s), "grupo": grupo(s),
                     "fora_da_pesquisa": pos.FORA_DA_PESQUISA.get(s),
                     "federacao": pos.FEDERACOES.get(s), "governismo": pct_gov,
                     "votos_governismo": votos,
                     "comportamento": pos.comportamento(pct_gov, votos)}
    return perfis


def grupos_divididos(perfis, siglas):
    """Grupos ideológicos cujos partidos (entre `siglas`) votam de formas diferentes."""
    comp = {}
    for s in siglas:
        p = perfis.get(s)
        if p and p["comportamento"] != pos.SEM_DADOS:
            comp.setdefault(p["grupo"], set()).add(p["comportamento"])
    return {g for g, c in comp.items() if len(c) > 1}


def fabrica_bloco(perfis, divididos):
    """Função sigla -> bloco: o grupo ideológico, dividido pelo comportamento quando preciso."""
    def bloco_de(sigla):
        p = perfis.get(sigla)
        g = p["grupo"] if p else grupo(sigla)
        if g in divididos and p:
            return f"{g} · {p['comportamento'].lower()}"
        return g
    return bloco_de


def ordem_blocos(nomes):
    """Esquerda -> Direita e, dentro do grupo, Base -> Independente -> Oposição."""
    grupos = pos.GRUPOS + [pos.ROTULO_FORA]
    comps = [c.lower() for c in pos.COMPORTAMENTOS] + [pos.SEM_DADOS.lower()]
    def chave(n):
        g, _, c = n.partition(" · ")
        return (grupos.index(g) if g in grupos else len(grupos), comps.index(c) if c in comps else -1)
    return sorted(nomes, key=chave)


def lado_vencedor_partidos(nominais, minimo=MIN_VOTACOES_LADO, bloco_de=grupo):
    """% das votações nominais em que a maioria de cada partido ficou do lado que venceu."""
    contas = {}
    for v in nominais:
        for p in v["partidos"]:
            r = _venceu(p["sim"], p["nao"], v["aprovada"])
            if r is not None:
                c = contas.setdefault(p["sigla"], [0, 0])
                c[0] += 1
                c[1] += r
    saida = [{"sigla": s, "votacoes": n, "pct": pct(ganhou, n), "grupo": bloco_de(s)}
             for s, (n, ganhou) in contas.items() if n >= minimo]
    return sorted(saida, key=lambda x: (-x["pct"], x["sigla"]))


def blocos(nominais, deputados_partido, bloco_de=grupo):
    """Cada bloco: tamanho, % do lado vencedor e união (votos juntos)."""
    deps, partidos = {}, {}
    for l in sorted(deputados_partido, key=lambda l: (-l["deputados"], l["sigla"])):
        b = bloco_de(l["sigla"])
        deps[b] = deps.get(b, 0) + l["deputados"]
        partidos.setdefault(b, []).append(l["sigla"])
    total_deps = sum(deps.values())
    contas = {}
    for v in nominais:
        soma = {}
        for p in v["partidos"]:
            s = soma.setdefault(bloco_de(p["sigla"]), [0, 0])
            s[0] += p["sim"]
            s[1] += p["nao"]
        for b, (sim, nao) in soma.items():
            r = _venceu(sim, nao, v["aprovada"])
            if r is not None:
                c = contas.setdefault(b, {"votacoes": 0, "venceu": 0, "uniao": 0.0})
                c["votacoes"] += 1
                c["venceu"] += r
                c["uniao"] += max(sim, nao) / (sim + nao)
    saida = []
    for b in ordem_blocos(set(deps) | set(contas)):
        c = contas.get(b, {"votacoes": 0, "venceu": 0, "uniao": 0.0})
        saida.append({"grupo": b, "deputados": deps.get(b, 0),
                      "pct_deputados": pct(deps.get(b, 0), total_deps),
                      "partidos": partidos.get(b, []), "votacoes": c["votacoes"],
                      "pct_lado_vencedor": pct(c["venceu"], c["votacoes"]),
                      "uniao": round(100 * c["uniao"] / c["votacoes"], 1) if c["votacoes"] else None})
    return saida


def custo_tokens(chamadas, tokens_in, tokens_out, custo_usd, feitas_pela_ia,
                 classificaveis=None, dias_janela=config.DIAS_PADRAO):
    """Detalhe do custo de tokens para o painel (equivalente no plano pago).

    `feitas_pela_ia`: proposições cujo tema veio da IA (a herança não gasta token).
    `classificaveis`: proposições na base (janela de `dias_janela` dias), para estimar
    quanto custaria por mês manter a classificação em dia no plano pago.
    """
    preco = config.PRECOS_IA_USD[config.MODELO_IA]
    tokens_in, tokens_out, custo_usd = int(tokens_in), int(tokens_out), float(custo_usd)
    por_proposicao = custo_usd / feitas_pela_ia if feitas_pela_ia else None
    por_mes = (classificaveis / (dias_janela / 30.44) if classificaveis else None)
    return {
        "tokens_entrada": tokens_in,
        "tokens_saida": tokens_out,
        "custo_entrada_usd": round(tokens_in * preco["entrada"] / 1e6, 2),
        "custo_saida_usd": round(tokens_out * preco["saida"] / 1e6, 2),
        "preco_entrada": preco["entrada"],
        "preco_saida": preco["saida"],
        "precos_consultados_em": config.PRECOS_IA_CONSULTADOS_EM,
        "feitas_pela_ia": int(feitas_pela_ia),
        "tokens_por_proposicao": round((tokens_in + tokens_out) / feitas_pela_ia) if feitas_pela_ia else None,
        "custo_por_mil_usd": round(1000 * por_proposicao, 2) if por_proposicao is not None else None,
        "proposicoes_por_mes": round(por_mes) if por_mes else None,
        "custo_mes_usd": (round(por_mes * por_proposicao, 2)
                          if por_mes and por_proposicao is not None else None),
        "chamadas": int(chamadas),
    }


def dados_ia(resumo, custo, por_origem, revisao, classificaveis=None):
    """Números da tela da dor 1 a partir do resumo da Camada de IA e da revisão da amostra."""
    n_execucoes, chamadas, tokens_in, tokens_out, custo_usd = custo
    return {
        "custo": custo_tokens(chamadas, tokens_in, tokens_out, custo_usd,
                              por_origem.get("ia", 0), classificaveis),
        "classificadas": sum(por_origem.values()),
        "por_origem": por_origem,
        "por_confianca": resumo["por_confianca"],
        "concordancia_ampla": pct(resumo["ampla"]["sim"], resumo["ampla"]["comparadas"]),
        "concordancia_estrita": pct(resumo["estrita"]["sim"], resumo["estrita"]["comparadas"]),
        "comparadas": resumo["ampla"]["comparadas"],
        "chamadas": int(chamadas),
        "tokens": int(tokens_in) + int(tokens_out),
        "custo_pago_usd": round(float(custo_usd), 2),
        "custo_real_usd": 0,
        "modelo": config.MODELO_IA,
        "revisao": revisao,
    }


def resumo_revisao(r):
    """Só o que o dashboard mostra da revisão (sem as linhas inteiras)."""
    if not r or not r["revisadas"]:
        return None
    return {"revisadas": r["revisadas"], "certo": r["certo"], "parcial": r["parcial"],
            "errado": r["errado"], "acerto_estrito": pct(r["certo"], r["revisadas"]),
            "acerto_amplo": pct(r["certo"] + r["parcial"], r["revisadas"])}


def montar_html(dados, template):
    if template.count(MARCADOR) != 1:
        raise ValueError(f"o template precisa ter o marcador {MARCADOR} exatamente uma vez")
    return template.replace(MARCADOR, para_json(dados))


# =============================================================================
# BANCO E ARQUIVOS
# =============================================================================

def _linhas(conexao, sql, **params):
    return [dict(l._mapping) for l in conexao.execute(text(sql), params)]


def ler_revisao():
    from src.revisao_ia import ARQUIVO_AMOSTRA, apurar, ler_csv
    if not ARQUIVO_AMOSTRA.exists():
        return None
    try:
        return resumo_revisao(apurar(ler_csv(ARQUIVO_AMOSTRA)))
    except ValueError:  # veredito inválido na planilha: o dashboard sai sem a revisão
        return None


def ler_historico(conexao, schema, ano=None):
    """Nominais do Plenário de 2 anos, no mesmo formato de `nominais`. None se não houver."""
    from src.banco import tabela_existe
    if not (tabela_existe(conexao, schema, "votacoes_plenario")
            and tabela_existe(conexao, schema, "votos_plenario")):
        return None
    q = consultas_historico(schema, ano)
    periodo = _linhas(conexao, q["periodo"])[0]
    if not periodo["nominais"]:
        return None
    nominais = juntar_votos_partido(_linhas(conexao, q["nominais"]), _linhas(conexao, q["partidos"]))
    governismo, orientadas = [], 0
    if tabela_existe(conexao, schema, "orientacoes_plenario"):
        governismo = _linhas(conexao, q["governismo"])
        orientadas = _linhas(conexao, q["votacoes_orientadas"])[0]["n"]
    return periodo, nominais, governismo, orientadas


# ----------------------------------------------------------------------------- cota parlamentar
MESES_COTA = 24            # janela móvel: os últimos 24 meses fechados
MIN_MESES_COTA = 6         # mínimo de meses com despesa para entrar na comparação com os pares
TOP_FORNECEDORES = 5
# Nomes curtos das categorias da API (as 4 de passagem aérea viram uma só)
CATEGORIAS = {
    "DIVULGAÇÃO DA ATIVIDADE PARLAMENTAR.": "Divulgação do mandato",
    "PASSAGEM AÉREA - SIGEPA": "Passagens aéreas", "PASSAGEM AÉREA - REEMBOLSO": "Passagens aéreas",
    "PASSAGEM AÉREA - RPA": "Passagens aéreas", "PASSAGEM AÉREA - MISSÃO OFICIAL": "Passagens aéreas",
    "LOCAÇÃO OU FRETAMENTO DE VEÍCULOS AUTOMOTORES": "Aluguel de veículos",
    "MANUTENÇÃO DE ESCRITÓRIO DE APOIO À ATIVIDADE PARLAMENTAR": "Escritório no estado",
    "COMBUSTÍVEIS E LUBRIFICANTES.": "Combustível",
    "HOSPEDAGEM ,EXCETO DO PARLAMENTAR NO DISTRITO FEDERAL.": "Hospedagem",
    "TELEFONIA": "Telefonia",
    "LOCAÇÃO OU FRETAMENTO DE AERONAVES": "Aluguel de aeronaves",
    "COMPLEMENTAÇÃO DO AUXÍLIO-MORADIA": "Complemento de auxílio-moradia",
    "SERVIÇO DE SEGURANÇA PRESTADO POR EMPRESA ESPECIALIZADA.": "Segurança",
    "SERVIÇO DE TÁXI, PEDÁGIO E ESTACIONAMENTO": "Táxi, pedágio e estacionamento",
    "FORNECIMENTO DE ALIMENTAÇÃO DO PARLAMENTAR": "Alimentação",
}


def nome_categoria(tipo):
    """Nome curto da categoria; as que não estão no dicionário viram 'Primeira maiúscula'."""
    if tipo in CATEGORIAS:
        return CATEGORIAS[tipo]
    t = (tipo or "Outros").strip().rstrip(".").lower()
    return t[:1].upper() + t[1:]


def consultas_despesas(h, ano=None):
    """Cota parlamentar (src/despesas_deputados.py): só meses fechados.

    `ano`: None = os últimos MESES_COTA meses; 2025, 2026... = os meses daquele ano civil.
    """
    if ano is None:
        janela = (f"ano_mes < to_char(current_date, 'YYYY-MM') AND "
                  f"ano_mes >= to_char(current_date - interval '{MESES_COTA} months', 'YYYY-MM')")
    else:
        janela = f"ano_mes < to_char(current_date, 'YYYY-MM') AND ano_mes LIKE '{int(ano)}-%'"
    t = f"{h}.despesas_deputados"
    return {
        "mensal": (f"SELECT ano_mes, sum(valor_liquido) AS valor, count(DISTINCT id_deputado) AS deputados "
                   f"FROM {t} WHERE {janela} GROUP BY 1 ORDER BY 1"),
        "deputados": (f"SELECT id_deputado, max(nome_deputado) AS nome, max(sigla_uf) AS uf, "
                      f"count(DISTINCT ano_mes) AS meses, sum(valor_liquido) AS total "
                      f"FROM {t} WHERE {janela} GROUP BY 1"),
        "categorias": (f"SELECT id_deputado, tipo_despesa, sum(valor_liquido) AS valor "
                       f"FROM {t} WHERE {janela} GROUP BY 1, 2"),
        "fornecedores": (f"SELECT id_deputado, nome, valor FROM ("
                         f"SELECT id_deputado, max(nome_fornecedor) AS nome, sum(valor_liquido) AS valor, "
                         f"row_number() OVER (PARTITION BY id_deputado ORDER BY sum(valor_liquido) DESC) AS n "
                         f"FROM {t} WHERE {janela} AND cnpj_fornecedor IS NOT NULL "
                         f"GROUP BY id_deputado, cnpj_fornecedor) x WHERE n <= {TOP_FORNECEDORES}"),
    }


def mediana(valores):
    v = sorted(valores)
    if not v:
        return None
    m = len(v) // 2
    return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2


def perfil_cota(deputados, minimo=MIN_MESES_COTA):
    """Por deputado: R$ por mês com despesa e a diferença para a MEDIANA dos pares do estado.

    Só entra na comparação (e na mediana) quem tem pelo menos `minimo` meses com despesa:
    um suplente com 1 mês distorceria a conta. Devolve (deputados, estados).
    """
    for d in deputados:
        d["mensal"] = round(float(d["total"]) / d["meses"], 2) if d["meses"] else None
        d["comparavel"] = d["meses"] >= minimo
    por_uf = {}
    for d in deputados:
        if d["comparavel"]:
            por_uf.setdefault(d["uf"], []).append(d["mensal"])
    estados = sorted(({"uf": uf, "mediana": round(mediana(v), 2), "deputados": len(v)}
                      for uf, v in por_uf.items()), key=lambda e: -e["mediana"])
    med = {e["uf"]: e["mediana"] for e in estados}
    for d in deputados:
        m = med.get(d["uf"])
        d["mediana_uf"] = m
        d["dif_uf"] = round(100 * (d["mensal"] / m - 1), 1) if d["comparavel"] and m else None
    return sorted(deputados, key=lambda d: (d["nome"] or "")), estados


def dados_cota(mensal, deputados, categorias, fornecedores):
    deps, estados = perfil_cota([dict(d) for d in deputados])
    por_cat, cat_dep = {}, {}
    for l in categorias:
        nome = nome_categoria(l["tipo_despesa"])
        por_cat[nome] = por_cat.get(nome, 0) + float(l["valor"])
        cd = cat_dep.setdefault(l["id_deputado"], {})
        cd[nome] = cd.get(nome, 0) + float(l["valor"])
    total = sum(por_cat.values())
    cats = sorted(({"categoria": k, "valor": round(v, 2), "pct": pct(v, total)}
                   for k, v in por_cat.items()), key=lambda c: -c["valor"])
    forn = {}
    for l in sorted(fornecedores, key=lambda l: -float(l["valor"])):
        forn.setdefault(l["id_deputado"], []).append({"nome": l["nome"], "valor": round(float(l["valor"]), 2)})
    for d in deps:
        d["categorias"] = sorted(([k, round(v, 2)] for k, v in cat_dep.get(d["id_deputado"], {}).items()),
                                 key=lambda c: -c[1])
        d["fornecedores"] = forn.get(d["id_deputado"], [])
        d["total"] = round(float(d["total"]), 2)
    comparaveis = [d["mensal"] for d in deps if d["comparavel"]]
    return {"total": round(total, 2), "categorias": cats,
            "mensal": [{"ano_mes": m["ano_mes"], "valor": round(float(m["valor"]), 2),
                        "deputados": m["deputados"]} for m in mensal],
            "estados": estados, "deputados": deps,
            "mediana_nacional": round(mediana(comparaveis), 2) if comparaveis else None,
            "min_meses": MIN_MESES_COTA}


def ler_despesas(conexao, schema, ano=None):
    from src.banco import tabela_existe
    if not tabela_existe(conexao, schema, "despesas_deputados"):
        return None
    q = consultas_despesas(schema, ano)
    mensal = _linhas(conexao, q["mensal"])
    if not mensal:
        return None
    return dados_cota(mensal, _linhas(conexao, q["deputados"]), _linhas(conexao, q["categorias"]),
                      _linhas(conexao, q["fornecedores"]))


def dados_quem_decide(nominais_180d, deputados_partido, historico):
    """Usa o histórico de 2 anos do Plenário quando existe; senão, as nominais dos 180 dias.

    Os blocos seguem a ideologia (especialistas) e, quando os partidos de um mesmo grupo
    votam de formas diferentes (ex.: parte da direita negocia com o governo, parte faz
    oposição), o grupo é dividido pelo comportamento medido no voto.
    """
    if historico:
        periodo, nominais, governismo, orientadas = historico
        base = {"fonte": "historico", "inicio": periodo["inicio"], "fim": periodo["fim"],
                "orgao": "Plenário", "votacoes_orientadas": orientadas}
    else:
        nominais, governismo = nominais_180d, []
        datas = [v["data"] for v in nominais if v.get("data")]
        base = {"fonte": "180d", "inicio": min(datas) if datas else None,
                "fim": max(datas) if datas else None, "orgao": "Plenário e comissões",
                "votacoes_orientadas": 0}
    base["nominais"] = len(nominais)
    base["com_resultado"] = sum(1 for v in nominais if v["aprovada"] is not None)

    perfis = perfil_partidos(governismo)
    presentes = {l["sigla"] for l in deputados_partido} | {
        p["sigla"] for v in nominais for p in v["partidos"]}
    bloco_de = fabrica_bloco(perfis, grupos_divididos(perfis, presentes))
    lado = lado_vencedor_partidos(nominais, bloco_de=bloco_de)
    lado_por_sigla = {l["sigla"]: l for l in lado}
    deps = {l["sigla"]: l["deputados"] for l in deputados_partido}
    tabela = []
    for s in sorted(presentes):
        p = perfis.get(s) or {"sigla": s, "nota": None, "grupo": grupo(s), "federacao": None,
                              "fora_da_pesquisa": None, "governismo": None,
                              "votos_governismo": 0, "comportamento": pos.SEM_DADOS}
        l = lado_por_sigla.get(s)
        tabela.append({**p, "bloco": bloco_de(s), "deputados": deps.get(s, 0),
                       "pct_lado_vencedor": l["pct"] if l else None,
                       "votacoes_lado": l["votacoes"] if l else 0})
    tabela.sort(key=lambda x: (x["nota"] is None, x["nota"] or 0, x["sigla"]))
    return {"base": base, "lado_vencedor": lado, "partidos": tabela,
            "blocos": blocos(nominais, deputados_partido, bloco_de),
            "regras": {"corte_base": pos.CORTE_BASE, "corte_oposicao": pos.CORTE_OPOSICAO,
                       "min_votos": pos.MIN_VOTOS_COMPORTAMENTO, "faixas": pos.FAIXAS}}


def anos_do_periodo(inicio, fim):
    """Anos civis que ganham um filtro próprio: os que têm dados desde janeiro.

    Ex.: dados de 09/12/2024 a 09/12/2026 -> [2025, 2026]; as semanas de dez/2024 só
    entram no período todo ("2 anos").
    """
    if not inicio or not fim:
        return []
    inicio, fim = date.fromisoformat(str(inicio)[:10]), date.fromisoformat(str(fim)[:10])
    return [a for a in range(inicio.year, fim.year + 1) if inicio <= date(a, 1, 31)]


def ler_periodo(conexao, nomes, ano=None):
    """Tudo o que muda com o período escolhido (gold, histórico do Plenário e cota)."""
    q = consultas(nomes["gold"], ano)
    d = {nome: _linhas(conexao, q[nome]) for nome in
         ["linhas", "resumo", "nominais", "coesao", "deputados", "meses", "pauta",
          "transparencia", "tema_partido", "exemplos", "deputados_partido"]}
    d["nominais"] = juntar_votos_partido(d["nominais"], _linhas(conexao, q["nominais_partido"]))
    schema_h = nomes.get("historico", config.SCHEMA_HISTORICO)
    historico = ler_historico(conexao, schema_h, ano)
    d["cota"] = ler_despesas(conexao, schema_h, ano)
    d["linhas"] = {l["tabela"]: l["linhas"] for l in d["linhas"]}
    d["resumo"] = d["resumo"][0]
    d["pauta"] = indicador_pauta(d["pauta"])
    d["transparencia"] = indicador_transparencia(d["transparencia"][0])
    d["quem_decide"] = dados_quem_decide(d["nominais"], d.pop("deputados_partido"), historico)
    d["grupo_partido"] = {l["sigla"]: grupo(l["sigla"]) for v in d["nominais"] for l in v["partidos"]}
    d["ano"] = ano
    return d


def resumo_comparacao(p):
    """Os números de um período que a comparação entre anos mostra lado a lado."""
    t, qd, cota = p["transparencia"], p["quem_decide"], p.get("cota")
    aprovadas = sum(m["aprovadas"] for m in p["meses"])
    return {"votacoes": t["votacoes"], "pct_aprovadas": pct(aprovadas, t["votacoes"]),
            "pct_nominais": t["pct_nominais"],
            "nominais_plenario": qd["base"]["nominais"],
            "blocos": {b["grupo"]: b["pct_lado_vencedor"] for b in qd["blocos"] if b["votacoes"]},
            "governismo": {x["sigla"]: x["governismo"] for x in qd["partidos"]
                           if x["governismo"] is not None and x["votos_governismo"] >= 50},
            "cota_mensal": (round(cota["total"] / len(cota["mensal"]), 2)
                            if cota and cota["mensal"] else None),
            "cota_meses": len(cota["mensal"]) if cota else 0,
            "mais_votado": (max(p["pauta"]["temas"], key=lambda x: x["votadas"])["tema"]
                            if p["pauta"]["temas"] else None)}


def ler_dados(engine, nomes):
    """Um bloco de dados por período: os 2 anos ("todos") e cada ano civil com dados desde janeiro."""
    from src.classificacao_banco import ler_dados_resumo, resumir

    with engine.connect() as c:
        periodos = {"todos": ler_periodo(c, nomes)}
        anos = anos_do_periodo(periodos["todos"]["resumo"]["inicio"],
                               periodos["todos"]["resumo"]["fim"])
        for ano in anos:
            periodos[str(ano)] = ler_periodo(c, nomes, ano)
    classificacoes, oficiais, custo, n_classificaveis = ler_dados_resumo(engine, nomes)
    projetos = [x for x in classificacoes if x["sigla_tipo"] in config.TIPOS_PROJETO]
    por_origem = {}
    por_confianca = {nivel: 0 for nivel in ("alta", "media", "baixa")}
    for x in classificacoes:
        por_origem[x["origem_tema"]] = por_origem.get(x["origem_tema"], 0) + 1
        if x["origem_tema"] == "ia":  # a herança copia o tema; a confiança é da IA
            por_confianca[x["confianca"]] += 1
    ia = dados_ia(resumir(projetos, oficiais), custo, por_origem, ler_revisao(),
                  sum(int(n) for n in n_classificaveis.values()))
    ia["por_confianca"] = por_confianca
    return {
        "periodos": periodos,
        "anos": [str(a) for a in anos],
        "padrao": str(anos[-1]) if anos else "todos",
        "comparacao": {k: resumo_comparacao(v) for k, v in periodos.items() if k != "todos"},
        "ia": ia,
        "fonte_posicao": pos.FONTE,
        "mes_eleicao": MES_ELEICAO,
        "limites": {"min_votacoes_lado": MIN_VOTACOES_LADO, "min_votos_lado": MIN_VOTOS_LADO},
        "temas_lista": [nome for cod, nome in TEMAS.items()],
        "gerado_em": datetime.now().strftime("%d/%m/%Y %H:%M"),
    }


def gerar_dashboard(engine, nomes, log, caminho=ARQUIVO_DASHBOARD):
    dados = ler_dados(engine, nomes)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(montar_html(dados, TEMPLATE.read_text(encoding="utf-8")), encoding="utf-8")
    log.info("Dashboard salvo em %s (períodos: %s; %d KB)", caminho,
             ", ".join(dados["periodos"]), caminho.stat().st_size // 1024)
    return caminho


def main():
    from src.banco import ErroConfiguracao, criar_engine, diagnosticar, ler_url_banco, mascarar

    parser = argparse.ArgumentParser(description="Gera o dashboard interativo (HTML).")
    parser.add_argument("--schema-teste", action="store_true", help="lê os schemas *_teste")
    args = parser.parse_args()
    log = configurar_log("dashboard")
    try:
        url = ler_url_banco()
    except ErroConfiguracao as erro:
        log.error("%s", erro)
        raise SystemExit(1)
    try:
        nomes = config.schemas(teste=args.schema_teste)
        nomes["historico"] = config.SCHEMA_HISTORICO + (config.SUFIXO_SCHEMA_TESTE
                                                        if args.schema_teste else "")
        gerar_dashboard(criar_engine(url), nomes, log)
    except Exception as erro:
        log.error("Falhou: %s", mascarar(f"{type(erro).__name__}: {erro}", url))
        log.error("Diagnóstico: %s", diagnosticar(erro))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
