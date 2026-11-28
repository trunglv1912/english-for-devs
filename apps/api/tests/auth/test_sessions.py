from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from tests.support import sign_in


def last_seen(db: Session) -> object:
    db.expire_all()
    return db.scalar(text("SELECT last_seen_at FROM sessions"))


def test_x12_no_cookie_is_401_not_authenticated(client: TestClient) -> None:
    response = client.get("/api/me")

    assert response.status_code == 401
    assert response.json() == {"error": {"code": "not_authenticated", "message": "sign in required"}}


def test_ac10_10_sign_out_ends_only_this_session(
    client: TestClient, other_client: TestClient, db: Session, sender: MemorySender
) -> None:
    sign_in(client, db, sender)
    sign_in(other_client, db, sender)

    response = client.post("/api/auth/sign-out")

    assert response.status_code == 204
    assert 'efd_session=""' in response.headers["set-cookie"]
    assert "Max-Age=0" in response.headers["set-cookie"]
    assert client.get("/api/me").status_code == 401
    assert other_client.get("/api/me").status_code == 200


def test_ac10_10_a11_sign_out_everywhere_ends_all_sessions(
    client: TestClient, other_client: TestClient, db: Session, sender: MemorySender
) -> None:
    sign_in(client, db, sender)
    sign_in(other_client, db, sender)
    stolen = other_client.cookies.get("efd_session")

    assert client.post("/api/auth/sign-out-everywhere").status_code == 204

    assert db.scalar(text("SELECT count(*) FROM sessions")) == 0
    replay = TestClient(client.app, cookies={"efd_session": str(stolen)})
    assert replay.get("/api/me").status_code == 401


def test_ac10_10_session_expires_after_30_idle_days(
    client: TestClient, db: Session, sender: MemorySender, clock: FixedClock
) -> None:
    sign_in(client, db, sender)
    clock.advance(timedelta(days=30))

    assert client.get("/api/me").status_code == 401


def test_ac10_10_use_extends_the_idle_window(
    client: TestClient, db: Session, sender: MemorySender, clock: FixedClock
) -> None:
    sign_in(client, db, sender)
    clock.advance(timedelta(days=29))
    renewed = client.get("/api/me")
    clock.advance(timedelta(days=29))

    assert "Max-Age=2592000" in renewed.headers["set-cookie"]
    assert client.get("/api/me").status_code == 200


def test_ac10_10_last_seen_is_written_at_most_once_an_hour(
    client: TestClient, db: Session, sender: MemorySender, clock: FixedClock
) -> None:
    sign_in(client, db, sender)
    signed_in_at = last_seen(db)

    clock.advance(timedelta(minutes=59))
    quiet = client.get("/api/me")
    assert last_seen(db) == signed_in_at
    assert "set-cookie" not in quiet.headers

    clock.advance(timedelta(minutes=1))
    client.get("/api/me")
    assert last_seen(db) == clock.now()


def test_sign_out_requires_a_session(client: TestClient) -> None:
    assert client.post("/api/auth/sign-out").status_code == 401
