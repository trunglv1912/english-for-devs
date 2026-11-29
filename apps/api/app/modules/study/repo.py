import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modules.study.models import StudyReminder, StudySession

ACTIVE = "active"
FINISHED = "finished"
FULL = "full"
START_LOCK_SPACE = 3


def lock_learner(db: Session, user_id: uuid.UUID) -> None:
    key = int.from_bytes(user_id.bytes[:4], signed=True)
    db.execute(select(func.pg_advisory_xact_lock(START_LOCK_SPACE, key)))


def expire_other_days(db: Session, user_id: uuid.UUID, today: date) -> None:
    db.execute(
        update(StudySession)
        .where(
            StudySession.user_id == user_id, StudySession.status == ACTIVE, StudySession.study_day != today
        )
        .values(status="expired")
    )


def lock_active(db: Session, user_id: uuid.UUID) -> StudySession | None:
    query = (
        select(StudySession)
        .where(StudySession.user_id == user_id, StudySession.status == ACTIVE)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return db.scalar(query)


def find_active(db: Session, user_id: uuid.UUID, day: date) -> StudySession | None:
    query = select(StudySession).where(
        StudySession.user_id == user_id, StudySession.status == ACTIVE, StudySession.study_day == day
    )
    return db.scalar(query)


def latest_finished(db: Session, user_id: uuid.UUID, day: date) -> StudySession | None:
    query = (
        select(StudySession)
        .where(
            StudySession.user_id == user_id, StudySession.status == FINISHED, StudySession.study_day == day
        )
        .order_by(StudySession.finished_at.desc())
        .limit(1)
    )
    return db.scalar(query)


def get_session(db: Session, user_id: uuid.UUID, session_id: uuid.UUID, lock: bool) -> StudySession | None:
    query = select(StudySession).where(StudySession.user_id == user_id, StudySession.id == session_id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    return db.scalar(query)


def add_session(
    db: Session,
    user_id: uuid.UUID,
    day: date,
    kind: str,
    minutes: int,
    steps: list[dict[str, Any]],
    now: datetime,
) -> StudySession:
    session = StudySession(
        user_id=user_id,
        study_day=day,
        kind=kind,
        minutes=minutes,
        status=ACTIVE,
        steps=steps,
        started_at=now,
        created_at=now,
    )
    db.add(session)
    db.flush()
    return session


def counted_days(db: Session, user_id: uuid.UUID, since: date) -> dict[date, bool]:
    query = (
        select(StudySession.study_day, func.bool_or(StudySession.kind == FULL))
        .where(
            StudySession.user_id == user_id,
            StudySession.status == FINISHED,
            StudySession.study_day > since,
        )
        .group_by(StudySession.study_day)
    )
    return {day: full for day, full in db.execute(query)}


def has_session(db: Session, user_id: uuid.UUID, day: date) -> bool:
    query = select(StudySession.id).where(StudySession.user_id == user_id, StudySession.study_day == day)
    return db.scalar(query.limit(1)) is not None


def claim_reminder(db: Session, user_id: uuid.UUID, day: date, now: datetime) -> bool:
    query = insert(StudyReminder).values(user_id=user_id, study_day=day, sent_at=now)
    query = query.on_conflict_do_update(
        index_elements=[StudyReminder.user_id],
        set_={"study_day": query.excluded.study_day, "sent_at": query.excluded.sent_at},
        where=StudyReminder.study_day < query.excluded.study_day,
    )
    return db.scalar(query.returning(StudyReminder.user_id)) is not None


def reminders_of(db: Session, user_id: uuid.UUID) -> list[StudyReminder]:
    return list(db.scalars(select(StudyReminder).where(StudyReminder.user_id == user_id)))


def list_sessions(db: Session, user_id: uuid.UUID) -> list[StudySession]:
    query = select(StudySession).where(StudySession.user_id == user_id)
    return list(db.scalars(query.order_by(StudySession.started_at, StudySession.id)))
