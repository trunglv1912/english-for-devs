import math
import uuid
from collections.abc import Collection
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from psycopg.errors import UniqueViolation
from pydantic import TypeAdapter
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ApiError, ErrorCode
from app.modules.account import service as account
from app.modules.content import service as content
from app.modules.phrases import service as phrases
from app.modules.phrases.schemas import ReviewIn, WarmUpOut
from app.modules.study import repo
from app.modules.study.models import StudySession
from app.modules.study.schemas import (
    CatchUp,
    Habit,
    Plan,
    PlanStep,
    SessionOut,
    StoredStep,
    StoredTense,
    StoredWarmUp,
    StudyStep,
    Summary,
    TensePlanStep,
    TensePracticeResult,
    TenseStudyStep,
    TenseSummary,
    TodayOut,
    WarmUpPlanStep,
    WarmUpStudyStep,
)
from app.modules.tenses import service as tenses

DAY_STARTS_AT = time(4)
ONE_DAY = timedelta(days=1)
SECONDS_PER_CARD = 20
STRIP_DAYS = 14
LONGEST_TIMED_SESSION = 60
ACTIVE_KEY = "ix_study_sessions_user_id"
STEPS = TypeAdapter(list[StoredStep])


def study_day(now: datetime, zone: ZoneInfo) -> date:
    return (now.astimezone(zone) - timedelta(hours=DAY_STARTS_AT.hour)).date()


def day_end(day: date, zone: ZoneInfo) -> datetime:
    return datetime.combine(day + ONE_DAY, DAY_STARTS_AT, tzinfo=zone).astimezone(UTC)


def step_minutes(cards: int) -> int:
    return math.ceil(cards * SECONDS_PER_CARD / 60)


def habit(days: Collection[date], today: date) -> Habit:
    end = today if today in days else today - ONE_DAY
    streak = 0
    while end - timedelta(days=streak) in days:
        streak += 1
    monday = today - timedelta(days=today.weekday())
    return Habit(
        streak_days=streak,
        week_done=sum(monday <= day <= today for day in days),
        strip=[today - timedelta(days=back) in days for back in reversed(range(STRIP_DAYS))],
    )


@dataclass(frozen=True)
class Learner:
    user_id: uuid.UUID
    zone: ZoneInfo
    minutes: int
    new_per_day: int
    catalog: content.Catalog
    today: date

    @property
    def tonight_ends(self) -> datetime:
        return day_end(self.today, self.zone)


def _learner(db: Session, user_id: uuid.UUID, is_production: bool, now: datetime) -> Learner:
    settings = account.settings_of(db, user_id)
    zone = ZoneInfo(settings.timezone)
    return Learner(
        user_id=user_id,
        zone=zone,
        minutes=settings.session_minutes,
        new_per_day=settings.new_phrases_per_day,
        catalog=content.catalog(db, is_production),
        today=study_day(now, zone),
    )


def _path(db: Session, learner: Learner) -> tenses.LearnerPath:
    return tenses.learner_path(db, learner.catalog, learner.user_id)


def _steps(session: StudySession) -> list[StoredStep]:
    return STEPS.validate_python(session.steps)


def _warm_up_cards(steps: list[StoredStep]) -> list[uuid.UUID]:
    return next((step.card_ids for step in steps if isinstance(step, StoredWarmUp)), [])


def _load(db: Session, learner: Learner, session: StudySession) -> phrases.WarmUp:
    card_ids = _warm_up_cards(_steps(session))
    return phrases.load_warm_up(db, learner.catalog, learner.user_id, session.id, card_ids)


def _tense(
    db: Session, learner: Learner, path: tenses.LearnerPath, session: StudySession, step: StoredTense
) -> tenses.SessionStep:
    return tenses.session_step(
        db,
        learner.catalog,
        learner.user_id,
        path,
        step.unit_id,
        step.unit_step,
        session.started_at,
        session.finished_at,
    )


