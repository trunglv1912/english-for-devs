import logging
import math
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Final
from zoneinfo import ZoneInfo

from psycopg.errors import UniqueViolation
from pydantic import TypeAdapter
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ApiError, ErrorCode
from app.core.studyday import ONE_DAY, day_end, study_day
from app.modules.account import service as account
from app.modules.content import service as content
from app.modules.emails import service as emails
from app.modules.phrases import service as phrases
from app.modules.phrases.schemas import ReviewIn, WarmUpOut
from app.modules.practice import service as practice
from app.modules.practice.schemas import RunOut
from app.modules.study import repo
from app.modules.study.models import StudyReminder, StudySession
from app.modules.study.schemas import (
    CatchUp,
    Habit,
    Plan,
    PlanStep,
    PracticePlanStep,
    PracticeStudyStep,
    PracticeSummary,
    QuickOffer,
    SessionKind,
    SessionOut,
    StoredPractice,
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
    WelcomeBack,
)
from app.modules.tenses import service as tenses

log = logging.getLogger("app.study")

SECONDS_PER_CARD = 20
STRIP_DAYS = 14
MAX_FREEZES = 2
FREEZE_EVERY = 5
HISTORY_DAYS = 730
HISTORY = timedelta(days=HISTORY_DAYS)
QUICK_CARDS = 10
REMIND_WINDOW = emails.REMINDER_LIFETIME
REMIND_BATCH = 200
FULL: Final = "full"
QUICK: Final = "quick"
LONGEST_TIMED_SESSION = 60
ACTIVE_KEY = "ix_study_sessions_user_id"
STEPS = TypeAdapter(list[StoredStep])


def step_minutes(cards: int) -> int:
    return math.ceil(cards * SECONDS_PER_CARD / 60)


@dataclass(frozen=True)
class Replay:
    streak: int
    freezes: int
    counter: int
    frozen: frozenset[date]
    earned: frozenset[date]


def replay(days: Mapping[date, bool], today: date) -> Replay:
    streak = freezes = counter = 0
    frozen: set[date] = set()
    earned: set[date] = set()
    since = today - HISTORY
    day = min((day for day in days if since < day <= today), default=today + ONE_DAY)
    while day <= today:
        if day in days:
            streak += 1
            counter += 1 if days[day] else 0
            if counter == FREEZE_EVERY:
                counter = 0
                if freezes < MAX_FREEZES:
                    freezes += 1
                    earned.add(day)
        elif day < today and streak:
            if freezes:
                freezes -= 1
                frozen.add(day)
            else:
                streak = 0
        day += ONE_DAY
    return Replay(streak, freezes, counter, frozenset(frozen), frozenset(earned))


def habit(days: Mapping[date, bool], today: date, played: Replay | None = None) -> Habit:
    played = played or replay(days, today)
    monday = today - timedelta(days=today.weekday())
    strip = [today - timedelta(days=back) for back in reversed(range(STRIP_DAYS))]
    return Habit(
        streak_days=played.streak,
        week_done=sum(monday <= day <= today for day in days),
        strip=[day in days for day in strip],
        freezes=played.freezes,
        next_freeze_in=FREEZE_EVERY - played.counter,
        frozen=[day in played.frozen for day in strip],
    )


def welcome(days: Mapping[date, bool], today: date, played: Replay) -> WelcomeBack | None:
    past = [day for day in days if day < today]
    if today in days or today - ONE_DAY in days or not past:
        return None
    missed = (today - max(past)).days - 1
    if played.streak:
        return WelcomeBack(kind="freeze_kept", streak_days=played.streak, missed_days=missed)
    return WelcomeBack(kind="new_streak", streak_days=0, missed_days=missed)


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


def _counted(db: Session, user_id: uuid.UUID, today: date) -> dict[date, bool]:
    return repo.counted_days(db, user_id, today - HISTORY)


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


def _shelf(db: Session, learner: Learner, now: datetime) -> practice.Shelf:
    return practice.Shelf(db, learner.catalog, learner.user_id, now)


def _level(path: tenses.LearnerPath) -> str:
    entry = path.current or (path.entries[-1] if path.entries else None)
    return entry.unit.level if entry else content.START_LEVEL


def _tonight_set(shelf: practice.Shelf, path: tenses.LearnerPath) -> practice.SetChoice | None:
    return shelf.tonight(_level(path))


