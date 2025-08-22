#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AdaptiveCardFlowClient v2.0
— Factory de Adaptive + Notification Cards
— send_single_message com bool + erros
— send_batch com stats detalhadas e lista de erros
— Retry/Backoff expostos no construtor
— Debug do payload antes do POST
— NSU opcional e delay override por chamada
— Configuração via .env ou parâmetros de instância
"""

import os
import sys
import time
import json
import logging
import requests
from typing import Any, Dict, List, Optional
from datetime import datetime
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# ─── Load .env ────────────────────────────────────────────────────────────────
load_dotenv()

# ─── Logging ─────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("AdaptiveCardFlowClient")
# .setLevel(logging.DEBUG)
# logger = logging.getLogger("AdaptiveCardFlowClient")

class AdaptiveCardFlowClient:
    def __init__(self,
                 flow_url: Optional[str] = None,
                 recipient_to: Optional[str] = None,
                 delay: Optional[float] = None,
                 retry_total: Optional[int] = None,
                 backoff_factor: Optional[float] = None):
        """
        Inicializa o client híbrido para Adaptive Cards + Flow.

        Params via args (mais prioritários) ou via .env:
          - flow_url / FLOW_TRIGGER_URL
          - recipient_to / RECIPIENT_TO
          - delay / DELAY_INTERVAL
          - retry_total / HTTP_RETRY_TOTAL
          - backoff_factor / HTTP_BACKOFF_FACTOR
        """
        # Configuração flexível: args > env
        self.url           = flow_url or os.getenv("FLOW_TRIGGER_URL")
        self.recipient_to  = recipient_to or os.getenv("RECIPIENT_TO")
        if not self.recipient_to:
            logger.critical("RECIPIENT_TO não definida. Defina no .env ou como parâmetro.")
            sys.exit(1)
        self.delay_default = delay if delay is not None else float(os.getenv("DELAY_INTERVAL", "60"))
        self.retry_total   = retry_total if retry_total is not None else int(os.getenv("HTTP_RETRY_TOTAL", "3"))
        self.backoff       = backoff_factor if backoff_factor is not None else float(os.getenv("HTTP_BACKOFF_FACTOR", "1"))

        # Validação fail-fast
        missing = []
        if not self.url:
            missing.append("FLOW_TRIGGER_URL")
        if not self.recipient_to:
            missing.append("RECIPIENT_TO")
        if missing:
            logger.critical("❌ Variáveis faltando: %s. Abortando.", ", ".join(missing))
            sys.exit(1)
        
        
        # missing = [k for k in ("FLOW_TRIGGER_URL","RECIPIENT_TO") if not getattr(self, k.lower())]
        # if missing:
        #     logger.critical("❌ Variáveis faltando: %s. Abortando.", ", ".join(missing))
        #     sys.exit(1)

        # Monta sessão com retry/backoff
        self.session = requests.Session()
        retry_strategy = Retry(
            total=self.retry_total,
            backoff_factor=self.backoff,
            status_forcelist=[429,500,502,503,504],
            allowed_methods=["POST"]
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)

    def create_adaptive_card(self,
                             title: str,
                             message: str,
                             facts: Optional[List[Dict[str,str]]] = None,
                             actions: Optional[List[Dict[str,Any]]] = None) -> Dict[str,Any]:
        """
        Gera um JSON puro do AdaptiveCard, com $schema, type e version no topo.
        """
        body = [
            {"type":"TextBlock","size":"Large","weight":"Bolder","text":title},
            {"type":"TextBlock","wrap":True,"text":message}
        ]
        if facts:
            body.append({"type":"FactSet","facts":facts, "spacing":"Medium"})
        
        card: Dict[str,Any] = {
            "$schema":"http://adaptivecards.io/schemas/adaptive-card.json",
            "type":"AdaptiveCard",
            "version":"1.4",
            "body":body
        }
        if actions:
            card["actions"] = actions
        return card

    def create_notification_card(self,
                                 notification_type: str,
                                 message: str,
                                 details: Optional[Dict[str,str]] = None) -> Dict[str,Any]:
        """
        Factory de Notification Card com Timestamp + Tipo + Details automáticos.
        """
        colors = {"success":"Good","warning":"Warning","error":"Attention","info":"Accent"}
        facts = [
            {"name":"Timestamp","value":datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
            {"name":"Tipo","value":notification_type.upper()}
        ]
        if details:
            facts.extend([{"name":k,"value":str(v)} for k,v in details.items()])
        return self.create_adaptive_card(
            title=f"🔔 {notification_type.title()} Notification",
            message=message,
            facts=facts,
            actions=None if not details else [
                {"type":"Action.OpenUrl","title":"Ver Detalhes","url":"#"}
            ]
        )

    def send_single_message(self,
                            card: Dict[str,Any],
                            nsu: Optional[int] = None,
                            delay: Optional[float] = None) -> bool:
        """
        Envia um único card ao Flow, retornando True/False.
        """
        payload: Dict[str,Any] = {
            "to": self.recipient_to,
            "type": "message",
            "attachments": [
                {
                    "contentType":"application/vnd.microsoft.card.adaptive","contentUrl": None,
                    "content": card
                }
            ]
        }
        if nsu is not None:
            payload["nsu"] = nsu

        headers = {"Content-Type":"application/json"}
        logger.debug("▶ Full Payload: \n%s", json.dumps(payload, indent=2))
        try:
            resp = self.session.post(self.url, json=payload, headers=headers, timeout=10)
            time.sleep(2)
            resp.raise_for_status()
            logger.info("✔️ NSU %s enviado (status %d)", nsu, resp.status_code)
            return True
        except requests.RequestException as e:
            logger.error("❌ Falha NSU %s: %s", nsu, e)
            logger.debug("Resposta completa: %s", getattr(e.response, "text", "<none>"))
            return False
        finally:
            # aplica delay custom ou default
            wait = delay if delay is not None else self.delay_default
            logger.info("⌛ Aguardando %.1f segundos", wait)
            time.sleep(wait)

    def send_batch(self,
                   cards: List[Dict[str,Any]],
                   stop_on_error: bool = True,
                   include_errors: bool = True) -> Dict[str,Any]:
        """
        Envia em lote, retornando estatísticas e lista de erros:
          {"total":n,"success":x,"failed":y,"errors":[idx,...]}
        """
        stats = {"total":len(cards), "success":0, "failed":0, "errors":[]}
        logger.info("▶ Iniciando batch de %d cards", stats["total"])
        for idx, card in enumerate(cards, start=1):
            ok = self.send_single_message(card, nsu=idx)
            if ok:
                stats["success"] += 1
            else:
                stats["failed"] += 1
                if include_errors:
                    stats["errors"].append(idx)
                if stop_on_error:
                    logger.warning("⚠️ Abortando batch em %d/%d", idx, stats["total"])
                    break
        logger.info("✔️ Batch finalizado: %d/%d sucesso(s)", stats["success"], stats["total"])
        return stats

# ─── Exemplo de uso ───────────────────────────────────────────────────────────
def main():
    client = AdaptiveCardFlowClient()
    # Dois cards de exemplo
    cards = [
        client.create_notification_card(
            notification_type="success",
            message="Backup mensa l executado com sucesso",
            details={"Servidor":"PROD-01","Arquivos":"1247"}
        ),
        client.create_adaptive_card(
            title="📊 Relatório Diário",
            message="Resumo das atividades",
            facts=[{"name":"Users","value":"1234"}],
            actions=[{"type":"Action.OpenUrl","title":"Ver Dashboard","url":"https://dashboard"}]
        )
    ]
    stats = client.send_batch(cards, stop_on_error=False, include_errors=True)
    logger.info("Resultado: %s", stats)

# if __name__ == "__main__":
#     main()

if __name__ == "__main__":
    client = AdaptiveCardFlowClient()
    
    # Teste único
    card = client.create_notification_card(
        notification_type="warning",
        
        message="""Lorem ipsum dolor sit amet, consectetur adipiscing elit. Vestibulum non cursus nunc. Cras cursus tempor ligula, id congue tortor condimentum eget. Maecenas gravida ac odio a efficitur. Nam dui ligula, imperdiet ac velit at, blandit volutpat eros. Maecenas at aliquet orci, et vehicula nisl. Nam efficitur tristique lectus eu dictum. Maecenas vel ipsum id dolor ultricies faucibus. Nunc egestas mi quis risus fringilla, sed consectetur tellus mollis. Aenean tristique orci eros, eget pretium nisl sagittis ultricies. Pellentesque eros sem, vestibulum at """,
        
        details={"Teste":"Sim","Status":"OK"}
    )
    
    # result = client.send_single_message(card, nsu=999, delay=0) # sem delay para o teste rapido
    # print("send_single_message retornou: ", result)
    
    # Teste em lote
    cards = [card for _ in range(1)]  # 5 cards iguais para o teste
    stats = client.send_batch(cards, stop_on_error=False, include_errors=True)
    print("send_batch stats: ", stats)
    
    



# #!/usr/bin/env python3
# # -*- coding: utf-8 -*-
# """
# AdaptiveCardFlowClient: Classe híbrida que gera Adaptive Cards
# e dispara o Power Automate Flow, garantindo SLAs de retry, logging,
# timeboxing e configurabilidade via .env.
# """

