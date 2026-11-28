import dataclasses
import logging
from pathlib import Path

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from app.core.container import Container
from app.core.security import client_ip
from tests.conftest import make_app
from tests.support import EMAIL, ORIGIN, allowlist, last_token, request_link

BASE_HEADERS = {
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "x-frame-options": "DENY",
}


def test_nfr08_security_headers_on_api_responses(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.json() == {"status": "ok"}
    assert BASE_HEADERS.items() <= dict(response.headers).items()
    assert response.headers["cache-control"] == "no-store"


def test_unknown_api_path_is_a_json_404(client: TestClient) -> None:
    response = client.get("/api/nope")

    assert (response.status_code, response.json()["error"]["code"]) == (404, "not_found")


def test_wrong_method_uses_the_error_shape(client: TestClient) -> None:
    response = client.put("/api/health")

    assert (response.status_code, response.json()["error"]["code"]) == (405, "method_not_allowed")


@pytest.fixture
def web_dist(tmp_path: Path) -> Path:
    (tmp_path / "signin").mkdir()
    (tmp_path / "index.html").write_text("<!doctype html><title>home</title>")
    (tmp_path / "signin" / "index.html").write_text("<!doctype html><title>signin</title>")
    (tmp_path / "404.html").write_text("<!doctype html><title>missing</title>")
    return tmp_path


@pytest.fixture
def web_client(container: Container, web_dist: Path) -> TestClient:
    settings = container.settings.model_copy(update={"web_dist": web_dist})
    app = make_app(dataclasses.replace(container, settings=settings), FixedClock(), MemorySender())
    return TestClient(app, headers={"Origin": ORIGIN})


def test_adr015_d2_export_serves_trailing_slash_routes_with_csp(web_client: TestClient) -> None:
    response = web_client.get("/signin/")

    assert (response.status_code, "signin" in response.text) == (200, True)
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    assert BASE_HEADERS.items() <= dict(response.headers).items()


def test_adr015_d2_export_falls_back_to_404_page(web_client: TestClient) -> None:
    response = web_client.get("/nowhere/")

    assert (response.status_code, "missing" in response.text) == (404, True)


def test_adr015_d2_unknown_api_path_stays_json_with_export(web_client: TestClient) -> None:
    response = web_client.get("/api/nope")

    assert (response.status_code, response.json()["error"]["code"]) == (404, "not_found")
    assert web_client.get("/api/health").json() == {"status": "ok"}


def test_client_ip_trusts_forwarded_for_only_with_the_proxy_secret(app: FastAPI) -> None:
    @app.get("/api/test-ip")
    def echo(request: Request) -> dict[str, str]:
        return {"ip": client_ip(request, "edge-secret")}

    client = TestClient(app)
    forwarded = {"X-Forwarded-For": "203.0.113.9, 10.0.0.1"}

    assert client.get("/api/test-ip", headers=forwarded).json() == {"ip": "testclient"}
    wrong = {**forwarded, "X-Origin-Auth": "guess"}
    assert client.get("/api/test-ip", headers=wrong).json() == {"ip": "testclient"}
    right = {**forwarded, "X-Origin-Auth": "edge-secret"}
    assert client.get("/api/test-ip", headers=right).json() == {"ip": "203.0.113.9"}


def test_nfr05_logs_never_contain_email_or_token(
    client: TestClient, db: Session, sender: MemorySender, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    allowlist(db)
    request_link(client)
    token = last_token(sender)
    client.post("/api/auth/confirm/preview", json={"token": token})
    client.post("/api/auth/confirm", json={"token": token})
    session = str(client.cookies.get("efd_session"))
    client.get("/api/me")

    assert "route=/api/auth/link status=202" in caplog.text
    for secret in (EMAIL, token, session, EMAIL.split("@")[0]):
        assert secret not in caplog.text
