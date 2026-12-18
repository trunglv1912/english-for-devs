import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any, cast

from sqlalchemy import (
    Connection,
    CursorResult,
    DateTime,
    Engine,
    Executable,
    MetaData,
    create_engine,
    event,
    func,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class IdMixin:
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))


class CreatedAtMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


@dataclass(frozen=True)
class Timeouts:
    statement_ms: int
    lock_ms: int
    connect_s: int


SET_TIMEOUTS = "SELECT set_config('statement_timeout', %s, true), set_config('lock_timeout', %s, true)"


def make_engine(url: str, timeouts: Timeouts, max_overflow: int) -> Engine:
    engine = create_engine(
        url,
        pool_size=1,
        max_overflow=max_overflow,
        pool_pre_ping=True,
        connect_args={"prepare_threshold": None, "connect_timeout": timeouts.connect_s},
    )
    limits = (f"{timeouts.statement_ms}ms", f"{timeouts.lock_ms}ms")

    # WHY: SET LOCAL per transaction; a session SET would leak to other clients of the transaction pooler.
    @event.listens_for(engine, "begin")
    def set_timeouts(connection: Connection) -> None:
        connection.exec_driver_sql(SET_TIMEOUTS, limits)

    return engine


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(engine, expire_on_commit=False)


def affected(db: Session, statement: Executable) -> int:
    return cast(CursorResult[Any], db.execute(statement)).rowcount
