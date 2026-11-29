import logging
import math
import uuid
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from psycopg.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ApiError, ErrorCode
from app.core.security import sign_link, verify_link
from app.modules.account import repo
from app.modules.account.models import User
from app.modules.account.schemas import (
    DeletionOut,
    ExportedCard,
    ExportedPracticeAttempt,
    ExportedPracticeRun,
    ExportedReview,
    ExportedSession,
    ExportedStudyReminder,
    ExportedStudySession,
    ExportedUnitProgress,
    ExportedUser,
    ExportOut,
    MeOut,
    OnboardingOut,
    OnboardingUpdate,
    ReminderChangeIn,
    ReminderLinkOut,
    SettingsOut,
    SettingsUpdate,
    TeacherIn,
    TeacherOut,
    TeacherUpdate,
)
from app.modules.emails import service as emails
from app.modules.meta import service as meta

log = logging.getLogger("app.account")

CONSENT_VERSION = "draft-0"
DELETION_GRACE = timedelta(days=30)
REMINDER_LEAD = timedelta(days=7)
REMINDER_LINK_LIFETIME = timedelta(days=30)
REMINDER_PURPOSE = "reminder"
REMINDER_OPTIONS = [time for time in meta.REMINDER_TIMES if time is not None]
LAST_STEP = 3
TEACHER_EMAIL_KEY = "uq_teachers_user_id_email"
OTHER_ROLE = "other"
STEP_DEFAULTS: dict[int, dict[str, Any]] = {
    1: {"explanation_lang": meta.DEFAULTS.explanation_lang, "role": meta.DEFAULTS.role, "role_other": None},
    2: {"goal": meta.DEFAULTS.goal},
    3: {"session_minutes": meta.DEFAULTS.session_minutes, "reminder_time": meta.DEFAULTS.reminder_time},
}


@dataclass(frozen=True)
class UserIdentity:
    id: uuid.UUID
    email: str
    onboarded: bool


def _identity(user: User) -> UserIdentity:
    return UserIdentity(id=user.id, email=user.email, onboarded=user.onboarded_at is not None)


def find_user(db: Session, email: str) -> UserIdentity | None:
    user = repo.find_user_by_email(db, email)
    return _identity(user) if user else None


def identity(db: Session, user_id: uuid.UUID) -> UserIdentity:
    return _identity(repo.get_user(db, user_id))


def user_email(db: Session, user_id: uuid.UUID) -> str:
    return repo.get_user(db, user_id).email


def get_or_create_user(db: Session, email: str, now: datetime) -> UserIdentity:
    return _identity(repo.insert_user(db, email, CONSENT_VERSION, now) or repo.get_user_by_email(db, email))


def _deletion(user: User) -> DeletionOut | None:
    if user.deletion_requested_at is None or user.deletion_due_at is None:
        return None
    return DeletionOut(requested_at=user.deletion_requested_at, due_at=user.deletion_due_at)


def me(db: Session, user_id: uuid.UUID) -> MeOut:
    user = repo.get_user(db, user_id)
    return MeOut(
        id=user.id,
        email=user.email,
        onboarding=OnboardingOut(step=user.onboarding_step, done=user.onboarded_at is not None),
        settings=SettingsOut.model_validate(repo.get_settings(db, user_id)),
        deletion=_deletion(user),
    )


def save_onboarding(db: Session, user_id: uuid.UUID, update: OnboardingUpdate, now: datetime) -> MeOut:
    user = repo.get_user(db, user_id)
    done = user.onboarded_at is not None
    if not done and update.step > user.onboarding_step:
        raise ApiError(409, ErrorCode.ONBOARDING_STEP_LOCKED, "finish the earlier steps first")
    completed = done or update.step < user.onboarding_step
    if update.data is not None:
        _save_settings(db, user_id, update.data.model_dump(), now)
    elif not completed:
        _save_settings(db, user_id, STEP_DEFAULTS[update.step], now)
    progress: dict[str, Any] = {"onboarding_step": min(max(user.onboarding_step, update.step + 1), LAST_STEP)}
    if update.step == LAST_STEP and not done:
        progress["onboarded_at"] = now
    repo.update_user(db, user_id, progress)
    db.commit()
    return me(db, user_id)


