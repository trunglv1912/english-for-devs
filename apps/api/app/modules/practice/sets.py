import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from app.modules.content.service import IndexEntry

SET_MIN = 7
SET_SIZE = 10
SESSION_SET_SIZE = 7
SESSION_MISSED_MIN = 3
MISSED_SIZE = 10
MIN_MINUTES = 2
WINDOW = timedelta(days=60)
MISSED = "missed"
TYPE_ORDER = ("choose", "fill", "rewrite")
NEVER = datetime.min.replace(tzinfo=UTC)


@dataclass(frozen=True)
class FirstTry:
    item_id: str
    outcome: str
    answered_at: datetime


@dataclass(frozen=True)
class Turn:
    item_id: str
    attempt_no: int


def minutes(questions: int) -> int:
    return max(MIN_MINUTES, math.ceil(questions / 2))


def pools(index: Sequence[IndexEntry]) -> dict[str, list[IndexEntry]]:
    by_level: dict[str, list[IndexEntry]] = {}
    for entry in index:
        by_level.setdefault(entry.level, []).append(entry)
    return {level: entries for level, entries in by_level.items() if len(entries) >= SET_MIN}


def _type_rank(item_type: str) -> tuple[int, str]:
    return (TYPE_ORDER.index(item_type), "") if item_type in TYPE_ORDER else (len(TYPE_ORDER), item_type)


def arrange(entries: Sequence[IndexEntry]) -> list[IndexEntry]:
    by_type: dict[str, list[IndexEntry]] = {}
    for entry in entries:
        by_type.setdefault(entry.type, []).append(entry)
    order = sorted(by_type, key=_type_rank)
    dealt: list[IndexEntry] = []
    for round_no in range(max((len(group) for group in by_type.values()), default=0)):
        dealt.extend(
            by_type[item_type][round_no] for item_type in order if round_no < len(by_type[item_type])
        )
    return dealt


def pick(pool: Sequence[IndexEntry], tries: Mapping[str, FirstTry], size: int) -> list[IndexEntry]:
    def unseen_first(entry: IndexEntry) -> tuple[bool, datetime, str]:
        last = tries.get(entry.id)
        return last is not None, last.answered_at if last else NEVER, entry.id

    return arrange(sorted(pool, key=unseen_first)[:size])


def missed(
    tries: Mapping[str, FirstTry], visible: Mapping[str, IndexEntry], size: int = MISSED_SIZE
) -> list[IndexEntry]:
    misses = sorted(
        (attempt for attempt in tries.values() if attempt.outcome == "wrong" and attempt.item_id in visible),
        key=lambda attempt: (attempt.answered_at, attempt.item_id),
    )
    return arrange([visible[attempt.item_id] for attempt in misses[:size]])


def returned(item_ids: Sequence[str], first: Mapping[str, str]) -> list[str]:
    return [item_id for item_id in item_ids if first.get(item_id) == "wrong"]


def queue(
    item_ids: Sequence[str], first: Mapping[str, str], second: Mapping[str, str], returns: bool
) -> Turn | None:
    new = next((item_id for item_id in item_ids if first.get(item_id, "check") == "check"), None)
    if new is not None:
        return Turn(new, 1)
    if not returns:
        return None
    again = next(
        (item_id for item_id in returned(item_ids, first) if second.get(item_id, "check") == "check"), None
    )
    return Turn(again, 2) if again is not None else None
