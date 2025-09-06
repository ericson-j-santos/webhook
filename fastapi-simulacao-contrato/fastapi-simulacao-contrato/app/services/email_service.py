import smtplib
from email.mime.text import MIMEText
from email.utils import formataddr
from app.domain.models import EmailRequest
from app.core.config import settings
import uuid

class EmailService:
    def send_email(self, payload: EmailRequest) -> str:
        # modo simulado
        message_id = f"SIM-{uuid.uuid4()}"
        if payload.simulate_only:
            return message_id

        # envio real via SMTP
        msg = MIMEText(payload.body, "plain", "utf-8")
        msg["Subject"] = payload.subject
        msg["From"] = formataddr(("Simulador", settings.email_from))
        msg["To"] = payload.to
        if payload.cc:
            msg["Cc"] = ", ".join(payload.cc)

        recipients = [payload.to] + (payload.cc or []) + (payload.bcc or [])

        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
            if settings.smtp_username and settings.smtp_password:
                server.starttls()
                server.login(settings.smtp_username, settings.smtp_password)
            server.sendmail(settings.email_from, recipients, msg.as_string())

        return message_id
