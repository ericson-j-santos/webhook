#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script robusto para disparo de Adaptive Cards no Microsoft Teams
via Incoming Webhook ou Power Automate “When a Teams webhook request is received”.
Aplicação de boas práticas corporativas: governança de logs,
retry policy, timeboxing e segurança por ENV vars.
"""

import os
import sys
import json
import time
import logging
import requests
from typing import Dict, Any
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# ─── Configuração de Logging (audit trail e troubleshooting) ──────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("teams-notifier")

# ─── Retry Policy para requisições HTTP (resiliência) ─────────────────────────
retry_total      = int(os.getenv("HTTP_RETRY_TOTAL", "3"))
backoff_factor   = float(os.getenv("HTTP_BACKOFF_FACTOR", "1"))
status_forcelist = [429, 500, 502, 503, 504]

session = requests.Session()
retry_strategy = Retry(
    total=retry_total,
    backoff_factor=backoff_factor,
    status_forcelist=status_forcelist,
    allowed_methods=["POST"]
)
adapter = HTTPAdapter(max_retries=retry_strategy)
session.mount("https://", adapter)
session.mount("http://", adapter)

# ─── Leitura de ENV vars (compliance & governança) ───────────────────────────
TEAMS_WEBHOOK_URL = os.getenv("TEAMS_WEBHOOK_URL")
FLOW_TRIGGER_URL  = "https://default6d09c88c0617490c8329305e577684.bc.environment.api.powerplatform.com:443/powerautomate/automations/direct/workflows/0e49b601eca8492ea8b3c03d825c1ad9/triggers/manual/paths/invoke/?api-version=1" # URL do trigger “When a Teams webhook request is received”
FLOW_TRIGGER_KEY  = os.getenv("FLOW_TRIGGER_KEY")  # não usado para ‘Anyone’
DELAY_INTERVAL    = int(os.getenv("DELAY_INTERVAL", "60"))  # timebox em segundos

def build_adaptive_card(title: str, message: str) -> Dict[str, Any]:
    """
    Gera o payload JSON do Adaptive Card.
    """
    return {
        "type": "message",
        "attachments": [{
            "contentType": "application/vnd.microsoft.card.adaptive",
            "content": {
                "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
                "type": "AdaptiveCard",
                "version": "1.4",
                "body": [
                    {"type": "TextBlock", "size": "Large", "weight": "Bolder", "text": title},
                    {"type": "TextBlock", "wrap": True, "text": message}
                ],
                "actions": [{
                    "type": "Action.OpenUrl",
                    "title": "Ver Dashboard",
                    "url": "https://portal.exemplo.com/dashboard"
                }]
            }
        }]
    }

def send_to_teams(webhook_url: str, payload: Dict[str, Any]) -> None:
    """
    Envia o Adaptive Card via Incoming Webhook do Teams.
    """
    logger.info("▶ Enviando via Teams Incoming Webhook...")
    resp = session.post(webhook_url, json=payload, timeout=10)
    resp.raise_for_status()
    logger.info("✔️ Adaptive Card entregue (status %d)", resp.status_code)

def send_to_flow_noauth(flow_url: str, payload: Dict[str, Any]) -> None:
    """
    Dispara o Flow configurado como “Anyone” (When a Teams webhook request is received).
    """
    logger.info("▶ Disparando Flow (Anyone)...")
    resp = session.post(flow_url, json=payload, timeout=10)
    resp.raise_for_status()
    logger.info("✔️ Flow executado com sucesso (status %d)", resp.status_code)

def main():
    # ─── Conteúdo Dinâmico (origem: DB, CI/CD, etc.) ───────────────────────────
    titulo = "🚀 Atualização de SLA Financeiro"
    mensagem = (
        "Prezado time,\n\n"
        "O relatório financeiro mensal foi processado com sucesso. "
        "Acesse o dashboard para análise detalhada.\n\n"
        "Att,\nEquipe de BI"
    )
    card = build_adaptive_card(titulo, mensagem)

    # ─── Validação de Endpoints & Disparo (flow efficiency) ──────────────────
    if TEAMS_WEBHOOK_URL:
        send_to_teams(TEAMS_WEBHOOK_URL, card)
    elif FLOW_TRIGGER_URL and not FLOW_TRIGGER_KEY:
        send_to_flow_noauth(FLOW_TRIGGER_URL, card)
    else:
        logger.critical(
            "Configuração inválida: defina TEAMS_WEBHOOK_URL ou FLOW_TRIGGER_URL (Anyone)."
        )
        sys.exit(1)

    # ─── Timeboxing (WIP limit) ───────────────────────────────────────────────
    logger.info("⌛ Aguardando %d segundos antes do próximo run...", DELAY_INTERVAL)
    time.sleep(DELAY_INTERVAL)

if __name__ == "__main__":
    main()




# #!/usr/bin/env python3
# # -*- coding: utf-8 -*-
# """
# Script robusto para disparo de Adaptive Cards no Microsoft Teams
# via Incoming Webhook ou Power Automate HTTP Trigger.
# Aplicação de boas práticas corporativas: governança de logs,
# retry policy, timeboxing e segurança por ENV vars.
# """

