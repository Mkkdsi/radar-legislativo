"""
REVISÃO HUMANA DA CAMADA DE IA  ->  reports/revisao_ia_amostra.csv  e  reports/revisao_ia.md

Pergunta: quando a IA diz que tem confiança "alta", ela acerta o tema?
A concordância com os temas oficiais da Câmara mede outra coisa (a Câmara usa outra lista de
temas e nem toda proposição tem tema oficial). Aqui, uma pessoa lê a ementa e julga.

Passo 1 (gerar):  sorteia 60 classificações de confiança "alta" feitas pela IA (não entram as
                  herdadas), respeitando a proporção de cada tipo (PL, REQ, SLD...).
                  O sorteio usa semente fixa: rodar de novo com a mesma base dá a mesma amostra.
Passo 2 (revisar): abra o CSV no Excel/Google Sheets e preencha a coluna "veredito" com
                  certo, parcial ou errado (e, se quiser, "comentario").
Passo 3 (apurar): calcula a taxa de acerto e grava reports/revisao_ia.md.

Uso:
    python -m src.revisao_ia                 # passo 1 (não sobrescreve uma revisão já começada)
    python -m src.revisao_ia --apurar        # passo 3
    python -m src.revisao_ia --forcar        # sorteia de novo, APAGANDO os vereditos preenchidos
"""
import argparse
import csv
import random
from datetime import date

from sqlalchemy import text

from src import config
from src.temas import TEMAS
from src.utils import configurar_log

ARQUIVO_AMOSTRA = config.PASTA_REPORTS / "revisao_ia_amostra.csv"
ARQUIVO_RELATORIO = config.PASTA_REPORTS / "revisao_ia.md"
TAMANHO_AMOSTRA = 60
SEMENTE = 42
VEREDITOS = ["certo", "parcial", "errado"]
COLUNAS = ["n", "proposicao", "tipo", "link", "ementa", "tema_ia", "temas_secundarios_ia",
           "resumo_ia", "temas_oficiais_camara", "veredito", "comentario"]


# =============================================================================
# FUNÇÕES PURAS (testadas em tests/test_revisao_ia.py)
# =============================================================================

def alocar_por_tipo(contagens, total):
    """Quantas linhas sortear de cada tipo, proporcional ao tamanho (maiores restos).
    Todo tipo presente recebe pelo menos 1, para a amostra cobrir todos."""
    tipos = sorted(t for t, n in contagens.items() if n > 0)
    if not tipos or total <= 0:
        return {}
    soma = sum(contagens[t] for t in tipos)
    cotas = {t: total * contagens[t] / soma for t in tipos}
    alocacao = {t: max(1, int(cotas[t])) for t in tipos}
    # acerta a soma: tira dos maiores (sem baixar de 1) ou dá aos maiores restos
    while sum(alocacao.values()) > total:
        candidatos = [t for t in tipos if alocacao[t] > 1]
        if not candidatos:  # mais tipos do que vagas: fica 1 por tipo
            break
        t = max(candidatos, key=lambda t: alocacao[t] - cotas[t])
        alocacao[t] -= 1
    while sum(alocacao.values()) < total:
        t = max(tipos, key=lambda t: cotas[t] - alocacao[t])
        alocacao[t] += 1
    return {t: min(alocacao[t], contagens[t]) for t in tipos}


def sortear(linhas, total=TAMANHO_AMOSTRA, semente=SEMENTE):
    """Sorteio estratificado por tipo, reproduzível (mesma base + mesma semente = mesma amostra)."""
    por_tipo = {}
    for linha in sorted(linhas, key=lambda l: l["id_proposicao"]):
        por_tipo.setdefault(linha["sigla_tipo"], []).append(linha)
    alocacao = alocar_por_tipo({t: len(v) for t, v in por_tipo.items()}, total)
    aleatorio = random.Random(semente)
    amostra = []
    for tipo in sorted(alocacao):
        amostra += aleatorio.sample(por_tipo[tipo], alocacao[tipo])
    aleatorio.shuffle(amostra)  # mistura os tipos para a revisão não ficar em blocos
    return amostra


