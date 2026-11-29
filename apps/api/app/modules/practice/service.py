import logging
import uuid
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass
from datetime import datetime
from functools import cached_property

from sqlalchemy.orm import Session

from app.core.errors import ApiError, ErrorCode
from app.modules.content import service as content
from app.modules.practice import grading, repo, sets
from app.modules.practice.models import PracticeAttempt, PracticeRun
from app.modules.practice.schemas import (
    ActiveSetRun,
    AnswerIn,
    AnswerOut,
    PracticeAnswer,
    PracticeItem,
    PracticeSetKind,
    PracticeSetOut,
    PracticeSetsOut,
    PracticeSkill,
    ReturnedProgress,
    RunOut,
)

UNIT = "unit"
SET = "set"
SESSION_SET_SIZE = sets.SESSION_SET_SIZE
SKILLS: tuple[PracticeSkill, ...] = ("tense", "pattern")
log = logging.getLogger("app.practice")


@dataclass(frozen=True)
class Results:
    passed: bool
    fails: int
    best: tuple[int, int] | None


NO_RESULTS = Results(passed=False, fails=0, best=None)


@dataclass(frozen=True)
class RunTally:
    status: str
    right: int
    total: int
    done: int
    finished_at: datetime | None


@dataclass(frozen=True)
class _Tries:
    ids: list[str]
    first: dict[str, PracticeAttempt]
    second: dict[str, PracticeAttempt]
    returns: bool

    @classmethod
    def of(cls, ids: list[str], attempts: list[PracticeAttempt], returns: bool) -> "_Tries":
        visible = set(ids)
        tries = [attempt for attempt in attempts if attempt.item_id in visible]
        return cls(
            ids=ids,
            first={attempt.item_id: attempt for attempt in tries if attempt.attempt_no == 1},
            second={attempt.item_id: attempt for attempt in tries if attempt.attempt_no == 2},
            returns=returns,
        )

    def turn(self) -> sets.Turn | None:
        first = {item_id: attempt.outcome for item_id, attempt in self.first.items()}
        second = {item_id: attempt.outcome for item_id, attempt in self.second.items()}
        return sets.queue(self.ids, first, second, self.returns)

    def resolved(self) -> list[PracticeAttempt]:
        return [attempt for attempt in self.first.values() if attempt.outcome != "check"]

    def right(self) -> int:
        return sum(attempt.outcome in grading.RIGHT for attempt in self.resolved())

    def returned_ids(self) -> list[str]:
        first = {item_id: attempt.outcome for item_id, attempt in self.first.items()}
        return sets.returned(self.ids, first) if self.returns else []

    def position(self, turn: sets.Turn | None) -> int:
        return self.ids.index(turn.item_id) + 1 if turn and turn.attempt_no == 1 else len(self.ids)

    def returned(self, turn: sets.Turn | None) -> ReturnedProgress | None:
        if turn is None or turn.attempt_no == 1:
            return None
        returned = self.returned_ids()
        return ReturnedProgress(position=returned.index(turn.item_id) + 1, total=len(returned))

    def pending(self) -> PracticeAttempt | None:
        attempts = [*self.first.values(), *self.second.values()]
        return next((attempt for attempt in attempts if attempt.outcome == "check"), None)


@dataclass
class _Run:
    row: PracticeRun
    items: list[content.Item]
    attempts: list[PracticeAttempt]

    @property
    def tries(self) -> _Tries:
        return _Tries.of([item.id for item in self.items], self.attempts, self.row.kind == SET)

    def current(self) -> tuple[content.Item, int] | None:
        turn = self.tries.turn()
        return (self.item(turn.item_id), turn.attempt_no) if turn else None

    def find(self, attempt_id: uuid.UUID) -> PracticeAttempt | None:
        return next((attempt for attempt in self.attempts if attempt.id == attempt_id), None)

    def item(self, item_id: str) -> content.Item:
        found = next((item for item in self.items if item.id == item_id), None)
        if found is None:
            raise ApiError(409, ErrorCode.ITEM_NOT_IN_RUN, "this item is not in the run")
        return found


def _not_found() -> ApiError:
    return ApiError(404, ErrorCode.NOT_FOUND, "practice run not found")


def _conflict() -> ApiError:
    return ApiError(409, ErrorCode.ANSWER_CONFLICT, "this answer conflicts with a saved one")


def _not_active() -> ApiError:
    return ApiError(409, ErrorCode.RUN_NOT_ACTIVE, "this practice run is finished")


def _run_of(db: Session, catalog: content.Catalog, row: PracticeRun) -> _Run:
    attempts = repo.run_attempts(db, row.user_id, row.id)
    return _Run(row=row, items=content.items(db, catalog, row.item_ids), attempts=attempts)


