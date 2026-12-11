"""Gera n8n/workflow_radar_legislativo.json a partir deste script e de montar_mensagem.js.

Rodar na raiz do projeto:
    $env:PYTHONPATH = "."; python n8n/gerar_workflow.py n8n/montar_mensagem.js   (PowerShell)

O JSON gerado não tem tokens: as credenciais (GitHub, Telegram, banco) são escolhidas no n8n,
e o chatId vem como COLE_AQUI_O_SEU_CHAT_ID.
"""
import json
import sys
from pathlib import Path

from src.temas import TEMAS

RAIZ = Path(".")
js = Path(sys.argv[1]).read_text(encoding="utf-8")
js = js.replace("__TEMAS__", json.dumps(TEMAS, ensure_ascii=False))
sql = (RAIZ / "sql/resumo_diario.sql").read_text(encoding="utf-8")

# O n8n confere a cada 10 min se a rotina terminou e manda o alerta assim que ela acaba.
# Num dia normal ela leva ~30 min; em 11/12/2026, com a API da Câmara lenta, levou 75 min.
MINUTOS_ENTRE_CONFERENCIAS = 10
MAX_CONFERENCIAS = 13  # 13 x 10 min = 130 min, um pouco mais que o limite de 120 min do Actions
ESPERA = f"Esperar {MINUTOS_ENTRE_CONFERENCIAS} min"
TERMINOU = "A rotina terminou?"

REPO = "https://api.github.com/repos/Mkkdsi/radar-legislativo/actions/workflows/rotina_diaria.yml"
cabecalhos = {"parameters": [
    {"name": "Accept", "value": "application/vnd.github+json"},
    {"name": "X-GitHub-Api-Version", "value": "2022-11-28"},
]}


def no(nome, tipo, versao, pos, params, **extra):
    return {"parameters": params, "name": nome, "type": tipo, "typeVersion": versao,
            "position": pos, **extra}


nos = [
    no("Todo dia às 6h (Brasília)", "n8n-nodes-base.scheduleTrigger", 1.2, [0, 0],
       {"rule": {"interval": [{"field": "days", "daysInterval": 1, "triggerAtHour": 6}]}}),
    no("Testar agora (manual)", "n8n-nodes-base.manualTrigger", 1, [0, 200], {}),
    no("Disparar GitHub Actions", "n8n-nodes-base.httpRequest", 4.2, [240, 100], {
        "method": "POST", "url": f"{REPO}/dispatches",
        "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth",
        "sendHeaders": True, "headerParameters": cabecalhos,
        "sendBody": True, "specifyBody": "json", "jsonBody": "{ \"ref\": \"main\" }",
        "options": {}}),
    no(ESPERA, "n8n-nodes-base.wait", 1.1, [480, 100],
       {"amount": MINUTOS_ENTRE_CONFERENCIAS, "unit": "minutes"}),
    no("Testar só o resumo (sem disparar)", "n8n-nodes-base.manualTrigger", 1, [480, 320], {}),
    no("Status no GitHub", "n8n-nodes-base.httpRequest", 4.2, [720, 200], {
        "method": "GET", "url": f"{REPO}/runs",
        "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth",
        "sendQuery": True,
        "queryParameters": {"parameters": [{"name": "per_page", "value": "1"},
                                           {"name": "event", "value": "workflow_dispatch"}]},
        "sendHeaders": True, "headerParameters": cabecalhos, "options": {}},
       onError="continueRegularOutput", alwaysOutputData=True),
    # Terminou? Sai do laço quando a rotina acabou, quando o GitHub não respondeu (não adianta
    # esperar) ou depois de MAX_CONFERENCIAS (o GitHub Actions corta a rotina em 120 min).
    no(TERMINOU, "n8n-nodes-base.if", 2, [940, 200], {
        "conditions": {
            "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose"},
            "conditions": [{
                "id": "rotina-terminou",
                "leftValue": ("={{ !$json.workflow_runs || !$json.workflow_runs[0] || "
                              "$json.workflow_runs[0].status === 'completed' || "
                              f"$runIndex >= {MAX_CONFERENCIAS - 1} }}}}"),
                "rightValue": "",
                "operator": {"type": "boolean", "operation": "true", "singleValue": True}}],
            "combinator": "and"},
        "options": {}}),
    no("Etapas no GitHub", "n8n-nodes-base.httpRequest", 4.2, [1160, 200], {
        "method": "GET", "url": "={{ $json.workflow_runs[0].jobs_url }}",
        "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth",
        "sendHeaders": True, "headerParameters": cabecalhos, "options": {}},
       onError="continueRegularOutput", alwaysOutputData=True),
    no("Resumo no banco", "n8n-nodes-base.postgres", 2.5, [1380, 200], {
        "operation": "executeQuery", "query": sql, "options": {}},
       onError="continueRegularOutput", alwaysOutputData=True),
    no("Montar mensagem", "n8n-nodes-base.code", 2, [1600, 200], {"jsCode": js}),
    no("Enviar no Telegram", "n8n-nodes-base.telegram", 1.2, [1820, 200], {
        "chatId": "COLE_AQUI_O_SEU_CHAT_ID",
        "text": "={{ $json.mensagem }}",
        "additionalFields": {"appendAttribution": False, "disable_web_page_preview": True}}),
]


def liga(destino):
    return {"main": [[{"node": destino, "type": "main", "index": 0}]]}


fluxo = {
    "name": "Radar Legislativo - rotina diária e alerta no Telegram",
    "nodes": nos,
    "connections": {
        "Todo dia às 6h (Brasília)": liga("Disparar GitHub Actions"),
        "Testar agora (manual)": liga("Disparar GitHub Actions"),
        "Disparar GitHub Actions": liga(ESPERA),
        ESPERA: liga("Status no GitHub"),
        "Testar só o resumo (sem disparar)": liga("Status no GitHub"),
        "Status no GitHub": liga(TERMINOU),
        # saída 0 = sim (segue para o alerta); saída 1 = não (espera mais 10 min e confere de novo)
        TERMINOU: {"main": [[{"node": "Etapas no GitHub", "type": "main", "index": 0}],
                            [{"node": ESPERA, "type": "main", "index": 0}]]},
        "Etapas no GitHub": liga("Resumo no banco"),
        "Resumo no banco": liga("Montar mensagem"),
        "Montar mensagem": liga("Enviar no Telegram"),
    },
    "settings": {"timezone": "America/Sao_Paulo", "executionOrder": "v1"},
}
destino = RAIZ / "n8n/workflow_radar_legislativo.json"
destino.write_text(json.dumps(fluxo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("gerado:", destino)
