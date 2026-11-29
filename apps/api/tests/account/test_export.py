from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from tests.support import EMAIL, OTHER_EMAIL, sign_in

EXPORT_KEY_BY_TABLE = {
    "users": "user",
    "user_settings": "settings",
    "teachers": "teachers",
    "sessions": "sessions",
    "study_sessions": "study_sessions",
    "srs_cards": "srs_cards",
    "srs_reviews": "srs_reviews",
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


def test_nfr08_export_holds_no_secret(client: TestClient, db: Session, sender: MemorySender) -> None:
    sign_in(client, db, sender)

    body = client.get("/api/me/export").text

    assert "token" not in body
    assert str(client.cookies.get("efd_session")) not in body
