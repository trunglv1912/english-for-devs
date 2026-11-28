import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.support import EMAIL, ORIGIN

CSRF_BODY = {"error": {"code": "csrf_rejected", "message": "cross-site request rejected"}}


@pytest.mark.parametrize(
    "headers",
    [
        {"Sec-Fetch-Site": "cross-site", "Origin": ORIGIN},
        {"Sec-Fetch-Site": "same-site"},
        {"Sec-Fetch-Site": "none"},
        {"Origin": "https://evil.example.com"},
        {"Origin": "null"},
        {},
    ],
    ids=["cross-site", "same-site", "none", "wrong-origin", "null-origin", "missing-both"],
)
def test_nfr08_unsafe_request_without_same_origin_proof_is_rejected(
    app: FastAPI, headers: dict[str, str]
) -> None:
    response = TestClient(app).post("/api/auth/link", json={"email": EMAIL}, headers=headers)

    assert (response.status_code, response.json()) == (403, CSRF_BODY)


@pytest.mark.parametrize(
    "headers",
    [
        {"Sec-Fetch-Site": "same-origin"},
        {"Origin": ORIGIN},
        {"Sec-Fetch-Site": "same-origin", "Origin": ORIGIN},
    ],
    ids=["fetch-metadata", "origin", "both"],
)
def test_nfr08_same_origin_request_is_accepted(app: FastAPI, headers: dict[str, str]) -> None:
    response = TestClient(app).post("/api/auth/link", json={"email": EMAIL}, headers=headers)

    assert response.status_code == 202


@pytest.mark.parametrize("method", ["PATCH", "DELETE", "PUT"])
def test_nfr08_every_unsafe_method_is_checked(app: FastAPI, method: str) -> None:
    response = TestClient(app).request(method, "/api/me/settings", headers={"Sec-Fetch-Site": "cross-site"})

    assert response.status_code == 403


def test_nfr08_safe_methods_need_no_origin(app: FastAPI) -> None:
    assert TestClient(app).get("/api/meta/options").status_code == 200
