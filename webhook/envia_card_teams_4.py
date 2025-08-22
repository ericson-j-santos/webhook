import json
import requests

FLOW_URL = "https://default6d09c88c0617490c8329305e577684.bc.environment.api.powerplatform.com:443/powerautomate/automations/direct/workflows/5e17dd7a595641d98ea75baf2f2cf636/triggers/manual/paths/invoke/?api-version=1&sp=%2Ftriggers%2Fmanual%2Frun&sv=1.0&sig=nO_Sp56-wUx-0STu4-O2wLiTSyYoE9HLZ0B35jg4Quk"
  # URL do seu trigger

payload = {
    "type": "message",
    "attachments": [
        {
            "contentType": "application/vnd.microsoft.card.adaptive",
            "content": {
                "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
                "type": "AdaptiveCard",
                "version": "1.5",
                "body": [
                    { "type": "TextBlock", "text": "Alerta de SLA", "weight": "Bolder", "size": "Medium" },
                    { "type": "TextBlock", "text": "Ticket 123 ultrapassou o SLA.", "wrap": True },
                    {
                        "type": "FactSet",
                        "facts": [
                            { "title": "Cliente", "value": "ACME" },
                            { "title": "SLA", "value": "4h" },
                            { "title": "Prioridade", "value": "High" },
                            { "title": "ID", "value": "MSG-001" }
                        ]
                    }
                ],
                "actions": [
                    {
                        "type": "Action.OpenUrl",
                        "title": "Abrir Ticket",
                        "url": "https://meuhelpdesk.local/ticket/123"
                    }
                ]
            }
        }
    ],
    # Se o Flow usa essas configs para retry/backoff, mantenha-as:
    "config": {
        "maxRetries": 4,
        "retryDelaysSec": [5, 10, 20, 30]
    }
}

resp = requests.post(FLOW_URL, json=payload, timeout=30)  # use json= em vez de data=+headers
print(resp.status_code, resp.text)
