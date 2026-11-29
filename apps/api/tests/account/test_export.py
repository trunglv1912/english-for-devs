import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from tests.support import EMAIL, OTHER_EMAIL, finish_onboarding, run_practice, sign_in

EXPORT_KEY_BY_TABLE = {
    "users": "user",
    "user_settings": "settings",
    "teachers": "teachers",
    "sessions": "sessions",
    "study_sessions": "study_sessions",
    "srs_cards": "srs_cards",
    "srs_reviews": "srs_reviews",
    "unit_progress": "unit_progress",
    "practice_runs": "practice_runs",
    "practice_attempts": "practice_attempts",
    "study_reminders": "study_reminders",
}


def user_owned_tables(engine: Engine) -> set[str]:
    query = text(
        "SELECT DISTINCT tc.table_name FROM information_schema.table_constraints tc "
        "JOIN information_schema.constraint_column_usage ccu USING (constraint_name, table_schema) "
        "WHERE tc.constraint_type = 'FOREIGN KEY' AND ccu.table_name = 'users'"
    )
    with engine.connect() as connection:
        return {*connection.scalars(query), "users"}


def test_ac10_4_export_lists_every_user_owned_table(engine: Engine) -> None:
    assert user_owned_tables(engine) == set(EXPORT_KEY_BY_TABLE)


def test_ac10_4_export_contains_every_row_the_user_owns(
    client: TestClient,
    other_client: TestClient,
    db: Session,
    sender: MemorySender,
    clock: FixedClock,
) -> None:
    sign_in(client, db, sender)
    sign_in(other_client, db, sender, OTHER_EMAIL)
    client.post("/api/me/teachers", json={"name": "Lan Pham", "email": "lan.pham@example.com"})
    other_client.post("/api/me/teachers", json={"name": "Not mine", "email": "x@example.com"})

    response = client.get("/api/me/export")

    assert response.status_code == 200
    assert (
        response.headers["content-disposition"]
        == f'attachment; filename="my-data-{clock.now():%Y-%m-%d}.json"'
    )
    data = response.json()
    assert set(data) == {"exported_at", *EXPORT_KEY_BY_TABLE.values()}
    assert data["user"]["email"] == EMAIL
    assert data["settings"]["explanation_lang"] == "vi"
    assert [teacher["name"] for teacher in data["teachers"]] == ["Lan Pham"]
    assert len(data["sessions"]) == 1
    assert data["sessions"][0]["user_agent"] == "testclient"


@pytest.mark.usefixtures("seeded")
def test_ac10_4_export_contains_the_study_rows(learner: TestClient) -> None:
    finish_onboarding(learner)
    session = learner.post("/api/study/sessions", json={}).json()
    card = learner.get(f"/api/study/sessions/{session['id']}/warm-up").json()["cards"][0]
    review = {"id": str(uuid.uuid4()), "card_id": card["id"], "rating": "good"}
    learner.post(f"/api/study/sessions/{session['id']}/warm-up/reviews", json=review)

    data = learner.get("/api/me/export").json()

    assert [row["id"] for row in data["study_sessions"]] == [session["id"]]
    assert data["study_sessions"][0]["steps"][0]["kind"] == "warm_up"
    assert data["study_sessions"][0]["kind"] == "full"
    assert len(data["srs_cards"]) == 10
    assert {row["suspended_at"] for row in data["srs_cards"]} == {None}
    assert [(row["id"], row["card_id"], row["rating"]) for row in data["srs_reviews"]] == [
        (review["id"], card["id"], 3)
    ]
    assert all("user_id" not in data[key][0] for key in ("study_sessions", "srs_cards", "srs_reviews"))


@pytest.mark.usefixtures("seeded")
def test_ac10_4_export_contains_the_practice_rows(learner: TestClient, db: Session) -> None:
    finish_onboarding(learner)
    run = run_practice(learner, db, "A2-T-01", right=2)

    data = learner.get("/api/me/export").json()

    assert [row["unit_id"] for row in data["unit_progress"]] == ["A2-T-01"]
    assert data["unit_progress"][0]["concept_at"] is not None
    assert [(row["id"], row["status"], row["right_count"]) for row in data["practice_runs"]] == [
        (run["id"], "failed", 2)
    ]
    assert sorted(
        (row["item_id"], row["attempt_no"], row["outcome"], row["graded_by"], row["answer"])
        for row in data["practice_attempts"]
    ) == [
        ("A2-T-01-P01", 1, "right", "rule", "shipped"),
        ("A2-T-01-P02", 1, "right", "rule", "wrote"),
        ("A2-T-01-P03", 1, "wrong", "self", "no idea"),
    ]
    assert all(
        "user_id" not in data[key][0] for key in ("unit_progress", "practice_runs", "practice_attempts")
    )


def test_nfr08_export_holds_no_secret(client: TestClient, db: Session, sender: MemorySender) -> None:
    sign_in(client, db, sender)

    body = client.get("/api/me/export").text

    assert "token" not in body
    assert str(client.cookies.get("efd_session")) not in body
