import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import get_args

from sqlalchemy.orm import Session

from app.core.errors import ApiError, ErrorCode
from app.modules.content import service as content
from app.modules.practice import service as practice
from app.modules.practice.schemas import RunOut
from app.modules.tenses import repo
from app.modules.tenses.models import UnitProgress
from app.modules.tenses.schemas import (
    AckStep,
    BestScore,
    Lesson,
    LessonMistake,
    LessonPair,
    PathOut,
    PathUnit,
    StepKey,
    StepNumber,
    TenseUnitOut,
    UnitPractice,
    UnitRef,
    UnitState,
    UnitStepOut,
    UnitUse,
    Unlock,
)

STEPS: tuple[StepNumber, ...] = get_args(StepNumber)
STEP_KEYS: dict[StepNumber, StepKey] = dict(zip(STEPS, get_args(StepKey), strict=True))
PRACTICE: StepNumber = 3
PROGRESS_COLUMNS = {
    AckStep.CONCEPT: "concept_at",
    AckStep.EXAMPLES: "examples_at",
    AckStep.USE: "use_seen_at",
}
STEP_MINUTES: dict[StepNumber, int] = {1: 2, 2: 2, 4: 1}
MIN_PRACTICE_MINUTES = 2


@dataclass(frozen=True)
class Entry:
    unit: content.Unit
    number: int
    state: UnitState
    done_steps: frozenset[StepNumber]
    results: practice.Results

    @property
    def next_step(self) -> StepNumber | None:
        return next((step for step in STEPS if step not in self.done_steps), None)

    def ref(self) -> UnitRef:
        return UnitRef(id=self.unit.id, title=self.unit.title)


@dataclass(frozen=True)
class LearnerPath:
    entries: list[Entry]

    def find(self, unit_id: str) -> Entry | None:
        return next((entry for entry in self.entries if entry.unit.id == unit_id), None)

    def after(self, entry: Entry) -> Entry | None:
        return self.entries[entry.number] if entry.number < len(self.entries) else None

    @property
    def current(self) -> Entry | None:
        return next((entry for entry in self.entries if entry.state == "current"), None)


@dataclass(frozen=True)
class TenseStep:
    unit_id: str
    title: str
    level: str
    number: int
    unit_step: StepNumber
    step_key: StepKey
    minutes: int


@dataclass(frozen=True)
class SessionStep:
    title: str
    step_key: StepKey
    total: int
    done: int
    practice: practice.RunTally | None
    unit_done: bool
    opened: UnitRef | None


def _done_steps(row: UnitProgress | None, results: practice.Results) -> frozenset[StepNumber]:
    marks: dict[StepNumber, object] = {
        1: row and row.concept_at,
        2: row and row.examples_at,
        3: results.passed,
        4: row and row.use_seen_at,
    }
    return frozenset(step for step, mark in marks.items() if mark)


def learner_path(db: Session, catalog: content.Catalog, user_id: uuid.UUID) -> LearnerPath:
    units = content.tense_units(db, catalog)
    progress = {row.unit_id: row for row in repo.list_progress(db, user_id)}
    results = practice.unit_results(db, user_id, [unit.id for unit in units])
    entries: list[Entry] = []
    opened, has_current = True, False
    for number, unit in enumerate(units, start=1):
        result = results.get(unit.id, practice.NO_RESULTS)
        done_steps = _done_steps(progress.get(unit.id), result)
        state: UnitState = "locked"
        if opened and len(done_steps) == len(STEPS):
            state = "done"
        elif opened:
            state = "open" if has_current else "current"
            has_current = True
        entries.append(Entry(unit=unit, number=number, state=state, done_steps=done_steps, results=result))
        opened = result.passed
    return LearnerPath(entries=entries)


def _step(entry: Entry) -> StepNumber | None:
    return entry.next_step if entry.state in ("current", "open") else None


def path(db: Session, catalog: content.Catalog, user_id: uuid.UUID) -> PathOut:
    learner = learner_path(db, catalog, user_id)
    current = learner.current
    return PathOut(
        done=sum(entry.state == "done" for entry in learner.entries),
        total=len(learner.entries),
        current=current.unit.id if current else None,
        units=[
            PathUnit(
                id=entry.unit.id,
                level=entry.unit.level,
                number=entry.number,
                title=entry.unit.title,
                state=entry.state,
                step=_step(entry),
            )
            for entry in learner.entries
        ],
    )


def _open_entry(learner: LearnerPath, unit_id: str) -> Entry:
    entry = learner.find(unit_id)
    if entry is None:
        raise ApiError(404, ErrorCode.NOT_FOUND, "unit not found")
    if entry.state == "locked":
        raise ApiError(409, ErrorCode.UNIT_LOCKED, "pass the unit before this one first")
    return entry


def _lesson(unit: content.Unit) -> Lesson:
    return Lesson(
        rule_en=unit.rule_en,
        rule_vi=unit.rule_vi,
        form=list(unit.form),
        examples=list(unit.examples),
        mistakes=[LessonMistake(wrong=m.wrong, right=m.right, why_vi=m.why_vi) for m in unit.mistakes],
        pairs=[LessonPair(teammate=pair.teammate, client=pair.client) for pair in unit.pairs],
    )