# import os
# import sys
# import time
# import logging
# import requests
# from typing import Any, Dict, List
# from dotenv import load_dotenv
# from requests.adapters import HTTPAdapter
# from urllib3.util.retry import Retry

# # ─── Carrega variáveis de ambiente ────────────────────────────────────────────
# load_dotenv()

# # ─── Configuração de Logging (audit trail) ────────────────────────────────────
# logging.basicConfig(
#     level=logging.INFO,
#     format="%(asctime)s [%(levelname)s] %(message)s",
#     datefmt="%Y-%m-%d %H:%M:%S",
# )
# logger = logging.getLogger("AdaptiveCardFlowClient")

# class AdaptiveCardFlowClient:
#     def __init__(self):
#         # Leitura de config
#         self.url = os.getenv("FLOW_TRIGGER_URL")
#         self.recipient_to = os.getenv("RECIPIENT_TO")
#         self.delay = int(os.getenv("DELAY_INTERVAL", "60"))
#         total = int(os.getenv("HTTP_RETRY_TOTAL", "3"))
#         backoff = float(os.getenv("HTTP_BACKOFF_FACTOR", "1"))

#         # Validação fail-fast
#         missing = [k for k in ("FLOW_TRIGGER_URL","RECIPIENT_TO") if not os.getenv(k)]
#         if missing:
#             logger.critical(f"❌ Variáveis faltando no .env: {', '.join(missing)}")
#             sys.exit(1)

