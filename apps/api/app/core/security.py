import hashlib
import hmac
import secrets
from datetime import timedelta

from fastapi import Request, Response

from app.core.config import Settings

SESSION_IDLE = timedelta(days=30)


def new_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def keyed_hash(key: str, value: str) -> bytes:
    return hmac.new(key.encode(), value.encode(), hashlib.sha256).digest()


def normalize_email(raw: str) -> str:
    return raw.strip().lower()


def client_ip(request: Request, trust_proxy_secret: str) -> str:
    presented = request.headers.get("x-origin-auth", "")
    forwarded = request.headers.get("x-forwarded-for", "")
    if trust_proxy_secret and forwarded and hmac.compare_digest(presented, trust_proxy_secret):
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else ""


def session_cookie_name(settings: Settings) -> str:
    return "__Host-efd_session" if settings.session_cookie_secure else "efd_session"


def set_session_cookie(response: Response, settings: Settings, token: str) -> None:
    response.set_cookie(
        session_cookie_name(settings),
        token,
        max_age=int(SESSION_IDLE.total_seconds()),
        path="/",
        secure=settings.session_cookie_secure,
        httponly=True,
        samesite="lax",
    )


def clear_session_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        session_cookie_name(settings),
        path="/",
        secure=settings.session_cookie_secure,
        httponly=True,
        samesite="lax",
    )