def _tense_summary(step: StoredTense, tense: tenses.SessionStep) -> TenseSummary:
    run = tense.practice
    return TenseSummary(
        unit_id=step.unit_id,
        title=tense.title,
        unit_step=step.unit_step,
        step_key=tense.step_key,
        practice=TensePracticeResult(right=run.right, total=run.total, passed=run.status == "passed")
        if run
        else None,
        unit_done=tense.unit_done,
        opened=tense.opened,
    )


def _summary(
    db: Session,
    learner: Learner,
    session: StudySession,
    warm_up: phrases.WarmUp,
    tense: tuple[StoredTense, tenses.SessionStep] | None,
) -> Summary | None:
    if session.finished_at is None:
        return None
    spent = math.ceil((session.finished_at - session.started_at) / timedelta(minutes=1))
    tomorrow = day_end(session.study_day + ONE_DAY, learner.zone)
    return Summary(
        **phrases.summary(warm_up).model_dump(),
        minutes_spent=spent if spent <= LONGEST_TIMED_SESSION else None,
        tomorrow_due=phrases.due_count(db, learner.catalog, learner.user_id, tomorrow),
        tense=_tense_summary(*tense) if tense else None,
    )


def _warm_up_step(position: int, step: StoredWarmUp, progress: phrases.Progress) -> WarmUpStudyStep:
    return WarmUpStudyStep(
        position=position,
        kind=step.kind,
        status=step.status,
        minutes=step.minutes,
        total=progress.total,
        done=progress.done,
    )


def _tense_step(position: int, step: StoredTense, tense: tenses.SessionStep) -> TenseStudyStep:
    return TenseStudyStep(
        position=position,
        kind=step.kind,
        status=step.status,
        minutes=step.minutes,
        total=tense.total,
        done=tense.done,
        unit_id=step.unit_id,
        title=tense.title,
        unit_step=step.unit_step,
        step_key=tense.step_key,
    )


def _minutes_left(step: StoredStep, progress: phrases.Progress) -> int:
    if step.status == "done":
        return 0
    return step_minutes(progress.remaining) if isinstance(step, StoredWarmUp) else step.minutes


def _out(
    db: Session,
    learner: Learner,
    session: StudySession,
    path: tenses.LearnerPath,
    warm_up: phrases.WarmUp | None = None,
) -> SessionOut:
    warm_up = warm_up or _load(db, learner, session)
    progress = warm_up.progress()
    steps = _steps(session)
    pending = [position for position, step in enumerate(steps, start=1) if step.status == "pending"]
    tense = {
        position: (step, _tense(db, learner, path, session, step))
        for position, step in enumerate(steps, start=1)
        if isinstance(step, StoredTense)
    }
    out_steps: list[StudyStep] = []
    for position, step in enumerate(steps, start=1):
        if isinstance(step, StoredWarmUp):
            out_steps.append(_warm_up_step(position, step, progress))
        else:
            out_steps.append(_tense_step(position, *tense[position]))
    return SessionOut(
        id=session.id,
        study_day=session.study_day,
        minutes=session.minutes,
        status=session.status,
        started_at=session.started_at,
        finished_at=session.finished_at,
        current=pending[0] if pending else None,
        minutes_left=sum(_minutes_left(step, progress) for step in steps),
        steps=out_steps,
        summary=_summary(db, learner, session, warm_up, next(iter(tense.values()), None)),
    )


def _plan(preview: phrases.QueuePreview, tonight: tenses.TenseStep | None) -> Plan:
    steps: list[PlanStep] = []
    if preview.count:
        steps.append(
            WarmUpPlanStep(
                kind="warm_up",
                minutes=step_minutes(preview.count),
                count=preview.count,
                due=preview.due,
                fresh=preview.fresh,
                topics=preview.topics,
            )
        )
    if tonight:
        steps.append(
            TensePlanStep(
                kind="tense",
                minutes=tonight.minutes,
                unit_id=tonight.unit_id,
                title=tonight.title,
                level=tonight.level,
                number=tonight.number,
                unit_step=tonight.unit_step,
                step_key=tonight.step_key,
            )
        )
    return Plan(minutes=sum(step.minutes for step in steps), steps=steps)