def _unit_out(
    db: Session,
    catalog: content.Catalog,
    user_id: uuid.UUID,
    learner: LearnerPath,
    entry: Entry,
    now: datetime,
) -> TenseUnitOut:
    unit, results = entry.unit, entry.results
    following = learner.after(entry)
    return TenseUnitOut(
        id=unit.id,
        level=unit.level,
        number=entry.number,
        title=unit.title,
        goal=unit.goal,
        state=entry.state,
        step=_step(entry),
        steps=[UnitStepOut(n=step, key=STEP_KEYS[step], done=step in entry.done_steps) for step in STEPS],
        lesson=_lesson(unit),
        practice=UnitPractice(
            count=len(content.items(db, catalog, unit.practice_ids)),
            passed=results.passed,
            fails=results.fails,
            best=BestScore(right=results.best[0], total=results.best[1]) if results.best else None,
            run=practice.active_run(db, catalog, user_id, practice.UNIT, unit.id, now),
        ),
        use=UnitUse(prompt=unit.use, seen=4 in entry.done_steps),
        unlock=Unlock(
            practice_ok=results.passed, real_use_ok=False, next=following.ref() if following else None
        ),
    )


def unit(
    db: Session, catalog: content.Catalog, user_id: uuid.UUID, unit_id: str, now: datetime
) -> TenseUnitOut:
    learner = learner_path(db, catalog, user_id)
    return _unit_out(db, catalog, user_id, learner, _open_entry(learner, unit_id), now)


def _require_steps_before(entry: Entry, step: int) -> None:
    if any(earlier not in entry.done_steps for earlier in STEPS if earlier < step):
        raise ApiError(409, ErrorCode.STEP_OUT_OF_ORDER, "finish the earlier steps first")


def complete_step(
    db: Session, catalog: content.Catalog, user_id: uuid.UUID, unit_id: str, step: AckStep, now: datetime
) -> TenseUnitOut:
    learner = learner_path(db, catalog, user_id)
    entry = _open_entry(learner, unit_id)
    if step in entry.done_steps:
        return _unit_out(db, catalog, user_id, learner, entry, now)
    _require_steps_before(entry, step)
    repo.mark_step(db, user_id, unit_id, PROGRESS_COLUMNS[step], now)
    db.commit()
    return unit(db, catalog, user_id, unit_id, now)


def start_practice(
    db: Session, catalog: content.Catalog, user_id: uuid.UUID, unit_id: str, now: datetime
) -> tuple[RunOut, bool]:
    entry = _open_entry(learner_path(db, catalog, user_id), unit_id)
    _require_steps_before(entry, PRACTICE)
    items = content.items(db, catalog, entry.unit.practice_ids)
    if not items:
        raise ApiError(409, ErrorCode.NOTHING_TO_STUDY, "this unit has no practice yet")
    return practice.start_run(db, catalog, user_id, practice.UNIT, unit_id, [item.id for item in items], now)


def _item_count(db: Session, catalog: content.Catalog, entry: Entry) -> int:
    return len(content.items(db, catalog, entry.unit.practice_ids))


def tonight(db: Session, catalog: content.Catalog, learner: LearnerPath) -> TenseStep | None:
    entry = learner.current
    step = entry.next_step if entry else None
    if entry is None or step is None:
        return None
    minutes = STEP_MINUTES.get(step, 0)
    if step == PRACTICE:
        items = _item_count(db, catalog, entry)
        if not items:
            return None
        minutes = max(MIN_PRACTICE_MINUTES, items)
    return TenseStep(
        unit_id=entry.unit.id,
        title=entry.unit.title,
        level=entry.unit.level,
        number=entry.number,
        unit_step=step,
        step_key=STEP_KEYS[step],
        minutes=minutes,
    )


def step_done(
    db: Session,
    catalog: content.Catalog,
    user_id: uuid.UUID,
    learner: LearnerPath,
    unit_id: str,
    step: StepNumber,
    since: datetime,
) -> bool:
    entry = learner.find(unit_id)
    if entry is None or step in entry.done_steps:
        return True
    if step != PRACTICE:
        return False
    runs = practice.recent_unit_runs(db, user_id, unit_id, since)
    return any(run.status != "active" for run in runs) or not _item_count(db, catalog, entry)


def session_step(
    db: Session,
    catalog: content.Catalog,
    user_id: uuid.UUID,
    learner: LearnerPath,
    unit_id: str,
    step: StepNumber,
    since: datetime,
    until: datetime | None,
) -> SessionStep:
    entry = learner.find(unit_id)
    key = STEP_KEYS[step]
    if entry is None:
        return SessionStep(
            title=unit_id, step_key=key, total=1, done=1, practice=None, unit_done=False, opened=None
        )
    if step != PRACTICE:
        done = int(step in entry.done_steps)
        return SessionStep(
            title=entry.unit.title,
            step_key=key,
            total=1,
            done=done,
            practice=None,
            unit_done=entry.state == "done",
            opened=None,
        )
    runs = practice.recent_unit_runs(db, user_id, unit_id, since)
    finished = [run for run in runs if run.finished_at and (until is None or run.finished_at <= until)]
    last = finished[-1] if finished else None
    latest = runs[-1] if runs else None
    total = latest.total if latest else _item_count(db, catalog, entry)
    following = learner.after(entry)
    return SessionStep(
        title=entry.unit.title,
        step_key=key,
        total=total,
        done=latest.done if latest else total * (PRACTICE in entry.done_steps),
        practice=last,
        unit_done=entry.state == "done",
        opened=following.ref() if following and last and last.status == "passed" else None,
    )


def export_rows(db: Session, user_id: uuid.UUID) -> list[UnitProgress]:
    return repo.list_progress(db, user_id)
