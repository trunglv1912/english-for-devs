import base64
import hashlib
import hmac
import ipaddress
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import Request, Response

from app.core.config import Settings

SESSION_IDLE = timedelta(days=30)
LINK_VERSION = "v1"


def new_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def keyed_hash(key: str, value: str) -> bytes:
    return hmac.new(key.encode(), value.encode(), hashlib.sha256).digest()


def _link_mac(key: str, purpose: str, body: str) -> str:
    digest = hmac.new(key.encode(), f"{purpose}.{body}".encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


def sign_link(key: str, user_id: uuid.UUID, purpose: str, expires: datetime) -> str:
    body = f"{LINK_VERSION}.{user_id}.{int(expires.timestamp())}"
    return f"{body}.{_link_mac(key, purpose, body)}"


def verify_link(key: str, token: str, purpose: str, now: datetime) -> uuid.UUID | None:
    parts = token.split(".")
    if not key or len(parts) != 4 or parts[0] != LINK_VERSION:
        return None
    body = ".".join(parts[:3])
    if not hmac.compare_digest(parts[3].encode(), _link_mac(key, purpose, body).encode()):
        return None
    try:
        user_id, expires = uuid.UUID(parts[1]), datetime.fromtimestamp(int(parts[2]), UTC)
    except (ValueError, OverflowError, OSError):
        return None
    return user_id if expires > now else None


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