def _catch_up(preview: phrases.QueuePreview) -> CatchUp | None:
    extra = preview.due_total - phrases.QUEUE_LIMIT
    if extra <= 0:
        return None
    return CatchUp(
        due_total=preview.due_total, tonight=phrases.QUEUE_LIMIT, days=math.ceil(extra / phrases.QUEUE_LIMIT)
    )


def today(db: Session, user_id: uuid.UUID, is_production: bool, now: datetime) -> TodayOut:
    learner = _learner(db, user_id, is_production, now)
    preview = phrases.preview_queue(
        db, learner.catalog, user_id, learner.today, learner.tonight_ends, learner.new_per_day
    )
    path = _path(db, learner)
    active = repo.find_active(db, user_id, learner.today)
    finished = repo.latest_finished(db, user_id, learner.today)
    planned = finished is None
    return TodayOut(
        study_day=learner.today,
        habit=habit(repo.counted_days(db, user_id), learner.today),
        plan=_plan(preview, tenses.tonight(db, learner.catalog, path))
        if planned
        else Plan(minutes=0, steps=[]),
        catch_up=_catch_up(preview) if planned else None,
        active=_out(db, learner, active, path) if active else None,
        finished=_out(db, learner, finished, path) if finished else None,
    )


def _planned_steps(card_ids: list[uuid.UUID], tonight: tenses.TenseStep | None) -> list[StoredStep]:
    steps: list[StoredStep] = []
    if card_ids:
        steps.append(
            StoredWarmUp(
                kind="warm_up", status="pending", minutes=step_minutes(len(card_ids)), card_ids=card_ids
            )
        )
    if tonight:
        steps.append(
            StoredTense(
                kind="tense",
                status="pending",
                minutes=tonight.minutes,
                unit_id=tonight.unit_id,
                unit_step=tonight.unit_step,
            )
        )
    return steps


def _same_tense(session: StudySession, tonight: tenses.TenseStep | None) -> bool:
    stored = next((step for step in _steps(session) if isinstance(step, StoredTense)), None)
    planned = (tonight.unit_id, tonight.unit_step) if tonight else None
    return planned is None or (stored is not None and (stored.unit_id, stored.unit_step) == planned)


def _insert_session(
    db: Session, learner: Learner, steps: list[StoredStep], path: tenses.LearnerPath, now: datetime
) -> SessionOut:
    stored = STEPS.dump_python(steps, mode="json")
    session = repo.add_session(db, learner.user_id, learner.today, learner.minutes, stored, now)
    db.commit()
    return _out(db, learner, session, path)


def start(
    db: Session, user_id: uuid.UUID, is_production: bool, restart: bool, now: datetime
) -> tuple[SessionOut, bool]:
    repo.lock_learner(db, user_id)
    learner = _learner(db, user_id, is_production, now)
    repo.expire_other_days(db, user_id, learner.today)
    active = repo.lock_active(db, user_id)
    path = _path(db, learner)
    if active is not None and not restart:
        db.commit()
        return _out(db, learner, active, path), False
    if repo.latest_finished(db, user_id, learner.today) is not None:
        raise ApiError(409, ErrorCode.NOTHING_TO_STUDY, "tonight's session is finished")
    card_ids = phrases.build_queue(
        db, learner.catalog, user_id, learner.today, learner.tonight_ends, learner.new_per_day, now
    )
    tonight = tenses.tonight(db, learner.catalog, path)
    if active is not None and not card_ids and _same_tense(active, tonight):
        db.commit()
        return _out(db, learner, active, path), False
    steps = _planned_steps(card_ids, tonight)
    if not steps:
        raise ApiError(409, ErrorCode.NOTHING_TO_STUDY, "nothing to study tonight")
    if active is not None:
        active.status = "discarded"
    try:
        return _insert_session(db, learner, steps, path, now), True
    except IntegrityError as error:
        db.rollback()
        winner = repo.find_active(db, user_id, learner.today)
        lost_race = isinstance(error.orig, UniqueViolation) and error.orig.diag.constraint_name == ACTIVE_KEY
        if not lost_race or winner is None:
            raise
        return _out(db, learner, winner, path), False