#         # Sessão HTTP com Retry Policy
#         self.session = requests.Session()
#         retry = Retry(
#             total=total,
#             backoff_factor=backoff,
#             status_forcelist=[429,500,502,503,504],
#             allowed_methods=["POST"]
#         )
#         adapter = HTTPAdapter(max_retries=retry)
#         self.session.mount("https://", adapter)
#         self.session.mount("http://", adapter)

#     def create_adaptive_card(self,
#                              title: str,
#                              message: str,
#                              facts: List[Dict[str,str]] = None,
#                              actions: List[Dict[str,Any]] = None
#                              ) -> Dict[str,Any]:
#         """
#         DSL corporativa para criar um Adaptive Card:
#         - title: cabeçalho bold
#         - message: texto principal
#         - facts: lista de pares name/value
#         - actions: botões (Action.OpenUrl)
#         """
#         body = [
#             {"type":"TextBlock","size":"Large","weight":"Bolder","text":title},
#             {"type":"TextBlock","wrap":True,"text":message}
#         ]
#         if facts:
#             body.append({"type":"FactSet","facts":facts})
#         card = {
#             "$schema":"http://adaptivecards.io/schemas/adaptive-card.json",
#             "type":"AdaptiveCard","version":"1.4","body":body
#         }
#         if actions:
#             card["actions"] = actions
#         return card

#     def send_batch(self,
#                    cards: List[Dict[str,Any]],
#                    stop_on_error: bool = True
#                    ) -> Dict[str,int]:
#         """
#         Envia em lote via Flow:
#         - Cada card é transformado em attachment + payload.recipient
#         - Respeita timebox e retry automático
#         - stop_on_error: fail-fast ou best-effort
#         """
#         stats = {"total":len(cards),"success":0,"failed":0}
#         logger.info(f"Iniciando batch de {stats['total']} cartões...")
#         for idx, card in enumerate(cards, start=1):
#             payload = {
#                 "to": self.recipient_to,
#                 "type": "message",
#                 "attachments": [
#                     {"contentType":"application/vnd.microsoft.card.adaptive",
#                      "content": card}
#                 ],
#                 "nsu": idx  # tracking interno
#             }
#             try:
#                 logger.info(f"▶ Disparando cartão {idx}/{stats['total']}…")
#                 resp = self.session.post(self.url, json=payload, timeout=10)
#                 resp.raise_for_status()
#                 stats["success"] += 1
#                 logger.info(f"✔️ Cartão {idx} enviado (status {resp.status_code})")
#             except requests.RequestException as err:
#                 stats["failed"] += 1
#                 logger.error(f"❌ Erro no cartão {idx}: {err}")
#                 logger.debug("Resposta completa: %s", resp.text if 'resp' in locals() else "<nenhuma>")
#                 if stop_on_error:
#                     logger.warning("⚠️ Abortando batch (stop_on_error=True).")
#                     break
#             finally:
#                 logger.info(f"⌛ Aguardando {self.delay}s antes do próximo envio…")
#                 time.sleep(self.delay)
#         logger.info(f"Batch concluído: {stats['success']} sucesso(s), {stats['failed']} falha(s).")
#         return stats

