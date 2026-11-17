"""Отправка писем по SMTP. В docker-compose это Mailpit — тестовый почтовый сервер с веб-интерфейсом
(http://localhost:8025), где видны все «отправленные» письма. Без SMTP_HOST письма только логируются."""
import asyncio
import logging
import smtplib
from email.message import EmailMessage

log = logging.getLogger("mailer")


class Mailer:
    def __init__(self, host: str, port: int, sender: str, timeout: float):
        self.host, self.port, self.sender, self.timeout = host, port, sender, timeout

    @property
    def enabled(self) -> bool:
        return bool(self.host)

    def _send(self, to: str, subject: str, body: str) -> None:
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = self.sender, to, subject
        msg.set_content(body)
        with smtplib.SMTP(self.host, self.port, timeout=self.timeout) as smtp:
            smtp.send_message(msg)

    async def send(self, to: str, subject: str, body: str) -> str:
        if not self.enabled:
            log.info("email (not sent, SMTP disabled)", extra={"to": to, "subject": subject})
            return "logged"
        # ошибка SMTP → исключение → событие будет обработано повторно, после 3 попыток уйдёт в DLQ
        await asyncio.to_thread(self._send, to, subject, body)
        log.info("email sent", extra={"to": to, "subject": subject})
        return "sent"
