import os
import json
import logging
import requests
from typing import Dict, Any

# — Configuração de Logging (governança de logs e troubleshooting)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

def build_adaptive_card(title: str, message: str) -> Dict[str, Any]:
    """
    Monta o payload do Adaptive Card em formato JSON.
    """
    return {
        "type": "message",
        "attachments": [
            {
                "contentType": "application/vnd.microsoft.card.adaptive",
                "content": {
                    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
                    "type": "AdaptiveCard",
                    "version": "1.4",
                    "body": [
                        {
                            "type": "TextBlock",
                            "size": "Large",
                            "weight": "Bolder",
                            "text": title
                        },
                        {
                            "type": "TextBlock",
                            "text": message,
                            "wrap": True
                        }
                    ],
                    "actions": [
                        {
                            "type": "Action.OpenUrl",
                            "title": "Ver Dashboard",
                            "url": "https://portal.exemplo.com/dashboard"
                        }
                    ]
                }
            }
        ]
    }

def send_adaptive_card(webhook_url: str, card_payload: Dict[str, Any]) -> None:
    """
    Envia o Adaptive Card para o Teams via Webhook.
    """
    headers = {"Content-Type": "application/json"}
    try:
        logger.info("Enviando Adaptive Card para o Teams...")
        response = requests.post(
            webhook_url,
            headers=headers,
            data=json.dumps(card_payload),
            timeout=10  # SLA de resposta
        )
        response.raise_for_status()
        logger.info("Adaptive Card enviado com sucesso (status %d).", response.status_code)
    except requests.exceptions.RequestException as err:
        logger.error("Falha ao enviar Adaptive Card: %s", err)
        # Aqui você pode integrar com sistema de alerta (ex. PagerDuty, Teams via outro canal, etc.)
        raise

def main():
    # URL do Webhook armazenada em variável de ambiente
    # webhook_url = os.getenv("TEAMS_WEBHOOK_URL")
    webhook_url = "https://default6d09c88c0617490c8329305e577684.bc.environment.api.powerplatform.com:443/powerautomate/automations/direct/workflows/0e49b601eca8492ea8b3c03d825c1ad9/triggers/manual/paths/invoke/?api-version=1"
    if not webhook_url:
        logger.critical("Variável de ambiente TEAMS_WEBHOOK_URL não definida.")
        return

    # Exemplo de entradas (poderiam vir de API, banco de dados ou pipeline de CI/CD)
    titulo = "🚀 Atualização de SLA Financeiro"
    mensagem = (
        "Prezado time,\n\n"
        "O relatório financeiro mensal foi processado com sucesso. "
        "Por favor, acessem o dashboard para análise aprofundada.\n\n"
        "Abraços,\nEquipe de BI"
    )

    card = build_adaptive_card(titulo, mensagem)
    send_adaptive_card(webhook_url, card)

if __name__ == "__main__":
    main()