# def main():
#     client = AdaptiveCardFlowClient()

#     # Exemplo de cards a enviar
#     cards = [
#         client.create_adaptive_card(
#             title="🚀 Deploy Concluído",
#             message="O build v2.3.4 foi publicado com sucesso!",
#             facts=[{"name":"Branch","value":"main"},{"name":"Build","value":"2.3.4"}],
#             actions=[{"type":"Action.OpenUrl","title":"Ver Release","url":"https://repo.exemplo.com"}]
#         ),
#         client.create_adaptive_card(
#             title="⚠️ Atenção: Uso de CPU Alto",
#             message="O servidor DB-02 está com 92% de uso de CPU.",
#             facts=[{"name":"Servidor","value":"DB-02"},{"name":"CPU","value":"92%"}],
#             actions=[{"type":"Action.OpenUrl","title":"Ver Métricas","url":"https://metrics.exemplo.com"}]
#         )
#     ]

#     # Envio
#     stats = client.send_batch(cards, stop_on_error=False)
#     logger.info(f"Resumo final: {stats}")

# if __name__ == "__main__":
#     main()


# #!/usr/bin/env python3
# # -*- coding: utf-8 -*-
# """
# Invoca o workflow Power Automate “When a Teams webhook request is received”,
# incluindo recipient.to e attachments, via HTTP POST.
# Refatorado para usar a função enviar_adaptive_card conforme novo payload.
# """

# import os
# import sys
# import time
# import logging
# import requests
# from typing import Any, Dict, List
# from dotenv import load_dotenv
# from requests.adapters import HTTPAdapter
# from urllib3.util.retry import Retry

# # ─── Carrega .env ─────────────────────────────────────────────────────────────
# load_dotenv()

# # ─── Configuração de Logging ─────────────────────────────────────────────────
# logging.basicConfig(
#     level=logging.INFO,
#     format="%(asctime)s [%(levelname)s] %(message)s",
#     datefmt="%Y-%m-%d %H:%M:%S",
# )
# logger = logging.getLogger("flow-trigger")

# # ─── ENV vars ────────────────────────────────────────────────────────────────
# FLOW_TRIGGER_URL    = os.getenv("FLOW_TRIGGER_URL")
# RECIPIENT_TO        = os.getenv("RECIPIENT_TO")
# DELAY_INTERVAL      = int(os.getenv("DELAY_INTERVAL", "60"))
# HTTP_RETRY_TOTAL    = int(os.getenv("HTTP_RETRY_TOTAL", "3"))
# HTTP_BACKOFF_FACTOR = float(os.getenv("HTTP_BACKOFF_FACTOR", "1"))

# # ─── Validação de configuração ────────────────────────────────────────────────
# missing = [v for v in ("FLOW_TRIGGER_URL","RECIPIENT_TO") if not globals()[v]]
# if missing:
#     logger.critical(f"❌ Variáveis faltando no .env: {', '.join(missing)}. Abortando.")
#     sys.exit(1)

# # ─── Sessão HTTP com retry ────────────────────────────────────────────────────
# session = requests.Session()
# retry_strategy = Retry(
#     total=HTTP_RETRY_TOTAL,
#     backoff_factor=HTTP_BACKOFF_FACTOR,
#     status_forcelist=[429, 500, 502, 503, 504],
#     allowed_methods=["POST"]
# )
# adapter = HTTPAdapter(max_retries=retry_strategy)
# session.mount("https://", adapter)
# session.mount("http://", adapter)

# def enviar_adaptive_card(
#     sessao: requests.Session,
#     webhook_url: str,
#     adaptive_card: Dict[str, Any],
#     destinatario: str,
#     nsu: int = None
# ) -> None:
#     """
#     Envia um Adaptive Card ao Flow:
#       - sessao: sessão HTTP com retry configurado
#       - webhook_url: URL do trigger do Flow (com sig na query)
#       - adaptive_card: JSON do Adaptive Card
#       - destinatario: valor para recipient.to no Flow
#       - nsu: opcional, valor de rastreamento
#     """
#     payload: Dict[str, Any] = {
#         "to": destinatario,
#         "type": "message",
#         "attachments": [
#             {
#                 "contentType": "application/vnd.microsoft.card.adaptive",
#                 "content": adaptive_card,
#             }
#         ]
#     }
#     if nsu is not None:
#         payload["nsu"] = nsu