def _steps(session: StudySession) -> list[StoredStep]:
    return STEPS.validate_python(session.steps)


def _warm_up_cards(steps: list[StoredStep]) -> list[uuid.UUID]:
    return next((step.card_ids for step in steps if isinstance(step, StoredWarmUp)), [])


def _load(db: Session, learner: Learner, session: StudySession) -> phrases.WarmUp:
    card_ids = _warm_up_cards(_steps(session))
    return phrases.load_warm_up(
        db, learner.catalog, learner.user_id, session.id, card_ids, session.started_at
    )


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


def _practice_summary(step: StoredPractice, tally: practice.SetTally) -> PracticeSummary:
    return PracticeSummary(
        set_id=step.set_id,
        set_kind=practice.set_kind(step.set_id),
        right=tally.right,
        total=tally.total,
        returned=tally.returned,
    )


def _summary(
    db: Session,
    learner: Learner,
    session: StudySession,
    warm_up: phrases.WarmUp,
    tense: tuple[StoredTense, tenses.SessionStep] | None,
    practice_run: tuple[StoredPractice, practice.SetTally] | None,
    days: Mapping[date, bool] | None,
) -> Summary | None:
    if session.finished_at is None:
        return None
    days = _counted(db, learner.user_id, session.study_day) if days is None else days
    spent = math.ceil((session.finished_at - session.started_at) / timedelta(minutes=1))
    tomorrow = day_end(session.study_day + ONE_DAY, learner.zone)
    return Summary(
        **phrases.summary(warm_up).model_dump(),
        minutes_spent=spent if spent <= LONGEST_TIMED_SESSION else None,
        tomorrow_due=phrases.due_count(db, learner.catalog, learner.user_id, tomorrow),
        tense=_tense_summary(*tense) if tense else None,
        practice=_practice_summary(*practice_run) if practice_run else None,
        freeze_earned=session.study_day in replay(days, session.study_day).earned,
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


def _set_level(set_id: str) -> str | None:
    return None if practice.set_kind(set_id) == "missed" else set_id


def _tally(db: Session, shelf: practice.Shelf, step: StoredPractice) -> practice.SetTally | None:
    return practice.set_tally(db, shelf, step.run_id) if step.run_id else None


def _practice_step(
    position: int, step: StoredPractice, tally: practice.SetTally | None, shelf: practice.Shelf
) -> PracticeStudyStep:
    return PracticeStudyStep(
        position=position,
        kind=step.kind,
        status=step.status,
        minutes=step.minutes,
        set_id=step.set_id,
        set_kind=practice.set_kind(step.set_id),
        level=_set_level(step.set_id),
        total=tally.total if tally else step.questions,
        done=tally.done if tally else 0,
        run_id=step.run_id,
        available=tally is not None or shelf.available(step.set_id),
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
    shelf: practice.Shelf,
    warm_up: phrases.WarmUp | None = None,
    days: Mapping[date, bool] | None = None,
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
    sets = {
        position: (step, _tally(db, shelf, step))
        for position, step in enumerate(steps, start=1)
        if isinstance(step, StoredPractice)
    }
    out_steps: list[StudyStep] = []
    for position, step in enumerate(steps, start=1):
        if isinstance(step, StoredWarmUp):
            out_steps.append(_warm_up_step(position, step, progress))
        elif isinstance(step, StoredTense):
            out_steps.append(_tense_step(position, *tense[position]))
        else:
            out_steps.append(_practice_step(position, step, sets[position][1], shelf))
    practice_run = next(((step, tally) for step, tally in sets.values() if tally), None)
    return SessionOut(
        id=session.id,
        study_day=session.study_day,
        kind=session.kind,
        minutes=session.minutes,
        status=session.status,
        started_at=session.started_at,
        finished_at=session.finished_at,
        current=pending[0] if pending else None,
        minutes_left=sum(_minutes_left(step, progress) for step in steps),
        steps=out_steps,
        summary=_summary(db, learner, session, warm_up, next(iter(tense.values()), None), practice_run, days),
    )


def _plan(
    preview: phrases.QueuePreview, tonight: tenses.TenseStep | None, choice: practice.SetChoice | None
) -> Plan:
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
    if choice:
        steps.append(
            PracticePlanStep(
                kind="practice",
                minutes=choice.minutes,
                set_id=choice.set_id,
                set_kind=practice.set_kind(choice.set_id),
                level=_set_level(choice.set_id),
                questions=choice.questions,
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


def _quick_offer(preview: phrases.QueuePreview, plan: Plan) -> QuickOffer | None:
    if not preview.count or (len(plan.steps) == 1 and preview.count <= QUICK_CARDS):
        return None
    cards = min(preview.count, QUICK_CARDS)
    return QuickOffer(cards=cards, minutes=step_minutes(cards))


@dataclass(frozen=True)
class Tonight:
    preview: phrases.QueuePreview
    path: tenses.LearnerPath
    shelf: practice.Shelf

    def plan(self, db: Session, learner: Learner) -> Plan:
        return _plan(
            self.preview, tenses.tonight(db, learner.catalog, self.path), _tonight_set(self.shelf, self.path)
        )


def _tonight(db: Session, learner: Learner, now: datetime) -> Tonight:
    preview = phrases.preview_queue(
        db, learner.catalog, learner.user_id, learner.today, learner.tonight_ends, learner.new_per_day
    )
    return Tonight(preview=preview, path=_path(db, learner), shelf=_shelf(db, learner, now))


def today(db: Session, user_id: uuid.UUID, is_production: bool, now: datetime) -> TodayOut:
    learner = _learner(db, user_id, is_production, now)
    tonight = _tonight(db, learner, now)
    path, shelf = tonight.path, tonight.shelf
    active = repo.find_active(db, user_id, learner.today)
    finished = repo.latest_finished(db, user_id, learner.today)
    planned = finished is None
    plan = tonight.plan(db, learner) if planned else Plan(minutes=0, steps=[])
    days = _counted(db, user_id, learner.today)
    played = replay(days, learner.today)
    return TodayOut(
        study_day=learner.today,
        habit=habit(days, learner.today, played),
        plan=plan,
        catch_up=_catch_up(tonight.preview) if planned else None,
        active=_out(db, learner, active, path, shelf) if active else None,
        finished=_out(db, learner, finished, path, shelf, days=days) if finished else None,
        welcome=welcome(days, learner.today, played),
        quick=_quick_offer(tonight.preview, plan) if planned and active is None else None,
    )


def _planned_steps(
    card_ids: list[uuid.UUID],
    tonight: tenses.TenseStep | None,
    choice: practice.SetChoice | None,
    carried: StoredPractice | None = None,
) -> list[StoredStep]:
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
    if carried:
        steps.append(carried)
    elif choice:
        steps.append(
            StoredPractice(
                kind="practice",
                status="pending",
                minutes=choice.minutes,
                set_id=choice.set_id,
                questions=choice.questions,
                run_id=None,
            )
        )
    return steps


def _carried(session: StudySession | None) -> StoredPractice | None:
    steps = _steps(session) if session else []
    return next((step for step in steps if isinstance(step, StoredPractice) and step.run_id), None)


def _same_tense(session: StudySession, tonight: tenses.TenseStep | None) -> bool:
    stored = next((step for step in _steps(session) if isinstance(step, StoredTense)), None)
    planned = (tonight.unit_id, tonight.unit_step) if tonight else None
    return planned is None or (stored is not None and (stored.unit_id, stored.unit_step) == planned)


def _insert_session(
    db: Session,
    learner: Learner,
    steps: list[StoredStep],
    path: tenses.LearnerPath,
    shelf: practice.Shelf,
    kind: SessionKind,
    now: datetime,
) -> SessionOut:
    stored = STEPS.dump_python(steps, mode="json")
    session = repo.add_session(db, learner.user_id, learner.today, kind, learner.minutes, stored, now)
    db.commit()
    return _out(db, learner, session, path, shelf)


def _quick_cards(db: Session, learner: Learner, now: datetime) -> list[uuid.UUID]:
    known = phrases.preview_queue(
        db, learner.catalog, learner.user_id, learner.today, learner.tonight_ends, 0
    )
    room = max(QUICK_CARDS - known.due - known.fresh, 0)
    cards = phrases.build_queue(
        db,
        learner.catalog,
        learner.user_id,
        learner.today,
        learner.tonight_ends,
        min(learner.new_per_day, room),
        now,
    )
    return cards[:QUICK_CARDS]


def _plan_steps(
    db: Session,
    learner: Learner,
    path: tenses.LearnerPath,
    shelf: practice.Shelf,
    active: StudySession | None,
    kind: SessionKind,
    now: datetime,
) -> list[StoredStep] | None:
    if kind == QUICK:
        card_ids = _quick_cards(db, learner, now)
        return _planned_steps(card_ids, None, None) if card_ids or active is None else None
    card_ids = phrases.build_queue(
        db, learner.catalog, learner.user_id, learner.today, learner.tonight_ends, learner.new_per_day, now
    )
    tonight = tenses.tonight(db, learner.catalog, path)
    if active is not None and not card_ids and _same_tense(active, tonight):
        return None
    carried = _carried(active)
    return _planned_steps(card_ids, tonight, None if carried else _tonight_set(shelf, path), carried)


def start(
    db: Session,
    user_id: uuid.UUID,
    is_production: bool,
    restart: bool,
    now: datetime,
    kind: SessionKind = FULL,
) -> tuple[SessionOut, bool]:
    repo.lock_learner(db, user_id)
    learner = _learner(db, user_id, is_production, now)
    repo.expire_other_days(db, user_id, learner.today)
    active = repo.lock_active(db, user_id)
    path = _path(db, learner)
    shelf = _shelf(db, learner, now)
    if active is not None and not restart:
        db.commit()
        return _out(db, learner, active, path, shelf), False
    if repo.latest_finished(db, user_id, learner.today) is not None:
        raise ApiError(409, ErrorCode.NOTHING_TO_STUDY, "tonight's session is finished")
    steps = _plan_steps(db, learner, path, shelf, active, kind, now)
    if steps is None and active is not None:
        db.commit()
        return _out(db, learner, active, path, shelf), False
    if not steps:
        raise ApiError(409, ErrorCode.NOTHING_TO_STUDY, "nothing to study tonight")
    if active is not None:
        active.status = "discarded"
    try:
        return _insert_session(db, learner, steps, path, shelf, kind, now), True
    except IntegrityError as error:
        db.rollback()
        winner = repo.find_active(db, user_id, learner.today)
        lost_race = isinstance(error.orig, UniqueViolation) and error.orig.diag.constraint_name == ACTIVE_KEY
        if not lost_race or winner is None:
            raise
        return _out(db, learner, winner, path, shelf), False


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
    shelf: practice.Shelf,
) -> bool:
    if isinstance(step, StoredWarmUp):
        return not warm_up.progress().remaining
    if isinstance(step, StoredPractice):
        tally = _tally(db, shelf, step)
        return tally.finished if tally else not shelf.available(step.set_id)
    return tenses.step_done(
        db, learner.catalog, learner.user_id, path, step.unit_id, step.unit_step, session.started_at
    )


def _pending(steps: list[StoredStep]) -> int | None:
    return next((index for index, step in enumerate(steps, start=1) if step.status == "pending"), None)


def complete_step(
    db: Session, user_id: uuid.UUID, session_id: uuid.UUID, position: int, is_production: bool, now: datetime
) -> SessionOut:
    learner = _learner(db, user_id, is_production, now)
    session = _get_session(db, user_id, session_id, lock=True)
    path = _path(db, learner)
    shelf = _shelf(db, learner, now)
    steps = _steps(session)
    if 1 <= position <= len(steps) and steps[position - 1].status == "done":
        db.commit()
        return _out(db, learner, session, path, shelf)
    _require_open(db, learner, session)
    if position != _pending(steps):
        raise ApiError(409, ErrorCode.STEP_OUT_OF_ORDER, "finish the earlier steps first")
    warm_up = _load(db, learner, session)
    if not _step_finished(db, learner, path, session, steps[position - 1], warm_up, shelf):
        raise ApiError(409, ErrorCode.STEP_NOT_FINISHED, "this step is not finished yet")
    steps[position - 1] = steps[position - 1].model_copy(update={"status": "done"})
    session.steps = STEPS.dump_python(steps, mode="json")
    if all(step.status == "done" for step in steps):
        session.status, session.finished_at = "finished", now
    db.commit()
    return _out(db, learner, session, path, shelf, warm_up)


def start_practice(
    db: Session, user_id: uuid.UUID, session_id: uuid.UUID, is_production: bool, now: datetime
) -> tuple[RunOut, bool]:
    learner = _learner(db, user_id, is_production, now)
    session = _get_session(db, user_id, session_id, lock=True)
    _require_open(db, learner, session)
    steps = _steps(session)
    position = _pending(steps)
    step = steps[position - 1] if position else None
    if position is None or not isinstance(step, StoredPractice):
        raise ApiError(409, ErrorCode.STEP_OUT_OF_ORDER, "the practice step is not the current one")
    shelf = _shelf(db, learner, now)
    tally = _tally(db, shelf, step)
    if step.run_id is not None and not (tally and tally.empty and shelf.available(step.set_id)):
        run = practice.run_out(db, learner.catalog, user_id, step.run_id, now)
        db.commit()
        return run, False
    if not shelf.available(step.set_id):
        raise ApiError(409, ErrorCode.NOTHING_TO_PRACTISE, "nothing left to practise tonight")
    run, created = practice.open_set(
        db, learner.catalog, user_id, step.set_id, practice.SESSION_SET_SIZE, now
    )
    steps[position - 1] = step.model_copy(update={"run_id": run.id})
    session.steps = STEPS.dump_python(steps, mode="json")
    db.commit()
    return run, created


def export_rows(db: Session, user_id: uuid.UUID) -> list[StudySession]:
    return repo.list_sessions(db, user_id)


def export_reminders(db: Session, user_id: uuid.UUID) -> list[StudyReminder]:
    return repo.reminders_of(db, user_id)


def _plural(count: int, one: str, other: str) -> str:
    return f"{count} {one if count == 1 else other}"


def reminder_lines(plan: Plan) -> list[str]:
    lines: list[str] = []
    for step in plan.steps:
        if isinstance(step, WarmUpPlanStep):
            lines.append(f"Warm-up · {_plural(step.count, 'phrase', 'phrases')}")
        elif isinstance(step, TensePlanStep):
            lines.append(f"{step.title} · step {step.unit_step}")
        else:
            lines.append(_plural(step.questions, "practice question", "practice questions"))
    return lines


def in_window(reminder_time: str, zone: ZoneInfo, now: datetime) -> bool:
    hour, minute = (int(part) for part in reminder_time.split(":"))
    starts = datetime.combine(now.astimezone(zone).date(), time(hour, minute), tzinfo=zone).astimezone(UTC)
    return starts <= now < starts + REMIND_WINDOW


@dataclass(frozen=True)
class Reminded:
    reminded: int
    skipped: int
    failed: int = 0


def _candidate_learner(
    candidate: account.ReminderCandidate, catalog: content.Catalog, now: datetime
) -> Learner:
    zone = ZoneInfo(candidate.timezone)
    return Learner(
        user_id=candidate.user_id,
        zone=zone,
        minutes=candidate.session_minutes,
        new_per_day=candidate.new_phrases_per_day,
        catalog=catalog,
        today=study_day(now, zone),
    )


def _remind_one(
    db: Session,
    candidate: account.ReminderCandidate,
    catalog: content.Catalog,
    origin: str,
    key: str,
    now: datetime,
) -> bool:
    learner = _candidate_learner(candidate, catalog, now)
    if not in_window(candidate.reminder_time, learner.zone, now):
        return False
    repo.lock_learner(db, learner.user_id)
    if repo.has_session(db, learner.user_id, learner.today):
        db.rollback()
        return False
    plan = _tonight(db, learner, now).plan(db, learner)
    if not plan.steps or not repo.claim_reminder(db, learner.user_id, learner.today, now):
        db.rollback()
        return False
    links = account.reminder_links(key, origin, learner.user_id, now)
    payload = {
        "time": candidate.reminder_time,
        "lines": "\n".join(reminder_lines(plan)[:3]),
        "link": f"{origin}/today/",
        "change_link": links.change,
        "stop_link": links.stop,
    }
    emails.queue(db, "email.reminder", candidate.email, payload, now)
    db.commit()
    return True


def remind(db: Session, is_production: bool, origin: str, key: str, now: datetime) -> Reminded:
    catalog = content.catalog(db, is_production)
    db.commit()
    reminded = skipped = failed = 0
    after: uuid.UUID | None = None
    while True:
        batch = account.reminder_candidates(db, after, REMIND_BATCH)
        db.commit()
        for candidate in batch:
            try:
                sent = _remind_one(db, candidate, catalog, origin, key, now)
            except Exception as error:
                db.rollback()
                log.error("reminder failed user_id=%s error=%s", candidate.user_id, type(error).__name__)
                failed += 1
                sent = False
            if sent:
                reminded += 1
            else:
                skipped += 1
        if len(batch) < REMIND_BATCH:
            return Reminded(reminded=reminded, skipped=skipped, failed=failed)
        after = batch[-1].user_id