# import os
# import sys
# import json
# import time
# import logging
# import requests
# from typing import Dict, Any
# from requests.adapters import HTTPAdapter
# from urllib3.util.retry import Retry

# # URL do gatilho Teams Webhook (Anyone → sem auth extra)
# # export 
# FLOW_TRIGGER_URL="https://default6d09c88c0617490c8329305e577684.bc.environment.api.powerplatform.com:443/powerautomate/automations/direct/workflows/0e49b601eca8492ea8b3c03d825c1ad9/triggers/manual/paths/invoke/?api-version=1"

# # # Não defina FLOW_TRIGGER_KEY quando usar 'Anyone'
# # unset FLOW_TRIGGER_KEY


# # ─── Configuração de Logging ───────────────────────────────────────────────────
# logging.basicConfig(
#     level=logging.INFO,
#     format="%(asctime)s [%(levelname)s] %(message)s",
#     datefmt="%Y-%m-%d %H:%M:%S",
# )
# logger = logging.getLogger("teams-notifier")

# # ─── Sessão HTTP com Retry Policy ──────────────────────────────────────────────
# retry_total     = int(os.getenv("HTTP_RETRY_TOTAL", "3"))
# backoff_factor  = float(os.getenv("HTTP_BACKOFF_FACTOR", "1"))
# status_forcelist= [429, 500, 502, 503, 504]

# session = requests.Session()
# retry_strategy = Retry(
#     total=retry_total,
#     backoff_factor=backoff_factor,
#     status_forcelist=status_forcelist,
#     allowed_methods=["POST"]
# )
# adapter = HTTPAdapter(max_retries=retry_strategy)
# session.mount("https://", adapter)
# session.mount("http://", adapter)

# # ─── Variáveis de Ambiente (Governança & Compliance) ───────────────────────────
# TEAMS_WEBHOOK_URL = os.getenv("TEAMS_WEBHOOK_URL")
# # FLOW_TRIGGER_URL  = os.getenv("FLOW_TRIGGER_URL")
# FLOW_TRIGGER_URL  = FLOW_TRIGGER_URL
# FLOW_TRIGGER_KEY  = os.getenv("FLOW_TRIGGER_KEY")
# DELAY_INTERVAL    = int(os.getenv("DELAY_INTERVAL", "60"))  # segundos

# def build_adaptive_card(title: str, message: str) -> Dict[str, Any]:
#     """
#     Monta o payload JSON do Adaptive Card.
#     """
#     return {
#         "type": "message",
#         "attachments": [
#             {
#                 "contentType": "application/vnd.microsoft.card.adaptive",
#                 "content": {
#                     "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
#                     "type": "AdaptiveCard",
#                     "version": "1.4",
#                     "body": [
#                         {
#                             "type": "TextBlock",
#                             "size": "Large",
#                             "weight": "Bolder",
#                             "text": title
#                         },
#                         {
#                             "type": "TextBlock",
#                             "wrap": True,
#                             "text": message
#                         }
#                     ],
#                     "actions": [
#                         {
#                             "type": "Action.OpenUrl",
#                             "title": "Ver Dashboard",
#                             "url": "https://portal.exemplo.com/dashboard"
#                         }
#                     ]
#                 }
#             }
#         ]
#     }
    
# def send_to_flow_noauth(flow_url: str, payload: Dict[str, Any]) -> None:
#     logger.info("Disparando Teams Webhook Flow (Anyone)...")
#     resp = session.post(flow_url, json=payload, timeout=10)
#     resp.raise_for_status()
#     logger.info("✅ Disparo bem-sucedido (status %d)", resp.status_code)


# def send_to_teams(webhook_url: str, payload: Dict[str, Any]) -> None:
#     """
#     Dispara o Adaptive Card via Incoming Webhook do Teams.
#     """
#     headers = {"Content-Type": "application/json"}
#     logger.info("Iniciando envio via Teams Incoming Webhook...")
#     response = session.post(webhook_url, headers=headers, json=payload, timeout=10)
#     response.raise_for_status()
#     logger.info("✅ Adaptive Card entregue ao Teams (status %d)", response.status_code)

