import logging
import uuid
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.errors import ApiError, ErrorCode
from app.modules.content import service as content
from app.modules.practice import grading, repo
from app.modules.practice.models import PracticeAttempt, PracticeRun
from app.modules.practice.schemas import AnswerIn, AnswerOut, PracticeAnswer, PracticeItem, RunOut

UNIT = "unit"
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


@dataclass
class _Run:
    row: PracticeRun
    items: list[content.Item]
    attempts: dict[str, PracticeAttempt]

    def resolved(self) -> list[PracticeAttempt]:
        return [
            attempt
            for item in self.items
            if (attempt := self.attempts.get(item.id)) is not None and attempt.outcome != "check"
        ]

    def right(self) -> int:
        return sum(attempt.outcome in grading.RIGHT for attempt in self.resolved())

    def current(self) -> content.Item | None:
        resolved = {attempt.item_id for attempt in self.resolved()}
        return next((item for item in self.items if item.id not in resolved), None)

    def pending(self) -> PracticeAttempt | None:
        visible = {item.id for item in self.items}
        return next(
            (a for a in self.attempts.values() if a.outcome == "check" and a.item_id in visible), None
        )

    def find(self, attempt_id: uuid.UUID) -> PracticeAttempt | None:
        return next((attempt for attempt in self.attempts.values() if attempt.id == attempt_id), None)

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
    attempts = {attempt.item_id: attempt for attempt in repo.run_attempts(db, row.user_id, row.id)}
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
    resolved = run.resolved()
    current, pending = run.current(), run.pending()
    return RunOut.model_validate(
        {
            "id": run.row.id,
            "kind": run.row.kind,
            "ref": run.row.ref,
            "status": run.row.status,
            "total": len(run.items),
            "done": len(resolved),
            "right": run.right(),
            "position": run.items.index(current) + 1 if current else len(run.items),
            "item": _item_out(current) if current else None,
            "pending": _answer_out(pending, run.item(pending.item_id), None) if pending else None,
        }
    )


def _rule_en(db: Session, catalog: content.Catalog, run: _Run, attempt: PracticeAttempt) -> str | None:
    if attempt.outcome != "wrong":
        return None
    unit = content.unit_of(db, catalog, run.row.ref)
    return unit.rule_en if unit else None


def _answered(db: Session, catalog: content.Catalog, run: _Run, attempt: PracticeAttempt) -> AnswerOut:
    item = run.item(attempt.item_id)
    return AnswerOut(answer=_answer_out(attempt, item, _rule_en(db, catalog, run, attempt)), run=_out(run))


def _finish_if_done(run: _Run, now: datetime) -> bool:
    if run.row.status != repo.ACTIVE or not run.items or run.current() is not None:
        return False
    right, row = run.right(), run.row
    row.item_ids = [item.id for item in run.items]
    row.right_count, row.finished_at = right, now
    row.status = "passed" if grading.passed(right, len(run.items)) else "failed"
    return True


def _settled(db: Session, run: _Run, now: datetime) -> _Run:
    if _finish_if_done(run, now):
        db.commit()
    return run


def start_run(
    db: Session,
    catalog: content.Catalog,
    user_id: uuid.UUID,
    kind: str,
    ref: str,
    item_ids: Sequence[str],
    now: datetime,
) -> tuple[RunOut, bool]:
    repo.lock_learner(db, user_id)
    active = repo.find_active(db, user_id, kind, ref)
    run = _run_of(db, catalog, active) if active else None
    if run is not None and not run.items:
        run.row.item_ids, run.row.started_at = list(item_ids), now
    elif run is not None and _finish_if_done(run, now):
        run = None
    row = run.row if run else repo.add_run(db, user_id, kind, ref, list(item_ids), now)
    db.commit()
    return _out(_run_of(db, catalog, row)), run is None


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
    if body.item_id in run.attempts or run.pending() is not None:
        raise _conflict()
    current = run.current()
    if current is None or current.id != body.item_id:
        raise ApiError(409, ErrorCode.ITEM_NOT_IN_RUN, "this item is not the current one")
    outcome = grading.grade(current, body.answer)
    attempt = repo.insert_attempt(
        db,
        {
            "id": body.id,
            "user_id": user_id,
            "run_id": run.row.id,
            "item_id": current.id,
            "item_version": current.version,
            "answer": body.answer,
            "outcome": outcome,
            "graded_by": "rule",
            "answered_at": now,
        },
    )
    if attempt is None:
        db.rollback()
        raise _conflict()
    run.attempts[current.id] = attempt
    _finish_if_done(run, now)
    db.commit()
    log.info(
        "practice answer run=%s item=%s type=%s outcome=%s", run.row.id, current.id, current.type, outcome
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
