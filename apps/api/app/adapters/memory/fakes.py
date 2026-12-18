from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from app.core.ports import Email, QueuedJob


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
    def enqueue(self, name: QueuedJob, run: Callable[[], object]) -> None:
        run()


class RecordingSqs:
    def __init__(self, error: Exception | None = None) -> None:
        self.sent: list[dict[str, str]] = []
        self._error = error

    def send_message(self, *, QueueUrl: str, MessageBody: str) -> object:  # noqa: N803
        if self._error is not None:
            raise self._error
        self.sent.append({"QueueUrl": QueueUrl, "MessageBody": MessageBody})
        return {}