# def send_to_flow(flow_url: str, flow_key: str, payload: Dict[str, Any]) -> None:
#     """
#     Invoca o Power Automate HTTP Trigger com Function Key.
#     """
#     headers = {
#         "Content-Type": "application/json",
#         "x-functions-key": flow_key
#     }
#     logger.info("Invocando Power Automate HTTP Trigger...")
#     response = session.post(flow_url, headers=headers, json=payload, timeout=10)
#     response.raise_for_status()
#     logger.info("✅ Power Automate disparado com sucesso (status %d)", response.status_code)

# def main():
#     # ─ Validação de Endpoints ──────────────────────────────────────────────────
#     # if TEAMS_WEBHOOK_URL:
#     #     channel = "Teams Incoming Webhook"
#     # elif FLOW_TRIGGER_URL and FLOW_TRIGGER_KEY:
#     #     channel = "Power Automate HTTP Trigger"
#     # else:
#     #     logger.critical(
#     #         "Configuração inválida: defina TEAMS_WEBHOOK_URL ou (FLOW_TRIGGER_URL + FLOW_TRIGGER_KEY)."
#     #     )
#     #     sys.exit(1)
#     if TEAMS_WEBHOOK_URL:
#         # channel = "Teams Incoming Webhook"
#         send_to_teams(TEAMS_WEBHOOK_URL, card)
#     elif FLOW_TRIGGER_URL and not FLOW_TRIGGER_KEY:
#         # channel = "Power Automate HTTP Trigger"
#         send_to_flow_noauth(FLOW_TRIGGER_URL, card)
#     else:
#         logger.critical(
#             "Configuração inválida: defina TEAMS_WEBHOOK_URL ou (FLOW_TRIGGER_URL + FLOW_TRIGGER_KEY)."
#         )
#         sys.exit(1)

#     # ─ Conteúdo Dinâmico (pode vir de DB, API, CI/CD, etc.) ───────────────────────
#     titulo = "🚀 Atualização de SLA Financeiro"
#     mensagem = (
#         "Prezado time,\n\n"
#         "O relatório financeiro mensal foi processado com sucesso. "
#         "Acesse o dashboard para análise detalhada.\n\n"
#         "Att,\nEquipe de BI"
#     )
#     card = build_adaptive_card(titulo, mensagem)

#     # ─ Disparo + Timebox (WIP limit) ─────────────────────────────────────────────
#     try:
#         if channel == "Teams Incoming Webhook":
#             send_to_teams(TEAMS_WEBHOOK_URL, card)
#         else:
#             send_to_flow(FLOW_TRIGGER_URL, FLOW_TRIGGER_KEY, card)

#         logger.info("Aplicando timebox: aguardando %d segundos antes do próximo run...", DELAY_INTERVAL)
#         time.sleep(DELAY_INTERVAL)

#     except requests.RequestException as e:
#         logger.error("❌ Falha irreversível no pipeline: %s", e)
#         # Aqui você pode integrar alertas externos (PagerDuty, outro Flow, etc.)
#         sys.exit(1)

# if __name__ == "__main__":
#     main()
    
    
    
    
    
    
# # ─── Trigger do fluxo Power Automate via Teams Webhook ────────────────────────
# # Este módulo lê arquivos, converte em attachments e aciona o fluxo.
# # Aplicação de boas práticas corporativas: governança de logs, retry policy,
# # timeboxing e segurança por ENV vars.



# #!/usr/bin/env python3
# # -*- coding: utf-8 -*-

# """
# Trigger do fluxo Power Automate via Teams Webhook.
# Este módulo lê arquivos, converte em attachments e aciona o fluxo.
# """

# import os
# import sys
# import logging
# import base64
# import mimetypes
# from typing import List, Dict

# import requests
# from dotenv import load_dotenv

# # Carregando variáveis de ambiente do .env
# load_dotenv()

# # Configuração de logging corporativo
# logging.basicConfig(
#     level=logging.INFO,
#     format="%(asctime)s [%(levelname)s] %(message)s",
#     handlers=[logging.StreamHandler(sys.stdout)]
# )

# # URL do seu Teams Webhook (definida como variável de ambiente)
# FLOW_WEBHOOK_URL = os.getenv("FLOW_WEBHOOK_URL")
# if not FLOW_WEBHOOK_URL:
#     logging.critical("Variável FLOW_WEBHOOK_URL não definida. Abortando.")
#     sys.exit(1)


# def build_attachment(path: str) -> Dict[str, str]:
#     """
#     Monta o dicionário de attachment a partir de um arquivo local.
#     - name: nome do arquivo
#     - contentType: MIME type inferido
#     - content: conteúdo em base64
#     """
#     if not os.path.isfile(path):
#         logging.error(f"Arquivo não encontrado: {path}")
#         raise FileNotFoundError(path)

