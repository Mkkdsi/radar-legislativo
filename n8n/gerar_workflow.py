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
    no("Esperar a rotina (45 min)", "n8n-nodes-base.wait", 1.1, [480, 100],
       {"amount": 45, "unit": "minutes"}),
    no("Testar só o resumo (sem disparar)", "n8n-nodes-base.manualTrigger", 1, [480, 320], {}),
    no("Status no GitHub", "n8n-nodes-base.httpRequest", 4.2, [720, 200], {
        "method": "GET", "url": f"{REPO}/runs",
        "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth",
        "sendQuery": True,
        "queryParameters": {"parameters": [{"name": "per_page", "value": "1"},
                                           {"name": "event", "value": "workflow_dispatch"}]},
        "sendHeaders": True, "headerParameters": cabecalhos, "options": {}},
       onError="continueRegularOutput", alwaysOutputData=True),
    no("Etapas no GitHub", "n8n-nodes-base.httpRequest", 4.2, [940, 200], {
        "method": "GET", "url": "={{ $json.workflow_runs[0].jobs_url }}",
        "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth",
        "sendHeaders": True, "headerParameters": cabecalhos, "options": {}},
       onError="continueRegularOutput", alwaysOutputData=True),
    no("Resumo no banco", "n8n-nodes-base.postgres", 2.5, [1160, 200], {
        "operation": "executeQuery", "query": sql, "options": {}},
       onError="continueRegularOutput", alwaysOutputData=True),
    no("Montar mensagem", "n8n-nodes-base.code", 2, [1380, 200], {"jsCode": js}),
    no("Enviar no Telegram", "n8n-nodes-base.telegram", 1.2, [1600, 200], {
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
        "Disparar GitHub Actions": liga("Esperar a rotina (45 min)"),
        "Esperar a rotina (45 min)": liga("Status no GitHub"),
        "Testar só o resumo (sem disparar)": liga("Status no GitHub"),
        "Status no GitHub": liga("Etapas no GitHub"),
        "Etapas no GitHub": liga("Resumo no banco"),
        "Resumo no banco": liga("Montar mensagem"),
        "Montar mensagem": liga("Enviar no Telegram"),
    },
    "settings": {"timezone": "America/Sao_Paulo", "executionOrder": "v1"},
}
destino = RAIZ / "n8n/workflow_radar_legislativo.json"
destino.write_text(json.dumps(fluxo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("gerado:", destino)
