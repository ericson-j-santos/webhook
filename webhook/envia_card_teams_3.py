#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, sys, time, json, logging, requests
from typing import Any, Dict, List, Optional
from datetime import datetime
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("AdaptiveCardFlowClient")

class AdaptiveCardFlowClient:
    def __init__(self,
                 flow_url: Optional[str] = None,
                 recipient_to: Optional[str] = None,
                 retry_total: int = int(os.getenv("HTTP_RETRY_TOTAL","3")),
                 backoff_factor: float = float(os.getenv("HTTP_BACKOFF_FACTOR","1"))):
        self.url = flow_url or os.getenv("FLOW_TRIGGER_URL")
        self.to  = recipient_to or os.getenv("RECIPIENT_TO")
        if not self.url or not self.to:
            logger.critical("Faltam variáveis: FLOW_TRIGGER_URL e/ou RECIPIENT_TO"); sys.exit(1)

        self.session = requests.Session()
        retry = Retry(total=retry_total, backoff_factor=backoff_factor,
                      status_forcelist=[429,500,502,503,504],
                      allowed_methods=["POST"])
        adapter = HTTPAdapter(max_retries=retry)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)

    # --------- Card factories ---------
    def create_adaptive_card(self, title: str, message: str,
                             facts: Optional[List[Dict[str,str]]] = None,
                             actions: Optional[List[Dict[str,Any]]] = None) -> Dict[str,Any]:
        body = [
            {"type":"TextBlock","size":"Large","weight":"Bolder","text":title},
            {"type":"TextBlock","wrap":True,"text":message}
        ]
        if facts: body.append({"type":"FactSet","facts":facts,"spacing":"Medium"})
        card: Dict[str,Any] = {
            "$schema":"http://adaptivecards.io/schemas/adaptive-card.json",
            "type":"AdaptiveCard","version":"1.4","body":body
        }
        if actions: card["actions"] = actions
        return card

    def create_notification_card(self, notification_type: str, message: str,
                                 details: Optional[Dict[str,str]] = None) -> Dict[str,Any]:
        facts = [
            {"name":"Timestamp","value":datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
            {"name":"Tipo","value":notification_type.upper()}
        ]
        if details:
            facts.extend([{"name":k,"value":str(v)} for k,v in details.items()])
        return self.create_adaptive_card(
            title=f"🔔 {notification_type.title()} Notification",
            message=message, facts=facts
        )

    # --------- Run senders (1 run = N attachments) ---------
    def send_run(self, attachments: List[Dict[str,Any]], micro_delay_sec: float = 2.0) -> bool:
        payload = {"to": self.to, "type":"message", "attachments": attachments}
        headers = {"Content-Type":"application/json"}
        logger.debug("Payload:\n%s", json.dumps(payload, indent=2))
        try:
            resp = self.session.post(self.url, json=payload, headers=headers, timeout=15)
            resp.raise_for_status()
            logger.info("Flow aceitou o run (status %d)", resp.status_code)
            time.sleep(micro_delay_sec)  # micro-delay ENTRE runs (evita tempestade)
            return True
        except requests.RequestException as e:
            logger.error("Falha ao disparar run: %s", e)
            logger.debug("Resposta: %s", getattr(e.response, "text", "<none>"))
            return False

    # Ajuda: empacotar cards em attachments
    @staticmethod
    def to_attachments(cards: List[Dict[str,Any]]) -> List[Dict[str,Any]]:
        return [
            {"contentType":"application/vnd.microsoft.card.adaptive",
             "contentUrl": None,
             "content": c}
            for c in cards
        ]

    # Opcional: quebrar em lotes para aliviar o conector
    def send_in_chunks(self, cards: List[Dict[str,Any]], chunk_size: int = 10) -> Dict[str,int]:
        total = len(cards); ok=0; fail=0
        for i in range(0, total, chunk_size):
            batch = cards[i:i+chunk_size]
            sent = self.send_run(self.to_attachments(batch), micro_delay_sec=2.0)
            ok += 1 if sent else 0
            fail += 0 if sent else 1
        return {"runs_total": (ok+fail), "runs_success": ok, "runs_failed": fail}

# ---------- Exemplo de uso ----------
if __name__ == "__main__":
    client = AdaptiveCardFlowClient()
    cards = [
        client.create_notification_card("info","Mensagem 1", {"SLA":"OK"}),
        client.create_adaptive_card("📊 Relatório Diário","Resumo...", [{"name":"Users","value":"1234"}],
                                    [{"type":"Action.OpenUrl","title":"Ver Dashboard","url":"https://dashboard"}]),
    ]
    # Lote único (2 attachments no mesmo run)
    client.send_run(client.to_attachments(cards))
    # Ou, se tiver muitos cards por dia, use chunks de 10:
    # stats = client.send_in_chunks(cards_grandes, chunk_size=10); print(stats)