def _save_settings(db: Session, user_id: uuid.UUID, values: dict[str, Any], now: datetime) -> None:
    if "role_other" in values or "role" in values:
        role = values.get("role") or repo.get_settings(db, user_id).role
        values = values if role == OTHER_ROLE else {**values, "role_other": None}
    repo.update_settings(db, user_id, {**values, "updated_at": now})


def settings_of(db: Session, user_id: uuid.UUID) -> SettingsOut:
    return SettingsOut.model_validate(repo.get_settings(db, user_id))


def update_settings(db: Session, user_id: uuid.UUID, patch: SettingsUpdate, now: datetime) -> SettingsOut:
    values = patch.model_dump(exclude_unset=True)
    if values:
        _save_settings(db, user_id, values, now)
        db.commit()
    return SettingsOut.model_validate(repo.get_settings(db, user_id))


def list_teachers(db: Session, user_id: uuid.UUID) -> list[TeacherOut]:
    return [TeacherOut.model_validate(teacher) for teacher in repo.list_teachers(db, user_id)]


@contextmanager
def _committed_teacher(db: Session) -> Iterator[None]:
    try:
        yield
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if isinstance(error.orig, UniqueViolation) and error.orig.diag.constraint_name == TEACHER_EMAIL_KEY:
            raise ApiError(409, ErrorCode.TEACHER_EXISTS, "a teacher with this email exists") from error
        raise


def add_teacher(db: Session, user_id: uuid.UUID, data: TeacherIn, now: datetime) -> TeacherOut:
    with _committed_teacher(db):
        teacher = repo.add_teacher(db, user_id, data.name, data.email, now)
    return TeacherOut.model_validate(teacher)


def _teacher_not_found() -> ApiError:
    return ApiError(404, ErrorCode.NOT_FOUND, "teacher not found")


def update_teacher(db: Session, user_id: uuid.UUID, teacher_id: uuid.UUID, data: TeacherUpdate) -> TeacherOut:
    teacher = repo.get_teacher(db, user_id, teacher_id)
    if teacher is None:
        raise _teacher_not_found()
    with _committed_teacher(db):
        teacher.email = data.email or teacher.email
        teacher.name = data.name or teacher.name
    return TeacherOut.model_validate(teacher)


def remove_teacher(db: Session, user_id: uuid.UUID, teacher_id: uuid.UUID) -> None:
    if not repo.delete_teacher(db, user_id, teacher_id):
        raise _teacher_not_found()
    db.commit()


@dataclass(frozen=True)
class OwnedRows:
    sessions: Sequence[object]
    study_sessions: Sequence[object]
    srs_cards: Sequence[object]
    srs_reviews: Sequence[object]
    unit_progress: Sequence[object]
    practice_runs: Sequence[object]
    practice_attempts: Sequence[object]
    study_reminders: Sequence[object] = ()


def export(db: Session, user_id: uuid.UUID, rows: OwnedRows, now: datetime) -> ExportOut:
    return ExportOut(
        exported_at=now,
        user=ExportedUser.model_validate(repo.get_user(db, user_id)),
        settings=SettingsOut.model_validate(repo.get_settings(db, user_id)),
        teachers=list_teachers(db, user_id),
        sessions=[ExportedSession.model_validate(row) for row in rows.sessions],
        study_sessions=[ExportedStudySession.model_validate(row) for row in rows.study_sessions],
        srs_cards=[ExportedCard.model_validate(row) for row in rows.srs_cards],
        srs_reviews=[ExportedReview.model_validate(row) for row in rows.srs_reviews],
        unit_progress=[ExportedUnitProgress.model_validate(row) for row in rows.unit_progress],
        practice_runs=[ExportedPracticeRun.model_validate(row) for row in rows.practice_runs],
        practice_attempts=[ExportedPracticeAttempt.model_validate(row) for row in rows.practice_attempts],
        study_reminders=[ExportedStudyReminder.model_validate(row) for row in rows.study_reminders],
    )


def schedule_deletion(db: Session, user_id: uuid.UUID, now: datetime) -> DeletionOut:
    scheduled = _deletion(repo.get_user(db, user_id))
    if scheduled is not None:
        return scheduled
    due = now + DELETION_GRACE
    values = {"deletion_requested_at": now, "deletion_due_at": due, "deletion_reminded_at": None}
    repo.update_user(db, user_id, values)
    return DeletionOut(requested_at=now, due_at=due)


