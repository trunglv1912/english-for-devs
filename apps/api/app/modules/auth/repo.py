import uuid
from datetime import datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.db import affected
from app.modules.auth.models import Allowlist, AuthAttempt, AuthSession, LoginToken


def add_attempt(db: Session, email_hash: bytes, ip_hash: bytes, now: datetime) -> None:
    db.add(AuthAttempt(email_hash=email_hash, ip_hash=ip_hash, created_at=now))
    db.flush()


def count_attempts_by_email(db: Session, email_hash: bytes, since: datetime) -> int:
    query = select(func.count()).where(AuthAttempt.email_hash == email_hash, AuthAttempt.created_at > since)
    return db.scalars(query).one()


def count_attempts_by_ip(db: Session, ip_hash: bytes, since: datetime) -> int:
    query = select(func.count()).where(AuthAttempt.ip_hash == ip_hash, AuthAttempt.created_at > since)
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


def delete_old_tokens(db: Session, before: datetime) -> int:
    return affected(db, delete(LoginToken).where(LoginToken.created_at < before))


def delete_old_attempts(db: Session, before: datetime) -> int:
    return affected(db, delete(AuthAttempt).where(AuthAttempt.created_at < before))


def delete_expired_sessions(db: Session, now: datetime) -> int:
    return affected(db, delete(AuthSession).where(AuthSession.expires_at <= now))