#     headers = {"Content-Type": "application/json"}
#     try:
#         logger.info("▶ Enviando Adaptive Card (to=%s, nsu=%s)...", destinatario, nsu)
#         resp = sessao.post(webhook_url, json=payload, headers=headers, timeout=10)
#         resp.raise_for_status()
#         logger.info("✔️ Payload aceito (status %d)", resp.status_code)
#     except requests.RequestException as err:
#         logger.error("❌ Falha ao invocar Flow: %s", err)
#         logger.debug("Resposta completa: %s", resp.text if 'resp' in locals() else "<sem resposta>")
#         raise

# def main():
#     # ─── Lista de Adaptive Cards a enviar ──────────────────────────────────────
#     cards: List[Dict[str, Any]] = [
#         {
#             "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
#             "type": "AdaptiveCard",
#             "version": "1.4",
#             "body": [
#                 {"type":"TextBlock","size":"Large","weight":"Bolder","text":"🚀 Título 1"},
#                 {"type":"TextBlock","wrap":True,"text":"Conteúdo do primeiro card."}
#             ]
#         },
#         {
#             "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
#             "type": "AdaptiveCard",
#             "version": "1.4",
#             "body": [
#                 {"type":"TextBlock","size":"Large","weight":"Bolder","text":"📊 Título 2"},
#                 {"type":"TextBlock","wrap":True,"text":"Conteúdo do segundo card."}
#             ]
#         }
#     ]

#     for idx, card in enumerate(cards, start=1):
#         try:
#             enviar_adaptive_card(
#                 sessao=session,
#                 webhook_url=FLOW_TRIGGER_URL,
#                 adaptive_card=card,
#                 destinatario=RECIPIENT_TO,
#                 nsu=idx
#             )
#         except Exception:
#             logger.critical("Aborting after failure at card %d.", idx)
#             sys.exit(1)

#         logger.info("⌛ Aguardando %d segundos antes do próximo envio...", DELAY_INTERVAL)
#         time.sleep(DELAY_INTERVAL)

# if __name__ == "__main__":
#     main()




# #!/usr/bin/env python3
# # -*- coding: utf-8 -*-
# """
# Invoca o workflow Power Automate “When a Teams webhook request is received”,
# incluindo o recipient.to para que o Flow possa executar o Post card in a chat.
# """

# import os, sys, time, logging, requests, json
# from typing import Any, Dict, List
# from dotenv import load_dotenv
# from requests.adapters import HTTPAdapter
# from urllib3.util.retry import Retry

# # ─── Carrega .env ─────────────────────────────────────────────────────────────
# load_dotenv()

# # ─── Logging ─────────────────────────────────────────────────────────────────
# logging.basicConfig(
#     level=logging.INFO,
#     format="%(asctime)s [%(levelname)s] %(message)s",
#     datefmt="%Y-%m-%d %H:%M:%S",
# )
# logger = logging.getLogger("flow-trigger")

# # ─── ENV vars ────────────────────────────────────────────────────────────────
# FLOW_TRIGGER_URL    = os.getenv("FLOW_TRIGGER_URL")
# RECIPIENT_TO        = os.getenv("RECIPIENT_TO")
# DELAY_INTERVAL      = int(os.getenv("DELAY_INTERVAL", "60"))
# HTTP_RETRY_TOTAL    = int(os.getenv("HTTP_RETRY_TOTAL", "3"))
# HTTP_BACKOFF_FACTOR = float(os.getenv("HTTP_BACKOFF_FACTOR", "1"))

# # ─── Validação de configuração ────────────────────────────────────────────────
# missing = [v for v in ("FLOW_TRIGGER_URL","RECIPIENT_TO") if not globals()[v]]
# if missing:
#     logger.critical(f"Variáveis faltando no .env: {', '.join(missing)}")
#     sys.exit(1)

# # ─── Sessão HTTP com retry ────────────────────────────────────────────────────
# session = requests.Session()
# retry = Retry(
#     total=HTTP_RETRY_TOTAL,
#     backoff_factor=HTTP_BACKOFF_FACTOR,
#     status_forcelist=[429,500,502,503,504],
#     allowed_methods=["POST"]
# )
# session.mount("https://", HTTPAdapter(max_retries=retry))
# session.mount("http://", HTTPAdapter(max_retries=retry))

# def build_payload(attachments: List[Dict[str, Any]]) -> Dict[str, Any]:
#     """
#     Monta o payload do Flow, incluindo recipient.to e lista de attachments.
#     """
#     return {
#         "recipient": {
#             "to": RECIPIENT_TO
#         },
#         "attachments": attachments
#     }

