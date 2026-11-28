import hashlib
import hmac
import ipaddress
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


def _from_edge(request: Request, trust_proxy_secret: str) -> bool:
    presented = request.headers.get("x-origin-auth", "").encode("latin-1")
    return bool(trust_proxy_secret) and hmac.compare_digest(presented, trust_proxy_secret.encode())


def client_ip(request: Request, trust_proxy_secret: str) -> str:
    socket_ip = request.client.host if request.client else ""
    values = request.headers.getlist("x-client-ip")
    if len(values) != 1 or not _from_edge(request, trust_proxy_secret):
        return socket_ip
    try:
        return str(ipaddress.ip_address(values[0].strip()))
    except ValueError:
        return socket_ip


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
