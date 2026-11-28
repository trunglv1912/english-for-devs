from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from app.core.ports import Email


class MemorySender:
    def __init__(self) -> None:
        self.sent: list[Email] = []

    def send(self, email: Email) -> None:
        self.sent.append(email)


class FixedClock:
    def __init__(self, start: datetime | None = None) -> None:
        self.current = start or datetime.now(UTC)

    def now(self) -> datetime:
        return self.current

    def advance(self, delta: timedelta) -> None:
        self.current += delta


class InlineJobQueue:
    def enqueue(self, job: Callable[[], object]) -> None:
        job()

    def close(self) -> None:
        return None
