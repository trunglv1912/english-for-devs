from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from app.core.config import Settings
from app.core.container import Container
from tests.conftest import client_with
from tests.support import API_DIR, EMAIL, PRODUCTION, allowlist, last_token, production


@pytest.mark.parametrize(
    ("override", "problem"),
    [
        ({"session_cookie_secure": False}, "SESSION_COOKIE_SECURE must be true"),
        ({"app_origin": "http://app.example.com"}, "APP_ORIGIN must be https"),
        ({"web_dist": Path("out")}, "WEB_DIST must be empty"),
        ({"email_provider": "memory"}, "EMAIL_PROVIDER must be smtp"),
        ({"auth_hash_key": "short"}, "AUTH_HASH_KEY must be a secret"),
        ({"trust_proxy_secret": ""}, "TRUST_PROXY_SECRET must be a secret"),
        ({"trust_proxy_secret": "p" * 31}, "TRUST_PROXY_SECRET must be a secret"),
        ({"smtp_starttls": False}, "SMTP_STARTTLS must be true"),
    ],
)
@pytest.mark.parametrize("env", ["staging", "production"])
def test_startup_refuses_unsafe_config_outside_local_and_test(
    env: str, override: dict[str, Any], problem: str
) -> None:
    with pytest.raises(ValidationError, match=problem):
        production(app_env=env, **override)


def test_startup_refuses_the_local_hash_key_outside_local_and_test() -> None:
    with pytest.raises(ValidationError, match="AUTH_HASH_KEY"):
        Settings(
            _env_file=None, **{**PRODUCTION, "auth_hash_key": Settings.model_fields["auth_hash_key"].default}
        )


def test_startup_refuses_the_default_product_name_outside_local_and_test() -> None:
    implicit = {key: value for key, value in PRODUCTION.items() if key != "product_name"}

    with pytest.raises(ValidationError, match="PRODUCT_NAME must be set"):
        Settings(_env_file=None, **implicit)


@pytest.mark.parametrize("env", ["local", "test"])
def test_local_and_test_allow_relaxed_config(env: str) -> None:
    settings = Settings(_env_file=None, app_env=env, web_dist=Path("out"), email_provider="memory")

    assert settings.session_cookie_secure is False


def test_empty_env_values_fall_back_to_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WEB_DIST", "")
    monkeypatch.setenv("TRUST_PROXY_SECRET", "")

    settings = Settings(_env_file=None, app_env="test")

    assert (settings.web_dist, settings.trust_proxy_secret.get_secret_value()) == (None, "")


@pytest.mark.parametrize("credentials", [{"smtp_username": "mailer"}, {"smtp_password": "smtp-pass"}])
def test_smtp_username_and_password_come_together(credentials: dict[str, Any]) -> None:
    with pytest.raises(ValidationError, match="SMTP_USERNAME and SMTP_PASSWORD"):
        Settings(_env_file=None, app_env="test", **credentials)


SECRETS: dict[str, Any] = {
    "smtp_password": "smtp-pass-value",
    "auth_hash_key": "h" * 40,
    "trust_proxy_secret": "t" * 40,
}


def test_nfr05_secrets_never_show_in_settings_output() -> None:
    settings = Settings(_env_file=None, app_env="test", smtp_username="mailer", **SECRETS)

    assert not [secret for secret in SECRETS.values() if secret in f"{settings!r} {settings}"]


@pytest.mark.parametrize("problem", [{"session_cookie_secure": False}, {"smtp_username": ""}])
def test_nfr05_config_errors_never_print_secrets(problem: dict[str, Any]) -> None:
    with pytest.raises(ValidationError) as error:
        production(**{"smtp_username": "mailer", **SECRETS, **problem})

    assert not [secret for secret in SECRETS.values() if secret in str(error.value)]


def test_startup_fails_without_app_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APP_ENV", raising=False)

    with pytest.raises(ValidationError, match="app_env"):
        Settings(_env_file=None)


def test_env_example_is_a_working_local_config(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APP_ENV", raising=False)

    assert Settings(_env_file=API_DIR / ".env.example").app_env == "local"


def confirm_cookie(container: Container, settings: Settings, db: Session) -> str:
    sender = MemorySender()
    client = client_with(container, settings, FixedClock(), sender)
    allowlist(db)
    client.post("/api/auth/link", json={"email": EMAIL})
    response = client.post("/api/auth/confirm", json={"token": last_token(sender)})
    assert response.status_code == 200
    return response.headers["set-cookie"]


def test_ac10_10_cookie_flags_local(container: Container, settings: Settings, db: Session) -> None:
    cookie = confirm_cookie(container, settings, db)

    assert cookie.startswith("efd_session=")
    assert all(flag in cookie for flag in ("HttpOnly", "Max-Age=2592000", "Path=/", "SameSite=lax"))
    assert "Secure" not in cookie


def test_ac10_10_cookie_flags_production(container: Container, db: Session) -> None:
    cookie = confirm_cookie(container, production(), db)

    assert cookie.startswith("__Host-efd_session=")
    assert all(flag in cookie for flag in ("HttpOnly", "Secure", "Path=/", "SameSite=lax"))
    assert "Domain" not in cookie


def test_spec009_production_refuses_the_thread_job_queue() -> None:
    with pytest.raises(ValidationError, match="JOB_QUEUE must be sqs in production"):
        production(job_queue="thread")


def test_spec009_staging_may_run_jobs_in_process() -> None:
    assert production(app_env="staging", job_queue="thread").job_queue == "thread"


def test_spec009_sqs_needs_a_queue_url() -> None:
    with pytest.raises(ValidationError, match="JOBS_QUEUE_URL must be set"):
        Settings(_env_file=None, app_env="test", job_queue="sqs")