def linha_csv(n, l):
    secundarios = [TEMAS.get(t, t) for t in (l.get("temas_secundarios") or [])]
    return {
        "n": n,
        "proposicao": f"{l['sigla_tipo']} {l['numero']}/{l['ano']}",
        "tipo": l["sigla_tipo"],
        "link": f"https://www.camara.leg.br/propostas-legislativas/{l['id_proposicao']}",
        "ementa": " ".join((l["ementa"] or "").split()),
        "tema_ia": TEMAS.get(l["tema_principal"], l["tema_principal"]),
        "temas_secundarios_ia": "; ".join(secundarios),
        "resumo_ia": l["resumo"],
        "temas_oficiais_camara": l.get("temas_oficiais") or "",
        "veredito": "",
        "comentario": "",
    }


def normalizar_veredito(valor):
    """Aceita maiúsculas, espaços e acentos comuns ('Certo ', 'ERRADO'). Vazio -> None."""
    v = (valor or "").strip().lower()
    if not v:
        return None
    if v not in VEREDITOS:
        raise ValueError(f"veredito inválido: {valor!r} (use {', '.join(VEREDITOS)})")
    return v


def apurar(linhas):
    """Conta vereditos e calcula as taxas. Só conta linhas já revisadas."""
    vereditos = [(l, normalizar_veredito(l.get("veredito"))) for l in linhas]
    revisadas = [(l, v) for l, v in vereditos if v]
    conta = {v: sum(1 for _, x in revisadas if x == v) for v in VEREDITOS}
    n = len(revisadas)
    por_tipo = {}
    for l, v in revisadas:
        t = por_tipo.setdefault(l["tipo"], {"n": 0, **{x: 0 for x in VEREDITOS}})
        t["n"] += 1
        t[v] += 1
    return {
        "total": len(linhas),
        "revisadas": n,
        **conta,
        "acerto_estrito": conta["certo"] / n if n else None,
        "acerto_amplo": (conta["certo"] + conta["parcial"]) / n if n else None,
        "por_tipo": por_tipo,
        "erros": [l for l, v in revisadas if v == "errado"],
    }


def _pct(x):
    return "—" if x is None else f"{x * 100:.1f}%".replace(".", ",")


def texto_relatorio(r, populacao, hoje=None, revisor="uma pessoa leu cada ementa e julgou o tema."):
    hoje = hoje or date.today()
    populacao_fmt = f"{populacao:,}".replace(",", ".")
    linhas = [
        "# Revisão da Camada de IA (confiança \"alta\")",
        "",
        f"Gerado em {hoje:%d/%m/%Y} por `python -m src.revisao_ia --apurar`.",
        "",
        f"Amostra de **{r['total']}** classificações sorteadas (semente {SEMENTE}, estratificada por "
        f"tipo) entre as **{populacao_fmt}** feitas pela IA com confiança \"alta\".",
        "",
        f"**Quem revisou:** {revisor}",
        "",
        "Critério para o tema principal:",
        "",
        "- **certo**: o tema principal é o que a pessoa escolheria;",
        "- **parcial**: defensável, mas a pessoa escolheria outro (por exemplo, um dos secundários);",
        "- **errado**: o tema principal não corresponde à ementa.",
        "",
        "## Resultado",
        "",
        f"| Revisadas | Certo | Parcial | Errado | Acerto estrito | Acerto amplo (certo + parcial) |",
        "|---:|---:|---:|---:|---:|---:|",
        f"| {r['revisadas']} de {r['total']} | {r['certo']} | {r['parcial']} | {r['errado']} "
        f"| **{_pct(r['acerto_estrito'])}** | **{_pct(r['acerto_amplo'])}** |",
        "",
        "## Por tipo",
        "",
        "| Tipo | Revisadas | Certo | Parcial | Errado |",
        "|---|---:|---:|---:|---:|",
    ]
    for tipo in sorted(r["por_tipo"]):
        t = r["por_tipo"][tipo]
        linhas.append(f"| {tipo} | {t['n']} | {t['certo']} | {t['parcial']} | {t['errado']} |")
    linhas += ["", "## Erros", ""]
    if r["erros"]:
        linhas += ["| Proposição | Tema da IA | Comentário |", "|---|---|---|"]
        for l in r["erros"]:
            comentario = (l.get("comentario") or "").replace("|", "/")
            linhas.append(f"| [{l['proposicao']}]({l['link']}) | {l['tema_ia']} | {comentario} |")
    else:
        linhas.append("Nenhum erro na amostra.")
    if r["revisadas"] < r["total"]:
        linhas += ["", f"> Atenção: faltam {r['total'] - r['revisadas']} linha(s) sem veredito."]
    return "\n".join(linhas) + "\n"