def _get_session(db: Session, user_id: uuid.UUID, session_id: uuid.UUID, lock: bool) -> StudySession:
    session = repo.get_session(db, user_id, session_id, lock)
    if session is None:
        raise ApiError(404, ErrorCode.NOT_FOUND, "session not found")
    return session


def _is_open(learner: Learner, session: StudySession) -> bool:
    return session.status == "active" and session.study_day == learner.today


def _not_active() -> ApiError:
    return ApiError(409, ErrorCode.SESSION_NOT_ACTIVE, "this session is no longer open")


def _require_open(db: Session, learner: Learner, session: StudySession) -> None:
    if _is_open(learner, session):
        return
    if session.status == "active":
        session.status = "expired"
        db.commit()
    raise _not_active()


def warm_up(
    db: Session, user_id: uuid.UUID, session_id: uuid.UUID, is_production: bool, now: datetime
) -> WarmUpOut:
    learner = _learner(db, user_id, is_production, now)
    session = _get_session(db, user_id, session_id, lock=False)
    if not _is_open(learner, session):
        raise _not_active()
    return phrases.warm_up_out(_load(db, learner, session), now)


def review(
    db: Session, user_id: uuid.UUID, session_id: uuid.UUID, body: ReviewIn, is_production: bool, now: datetime
) -> WarmUpOut:
    learner = _learner(db, user_id, is_production, now)
    session = _get_session(db, user_id, session_id, lock=True)
    _require_open(db, learner, session)
    result = phrases.review(db, user_id, _load(db, learner, session), body, now)
    db.commit()
    return result


def _step_finished(
    db: Session,
    learner: Learner,
    path: tenses.LearnerPath,
    session: StudySession,
    step: StoredStep,
    warm_up: phrases.WarmUp,
) -> bool:
    if isinstance(step, StoredWarmUp):
        return not warm_up.progress().remaining
    return tenses.step_done(
        db, learner.catalog, learner.user_id, path, step.unit_id, step.unit_step, session.started_at
    )


def complete_step(
    db: Session, user_id: uuid.UUID, session_id: uuid.UUID, position: int, is_production: bool, now: datetime
) -> SessionOut:
    learner = _learner(db, user_id, is_production, now)
    session = _get_session(db, user_id, session_id, lock=True)
    path = _path(db, learner)
    steps = _steps(session)
    if 1 <= position <= len(steps) and steps[position - 1].status == "done":
        db.commit()
        return _out(db, learner, session, path)
    _require_open(db, learner, session)
    pending = next((index for index, step in enumerate(steps, start=1) if step.status == "pending"), None)
    if position != pending:
        raise ApiError(409, ErrorCode.STEP_OUT_OF_ORDER, "finish the earlier steps first")
    warm_up = _load(db, learner, session)
    if not _step_finished(db, learner, path, session, steps[position - 1], warm_up):
        raise ApiError(409, ErrorCode.STEP_NOT_FINISHED, "this step is not finished yet")
    steps[position - 1] = steps[position - 1].model_copy(update={"status": "done"})
    session.steps = STEPS.dump_python(steps, mode="json")
    if all(step.status == "done" for step in steps):
        session.status, session.finished_at = "finished", now
    db.commit()
    return _out(db, learner, session, path, warm_up)


def export_rows(db: Session, user_id: uuid.UUID) -> list[StudySession]:
    return repo.list_sessions(db, user_id)