# def send_to_flow(url: str, payload: Dict[str, Any]) -> None:
#     """
#     Invoca o endpoint do Flow (sig na URL).
#     """
#     logger.info("▶ Disparando Power Automate Flow…")
#     resp = session.post(url, json=payload, timeout=10)
#     try:
#         resp.raise_for_status()
#         logger.info("✔️ Flow aceito (status %d)", resp.status_code)
#     except requests.HTTPError as e:
#         logger.error("❌ Erro ao invocar Flow: %s", e)
#         logger.debug("Resposta do Flow: %s", resp.text)
#         sys.exit(1)

# def main():
#     # ─── Defina a lista de attachments que seu Flow vai iterar ───────────────
#     attachments = [
#         {
#             "to": RECIPIENT_TO,
#             "contentType": "application/vnd.microsoft.card.adaptive",
#             "content": {
#                 "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
#                 "type": "AdaptiveCard",
#                 "version": "1.4",
#                 "body": [
#                     {"type":"TextBlock","size":"Large","weight":"Bolder","text":"🚀 Título do Card"},
#                     {"type":"TextBlock","wrap":True,"text":"Mensagem detalhada para o cartão."}
#                 ]
#             }
#         },
#         # … outros attachments
#     ]

#     payload = build_payload(attachments)
#     logger.debug("Payload enviado: %s", json.dumps(payload))
#     send_to_flow(FLOW_TRIGGER_URL, payload)

#     logger.info("⌛ Aguardando %d segundos antes do próximo run…", DELAY_INTERVAL)
#     time.sleep(DELAY_INTERVAL)

# if __name__ == "__main__":
#     main()




# #!/usr/bin/env python3
# # -*- coding: utf-8 -*-
# """
# Invoca o workflow Power Automate “When a Teams webhook request is received”,
# incluindo o recipient.to para que o Flow possa executar o Post card in a chat.
# """

# import os, sys, time, logging, requests, json
# from typing import Any, Dict, List
# from dotenv import load_dotenv
# from requests.adapters import HTTPAdapter
# from urllib3.util.retry import Retry

# # ─── Carrega .env ─────────────────────────────────────────────────────────────
# load_dotenv()

# # ─── Logging ─────────────────────────────────────────────────────────────────
# logging.basicConfig(
#     level=logging.INFO,
#     format="%(asctime)s [%(levelname)s] %(message)s",
#     datefmt="%Y-%m-%d %H:%M:%S",
# )
# logger = logging.getLogger("flow-trigger")

# # ─── ENV vars ────────────────────────────────────────────────────────────────
# FLOW_TRIGGER_URL    = os.getenv("FLOW_TRIGGER_URL")
# RECIPIENT_TO        = os.getenv("RECIPIENT_TO")
# DELAY_INTERVAL      = int(os.getenv("DELAY_INTERVAL", "60"))
# HTTP_RETRY_TOTAL    = int(os.getenv("HTTP_RETRY_TOTAL", "3"))
# HTTP_BACKOFF_FACTOR = float(os.getenv("HTTP_BACKOFF_FACTOR", "1"))

# # ─── Validação de configuração ────────────────────────────────────────────────
# missing = [v for v in ("FLOW_TRIGGER_URL","RECIPIENT_TO") if not globals()[v]]
# if missing:
#     logger.critical(f"Variáveis faltando no .env: {', '.join(missing)}")
#     sys.exit(1)

# # ─── Sessão HTTP com retry ────────────────────────────────────────────────────
# session = requests.Session()
# retry = Retry(
#     total=HTTP_RETRY_TOTAL,
#     backoff_factor=HTTP_BACKOFF_FACTOR,
#     status_forcelist=[429,500,502,503,504],
#     allowed_methods=["POST"]
# )
# session.mount("https://", HTTPAdapter(max_retries=retry))
# session.mount("http://", HTTPAdapter(max_retries=retry))

# def build_payload(attachments: List[Dict[str, Any]]) -> Dict[str, Any]:
#     """
#     Monta o payload do Flow, incluindo recipient.to e lista de attachments.
#     """
#     return {
#         "recipient": {
#             "to": RECIPIENT_TO
#         },
#         "attachments": attachments
#     }

# def send_to_flow(url: str, payload: Dict[str, Any]) -> None:
#     """
#     Invoca o endpoint do Flow (sig na URL).
#     """
#     logger.info("▶ Disparando Power Automate Flow…")
#     resp = session.post(url, json=payload, timeout=10)
#     try:
#         resp.raise_for_status()
#         logger.info("✔️ Flow aceito (status %d)", resp.status_code)
#     except requests.HTTPError as e:
#         logger.error("❌ Erro ao invocar Flow: %s", e)
#         logger.debug("Resposta do Flow: %s", resp.text)
#         sys.exit(1)

