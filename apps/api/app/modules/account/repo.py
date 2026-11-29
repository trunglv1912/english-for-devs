import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.db import affected
from app.modules.account.models import Teacher, User, UserSettings


def find_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def get_user_by_email(db: Session, email: str) -> User:
    return db.scalars(select(User).where(User.email == email)).one()


def get_user(db: Session, user_id: uuid.UUID) -> User:
    return db.get_one(User, user_id)


def get_settings(db: Session, user_id: uuid.UUID) -> UserSettings:
    return db.get_one(UserSettings, user_id)


def insert_user(db: Session, email: str, consent_version: str, now: datetime) -> User | None:
    query = (
        insert(User)
        .values(email=email, consent_at=now, consent_version=consent_version, created_at=now)
        .on_conflict_do_nothing(index_elements=[User.email])
        .returning(User.id)
    )
    user_id = db.scalar(query)
    if user_id is None:
        return None
    db.add(UserSettings(user_id=user_id, created_at=now, updated_at=now))
    db.flush()
    return get_user(db, user_id)


def update_user(db: Session, user_id: uuid.UUID, values: dict[str, Any]) -> None:
    db.execute(update(User).where(User.id == user_id).values(**values))


def update_settings(db: Session, user_id: uuid.UUID, values: dict[str, Any]) -> None:
    db.execute(update(UserSettings).where(UserSettings.user_id == user_id).values(**values))


def reminder_candidates(db: Session, after: uuid.UUID | None, limit: int) -> list[tuple[User, UserSettings]]:
    query = (
        select(User, UserSettings)
        .join(UserSettings, UserSettings.user_id == User.id)
        .where(
            User.onboarded_at.is_not(None),
            User.deletion_requested_at.is_(None),
            UserSettings.reminder_time.is_not(None),
        )
        .order_by(User.id)
        .limit(limit)
    )
    if after is not None:
        query = query.where(User.id > after)
    return [(user, settings) for user, settings in db.execute(query)]


def has_live_settings(db: Session, user_id: uuid.UUID) -> bool:
    query = (
        select(UserSettings.user_id)
        .join(User, User.id == UserSettings.user_id)
        .where(UserSettings.user_id == user_id, User.deletion_requested_at.is_(None))
    )
    return db.scalar(query) is not None


def users_to_remind(db: Session, remind_from: datetime, now: datetime) -> list[User]:
    query = select(User).where(
        User.deletion_due_at <= remind_from,
        User.deletion_due_at > now,
        User.deletion_reminded_at.is_(None),
    )
    return list(db.scalars(query))


def delete_users_due(db: Session, now: datetime) -> list[str]:
    return list(db.scalars(delete(User).where(User.deletion_due_at <= now).returning(User.email)))


def list_teachers(db: Session, user_id: uuid.UUID) -> list[Teacher]:
    query = select(Teacher).where(Teacher.user_id == user_id).order_by(Teacher.created_at, Teacher.id)
    return list(db.scalars(query))


def get_teacher(db: Session, user_id: uuid.UUID, teacher_id: uuid.UUID) -> Teacher | None:
    return db.scalar(select(Teacher).where(Teacher.user_id == user_id, Teacher.id == teacher_id))


def add_teacher(db: Session, user_id: uuid.UUID, name: str, email: str, now: datetime) -> Teacher:
    teacher = Teacher(user_id=user_id, name=name, email=email, created_at=now)
    db.add(teacher)
    db.flush()
    return teacher


def delete_teacher(db: Session, user_id: uuid.UUID, teacher_id: uuid.UUID) -> bool:
    query = delete(Teacher).where(Teacher.user_id == user_id, Teacher.id == teacher_id)
    return affected(db, query) > 0
