from datetime import UTC, datetime

import pytest

from app.adapters.memory.fakes import FixedClock

EVENING = datetime(2026, 11, 28, 14, 30, tzinfo=UTC)


@pytest.fixture(autouse=True)
def evening(clock: FixedClock, seeded: dict[str, int]) -> FixedClock:
    clock.current = EVENING
    return clock