def _load(db: Session, catalog: content.Catalog, user_id: uuid.UUID, run_id: uuid.UUID, lock: bool) -> _Run:
    row = repo.get_run(db, user_id, run_id, lock)
    if row is None:
        raise _not_found()
    return _run_of(db, catalog, row)


def _item_out(item: content.Item) -> PracticeItem:
    return PracticeItem.model_validate(
        {
            "id": item.id,
            "type": item.type,
            "prompt": item.prompt,
            "source": item.source,
            "options": list(item.options),
            "audience": item.audience,
        }
    )


def _answer_out(attempt: PracticeAttempt, item: content.Item, rule_en: str | None) -> PracticeAnswer:
    return PracticeAnswer.model_validate(
        {
            "id": attempt.id,
            "item_id": attempt.item_id,
            "outcome": attempt.outcome,
            "yours": attempt.answer,
            "sentence": grading.full_sentence(item),
            "why_vi": item.explain_vi,
            "rule_en": rule_en if attempt.outcome == "wrong" else None,
        }
    )


def _out(run: _Run) -> RunOut:
    tries = run.tries
    turn, pending = tries.turn(), tries.pending()
    return RunOut.model_validate(
        {
            "id": run.row.id,
            "kind": run.row.kind,
            "ref": run.row.ref,
            "status": run.row.status,
            "total": len(run.items),
            "done": len(tries.resolved()),
            "right": tries.right(),
            "position": tries.position(turn),
            "item": _item_out(run.item(turn.item_id)) if turn else None,
            "pending": _answer_out(pending, run.item(pending.item_id), None) if pending else None,
            "returned": tries.returned(turn),
        }
    )


def _rule_en(
    db: Session, catalog: content.Catalog, item: content.Item, attempt: PracticeAttempt
) -> str | None:
    if attempt.outcome != "wrong":
        return None
    unit = content.unit_of(db, catalog, item.unit_id)
    return unit.rule_en if unit else None


def _answered(db: Session, catalog: content.Catalog, run: _Run, attempt: PracticeAttempt) -> AnswerOut:
    item = run.item(attempt.item_id)
    return AnswerOut(answer=_answer_out(attempt, item, _rule_en(db, catalog, item, attempt)), run=_out(run))


def _finish_if_done(run: _Run, now: datetime) -> bool:
    tries = run.tries
    if run.row.status != repo.ACTIVE or not run.items or tries.turn() is not None:
        return False
    right, row = tries.right(), run.row
    row.item_ids = [item.id for item in run.items]
    row.right_count, row.finished_at = right, now
    if row.kind == SET:
        row.status = "done"
    else:
        row.status = "passed" if grading.passed(right, len(run.items)) else "failed"
    return True


def _settled(db: Session, run: _Run, now: datetime) -> _Run:
    if _finish_if_done(run, now):
        db.commit()
    return run


def _open_run(
    db: Session,
    catalog: content.Catalog,
    user_id: uuid.UUID,
    kind: str,
    ref: str,
    fresh: Callable[[], list[str]],
    now: datetime,
) -> tuple[RunOut, bool]:
    repo.lock_learner(db, user_id)
    active = repo.find_active(db, user_id, kind, ref)
    run = _run_of(db, catalog, active) if active else None
    if run is not None and not run.items:
        run.row.item_ids, run.row.started_at = fresh(), now
        repo.delete_attempts(db, user_id, run.row.id)
    elif run is not None and _finish_if_done(run, now):
        run = None
    row = run.row if run else repo.add_run(db, user_id, kind, ref, fresh(), now)
    db.flush()
    return _out(_run_of(db, catalog, row)), run is None


def start_run(
    db: Session,
    catalog: content.Catalog,
    user_id: uuid.UUID,
    kind: str,
    ref: str,
    item_ids: Sequence[str],
    now: datetime,
) -> tuple[RunOut, bool]:
    started = _open_run(db, catalog, user_id, kind, ref, lambda: list(item_ids), now)
    db.commit()
    return started


def run_out(
    db: Session, catalog: content.Catalog, user_id: uuid.UUID, run_id: uuid.UUID, now: datetime
) -> RunOut:
    return _out(_settled(db, _load(db, catalog, user_id, run_id, lock=True), now))


def active_run(
    db: Session, catalog: content.Catalog, user_id: uuid.UUID, kind: str, ref: str, now: datetime
) -> RunOut | None:
    row = repo.find_active(db, user_id, kind, ref)
    if row is None:
        return None
    run = _settled(db, _run_of(db, catalog, row), now)
    return _out(run) if run.row.status == repo.ACTIVE else None


