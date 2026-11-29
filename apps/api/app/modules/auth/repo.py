import uuid
from collections.abc import Collection
from datetime import datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import InstrumentedAttribute, Session

from app.core.db import affected
from app.modules.auth.models import Allowlist, AuthAttempt, AuthSession, LoginToken

EMAIL_LOCK_SPACE, IP_LOCK_SPACE = 1, 2


def lock_attempts(db: Session, email_hash: bytes, ip_hash: bytes) -> None:
    for space, value in ((EMAIL_LOCK_SPACE, email_hash), (IP_LOCK_SPACE, ip_hash)):
        db.execute(select(func.pg_advisory_xact_lock(space, int.from_bytes(value[:4], signed=True))))


def lock_address(db: Session, ip_hash: bytes) -> None:
    db.execute(select(func.pg_advisory_xact_lock(IP_LOCK_SPACE, int.from_bytes(ip_hash[:4], signed=True))))


def add_attempt(db: Session, email_hash: bytes | None, ip_hash: bytes, now: datetime) -> None:
    db.add(AuthAttempt(email_hash=email_hash, ip_hash=ip_hash, created_at=now))
    db.flush()


def count_attempts(
    db: Session,
    column: InstrumentedAttribute[bytes] | InstrumentedAttribute[bytes | None],
    value: bytes,
    since: datetime,
    *,
    address_only: bool = False,
) -> int:
    kind = AuthAttempt.email_hash.is_(None) if address_only else AuthAttempt.email_hash.is_not(None)
    query = select(func.count()).where(column == value, AuthAttempt.created_at > since, kind)
    return db.scalars(query).one()


def is_allowlisted(db: Session, email: str) -> bool:
    return db.get(Allowlist, email) is not None


def upsert_allowlist(db: Session, email: str, now: datetime) -> None:
    db.execute(insert(Allowlist).values(email=email, created_at=now).on_conflict_do_nothing())


def add_token(
    db: Session,
    token_hash: bytes,
    email: str,
    purpose: str,
    ip_hash: bytes | None,
    now: datetime,
    expires_at: datetime,
) -> None:
    token = LoginToken(
        token_hash=token_hash,
        email=email,
        purpose=purpose,
        request_ip_hash=ip_hash,
        created_at=now,
        expires_at=expires_at,
    )
    db.add(token)
    db.flush()


def find_token(db: Session, token_hash: bytes, purpose: str) -> LoginToken | None:
    return db.scalar(
        select(LoginToken).where(LoginToken.token_hash == token_hash, LoginToken.purpose == purpose)
    )


def consume_token(db: Session, token_hash: bytes, purpose: str, now: datetime) -> str | None:
    query = (
        update(LoginToken)
        .where(
            LoginToken.token_hash == token_hash,
            LoginToken.purpose == purpose,
            LoginToken.used_at.is_(None),
            LoginToken.expires_at > now,
        )
        .values(used_at=now)
        .returning(LoginToken.email)
    )
    return db.scalar(query)


def add_session(
    db: Session,
    token_hash: bytes,
    user_id: uuid.UUID,
    user_agent: str | None,
    now: datetime,
    expires_at: datetime,
) -> None:
    session = AuthSession(
        token_hash=token_hash,
        user_id=user_id,
        user_agent=user_agent,
        created_at=now,
        last_seen_at=now,
        expires_at=expires_at,
    )
    db.add(session)
    db.flush()


def find_live_session(db: Session, token_hash: bytes, now: datetime) -> AuthSession | None:
    query = select(AuthSession).where(AuthSession.token_hash == token_hash, AuthSession.expires_at > now)
    return db.scalar(query)


def delete_session(db: Session, user_id: uuid.UUID, session_id: uuid.UUID) -> None:
    db.execute(delete(AuthSession).where(AuthSession.user_id == user_id, AuthSession.id == session_id))


def delete_sessions_by_hash(db: Session, token_hash: bytes) -> None:
    db.execute(delete(AuthSession).where(AuthSession.token_hash == token_hash))


def delete_user_sessions(db: Session, user_id: uuid.UUID) -> int:
    return affected(db, delete(AuthSession).where(AuthSession.user_id == user_id))


def list_sessions(db: Session, user_id: uuid.UUID) -> list[AuthSession]:
    query = select(AuthSession).where(AuthSession.user_id == user_id).order_by(AuthSession.created_at)
    return list(db.scalars(query))


def delete_tokens_for(db: Session, emails: Collection[str]) -> int:
    return affected(db, delete(LoginToken).where(LoginToken.email.in_(emails)))


def delete_old_tokens(db: Session, before: datetime) -> int:
    return affected(db, delete(LoginToken).where(LoginToken.created_at < before))


def delete_old_attempts(db: Session, before: datetime) -> int:
    return affected(db, delete(AuthAttempt).where(AuthAttempt.created_at < before))


def delete_expired_sessions(db: Session, now: datetime) -> int:
    return affected(db, delete(AuthSession).where(AuthSession.expires_at <= now))