# def main():
#     # ─── Defina a lista de attachments que seu Flow vai iterar ───────────────
#     attachments = [
#         {
#             "contentType": "application/vnd.microsoft.card.adaptive",
#             "contentUrl": None,
#             "content": {
#                 "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
#                 "type": "AdaptiveCard",
#                 "version": "1.4",
#                 "body": [
#                     {"type":"TextBlock","size":"Large","weight":"Bolder","text":"🚀 Título do Card"},
#                     {"type":"TextBlock","wrap":True,"text":"Mensagem detalhada para o cartão."}
#                 ]
#             }
#         },
#         # … outros attachments
#     ]

#     payload = build_payload(attachments)
#     logger.debug("Payload enviado: %s", json.dumps(payload))
#     send_to_flow(FLOW_TRIGGER_URL, payload)

#     logger.info("⌛ Aguardando %d segundos antes do próximo run…", DELAY_INTERVAL)
#     time.sleep(DELAY_INTERVAL)

# if __name__ == "__main__":
#     main()



# #!/usr/bin/env python3
# # -*- coding: utf-8 -*-
# """
# Invoca o workflow Power Automate que
# processa attachments de um TeamsWebhook:
# 1) Apply to each attachment
# 2) Post card, Delay 1 min
# 3) Em caso de erro: cria tabela HTML e envia e-mail
# Tudo isso rodará dentro do Flow.
# """

# import os
# import sys
# import time
# import json
# import logging
# import requests
# from typing import Dict, Any
# from requests.adapters import HTTPAdapter
# from urllib3.util.retry import Retry
# from dotenv import load_dotenv

# # ─── Carrega .env ─────────────────────────────────────────────────────────────
# load_dotenv()

# # ─── Logging (audit trail) ────────────────────────────────────────────────────
# logging.basicConfig(
#     level=logging.INFO,
#     format="%(asctime)s [%(levelname)s] %(message)s",
#     datefmt="%Y-%m-%d %H:%M:%S",
# )
# logger = logging.getLogger("flow-trigger")

# # ─── Leitura de ENV vars (compliance) ─────────────────────────────────────────
# FLOW_TRIGGER_URL    = os.getenv("FLOW_TRIGGER_URL")
# RECIPIENT_TO        = os.getenv("RECIPIENT_TO")
# DELAY_INTERVAL      = int(os.getenv("DELAY_INTERVAL", "60"))
# HTTP_RETRY_TOTAL    = int(os.getenv("HTTP_RETRY_TOTAL", "3"))
# HTTP_BACKOFF_FACTOR = float(os.getenv("HTTP_BACKOFF_FACTOR", "1"))

# # ─── Validação de configuração ────────────────────────────────────────────────
# missing = [v for v in ("FLOW_TRIGGER_URL","RECIPIENT_TO") if not globals()[v]]
# if missing:
#     logger.critical(f"Variáveis faltando no .env: {', '.join(missing)}")
#     sys.exit(1)

# # ─── HTTP Session + Retry Policy ──────────────────────────────────────────────
# session = requests.Session()
# retry_strategy = Retry(
#     total=HTTP_RETRY_TOTAL,
#     backoff_factor=HTTP_BACKOFF_FACTOR,
#     status_forcelist=[429, 500, 502, 503, 504],
#     allowed_methods=["POST"]
# )
# adapter = HTTPAdapter(max_retries=retry_strategy)
# session.mount("https://", adapter)
# session.mount("http://", adapter)

# def build_payload(attachments: list[Dict[str, Any]]) -> Dict[str, Any]:
#     """
#     Monta o JSON que o Flow espera:
#     {
#       "attachments": [ {contentType, contentUrl, content}, … ]
#     }
#     """
#     return {"attachments": attachments}

# def send_to_flow(url: str, payload: Dict[str, Any]) -> None:
#     """
#     Chama o endpoint do Flow (sig na URL).
#     """
#     logger.info("▶ Disparando Power Automate Flow…")
#     resp = session.post(url, json=payload, timeout=10)
#     resp.raise_for_status()
#     logger.info("✔️ Flow aceito (status %d)", resp.status_code)

