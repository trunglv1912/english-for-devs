import uuid
from collections.abc import Collection
from datetime import datetime
from typing import Any

from sqlalchemy import Float, and_, cast, delete, func, or_, select
from sqlalchemy.dialects.postgresql import aggregate_order_by, distinct_on, insert
from sqlalchemy.orm import Session

from app.modules.practice.models import PracticeAttempt, PracticeRun

ACTIVE = "active"
START_LOCK_SPACE = 4


def lock_learner(db: Session, user_id: uuid.UUID) -> None:
    key = int.from_bytes(user_id.bytes[:4], signed=True)
    db.execute(select(func.pg_advisory_xact_lock(START_LOCK_SPACE, key)))


def find_active(db: Session, user_id: uuid.UUID, kind: str, ref: str) -> PracticeRun | None:
    query = select(PracticeRun).where(
        PracticeRun.user_id == user_id,
        PracticeRun.kind == kind,
        PracticeRun.ref == ref,
        PracticeRun.status == ACTIVE,
    )
    return db.scalar(query)


def add_run(
    db: Session, user_id: uuid.UUID, kind: str, ref: str, item_ids: list[str], now: datetime
) -> PracticeRun:
    run = PracticeRun(
        user_id=user_id, kind=kind, ref=ref, item_ids=item_ids, status=ACTIVE, started_at=now, created_at=now
    )
    db.add(run)
    db.flush()
    return run


def get_run(db: Session, user_id: uuid.UUID, run_id: uuid.UUID, lock: bool) -> PracticeRun | None:
    query = select(PracticeRun).where(PracticeRun.user_id == user_id, PracticeRun.id == run_id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    return db.scalar(query)


def run_attempts(db: Session, user_id: uuid.UUID, run_id: uuid.UUID) -> list[PracticeAttempt]:
    query = select(PracticeAttempt).where(
        PracticeAttempt.user_id == user_id, PracticeAttempt.run_id == run_id
    )
    return list(db.scalars(query.order_by(PracticeAttempt.answered_at, PracticeAttempt.id)))


def delete_attempts(db: Session, user_id: uuid.UUID, run_id: uuid.UUID) -> None:
    db.execute(
        delete(PracticeAttempt).where(PracticeAttempt.user_id == user_id, PracticeAttempt.run_id == run_id)
    )


def run_with_attempts(
    db: Session, user_id: uuid.UUID, run_id: uuid.UUID
) -> tuple[PracticeRun | None, list[PracticeAttempt]]:
    query = (
        select(PracticeRun, PracticeAttempt)
        .outerjoin(PracticeAttempt, PracticeAttempt.run_id == PracticeRun.id)
        .where(PracticeRun.user_id == user_id, PracticeRun.id == run_id)
    )
    rows = db.execute(query).all()
    run = rows[0][0] if rows else None
    return run, [attempt for _, attempt in rows if attempt is not None]


def active_runs(db: Session, user_id: uuid.UUID, kind: str) -> list[PracticeRun]:
    query = select(PracticeRun).where(
        PracticeRun.user_id == user_id, PracticeRun.kind == kind, PracticeRun.status == ACTIVE
    )
    return list(db.scalars(query))


def attempts_of(db: Session, user_id: uuid.UUID, run_ids: Collection[uuid.UUID]) -> list[PracticeAttempt]:
    if not run_ids:
        return []
    query = select(PracticeAttempt).where(
        PracticeAttempt.user_id == user_id, PracticeAttempt.run_id.in_(run_ids)
    )
    return list(db.scalars(query))


def first_tries(db: Session, user_id: uuid.UUID, since: datetime) -> list[tuple[str, str, datetime]]:
    query = (
        select(PracticeAttempt.item_id, PracticeAttempt.outcome, PracticeAttempt.answered_at)
        .where(
            PracticeAttempt.user_id == user_id,
            PracticeAttempt.attempt_no == 1,
            PracticeAttempt.outcome != "check",
            PracticeAttempt.answered_at >= since,
        )
        .ext(distinct_on(PracticeAttempt.item_id))
        .order_by(
            PracticeAttempt.item_id,
            PracticeAttempt.answered_at.desc(),
            PracticeAttempt.created_at.desc(),
            PracticeAttempt.id.desc(),
        )
    )
    return [(row.item_id, row.outcome, row.answered_at) for row in db.execute(query)]


def insert_attempt(db: Session, values: dict[str, Any]) -> PracticeAttempt | None:
    query = insert(PracticeAttempt).values(values).on_conflict_do_nothing().returning(PracticeAttempt)
    return db.scalar(query)


def results(db: Session, user_id: uuid.UUID, kind: str, refs: Collection[str]) -> list[tuple[Any, ...]]:
    total = func.nullif(func.jsonb_array_length(PracticeRun.item_ids), 0)
    best = (
        (cast(PracticeRun.right_count, Float) / total).desc().nulls_last(),
        PracticeRun.right_count.desc(),
        PracticeRun.finished_at,
    )
    query = (
        select(
            PracticeRun.ref,
            func.bool_or(PracticeRun.status == "passed"),
            func.count().filter(PracticeRun.status == "failed"),
            func.array_agg(aggregate_order_by(PracticeRun.right_count, *best))[1],
            func.array_agg(aggregate_order_by(total, *best))[1],
        )
        .where(
            PracticeRun.user_id == user_id,
            PracticeRun.kind == kind,
            PracticeRun.ref.in_(refs),
            PracticeRun.status != ACTIVE,
        )
        .group_by(PracticeRun.ref)
    )
    return [tuple(row) for row in db.execute(query)]


def recent_runs(
    db: Session, user_id: uuid.UUID, kind: str, ref: str, since: datetime
) -> list[tuple[Any, ...]]:
    resolved = (
        select(func.count())
        .where(PracticeAttempt.run_id == PracticeRun.id, PracticeAttempt.outcome != "check")
        .scalar_subquery()
    )
    query = (
        select(
            PracticeRun.status,
            PracticeRun.right_count,
            func.jsonb_array_length(PracticeRun.item_ids),
            resolved,
            PracticeRun.finished_at,
        )
        .where(
            PracticeRun.user_id == user_id,
            PracticeRun.kind == kind,
            PracticeRun.ref == ref,
            or_(
                PracticeRun.finished_at >= since,
                and_(PracticeRun.status == ACTIVE, PracticeRun.started_at >= since),
            ),
        )
        .order_by(PracticeRun.started_at, PracticeRun.id)
    )
    return [tuple(row) for row in db.execute(query)]


def list_runs(db: Session, user_id: uuid.UUID) -> list[PracticeRun]:
    query = select(PracticeRun).where(PracticeRun.user_id == user_id)
    return list(db.scalars(query.order_by(PracticeRun.started_at, PracticeRun.id)))


def list_attempts(db: Session, user_id: uuid.UUID) -> list[PracticeAttempt]:
    query = select(PracticeAttempt).where(PracticeAttempt.user_id == user_id)
    return list(db.scalars(query.order_by(PracticeAttempt.answered_at, PracticeAttempt.id)))
