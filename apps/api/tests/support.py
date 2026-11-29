import os
import re
import smtplib
import uuid
from pathlib import Path
from typing import Any

from alembic.config import Config
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import MemorySender
from app.core.config import Settings
from app.core.ports import Email

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://efd:efd@127.0.0.1:5432/efd_test"
)
API_DIR = Path(__file__).resolve().parents[1]
ORIGIN = "http://127.0.0.1:3000"
EMAIL = "minh.tran@example.com"
OTHER_EMAIL = "linh.nguyen@example.com"
PRODUCT = str(Settings.model_fields["product_name"].default)
LINK_TOKEN = re.compile(r"\?t=([A-Za-z0-9_-]+)")
DEFAULTS: dict[str, Any] = {
    "explanation_lang": "vi",
    "industry": "software",
    "role": "software_engineer",
    "goal": "clients",
    "session_minutes": 10,
    "reminder_time": "21:00",
    "new_phrases_per_day": 10,
    "appearance": "system",
    "keep_original": False,
    "timezone": "Asia/Ho_Chi_Minh",
}
PRODUCTION: dict[str, Any] = {
    "app_env": "production",
    "app_origin": "https://app.example.com",
    "session_cookie_secure": True,
    "auth_hash_key": "k" * 40,
    "trust_proxy_secret": "p" * 40,
    "smtp_starttls": True,
    "product_name": "Working Name",
    "database_url": TEST_DATABASE_URL,
}


def production(**overrides: Any) -> Settings:
    return Settings(_env_file=None, **{**PRODUCTION, **overrides})


class BrokenSender:
    def send(self, email: Email) -> None:
        raise smtplib.SMTPServerDisconnected("mail server down")


def alembic_config(url: str) -> Config:
    config = Config(API_DIR / "alembic.ini")
    config.attributes["database_url"] = url
    config.attributes["configure_logging"] = False
    return config


def public_tables(engine: Engine) -> list[str]:
    with engine.connect() as connection:
        query = text("SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename")
        return list(connection.scalars(query))


def allowlist(db: Session, email: str = EMAIL) -> None:
    db.execute(text("INSERT INTO allowlist (email) VALUES (:email) ON CONFLICT DO NOTHING"), {"email": email})
    db.commit()


def last_token(sender: MemorySender) -> str:
    match = LINK_TOKEN.search(sender.sent[-1].text)
    assert match, "no link in the last email"
    return match.group(1)


def request_link(client: TestClient, email: str = EMAIL) -> None:
    assert client.post("/api/auth/link", json={"email": email}).status_code == 202


def sign_in(client: TestClient, db: Session, sender: MemorySender, email: str = EMAIL) -> str:
    allowlist(db, email)
    request_link(client, email)
    response = client.post("/api/auth/confirm", json={"token": last_token(sender)})
    assert response.status_code == 200, response.text
    return str(response.json()["next"])


def finish_onboarding(client: TestClient) -> None:
    for step in (1, 2, 3):
        assert client.patch("/api/me/onboarding", json={"step": step, "skip": True}).status_code == 200


def onboard(client: TestClient, db: Session, sender: MemorySender, email: str = EMAIL) -> None:
    sign_in(client, db, sender, email)
    finish_onboarding(client)


def start_session(client: TestClient, restart: bool = False, status: int = 201) -> dict[str, Any]:
    response = client.post("/api/study/sessions", json={"restart": restart})
    assert response.status_code == status, response.text
    return dict(response.json())


def warm_up(client: TestClient, session_id: str) -> dict[str, Any]:
    response = client.get(f"/api/study/sessions/{session_id}/warm-up")
    assert response.status_code == 200, response.text
    return dict(response.json())


def rate(
    client: TestClient, session_id: str, card_id: str, rating: str, review_id: str | None = None
) -> Response:
    body = {"id": review_id or str(uuid.uuid4()), "card_id": card_id, "rating": rating}
    return client.post(f"/api/study/sessions/{session_id}/warm-up/reviews", json=body)


def rate_all(client: TestClient, session_id: str, rating: str = "good") -> None:
    for card in warm_up(client, session_id)["cards"]:
        assert rate(client, session_id, card["id"], rating).status_code == 200


def complete(client: TestClient, session_id: str, position: int = 1) -> Response:
    return client.post(f"/api/study/sessions/{session_id}/steps/{position}/complete")


def finish_session(client: TestClient, rating: str = "good") -> dict[str, Any]:
    session = start_session(client)
    rate_all(client, session["id"], rating)
    response = complete(client, session["id"])
    assert response.status_code == 200, response.text
    return dict(response.json())