# def main():
#     # ─── Defina aqui sua lista de attachments ────────────────────────────────
#     # Exemplo estático, mas você pode popular via leitura de arquivo ou API.
#     attachments = [
#         {
#           "contentType": "application/vnd.microsoft.card.adaptive",
#           "contentUrl": None,
#           "content": {
#             "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
#             "type": "AdaptiveCard",
#             "version": "1.4",
#             "body": [
#               {"type": "TextBlock", "size": "Large", "weight": "Bolder", "text": "🚀 Título 1"},
#               {"type": "TextBlock", "wrap": True, "text": "Mensagem do primeiro attachment."}
#             ]
#           }
#         },
#         {
#           "contentType": "application/vnd.microsoft.card.adaptive",
#           "contentUrl": None,
#           "content": {
#             "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
#             "type": "AdaptiveCard",
#             "version": "1.4",
#             "body": [
#               {"type": "TextBlock", "size": "Large", "weight": "Bolder", "text": "📊 Título 2"},
#               {"type": "TextBlock", "wrap": True, "text": "Mensagem do segundo attachment."}
#             ]
#           }
#         }
#     ]

#     payload = build_payload(attachments)

#     try:
#         send_to_flow(FLOW_TRIGGER_URL, payload)
#     except requests.RequestException as e:
#         logger.error("❌ Falha ao invocar Flow: %s", e)
#         # aqui você poderia reenfileirar ou notificar de outra forma
#         sys.exit(1)

#     # ─── Timebox (mesmo que o Flow já faça Delay de 1 min por attachment) ─────
#     logger.info("⌛ Aguardando %d segundos antes do próximo run…", DELAY_INTERVAL)
#     time.sleep(DELAY_INTERVAL)

# if __name__ == "__main__":
#     main()


# #!/usr/bin/env python3
# # -*- coding: utf-8 -*-
# """
# Envio de Adaptive Cards no Teams via Incoming Webhook.
# """

# import os, sys, time, logging, requests
# from typing import Dict, Any
# from requests.adapters import HTTPAdapter
# from urllib3.util.retry import Retry
# from dotenv import load_dotenv

# # carrega .env
# load_dotenv()

# # logging
# logging.basicConfig(
#     level=logging.INFO,
#     format="%(asctime)s [%(levelname)s] %(message)s",
#     datefmt="%Y-%m-%d %H:%M:%S",
# )
# logger = logging.getLogger("teams-notifier")

# # env vars
# TEAMS_WEBHOOK_URL   = os.getenv("TEAMS_WEBHOOK_URL")
# DELAY_INTERVAL      = int(os.getenv("DELAY_INTERVAL", "60"))
# HTTP_RETRY_TOTAL    = int(os.getenv("HTTP_RETRY_TOTAL", "3"))
# HTTP_BACKOFF_FACTOR = float(os.getenv("HTTP_BACKOFF_FACTOR", "1"))

# # valida webhook
# if not TEAMS_WEBHOOK_URL:
#     logger.critical("❌ TEAMS_WEBHOOK_URL não definido. Abortando.")
#     sys.exit(1)

# # monta sessão com retry
# session = requests.Session()
# retry = Retry(
#     total=HTTP_RETRY_TOTAL,
#     backoff_factor=HTTP_BACKOFF_FACTOR,
#     status_forcelist=[429,500,502,503,504],
#     allowed_methods=["POST"]
# )
# adapter = HTTPAdapter(max_retries=retry)
# session.mount("https://", adapter)
# session.mount("http://", adapter)

# def build_card(title: str, message: str) -> Dict[str, Any]:
#     return {
#         "type": "message",
#         "attachments": [{
#             "contentType": "application/vnd.microsoft.card.adaptive",
#             "content": {
#                 "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
#                 "type": "AdaptiveCard",
#                 "version": "1.4",
#                 "body": [
#                     {"type":"TextBlock","size":"Large","weight":"Bolder","text":title},
#                     {"type":"TextBlock","wrap":True,"text":message}
#                 ]
#             }
#         }]
#     }

# def send(webhook: str, card: Dict[str, Any]):
#     logger.info("▶ Enviando Adaptive Card via Incoming Webhook…")
#     resp = session.post(webhook, json=card, timeout=10)
#     resp.raise_for_status()
#     logger.info("✔️ Entregue (status %d)", resp.status_code)

# def main():
#     # conteúdo
#     title   = "🚀 Atualização de SLA Financeiro"
#     message = (
#         "Prezado time,\n\n"
#         "O relatório financeiro mensal foi processado com sucesso.\n"
#         "Acesse o dashboard para análise detalhada.\n\n"
#         "Att,\nEquipe de BI"
#     )
#     card = build_card(title, message)

#     # disparo
#     send(TEAMS_WEBHOOK_URL, card)

#     # timebox
#     logger.info("⌛ Aguardando %d segundos...", DELAY_INTERVAL)
#     time.sleep(DELAY_INTERVAL)

# if __name__ == "__main__":
#     main()
