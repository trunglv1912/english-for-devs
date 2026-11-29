from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from hypothesis import given
from hypothesis import strategies as st

from app.core import studyday
from app.modules.phrases import service as phrases
from app.modules.study import service as study

ZONES = ["Asia/Ho_Chi_Minh", "Europe/Berlin", "America/New_York", "Australia/Lord_Howe", "Pacific/Chatham"]
instants = st.datetimes(
    min_value=datetime(2020, 1, 1), max_value=datetime(2035, 12, 31), timezones=st.just(UTC)
)
zones = st.sampled_from(ZONES).map(ZoneInfo)
days = st.dates(min_value=date(2026, 1, 1), max_value=date(2026, 12, 31))


@given(now=instants, zone=zones)
def test_br16_x7_study_day_runs_from_4am_to_4am_local(now: datetime, zone: ZoneInfo) -> None:
    day = studyday.study_day(now, zone)

    assert studyday.day_end(day - timedelta(days=1), zone) <= now < studyday.day_end(day, zone)
    assert day == (now.astimezone(zone) - timedelta(hours=4)).date()


@pytest.mark.parametrize("zone", ZONES)
def test_br16_x7_0359_is_yesterday_and_0400_is_today(zone: str) -> None:
    tz = ZoneInfo(zone)
    for local_day in (date(2026, 3, 29), date(2026, 3, 8), date(2026, 11, 1), date(2026, 11, 28)):
        four = datetime(local_day.year, local_day.month, local_day.day, 4, tzinfo=tz).astimezone(UTC)

        assert studyday.study_day(four - timedelta(minutes=1), tz) == local_day - timedelta(days=1)
        assert studyday.study_day(four, tz) == local_day


def test_br16_dst_day_is_23_or_25_hours_long() -> None:
    berlin = ZoneInfo("Europe/Berlin")

    spring = studyday.day_end(date(2026, 3, 29), berlin) - studyday.day_end(date(2026, 3, 28), berlin)
    autumn = studyday.day_end(date(2026, 10, 25), berlin) - studyday.day_end(date(2026, 10, 24), berlin)

    assert (spring, autumn) == (timedelta(hours=24), timedelta(hours=24))
    assert studyday.day_end(date(2026, 3, 28), berlin) - studyday.day_end(
        date(2026, 3, 27), berlin
    ) == timedelta(hours=23)
    assert studyday.day_end(date(2026, 10, 24), berlin) - studyday.day_end(
        date(2026, 10, 23), berlin
    ) == timedelta(hours=25)


@given(counted=st.sets(days, max_size=60), today=days)
def test_br26_streak_week_and_strip_follow_the_counted_days(counted: set[date], today: date) -> None:
    habit = study.habit(counted, today)

    end = today if today in counted else today - timedelta(days=1)
    run = [end - timedelta(days=back) for back in range(habit.streak_days)]
    assert set(run) <= counted
    assert end - timedelta(days=habit.streak_days) not in counted
    monday = today - timedelta(days=today.weekday())
    assert habit.week_done == len({day for day in counted if monday <= day <= today})
    assert 0 <= habit.week_done <= today.weekday() + 1
    assert len(habit.strip) == 14
    assert habit.strip[-1] == (today in counted)
    assert habit.strip[-2] == (today - timedelta(days=1) in counted)


def test_br26_streak_ends_today_or_yesterday_else_zero() -> None:
    today = date(2026, 11, 28)
    three = {today - timedelta(days=offset) for offset in (1, 2, 3)}

    assert study.habit(three, today).streak_days == 3
    assert study.habit(three | {today}, today).streak_days == 4
    assert study.habit({today - timedelta(days=2)}, today).streak_days == 0


@pytest.mark.parametrize(
    ("days", "strength"), [(1, 1), (2, 2), (3, 2), (4, 3), (7, 3), (8, 4), (21, 4), (22, 5), (365, 5)]
)
def test_ac01_4_strength_maps_the_next_interval(days: int, strength: int) -> None:
    assert phrases.strength(days) == strength


def test_step_minutes_are_20_seconds_a_card_rounded_up() -> None:
    assert [study.step_minutes(cards) for cards in (0, 1, 3, 4, 6, 10, 40)] == [0, 1, 1, 2, 2, 4, 14]
