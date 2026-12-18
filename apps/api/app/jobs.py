from collections.abc import Callable
from typing import Literal

from app.core.container import Container
from app.modules.account import service as account
from app.modules.auth import service as auth
from app.modules.emails import service as emails
from app.modules.study import service as study

type JobName = Literal["drain-outbox", "cleanup", "purge", "remind"]


class JobRefusedError(Exception):
    pass


def _drain(container: Container) -> int:
    product = container.settings.product_name
    return emails.drain(container.session_factory, container.sender, container.clock, product)


def drain_outbox(container: Container) -> dict[str, int]:
    return {"sent": _drain(container)}


def cleanup(container: Container) -> dict[str, int]:
    with container.session_factory() as db:
        now = container.clock.now()
        result = {**auth.cleanup(db, now), **emails.cleanup(db, now)}
        db.commit()
        return result


def purge(container: Container) -> dict[str, int]:
    with container.session_factory() as db:
        result = account.purge(db, container.settings.origin, container.clock.now())
        auth.forget(db, result.emails)
        emails.forget(db, result.emails)
        db.commit()
    return {"reminded": result.reminded, "purged": len(result.emails), "outbox_sent": _drain(container)}


def remind(container: Container) -> dict[str, int]:
    settings = container.settings
    key = settings.reminder_link_key.get_secret_value()
    if not key:
        raise JobRefusedError("REMINDER_LINK_KEY is not set; reminders are off")
    with container.session_factory() as db:
        result = study.remind(db, settings.is_production, settings.origin, key, container.clock.now())
    return {
        "reminded": result.reminded,
        "skipped": result.skipped,
        "failed": result.failed,
        "outbox_sent": _drain(container),
    }


JOBS: dict[JobName, Callable[[Container], dict[str, int]]] = {
    "drain-outbox": drain_outbox,
    "cleanup": cleanup,
    "purge": purge,
    "remind": remind,
}
