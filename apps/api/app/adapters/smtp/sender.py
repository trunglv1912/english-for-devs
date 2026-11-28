import smtplib
from email.message import EmailMessage
from email.utils import formataddr, make_msgid

from app.core.ports import Email


class SmtpSender:
    def __init__(self, host: str, port: int, mail_from: str, from_name: str) -> None:
        self._host = host
        self._port = port
        self._mail_from = mail_from
        self._from_name = from_name

    def send(self, email: Email) -> None:
        message = EmailMessage()
        message["From"] = formataddr((self._from_name, self._mail_from))
        message["To"] = email.to
        message["Subject"] = email.subject
        message["Message-ID"] = make_msgid(domain=self._mail_from.rpartition("@")[2])
        message.set_content(email.text)
        message.add_alternative(email.html, subtype="html")
        with smtplib.SMTP(self._host, self._port, timeout=10) as smtp:
            smtp.send_message(message)
