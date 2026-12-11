"""Conferências do fluxo do n8n que fica no repositório (sem precisar do n8n rodando)."""
import json
import re

from src import config
from src.temas import TEMAS

ARQUIVO = config.RAIZ / "n8n" / "workflow_radar_legislativo.json"


def _fluxo():
    return json.loads(ARQUIVO.read_text(encoding="utf-8"))


def _no(nome):
    return next(n for n in _fluxo()["nodes"] if n["name"] == nome)


def test_json_sem_segredos():
    texto = ARQUIVO.read_text(encoding="utf-8")
    padroes = {
        "token do GitHub": r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}",
        "token de bot do Telegram": r"\d{6,}:[A-Za-z0-9_-]{30,}",
        "cabeçalho Bearer": r"Bearer\s+[A-Za-z0-9_.-]{10,}",
        "connection string com senha": r"postgres(ql)?://[^:\s]+:[^@\s]+@",
        "chave do Gemini": r"AIza[0-9A-Za-z_-]{30,}",
    }
    for nome, padrao in padroes.items():
        assert not re.search(padrao, texto), f"o JSON do n8n parece conter {nome}"
    # O chat do Telegram é colado no n8n; no repositório fica o marcador
    assert _no("Enviar no Telegram")["parameters"]["chatId"] == "COLE_AQUI_O_SEU_CHAT_ID"
    # Credenciais aparecem só como referência (id/nome), nunca com valores
    for n in _fluxo()["nodes"]:
        for cred in n.get("credentials", {}).values():
            assert set(cred) <= {"id", "name"}


def test_consulta_igual_ao_sql_do_repositorio():
    sql = (config.PASTA_SQL / "resumo_diario.sql").read_text(encoding="utf-8")
    assert _no("Resumo no banco")["parameters"]["query"].strip() == sql.strip()


def test_consulta_so_le():
    sql = (config.PASTA_SQL / "resumo_diario.sql").read_text(encoding="utf-8")
    sem_comentarios = "\n".join(l for l in sql.splitlines() if not l.strip().startswith("--"))
    for proibido in ("insert", "update", "delete", "drop", "alter", "create", "truncate"):
        assert not re.search(rf"\b{proibido}\b", sem_comentarios, re.I), proibido


def test_nomes_dos_temas_iguais_aos_do_projeto():
    codigo = _no("Montar mensagem")["parameters"]["jsCode"]
    temas_js = json.loads(re.search(r"const TEMAS = (\{.*?\});", codigo).group(1))
    assert temas_js == TEMAS


def test_ligacoes_do_fluxo():
    ligacoes = _fluxo()["connections"]
    destino = lambda origem: ligacoes[origem]["main"][0][0]["node"]
    assert destino("Todo dia às 6h (Brasília)") == "Disparar GitHub Actions"
    assert destino("Disparar GitHub Actions") == "Esperar 10 min"
    assert destino("Esperar 10 min") == "Status no GitHub"
    assert destino("Status no GitHub") == "A rotina terminou?"
    assert destino("Testar só o resumo (sem disparar)") == "Status no GitHub"
    # Laço: "sim" segue para o alerta; "não" volta para a espera de 10 min
    sim, nao = ligacoes["A rotina terminou?"]["main"]
    assert sim[0]["node"] == "Etapas no GitHub" and nao[0]["node"] == "Esperar 10 min"
    assert destino("Montar mensagem") == "Enviar no Telegram"
    nomes = {n["name"] for n in _fluxo()["nodes"]}
    for origem, saidas in ligacoes.items():
        assert origem in nomes
        assert all(s["node"] in nomes for grupo in saidas["main"] for s in grupo)


def test_laco_tem_saida_e_limite():
    """O laço não pode rodar para sempre: sai quando a rotina termina, quando o GitHub
    não responde ou depois de 13 conferências (130 min, mais que o limite de 120 min do Actions)."""
    espera = _no("Esperar 10 min")["parameters"]
    assert espera == {"amount": 10, "unit": "minutes"}
    condicao = _no("A rotina terminou?")["parameters"]["conditions"]["conditions"][0]["leftValue"]
    assert "status === 'completed'" in condicao
    assert "!$json.workflow_runs" in condicao
    assert "$runIndex >= 12" in condicao