def cancel_deletion(db: Session, user_id: uuid.UUID) -> None:
    values = {"deletion_requested_at": None, "deletion_due_at": None, "deletion_reminded_at": None}
    repo.update_user(db, user_id, values)
    db.commit()


def short_date(moment: datetime, timezone: str, now: datetime) -> str:
    local = moment.astimezone(ZoneInfo(timezone))
    same_year = local.year == now.astimezone(ZoneInfo(timezone)).year
    return f"{local:%b} {local.day}" if same_year else f"{local:%b} {local.day}, {local.year}"


def _remind(db: Session, user: User, origin: str, now: datetime) -> bool:
    if user.deletion_requested_at is None or user.deletion_due_at is None:
        return False
    delivered = emails.sent_at(db, "email.deletionReminder", user.email, user.deletion_requested_at)
    if delivered is not None:
        repo.update_user(db, user.id, {"deletion_reminded_at": delivered})
        return False
    due = short_date(user.deletion_due_at, repo.get_settings(db, user.id).timezone, now)
    days_left = math.ceil((user.deletion_due_at - now) / timedelta(days=1))
    payload = {"due_date": due, "days_left": str(days_left), "link": f"{origin}/settings/"}
    emails.requeue(db, "email.deletionReminder", user.email, payload, now)
    return True


@dataclass(frozen=True)
class Purged:
    reminded: int
    emails: list[str]


def purge(db: Session, origin: str, now: datetime) -> Purged:
    reminded = sum(
        _remind(db, user, origin, now) for user in repo.users_to_remind(db, now + REMINDER_LEAD, now)
    )
    return Purged(reminded=reminded, emails=repo.delete_users_due(db, now))


@dataclass(frozen=True)
class ReminderCandidate:
    user_id: uuid.UUID
    email: str
    timezone: str
    reminder_time: str
    session_minutes: int
    new_phrases_per_day: int


def reminder_candidates(db: Session, after: uuid.UUID | None, limit: int) -> list[ReminderCandidate]:
    return [
        ReminderCandidate(
            user_id=user.id,
            email=user.email,
            timezone=settings.timezone,
            reminder_time=settings.reminder_time or "",
            session_minutes=settings.session_minutes,
            new_phrases_per_day=settings.new_phrases_per_day,
        )
        for user, settings in repo.reminder_candidates(db, after, limit)
    ]


@dataclass(frozen=True)
class ReminderLinks:
    change: str
    stop: str


def reminder_links(key: str, origin: str, user_id: uuid.UUID, now: datetime) -> ReminderLinks:
    token = sign_link(key, user_id, REMINDER_PURPOSE, now + REMINDER_LINK_LIFETIME)
    page = f"{origin}/reminder/?t={token}"
    return ReminderLinks(change=page, stop=f"{page}&stop=1")


def reminder_link_invalid() -> ApiError:
    return ApiError(400, ErrorCode.REMINDER_LINK_INVALID, "this reminder link no longer works")


def _linked_learner(db: Session, key: str, token: str, now: datetime) -> uuid.UUID:
    if not key:
        log.warning("reminder link refused: REMINDER_LINK_KEY is not set")
    user_id = verify_link(key, token, REMINDER_PURPOSE, now)
    if user_id is None or repo.find_settings(db, user_id) is None:
        raise reminder_link_invalid()
    return user_id


def _reminder_out(db: Session, user_id: uuid.UUID) -> ReminderLinkOut:
    return ReminderLinkOut(
        reminder_time=repo.get_settings(db, user_id).reminder_time, options=REMINDER_OPTIONS
    )


def read_reminder_link(db: Session, key: str, token: str, now: datetime) -> ReminderLinkOut:
    return _reminder_out(db, _linked_learner(db, key, token, now))


def change_by_link(db: Session, key: str, body: ReminderChangeIn, now: datetime) -> ReminderLinkOut:
    user_id = _linked_learner(db, key, body.token, now)
    repo.update_settings(db, user_id, {"reminder_time": body.reminder_time, "updated_at": now})
    db.commit()
    return _reminder_out(db, user_id)
