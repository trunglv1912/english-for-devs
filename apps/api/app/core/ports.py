from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol


@dataclass(frozen=True)
class Email:
    to: str
    subject: str
    text: str
    html: str


class EmailSender(Protocol):
    def send(self, email: Email) -> None: ...


class Clock(Protocol):
    def now(self) -> datetime: ...


type QueuedJob = Literal["drain-outbox"]


class JobQueue(Protocol):
    def enqueue(self, name: QueuedJob, run: Callable[[], object]) -> None: ...
