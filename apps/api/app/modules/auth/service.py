import uuid
from collections.abc import Callable, Collection
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Annotated, Literal

from fastapi import Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.deps import ClockDep, DbDep, SettingsDep
from app.core.errors import ApiError, ErrorCode
from app.core.security import (
    SESSION_IDLE,
    hash_token,
    keyed_hash,
    new_token,
    session_cookie_name,
    set_session_cookie,
)
from app.modules.account import service as account
from app.modules.auth import repo
from app.modules.auth.models import AuthAttempt, Purpose
from app.modules.auth.schemas import DeletionScheduledOut, PreviewOut
from app.modules.emails import service as emails

LINK_LIFETIME = timedelta(minutes=15)
PREVIEW_WINDOW = timedelta(hours=24)
RATE_WINDOW = timedelta(hours=1)
RATE_LIMIT = 5
TOUCH_EVERY = timedelta(hours=1)
RETENTION = timedelta(hours=24)


@dataclass(frozen=True)
class Principal:
    user_id: uuid.UUID
    session_id: uuid.UUID


@dataclass(frozen=True)
class SignIn:
    session_token: str
    next: Literal["onboarding", "today"]


@dataclass(frozen=True)
class SessionInfo:
    id: uuid.UUID
    created_at: datetime
    last_seen_at: datetime
    expires_at: datetime
    user_agent: str | None


def link_invalid(**extra: object) -> ApiError:
    return ApiError(410, ErrorCode.LINK_INVALID, "link expired, used or unknown", extra)


def is_limited(db: Session, email_hash: bytes, ip_hash: bytes, now: datetime) -> bool:
    since = now - RATE_WINDOW
    return any(
        repo.count_attempts(db, column, value, since) >= RATE_LIMIT
        for column, value in ((AuthAttempt.email_hash, email_hash), (AuthAttempt.ip_hash, ip_hash))
    )


def by_address[T](
    db: Session,
    hash_key: str,
    ip: str,
    now: datetime,
    action: Callable[[], T],
    refused: Callable[[], ApiError],
) -> T:
    ip_hash = keyed_hash(hash_key, ip)
    repo.lock_address(db, ip_hash)
    since = now - RATE_WINDOW
    if repo.count_attempts(db, AuthAttempt.ip_hash, ip_hash, since, address_only=True) >= RATE_LIMIT:
        db.rollback()
        raise refused()
    try:
        return action()
    except ApiError as error:
        if error.code != refused().code:
            raise
        repo.add_attempt(db, None, ip_hash, now)
        db.commit()
        raise


def _issue_link(db: Session, email: str, purpose: Purpose, ip_hash: bytes | None, now: datetime) -> str:
    token = new_token()
    repo.add_token(db, hash_token(token), email, purpose, ip_hash, now, now + LINK_LIFETIME)
    return token


def request_link(db: Session, hash_key: str, origin: str, email: str, ip: str, now: datetime) -> None:
    email_hash, ip_hash = keyed_hash(hash_key, email), keyed_hash(hash_key, ip)
    repo.lock_attempts(db, email_hash, ip_hash)
    if is_limited(db, email_hash, ip_hash, now):
        db.rollback()
        return
    repo.add_attempt(db, email_hash, ip_hash, now)
    if account.find_user(db, email) is None and not repo.is_allowlisted(db, email):
        emails.queue(db, "email.waitlist", email, {}, now)
    else:
        token = _issue_link(db, email, "sign_in", ip_hash, now)
        emails.queue(db, "email.signIn", email, {"link": f"{origin}/auth/confirm/?t={token}"}, now)
    db.commit()


def preview_link(db: Session, token: str, purpose: Purpose, now: datetime) -> PreviewOut:
    row = repo.find_token(db, hash_token(token), purpose)
    if row and row.used_at is None and row.expires_at > now:
        return PreviewOut(email=row.email)
    raise link_invalid(email=row.email if row and row.created_at > now - PREVIEW_WINDOW else None)


def _start_session(db: Session, user_id: uuid.UUID, user_agent: str | None, now: datetime) -> str:
    token = new_token()
    repo.add_session(
        db, hash_token(token), user_id, (user_agent or "")[:200] or None, now, now + SESSION_IDLE
    )
    return token


