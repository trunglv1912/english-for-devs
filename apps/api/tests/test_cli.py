import json
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import cli
from app.adapters.memory.fakes import FixedClock
from app.modules.auth import repo as auth_repo
from app.modules.auth import service as auth
from app.modules.emails import service as emails
from app.modules.study import service as study
from tests.support import API_DIR, EMAIL, TEST_DATABASE_URL


@pytest.fixture
def cli_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_URL", TEST_DATABASE_URL)
    monkeypatch.setenv("EMAIL_PROVIDER", "memory")


def run(capsys: pytest.CaptureFixture[str], *argv: str) -> Any:
    cli.main(list(argv))
    return json.loads(capsys.readouterr().out)


@pytest.mark.usefixtures("cli_env")
def test_cli_allowlist_add_normalises_and_is_idempotent(
    capsys: pytest.CaptureFixture[str], db: Session
) -> None:
    for _ in range(2):
        assert run(capsys, "allowlist", "add", "  Minh.Tran@Example.com ") == {"allowlisted": 1}

    assert db.scalars(text("SELECT email FROM allowlist")).all() == [EMAIL]


@pytest.mark.usefixtures("cli_env")
def test_cli_seed_loads_the_pack(capsys: pytest.CaptureFixture[str]) -> None:
    result = run(capsys, "seed")

    assert result == {"levels": 5, "placement_items": 15, "practice_items": 79, "units": 52, "words": 96}


@pytest.mark.usefixtures("cli_env")
def test_cli_seed_reads_the_pack_from_content_dir(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("CONTENT_DIR", str(tmp_path))

    with pytest.raises(FileNotFoundError, match=str(tmp_path)):
        run(capsys, "seed")


@pytest.mark.usefixtures("cli_env")
def test_cli_purge_drain_and_cleanup_run(capsys: pytest.CaptureFixture[str]) -> None:
    assert run(capsys, "purge") == {"outbox_sent": 0, "purged": 0, "reminded": 0}
    assert run(capsys, "drain-outbox") == {"sent": 0}
    assert set(run(capsys, "cleanup")) == {
        "attempts_deleted",
        "outbox_deleted",
        "outbox_scrubbed",
        "sessions_deleted",
        "tokens_deleted",
    }


@pytest.mark.usefixtures("cli_env")
def test_br35_cli_remind_prints_one_json_line(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("REMINDER_LINK_KEY", "cli-test-reminder-link-key-not-secret")

    assert run(capsys, "remind") == {"failed": 0, "outbox_sent": 0, "reminded": 0, "skipped": 0}


@pytest.mark.usefixtures("cli_env")
def test_br35_cli_remind_exits_non_zero_when_a_learner_failed(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("REMINDER_LINK_KEY", "cli-test-reminder-link-key-not-secret")
    monkeypatch.setattr(study, "remind", lambda *_: study.Reminded(reminded=1, skipped=1, failed=1))

    with pytest.raises(SystemExit) as stopped:
        cli.main(["remind"])

    assert stopped.value.code == 1
    assert json.loads(capsys.readouterr().out) == {"failed": 1, "outbox_sent": 0, "reminded": 1, "skipped": 1}


@pytest.mark.usefixtures("cli_env")
def test_br35_cli_remind_refuses_to_run_without_a_link_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REMINDER_LINK_KEY", "")

    with pytest.raises(SystemExit) as stopped:
        cli.main(["remind"])

    assert stopped.value.code == "REMINDER_LINK_KEY is not set; reminders are off"


@pytest.mark.usefixtures("cli_env")
def test_adr008_committed_openapi_matches_the_app(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    out = tmp_path / "openapi.json"
    run(capsys, "export-openapi", "--out", str(out))

    assert out.read_text() == (API_DIR / "openapi.json").read_text()


def test_openapi_caps_every_request_email_at_254_characters() -> None:
    schemas = json.loads((API_DIR / "openapi.json").read_text())["components"]["schemas"]

    def max_length(model: str) -> object:
        field = schemas[model]["properties"]["email"]
        return next(
            (part.get("maxLength") for part in [field, *field.get("anyOf", [])] if "maxLength" in part), None
        )

    assert {
        model: max_length(model) for model in ("LinkRequest", "TeacherIn", "TeacherUpdate")
    } == dict.fromkeys(("LinkRequest", "TeacherIn", "TeacherUpdate"), 254)


def test_openapi_gives_every_operation_an_id_and_the_error_model() -> None:
    schema = json.loads((API_DIR / "openapi.json").read_text())
    operations = [op for path in schema["paths"].values() for op in path.values()]

    assert all(op.get("operationId") for op in operations)
    assert "HTTPValidationError" not in schema["components"]["schemas"]
    assert "ErrorResponse" in schema["components"]["schemas"]


def test_cleanup_removes_only_expired_rows(db: Session, clock: FixedClock) -> None:
    old = clock.now() - timedelta(hours=25)
    auth_repo.add_attempt(db, b"e" * 32, b"i" * 32, old)
    auth_repo.add_attempt(db, b"e" * 32, b"i" * 32, clock.now())
    auth_repo.add_token(db, b"a" * 32, EMAIL, "sign_in", None, old, old + timedelta(minutes=15))
    auth_repo.add_token(
        db, b"b" * 32, EMAIL, "sign_in", None, clock.now(), clock.now() + timedelta(minutes=15)
    )
    emails.queue(db, "email.waitlist", EMAIL, {}, clock.now() - timedelta(days=8))
    db.execute(text("UPDATE email_outbox SET status = 'sent', sent_at = created_at, payload = NULL"))
    for age in (8, 1):
        emails.queue(db, "email.signIn", EMAIL, {}, clock.now() - timedelta(days=age))
    db.execute(text("UPDATE email_outbox SET status = 'failed', payload = NULL WHERE status = 'pending'"))
    db.commit()

    result = {**auth.cleanup(db, clock.now()), **emails.cleanup(db, clock.now())}
    db.commit()

    assert result == {
        "attempts_deleted": 1,
        "tokens_deleted": 1,
        "sessions_deleted": 0,
        "outbox_scrubbed": 0,
        "outbox_deleted": 2,
    }
    assert db.scalar(text("SELECT count(*) FROM login_tokens")) == 1
    assert db.scalar(text("SELECT count(*) FROM email_outbox")) == 1
