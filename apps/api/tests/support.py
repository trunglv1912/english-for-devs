import os
import re
import smtplib
import uuid
from collections.abc import Callable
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
from app.modules.content import service as content

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://efd:efd@127.0.0.1:5432/efd_test"
)
API_DIR = Path(__file__).resolve().parents[1]
ORIGIN = "http://127.0.0.1:3000"
REMINDER_LINK_KEY = "test-only-reminder-link-key-not-secret"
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
    "job_queue": "sqs",
    "jobs_queue_url": "https://sqs.ap-southeast-1.amazonaws.com/000000000000/jobs",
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


def phrase_queue(client: TestClient, topic: str | None = None) -> dict[str, Any]:
    response = client.get("/api/phrases/review", params={"topic": topic} if topic else None)
    assert response.status_code == 200, response.text
    return dict(response.json())


def rate_phrase(
    client: TestClient, card_id: str, rating: str, review_id: str | None = None, topic: str | None = None
) -> Response:
    body = {"id": review_id or str(uuid.uuid4()), "card_id": card_id, "rating": rating}
    return client.post("/api/phrases/review/ratings", json=body, params={"topic": topic} if topic else None)


def phrase_library(client: TestClient) -> dict[str, Any]:
    response = client.get("/api/phrases/library")
    assert response.status_code == 200, response.text
    return dict(response.json())


def resume_card(client: TestClient, card_id: str) -> Response:
    return client.post(f"/api/phrases/cards/{card_id}/resume")


def complete(client: TestClient, session_id: str, position: int = 1) -> Response:
    return client.post(f"/api/study/sessions/{session_id}/steps/{position}/complete")


def ack(client: TestClient, unit_id: str, step: int) -> Response:
    return client.post(f"/api/tenses/units/{unit_id}/steps/{step}/complete")


def start_practice(client: TestClient, unit_id: str, status: int = 201) -> dict[str, Any]:
    response = client.post(f"/api/tenses/units/{unit_id}/practice")
    assert response.status_code == status, response.text
    return dict(response.json())


def answer(
    client: TestClient,
    run_id: str,
    item_id: str,
    text: str,
    answer_id: str | None = None,
    attempt_no: int | None = None,
) -> Response:
    body: dict[str, Any] = {"id": answer_id or str(uuid.uuid4()), "item_id": item_id, "answer": text}
    if attempt_no is not None:
        body["attempt_no"] = attempt_no
    return client.post(f"/api/practice/runs/{run_id}/answers", json=body)


def self_check(client: TestClient, run_id: str, answer_id: str, right: bool) -> Response:
    return client.post(f"/api/practice/runs/{run_id}/answers/{answer_id}/self-check", json={"right": right})


def right_answers(db: Session, unit_id: str) -> dict[str, str]:
    preview = content.catalog(db, False)
    unit = content.unit_of(db, preview, unit_id)
    assert unit is not None
    found = {item.id: item.answer for item in content.items(db, preview, unit.practice_ids)}
    db.rollback()
    return found


def start_set(client: TestClient, set_id: str, status: int = 201) -> dict[str, Any]:
    response = client.post(f"/api/practice/sets/{set_id}/runs")
    assert response.status_code == status, response.text
    return dict(response.json())


def all_answers(db: Session) -> dict[str, str]:
    preview = content.catalog(db, False)
    ids = [entry.id for entry in content.practice_index(db, preview)]
    found = {item.id: item.answer for item in content.items(db, preview, ids)}
    db.rollback()
    return found


def play_set(
    client: TestClient,
    run: dict[str, Any],
    reply: Callable[[str, bool], str],
    seen: list[dict[str, Any]] | None = None,
    marks: dict[str, list[bool]] | None = None,
) -> dict[str, Any]:
    marks = {item_id: list(values) for item_id, values in (marks or {}).items()}
    while run["item"] is not None:
        if seen is not None:
            seen.append(run)
        item_id = run["item"]["id"]
        response = answer(client, run["id"], item_id, reply(item_id, run["returned"] is not None))
        assert response.status_code == 200, response.text
        result = response.json()
        if result["answer"]["outcome"] == "check":
            planned = marks.get(item_id)
            mark = planned.pop(0) if planned else False
            result = self_check(client, run["id"], result["answer"]["id"], mark).json()
        run = result["run"]
    return run


def run_practice(client: TestClient, db: Session, unit_id: str, right: int | None = None) -> dict[str, Any]:
    ack(client, unit_id, 1)
    ack(client, unit_id, 2)
    run = start_practice(client, unit_id, status=201)
    answers = right_answers(db, unit_id)
    for index, (item_id, expected) in enumerate(answers.items()):
        correct = right is None or index < right
        response = answer(client, run["id"], item_id, expected if correct else "no idea")
        assert response.status_code == 200, response.text
        result = response.json()
        if result["answer"]["outcome"] == "check":
            result = self_check(client, run["id"], result["answer"]["id"], False).json()
        run = result["run"]
    return run


def pass_unit(client: TestClient, db: Session, unit_id: str) -> None:
    assert run_practice(client, db, unit_id)["status"] == "passed"
    assert ack(client, unit_id, 4).status_code == 200


def do_tense_step(client: TestClient, step: dict[str, Any]) -> None:
    assert step["unit_step"] != 3, "a practice step needs answers: use run_practice"
    assert ack(client, step["unit_id"], step["unit_step"]).status_code == 200


def finish_session(client: TestClient, rating: str = "good") -> dict[str, Any]:
    return finish_steps(client, start_session(client), rating)


def finish_steps(client: TestClient, session: dict[str, Any], rating: str = "good") -> dict[str, Any]:
    rate_all(client, session["id"], rating)
    for step in session["steps"]:
        if step["kind"] == "tense":
            do_tense_step(client, step)
        if step["kind"] == "practice":
            run = client.post(f"/api/study/sessions/{session['id']}/practice").json()
            play_set(client, run, lambda *_: "no idea")
        response = complete(client, session["id"], step["position"])
        assert response.status_code == 200, response.text
    return dict(response.json())