def confirm_sign_in(
    db: Session, token: str, user_agent: str | None, presented: str | None, now: datetime
) -> SignIn:
    email = repo.consume_token(db, hash_token(token), "sign_in", now)
    if email is None:
        raise link_invalid()
    user = account.get_or_create_user(db, email, now)
    if presented:
        repo.delete_sessions_by_hash(db, hash_token(presented))
    session_token = _start_session(db, user.id, user_agent, now)
    db.commit()
    return SignIn(session_token=session_token, next="today" if user.onboarded else "onboarding")


def authenticate(db: Session, token: str, now: datetime) -> tuple[Principal, bool] | None:
    session = repo.find_live_session(db, hash_token(token), now)
    if session is None:
        return None
    renewed = now - session.last_seen_at >= TOUCH_EVERY
    if renewed:
        session.last_seen_at = now
        session.expires_at = now + SESSION_IDLE
        db.commit()
    return Principal(user_id=session.user_id, session_id=session.id), renewed


def current_principal(
    request: Request, response: Response, db: DbDep, settings: SettingsDep, clock: ClockDep
) -> Principal:
    token = request.cookies.get(session_cookie_name(settings))
    result = authenticate(db, token, clock.now()) if token else None
    if token is None or result is None:
        raise ApiError(401, ErrorCode.NOT_AUTHENTICATED, "sign in required")
    principal, renewed = result
    if renewed:
        set_session_cookie(response, settings, token)
    request.state.user_id = principal.user_id
    return principal


CurrentPrincipal = Annotated[Principal, Depends(current_principal)]


def onboarded_principal(principal: CurrentPrincipal, db: DbDep) -> Principal:
    if not account.identity(db, principal.user_id).onboarded:
        raise ApiError(403, ErrorCode.ONBOARDING_REQUIRED, "finish onboarding first")
    return principal


OnboardedPrincipal = Annotated[Principal, Depends(onboarded_principal)]


def sign_out(db: Session, principal: Principal) -> None:
    repo.delete_session(db, principal.user_id, principal.session_id)
    db.commit()


def sign_out_everywhere(db: Session, user_id: uuid.UUID) -> None:
    repo.delete_user_sessions(db, user_id)
    db.commit()


def list_sessions(db: Session, user_id: uuid.UUID) -> list[SessionInfo]:
    return [
        SessionInfo(
            id=row.id,
            created_at=row.created_at,
            last_seen_at=row.last_seen_at,
            expires_at=row.expires_at,
            user_agent=row.user_agent,
        )
        for row in repo.list_sessions(db, user_id)
    ]


def request_deletion(db: Session, origin: str, user_id: uuid.UUID, now: datetime) -> None:
    email = account.user_email(db, user_id)
    token = _issue_link(db, email, "delete_account", None, now)
    emails.queue(db, "email.deleteConfirm", email, {"link": f"{origin}/account/delete/?t={token}"}, now)
    db.commit()


def confirm_deletion(db: Session, token: str, now: datetime) -> DeletionScheduledOut:
    email = repo.consume_token(db, hash_token(token), "delete_account", now)
    user = account.find_user(db, email) if email else None
    if user is None:
        db.rollback()
        raise link_invalid()
    state = account.schedule_deletion(db, user.id, now)
    repo.delete_user_sessions(db, user.id)
    db.commit()
    return DeletionScheduledOut(requested_at=state.requested_at, due_at=state.due_at)


def allow(db: Session, email: str, now: datetime) -> None:
    repo.upsert_allowlist(db, email, now)
    db.commit()


def forget(db: Session, emails: Collection[str]) -> int:
    return repo.delete_tokens_for(db, emails)


def cleanup(db: Session, now: datetime) -> dict[str, int]:
    return {
        "tokens_deleted": repo.delete_old_tokens(db, now - RETENTION),
        "attempts_deleted": repo.delete_old_attempts(db, now - RETENTION),
        "sessions_deleted": repo.delete_expired_sessions(db, now),
    }
