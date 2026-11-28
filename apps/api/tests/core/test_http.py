import logging
from pathlib import Path

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from app.core.container import Container
from app.core.security import client_ip
from tests.conftest import client_with
from tests.support import EMAIL, allowlist, last_token, production, request_link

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


def test_nfr05_nfr08_unhandled_error_keeps_headers_and_logs_only_the_type(
    app: FastAPI, caplog: pytest.LogCaptureFixture
) -> None:
    @app.get("/api/test-boom/{item}")
    def boom(item: str) -> None:
        raise RuntimeError(f"failed for {EMAIL}")

    caplog.set_level(logging.INFO)

    response = TestClient(app, raise_server_exceptions=False).get("/api/test-boom/x")

    assert (response.status_code, response.json()["error"]["code"]) == (500, "internal_error")
    assert BASE_HEADERS.items() <= dict(response.headers).items()
    assert response.headers["cache-control"] == "no-store"
    assert "route=/api/test-boom/{item} status=500" in caplog.text
    assert "error=RuntimeError" in caplog.text
    assert EMAIL not in caplog.text


def test_unknown_api_path_is_a_json_404(client: TestClient) -> None:
    response = client.get("/api/nope")

    assert (response.status_code, response.json()["error"]["code"]) == (404, "not_found")


def test_wrong_method_uses_the_error_shape(client: TestClient) -> None:
    response = client.put("/api/health")

    assert (response.status_code, response.json()["error"]["code"]) == (405, "method_not_allowed")


def test_api_docs_are_served_under_api_in_test(client: TestClient) -> None:
    assert client.get("/api/docs").status_code == 200
    assert client.get("/api/openapi.json").json()["info"]["title"]
    assert [client.get(path).status_code for path in ("/docs", "/redoc", "/openapi.json", "/api/redoc")] == [
        404
    ] * 4


def test_nfr08_api_docs_are_off_in_production(container: Container) -> None:
    client = client_with(container, production(), FixedClock(), MemorySender(), base_url="https://testserver")

    assert [client.get(path).status_code for path in ("/api/docs", "/api/openapi.json", "/docs")] == [404] * 3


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
    return client_with(container, settings, FixedClock(), MemorySender())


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


EDGE_SECRET = "edge-secret"
Headers = list[tuple[str, str | bytes]]


@pytest.fixture
def ip_client(app: FastAPI) -> TestClient:
    @app.get("/api/test-ip")
    def echo(request: Request) -> dict[str, str]:
        return {"ip": client_ip(request, EDGE_SECRET), "untrusted": client_ip(request, "")}

    return TestClient(app)


@pytest.mark.parametrize(
    ("headers", "ip"),
    [
        ([("X-Client-IP", "203.0.113.9")], "testclient"),
        ([("X-Client-IP", "203.0.113.9"), ("X-Origin-Auth", "guess")], "testclient"),
        ([("X-Client-IP", "203.0.113.9"), ("X-Origin-Auth", "édge".encode())], "testclient"),
        ([("X-Client-IP", "203.0.113.9"), ("X-Origin-Auth", EDGE_SECRET)], "203.0.113.9"),
        ([("X-Client-IP", "2001:db8::1"), ("X-Origin-Auth", EDGE_SECRET)], "2001:db8::1"),
        ([("X-Forwarded-For", "203.0.113.9"), ("X-Origin-Auth", EDGE_SECRET)], "testclient"),
        ([("X-Client-IP", "203.0.113.9, 10.0.0.1"), ("X-Origin-Auth", EDGE_SECRET)], "testclient"),
        ([("X-Client-IP", "not-an-ip"), ("X-Origin-Auth", EDGE_SECRET)], "testclient"),
        (
            [("X-Client-IP", "203.0.113.9"), ("X-Client-IP", "10.0.0.1"), ("X-Origin-Auth", EDGE_SECRET)],
            "testclient",
        ),
    ],
    ids=[
        "no-proof",
        "wrong-proof",
        "non-ascii-proof",
        "edge-ipv4",
        "edge-ipv6",
        "forwarded-for-ignored",
        "list-value",
        "malformed",
        "repeated",
    ],
)
def test_a4_client_ip_trusts_the_edge_header_only_with_the_proxy_secret(
    ip_client: TestClient, headers: Headers, ip: str
) -> None:
    raw = [(name.encode(), value if isinstance(value, bytes) else value.encode()) for name, value in headers]

    response = ip_client.get("/api/test-ip", headers=raw)

    assert response.json() == {"ip": ip, "untrusted": "testclient"}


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