def answer(
    db: Session,
    catalog: content.Catalog,
    user_id: uuid.UUID,
    run_id: uuid.UUID,
    body: AnswerIn,
    now: datetime,
) -> AnswerOut:
    run = _load(db, catalog, user_id, run_id, lock=True)
    stored = run.find(body.id)
    if stored is not None:
        if (stored.item_id, stored.answer) != (body.item_id, body.answer):
            raise _conflict()
        db.commit()
        return _answered(db, catalog, run, stored)
    if run.row.status != repo.ACTIVE:
        raise _not_active()
    current = run.current()
    is_current = current is not None and current[0].id == body.item_id
    answered = any(attempt.item_id == body.item_id for attempt in run.attempts)
    if run.tries.pending() is not None or (answered and not is_current):
        raise _conflict()
    if current is None or not is_current:
        raise ApiError(409, ErrorCode.ITEM_NOT_IN_RUN, "this item is not the current one")
    item, attempt_no = current
    if body.attempt_no is not None and body.attempt_no != attempt_no:
        raise _conflict()
    outcome = grading.grade(item, body.answer)
    attempt = repo.insert_attempt(
        db,
        {
            "id": body.id,
            "user_id": user_id,
            "run_id": run.row.id,
            "item_id": item.id,
            "item_version": item.version,
            "attempt_no": attempt_no,
            "answer": body.answer,
            "outcome": outcome,
            "graded_by": "rule",
            "answered_at": now,
        },
    )
    if attempt is None:
        db.rollback()
        raise _conflict()
    run.attempts.append(attempt)
    _finish_if_done(run, now)
    db.commit()
    log.info(
        "practice answer run=%s item=%s try=%s type=%s outcome=%s",
        run.row.id,
        item.id,
        attempt_no,
        item.type,
        outcome,
    )
    return _answered(db, catalog, run, attempt)


def self_check(
    db: Session,
    catalog: content.Catalog,
    user_id: uuid.UUID,
    run_id: uuid.UUID,
    answer_id: uuid.UUID,
    right: bool,
    now: datetime,
) -> AnswerOut:
    run = _load(db, catalog, user_id, run_id, lock=True)
    attempt = run.find(answer_id)
    if attempt is None:
        raise ApiError(404, ErrorCode.NOT_FOUND, "answer not found")
    outcome = "right" if right else "wrong"
    if attempt.graded_by == "self":
        if attempt.outcome != outcome:
            raise _conflict()
        db.commit()
        return _answered(db, catalog, run, attempt)
    if run.row.status != repo.ACTIVE:
        raise _not_active()
    if attempt.outcome != "check":
        raise _conflict()
    attempt.outcome, attempt.graded_by = outcome, "self"
    _finish_if_done(run, now)
    db.commit()
    log.info("practice self-check run=%s item=%s outcome=%s", run.row.id, attempt.item_id, outcome)
    return _answered(db, catalog, run, attempt)


@dataclass(frozen=True)
class SetChoice:
    set_id: str
    questions: int

    @property
    def minutes(self) -> int:
        return sets.minutes(self.questions)


class Shelf:
    def __init__(self, db: Session, catalog: content.Catalog, user_id: uuid.UUID, now: datetime) -> None:
        self.db, self.catalog, self.user_id, self.now = db, catalog, user_id, now

    @cached_property
    def index(self) -> list[content.IndexEntry]:
        return content.practice_index(self.db, self.catalog)

    @cached_property
    def visible(self) -> dict[str, content.IndexEntry]:
        return {entry.id: entry for entry in self.index}

    @cached_property
    def pools(self) -> dict[str, list[content.IndexEntry]]:
        return sets.pools(self.index)

    @cached_property
    def tries(self) -> dict[str, sets.FirstTry]:
        rows = repo.first_tries(self.db, self.user_id, self.now - sets.WINDOW)
        return {item_id: sets.FirstTry(item_id, outcome, at) for item_id, outcome, at in rows}

    def missed(self, size: int = sets.MISSED_SIZE) -> list[content.IndexEntry]:
        return sets.missed(self.tries, self.visible, size)

    def questions(self, set_id: str, size: int) -> list[content.IndexEntry] | None:
        if set_id == sets.MISSED:
            return self.missed(size)
        pool = self.pools.get(set_id)
        return sets.pick(pool, self.tries, size) if pool else None

    def tonight(self, level: str) -> SetChoice | None:
        missed = self.missed(sets.SESSION_SET_SIZE)
        if len(missed) >= sets.SESSION_MISSED_MIN:
            return SetChoice(set_id=sets.MISSED, questions=len(missed))
        pool = self.pools.get(level)
        return SetChoice(set_id=level, questions=min(sets.SESSION_SET_SIZE, len(pool))) if pool else None

    def available(self, set_id: str) -> bool:
        return bool(self.questions(set_id, sets.SESSION_SET_SIZE))


@dataclass(frozen=True)
class SetTally:
    finished: bool
    right: int
    total: int
    done: int
    returned: int
    empty: bool


def set_kind(set_id: str) -> PracticeSetKind:
    return "missed" if set_id == sets.MISSED else "level"


