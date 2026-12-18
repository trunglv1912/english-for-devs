import sys
from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo, available_timezones

from sqlalchemy import select, update

from app import cli
from app.core.container import build_container
from app.core.security import normalize_email
from app.modules.account.models import User, UserSettings
from tests.e2e_support.local_guard import local_settings

TIMES = ("20:30", "21:00", "21:30")
EARLIEST = timedelta(minutes=2)
LATEST = timedelta(minutes=70)


def evening_for(now: datetime) -> tuple[str, str]:
    for name in sorted(available_timezones()):
        if not name.startswith(("Asia/", "Europe/", "America/", "Australia/", "Pacific/", "Africa/")):
            continue
        zone = ZoneInfo(name)
        local = now.astimezone(zone)
        for chosen in TIMES:
            hour, minute = (int(part) for part in chosen.split(":"))
            since = local - datetime.combine(local.date(), time(hour, minute), tzinfo=zone)
            if EARLIEST <= since <= LATEST:
                return name, chosen
    raise SystemExit("no time zone is inside a reminder window right now")


def prepare(email: str) -> None:
    container = build_container(local_settings())
    try:
        with container.session_factory() as db:
            zone, chosen = evening_for(container.clock.now().astimezone(UTC))
            user_id = db.scalars(select(User.id).where(User.email == email)).one()
            db.execute(
                update(UserSettings)
                .where(UserSettings.user_id == user_id)
                .values(timezone=zone, reminder_time=chosen)
            )
            db.commit()
    finally:
        container.close()


if __name__ == "__main__":
    prepare(normalize_email(sys.argv[1]))
    cli.main(["remind"])
