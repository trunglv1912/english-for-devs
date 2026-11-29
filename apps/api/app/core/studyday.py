from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

DAY_STARTS_AT = time(4)
ONE_DAY = timedelta(days=1)


def study_day(now: datetime, zone: ZoneInfo) -> date:
    return (now.astimezone(zone) - timedelta(hours=DAY_STARTS_AT.hour)).date()


def day_end(day: date, zone: ZoneInfo) -> datetime:
    return datetime.combine(day + ONE_DAY, DAY_STARTS_AT, tzinfo=zone).astimezone(UTC)