def _skills(entries: list[content.IndexEntry]) -> list[PracticeSkill]:
    kinds = {entry.unit_kind for entry in entries}
    return [skill for skill in SKILLS if skill in kinds]


def _set_out(
    set_id: str, questions: int, entries: list[content.IndexEntry], run: ActiveSetRun | None
) -> PracticeSetOut:
    return PracticeSetOut(
        id=set_id,
        kind=set_kind(set_id),
        level=None if set_id == sets.MISSED else set_id,
        skills=_skills(entries),
        questions=questions,
        minutes=sets.minutes(questions),
        run=run,
    )


def list_sets(db: Session, catalog: content.Catalog, user_id: uuid.UUID, now: datetime) -> PracticeSetsOut:
    shelf = Shelf(db, catalog, user_id, now)
    runs = repo.active_runs(db, user_id, SET)
    attempts = repo.attempts_of(db, user_id, [row.id for row in runs])
    active: dict[str, tuple[ActiveSetRun, list[content.IndexEntry]]] = {}
    for row in runs:
        ids = [item_id for item_id in row.item_ids if item_id in shelf.visible]
        tries = _Tries.of(ids, [attempt for attempt in attempts if attempt.run_id == row.id], returns=True)
        turn = tries.turn()
        if turn is not None:
            run = ActiveSetRun(id=row.id, position=tries.position(turn), total=len(ids))
            active[row.ref] = run, [shelf.visible[item_id] for item_id in ids]
    levels = dict.fromkeys(entry.level for entry in shelf.index)
    return PracticeSetsOut(
        missed=_card(sets.MISSED, shelf.missed(), sets.MISSED_SIZE, active),
        sets=[
            _card(level, shelf.pools.get(level, []), sets.SET_SIZE, active)
            for level in levels
            if level in shelf.pools or level in active
        ],
    )


def _card(
    set_id: str,
    entries: list[content.IndexEntry],
    size: int,
    active: dict[str, tuple[ActiveSetRun, list[content.IndexEntry]]],
) -> PracticeSetOut:
    if set_id in active:
        run, picked = active[set_id]
        return _set_out(set_id, run.total, picked, run)
    return _set_out(set_id, min(size, len(entries)), entries, None)


def open_set(
    db: Session, catalog: content.Catalog, user_id: uuid.UUID, set_id: str, size: int, now: datetime
) -> tuple[RunOut, bool]:
    shelf = Shelf(db, catalog, user_id, now)

    def fresh() -> list[str]:
        questions = shelf.questions(set_id, size)
        if questions is None:
            raise ApiError(404, ErrorCode.NOT_FOUND, "practice set not found")
        if not questions:
            raise ApiError(409, ErrorCode.NOTHING_TO_PRACTISE, "this set has no question to practise")
        return [entry.id for entry in questions]

    return _open_run(db, catalog, user_id, SET, set_id, fresh, now)


def start_set(
    db: Session, catalog: content.Catalog, user_id: uuid.UUID, set_id: str, now: datetime
) -> tuple[RunOut, bool]:
    started = open_set(db, catalog, user_id, set_id, sets.SET_SIZE, now)
    db.commit()
    return started


def set_tally(db: Session, shelf: Shelf, run_id: uuid.UUID) -> SetTally | None:
    row, attempts = repo.run_with_attempts(db, shelf.user_id, run_id)
    if row is None:
        return None
    ids = [item_id for item_id in row.item_ids if item_id in shelf.visible]
    tries = _Tries.of(ids, attempts, returns=True)
    return SetTally(
        finished=row.status != repo.ACTIVE or not ids or tries.turn() is None,
        right=tries.right(),
        total=len(ids),
        done=len(tries.resolved()),
        returned=len(tries.returned_ids()),
        empty=row.status == repo.ACTIVE and not ids,
    )


def unit_results(db: Session, user_id: uuid.UUID, unit_ids: Collection[str]) -> dict[str, Results]:
    if not unit_ids:
        return {}
    return {
        ref: Results(passed=passed, fails=fails, best=(right, total) if total else None)
        for ref, passed, fails, right, total in repo.results(db, user_id, UNIT, unit_ids)
    }


def recent_unit_runs(db: Session, user_id: uuid.UUID, unit_id: str, since: datetime) -> list[RunTally]:
    return [
        RunTally(status=status, right=right, total=total, done=done, finished_at=finished_at)
        for status, right, total, done, finished_at in repo.recent_runs(db, user_id, UNIT, unit_id, since)
    ]


def export_runs(db: Session, user_id: uuid.UUID) -> list[PracticeRun]:
    return repo.list_runs(db, user_id)


def export_attempts(db: Session, user_id: uuid.UUID) -> list[PracticeAttempt]:
    return repo.list_attempts(db, user_id)
