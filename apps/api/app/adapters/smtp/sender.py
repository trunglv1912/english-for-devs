import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr, make_msgid

from pydantic import SecretStr

from app.core.ports import Email


class SmtpSender:
    def __init__(
        self,
        host: str,
        port: int,
        mail_from: str,
        from_name: str,
        *,
        starttls: bool,
        username: str,
        password: SecretStr | None,
    ) -> None:
        self._host = host
        self._port = port
        self._mail_from = mail_from
        self._from_name = from_name
        self._starttls = starttls
        self._username = username
        self._password = password

    def send(self, email: Email) -> None:
        message = EmailMessage()
        message["From"] = formataddr((self._from_name, self._mail_from))
        message["To"] = email.to
        message["Subject"] = email.subject
        message["Message-ID"] = make_msgid(domain=self._mail_from.rpartition("@")[2])
        message.set_content(email.text)
        message.add_alternative(email.html, subtype="html")
        with smtplib.SMTP(self._host, self._port, timeout=10) as smtp:
            if self._starttls:
                smtp.starttls(context=ssl.create_default_context())
            if self._username and self._password is not None:
                smtp.login(self._username, self._password.get_secret_value())
            smtp.send_message(message)