#     mime_type, _ = mimetypes.guess_type(path)
#     mime_type = mime_type or "application/octet-stream"

#     with open(path, "rb") as f:
#         raw = f.read()
#     encoded = base64.b64encode(raw).decode("utf-8")

#     return {
#         "name": os.path.basename(path),
#         "contentType": mime_type,
#         "content": encoded
#     }


# def trigger_flow(attachments: List[Dict[str, str]], payload_type: str = "ProcessAttachments") -> None:
#     """
#     Dispara o fluxo Power Automate enviando o payload JSON.
#     :param attachments: lista de dicionários gerados por build_attachment()
#     :param payload_type: tipo de processamento (campo 'type' do trigger)
#     """
#     payload = {
#         "type": payload_type,
#         "attachments": attachments
#     }

#     logging.debug(f"Payload enviado: {payload_type} com {len(attachments)} attachments")

#     try:
#         response = requests.post(FLOW_WEBHOOK_URL, json=payload, timeout=15)
#         response.raise_for_status()
#         logging.info(f"Fluxo acionado com sucesso! Status: {response.status_code}")
#     except requests.RequestException as err:
#         logging.error(f"Falha ao acionar fluxo: {err}")
#         raise
    
# def main(file_paths: List[str]):
#     # 🚧 DEBUG: mostrar diretório de trabalho e conteúdo
#     logging.debug(f"CWD atual: {os.getcwd()}")
#     logging.debug(f"Arquivos no diretório: {os.listdir(os.getcwd())}")

#     # Converter caminhos relativos em absolutos e validar existência
#     abs_paths = [os.path.abspath(fp) for fp in file_paths]
#     valid = [p for p in abs_paths if os.path.isfile(p)]
#     missing = set(abs_paths) - set(valid)

#     if missing:
#         nomes_missing = ", ".join(os.path.basename(m) for m in missing)
#         logging.warning(f"Ignorando arquivos não encontrados: {nomes_missing}")

#     if not valid:
#         logging.critical("Nenhum arquivo válido para processar. Abortando pipeline.")
#         sys.exit(1)

#     try:
#         attachments = [build_attachment(p) for p in valid]
#         trigger_flow(attachments)
#     except FileNotFoundError as e:
#         logging.critical(f"Erro crítico: arquivo não encontrado — {e}")
#         sys.exit(1)
#     except Exception as e:
#         logging.critical(f"Erro crítico na execução: {e}")
#         sys.exit(1)

    
# # def main(file_paths: List[str]):
# #     # DEBUG: mostre cwd e conteúdo do diretório
# #     logging.debug(f"Diretório/CWD atual: {os.getcwd()}")
# #     logging.debug(f"Arquivos recebidos/no diretório: {os.listdir(os.getcwd())}")
    
# #     #Pré-check: filtre só arquivos existentes (usando caminhos absolutos)
# #     abs_paths = [os.path.abspath(fp) for fp in file_paths]
# #     valid = [p for p in abs_paths if os.path.isfile(p)]
# #          logging.warning(f"Ignorando arquivos não encontrados: {', '.join(set(abs_paths) - set(valid))}")    

# # def main(file_paths: List[str]):
# #     # Pré=check: filtre só arquivos existentes
# #     valid = [fp for fp in file_paths if os.path.isfile(fp)]
# #     missing = set(file_paths) - set(valid)
# #     if missing:
# #         logging.warning(f"Ignorando arquivos não encontrados: {','.join(missing)}")
        
# #     if not valid:
# #         logging.critical("Nenhum arquivo válido para processar. Abortando pipeline.")
# #         sys.exit(1)
        
# #     try:
# #         attachments = [build_attachment(fp) for fp in valid]
# #         trigger_flow(attachments)
# #     except FileNotFoundError as e:
# #         logging.critical(f"Erro crítico: arquivo não encontrado - {e}")
# #         sys.exit(1)
# #     except Exception as e:
# #         logging.critical(f"Erro crítico na execução: {e}")
# #         sys.exit(1)

# # def main(file_paths: List[str]):
# #     """
# #     Exemplo de orquestração:
# #     1. Converte cada caminho em attachment
# #     2. Dispara o fluxo
# #     """
# #     try:
# #         attachments = [build_attachment(fp) for fp in file_paths]
# #         trigger_flow(attachments)
# #     except Exception as e:
# #         logging.critical(f"Erro crítico na execução: {e}")
# #         sys.exit(1)


# if __name__ == "__main__":
#     if len(sys.argv) < 2:
#         print("Uso: python trigger_flow.py arquivo1 [arquivo2 ...]")
#         sys.exit(0)
#     main(sys.argv[1:])
