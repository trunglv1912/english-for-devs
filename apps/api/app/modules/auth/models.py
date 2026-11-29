import uuid
from datetime import datetime
from typing import Literal, get_args

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, LargeBinary, String
from sqlalchemy.dialects.postgresql import CITEXT
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, CreatedAtMixin, IdMixin
from app.modules.meta import service as meta

Purpose = Literal["sign_in", "delete_account"]
PURPOSES: tuple[str, ...] = get_args(Purpose)


class Allowlist(CreatedAtMixin, Base):
    __tablename__ = "allowlist"

    email: Mapped[str] = mapped_column(CITEXT, primary_key=True)
    note: Mapped[str | None] = mapped_column(String(200))


class LoginToken(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "login_tokens"
    __table_args__ = (CheckConstraint(meta.sql_in("purpose", PURPOSES), name="purpose"),)

    token_hash: Mapped[bytes] = mapped_column(LargeBinary, unique=True)
    email: Mapped[str] = mapped_column(CITEXT)
    purpose: Mapped[str] = mapped_column(String(16))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    request_ip_hash: Mapped[bytes | None] = mapped_column(LargeBinary)


class AuthAttempt(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "auth_attempts"
    __table_args__ = (Index(None, "email_hash", "created_at"), Index(None, "ip_hash", "created_at"))

    email_hash: Mapped[bytes | None] = mapped_column(LargeBinary)
    ip_hash: Mapped[bytes] = mapped_column(LargeBinary)


class AuthSession(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "sessions"

    token_hash: Mapped[bytes] = mapped_column(LargeBinary, unique=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    user_agent: Mapped[str | None] = mapped_column(String(200))
