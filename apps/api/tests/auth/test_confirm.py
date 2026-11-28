import threading
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from app.core.container import Container
from app.core.errors import ApiError
from app.modules.auth import service
from tests.support import EMAIL, ORIGIN, allowlist, last_token, request_link


def issue_link(client: TestClient, db: Session, sender: MemorySender) -> str:
    allowlist(db)
    request_link(client)
    return last_token(sender)


def confirm(client: TestClient, token: str) -> tuple[int, dict[str, object]]:
    response = client.post("/api/auth/confirm", json={"token": token})
    return response.status_code, response.json()


def test_ac10_1_link_works_once(client: TestClient, db: Session, sender: MemorySender) -> None:
    token = issue_link(client, db, sender)

    assert confirm(client, token)[0] == 200
    assert confirm(client, token) == (
        410,
        {"error": {"code": "link_invalid", "message": "link expired, used or unknown"}},
    )


def test_ac10_1_link_expires_after_15_minutes(
    client: TestClient, db: Session, sender: MemorySender, clock: FixedClock
) -> None:
    token = issue_link(client, db, sender)
    clock.advance(timedelta(minutes=15))

    assert confirm(client, token)[0] == 410


def test_ac10_1_link_still_works_just_before_expiry(
    client: TestClient, db: Session, sender: MemorySender, clock: FixedClock
) -> None:
    token = issue_link(client, db, sender)
    clock.advance(timedelta(minutes=14, seconds=59))

    assert confirm(client, token)[0] == 200


def test_ac10_1_concurrent_double_confirm_exactly_one_wins(
    client: TestClient, db: Session, sender: MemorySender, container: Container, clock: FixedClock
) -> None:
    token = issue_link(client, db, sender)
    barrier = threading.Barrier(2)
    outcomes: list[str] = []

    def attempt() -> None:
        with container.session_factory() as session:
            barrier.wait()
            try:
                service.confirm_sign_in(session, token, None, None, clock.now())
                outcomes.append("signed_in")
            except ApiError as error:
                outcomes.append(error.code.value)

    threads = [threading.Thread(target=attempt) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(outcomes) == ["link_invalid", "signed_in"]
    assert db.scalar(text("SELECT count(*) FROM sessions")) == 1


def test_a1_preview_never_consumes_token(client: TestClient, db: Session, sender: MemorySender) -> None:
    token = issue_link(client, db, sender)

    for _ in range(2):
        preview = client.post("/api/auth/confirm/preview", json={"token": token})
        assert (preview.status_code, preview.json()) == (200, {"email": EMAIL, "state": "valid"})
    assert "set-cookie" not in preview.headers
    assert confirm(client, token)[0] == 200


def test_a1_get_on_confirm_endpoint_does_not_sign_in(
    client: TestClient, db: Session, sender: MemorySender
) -> None:
    token = issue_link(client, db, sender)

    assert client.get("/api/auth/confirm", params={"t": token}).status_code == 405
    assert confirm(client, token)[0] == 200


def test_a3_preview_of_expired_token_returns_email_for_a_new_link(
    client: TestClient, db: Session, sender: MemorySender, clock: FixedClock
) -> None:
    token = issue_link(client, db, sender)
    clock.advance(timedelta(minutes=16))

    preview = client.post("/api/auth/confirm/preview", json={"token": token})

    assert preview.status_code == 410
    assert preview.json() == {
        "error": {"code": "link_invalid", "message": "link expired, used or unknown"},
        "email": EMAIL,
    }


def test_a3_preview_of_used_token_returns_email(
    client: TestClient, db: Session, sender: MemorySender
) -> None:
    token = issue_link(client, db, sender)
    confirm(client, token)

    preview = client.post("/api/auth/confirm/preview", json={"token": token})

    assert (preview.status_code, preview.json()["email"]) == (410, EMAIL)


def test_a3_preview_hides_email_after_24_hours_and_for_unknown_tokens(
    client: TestClient, db: Session, sender: MemorySender, clock: FixedClock
) -> None:
    token = issue_link(client, db, sender)
    clock.advance(timedelta(hours=24, seconds=1))

    for candidate in (token, "unknown-token"):
        preview = client.post("/api/auth/confirm/preview", json={"token": candidate})
        assert (preview.status_code, preview.json()["email"]) == (410, None)


def test_ac10_8_first_confirm_creates_user_with_consent_and_starts_onboarding(
    client: TestClient, db: Session, sender: MemorySender, clock: FixedClock
) -> None:
    token = issue_link(client, db, sender)

    assert confirm(client, token) == (200, {"next": "onboarding"})
    user = db.execute(
        text("SELECT consent_at, consent_version FROM users WHERE email = :e"), {"e": EMAIL}
    ).one()
    assert (user.consent_at, user.consent_version) == (clock.now(), "draft-0")


def test_ac10_8_link_request_does_not_create_a_user(
    client: TestClient, db: Session, sender: MemorySender
) -> None:
    issue_link(client, db, sender)

    assert db.scalar(text("SELECT count(*) FROM users")) == 0


def test_a2_session_starts_on_the_confirming_device(
    client: TestClient, other_client: TestClient, db: Session, sender: MemorySender
) -> None:
    token = issue_link(client, db, sender)

    confirm(other_client, token)

    assert other_client.get("/api/me").status_code == 200
    assert client.get("/api/me").status_code == 401


def test_confirm_never_reuses_a_presented_session_id(
    client: TestClient, db: Session, sender: MemorySender
) -> None:
    token = issue_link(client, db, sender)
    planted = {"efd_session": "attacker-chosen-value"}
    victim = TestClient(client.app, headers={"Origin": ORIGIN}, cookies=planted)

    response = victim.post("/api/auth/confirm", json={"token": token})

    assert response.cookies["efd_session"] != "attacker-chosen-value"
    assert TestClient(client.app, cookies=planted).get("/api/me").status_code == 401


def test_confirm_replaces_the_session_already_on_the_device(
    client: TestClient, db: Session, sender: MemorySender
) -> None:
    confirm(client, issue_link(client, db, sender))
    old = client.cookies.get("efd_session")
    request_link(client)

    confirm(client, last_token(sender))

    assert client.cookies.get("efd_session") != old
    assert db.scalar(text("SELECT count(*) FROM sessions")) == 1


def test_sign_in_token_cannot_confirm_a_deletion(
    client: TestClient, db: Session, sender: MemorySender
) -> None:
    token = issue_link(client, db, sender)

    assert client.post("/api/me/deletion/confirm", json={"token": token}).status_code == 410
    assert confirm(client, token)[0] == 200
