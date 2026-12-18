from dataclasses import dataclass
from typing import Protocol

from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.adapters.aws.sqs import SqsJobQueue
from app.adapters.memory.fakes import MemorySender
from app.adapters.smtp.sender import SmtpSender
from app.adapters.system.clock import SystemClock
from app.adapters.system.jobs import ThreadJobQueue
from app.core.config import Settings
from app.core.db import Timeouts, make_engine, make_session_factory
from app.core.ports import Clock, EmailSender, JobQueue


class ClosableJobQueue(JobQueue, Protocol):
    def close(self) -> None: ...


@dataclass(frozen=True)
class Container:
    settings: Settings
    engine: Engine
    session_factory: sessionmaker[Session]
    clock: Clock
    sender: EmailSender
    jobs: ClosableJobQueue

    def close(self) -> None:
        self.jobs.close()
        self.engine.dispose()


def build_sender(settings: Settings) -> EmailSender:
    if settings.email_provider == "memory":
        return MemorySender()
    return SmtpSender(
        settings.smtp_host,
        settings.smtp_port,
        settings.mail_from,
        settings.product_name,
        starttls=settings.smtp_starttls,
        username=settings.smtp_username,
        password=settings.smtp_password,
    )


def build_jobs(settings: Settings) -> ClosableJobQueue:
    if settings.job_queue == "sqs":
        return SqsJobQueue(settings.jobs_queue_url)
    return ThreadJobQueue()


def build_container(settings: Settings) -> Container:
    timeouts = Timeouts(
        statement_ms=settings.db_statement_timeout_ms,
        lock_ms=settings.db_lock_timeout_ms,
        connect_s=settings.db_connect_timeout_s,
    )
    engine = make_engine(settings.database_url, timeouts, settings.db_pool_overflow)
    return Container(
        settings=settings,
        engine=engine,
        session_factory=make_session_factory(engine),
        clock=SystemClock(),
        sender=build_sender(settings),
        jobs=build_jobs(settings),
    )