# =============================================================================
# BANCO E ARQUIVOS
# =============================================================================

def sql_populacao(silver):
    return f"""
        SELECT c.id_proposicao, p.sigla_tipo, p.numero, p.ano, p.ementa,
               c.tema_principal, c.temas_secundarios, c.resumo,
               (SELECT string_agg(o.tema, '; ' ORDER BY o.tema)
                  FROM {silver}.proposicoes_temas_oficiais o
                 WHERE o.id_proposicao = c.id_proposicao) AS temas_oficiais
          FROM {silver}.proposicoes_classificacao_ia c
          JOIN {silver}.proposicoes p ON p.id = c.id_proposicao
         WHERE c.origem_tema = 'ia' AND c.confianca = 'alta'
           AND c.versao_prompt = :versao AND c.modelo = :modelo
    """


def ler_populacao(engine, silver):
    with engine.connect() as c:
        res = c.execute(text(sql_populacao(silver)),
                        {"versao": config.VERSAO_PROMPT, "modelo": config.MODELO_IA})
        return [dict(l) for l in res.mappings()]


def ler_csv(caminho=ARQUIVO_AMOSTRA):
    # utf-8-sig: o Excel grava com BOM; ';' é o separador do Excel em português
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def gravar_csv(linhas, caminho=ARQUIVO_AMOSTRA):
    with open(caminho, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS, delimiter=";")
        w.writeheader()
        w.writerows(linhas)


def revisao_comecada(caminho=ARQUIVO_AMOSTRA):
    return caminho.exists() and any((l.get("veredito") or "").strip() for l in ler_csv(caminho))


def main():
    from src.banco import ErroConfiguracao, criar_engine, diagnosticar, ler_url_banco, mascarar

    parser = argparse.ArgumentParser(description="Revisão humana da Camada de IA.")
    parser.add_argument("--apurar", action="store_true", help="calcula a taxa de acerto do CSV")
    parser.add_argument("--revisor", default="uma pessoa leu cada ementa e julgou o tema.",
                        help='quem revisou, para o relatório (ex.: "Claude (IA)")')
    parser.add_argument("--forcar", action="store_true",
                        help="sorteia de novo mesmo com vereditos preenchidos (apaga a revisão)")
    args = parser.parse_args()
    log = configurar_log("revisao_ia")
    silver = config.schemas()["silver"]

    if not args.apurar and revisao_comecada() and not args.forcar:
        log.error("%s já tem vereditos preenchidos; não vou sobrescrever. "
                  "Use --apurar para calcular ou --forcar para sortear de novo.", ARQUIVO_AMOSTRA.name)
        raise SystemExit(1)
    try:
        url = ler_url_banco()
    except ErroConfiguracao as erro:
        log.error("%s", erro)
        raise SystemExit(1)
    try:
        populacao = ler_populacao(criar_engine(url), silver)
    except Exception as erro:
        log.error("Falhou: %s", mascarar(f"{type(erro).__name__}: {erro}", url))
        log.error("Diagnóstico: %s", diagnosticar(erro))
        raise SystemExit(1)

    if args.apurar:
        try:
            r = apurar(ler_csv())
        except ValueError as erro:
            log.error("%s", erro)
            raise SystemExit(1)
        ARQUIVO_RELATORIO.write_text(texto_relatorio(r, len(populacao), revisor=args.revisor), encoding="utf-8")
        log.info("Revisadas %d de %d | acerto estrito %s | amplo %s -> %s", r["revisadas"],
                 r["total"], _pct(r["acerto_estrito"]), _pct(r["acerto_amplo"]), ARQUIVO_RELATORIO)
        return

    amostra = sortear(populacao)
    gravar_csv([linha_csv(i, l) for i, l in enumerate(amostra, 1)])
    tipos = {}
    for l in amostra:
        tipos[l["sigla_tipo"]] = tipos.get(l["sigla_tipo"], 0) + 1
    log.info("Sorteadas %d de %d classificações 'alta' (%s) -> %s", len(amostra), len(populacao),
             ", ".join(f"{t} {n}" for t, n in sorted(tipos.items())), ARQUIVO_AMOSTRA)


if __name__ == "__main__":
    main()
