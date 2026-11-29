from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from hypothesis import given
from hypothesis import strategies as st

from app.core import studyday
from app.modules.phrases import service as phrases
from app.modules.study import service as study
from app.modules.study.schemas import WelcomeBack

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
    habit = study.habit(dict.fromkeys(counted, False), today)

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

    assert study.habit(dict.fromkeys(three, True), today).streak_days == 3
    assert study.habit(dict.fromkeys(three | {today}, True), today).streak_days == 4
    assert study.habit({today - timedelta(days=2): True}, today).streak_days == 0


@pytest.mark.parametrize(
    ("days", "strength"), [(1, 1), (2, 2), (3, 2), (4, 3), (7, 3), (8, 4), (21, 4), (22, 5), (365, 5)]
)
def test_ac01_4_strength_maps_the_next_interval(days: int, strength: int) -> None:
    assert phrases.strength(days) == strength


def test_step_minutes_are_20_seconds_a_card_rounded_up() -> None:
    assert [study.step_minutes(cards) for cards in (0, 1, 3, 4, 6, 10, 40)] == [0, 1, 1, 2, 2, 4, 14]


TODAY = date(2026, 11, 28)


def present[T](value: T | None) -> T:
    assert value is not None
    return value


def back(*offsets: int) -> list[date]:
    return [TODAY - timedelta(days=offset) for offset in offsets]


def full(*offsets: int) -> dict[date, bool]:
    return dict.fromkeys(back(*offsets), True)


def light(*offsets: int) -> dict[date, bool]:
    return dict.fromkeys(back(*offsets), False)


def test_br34_five_full_days_earn_a_freeze() -> None:
    four, five = study.habit(full(*range(1, 5)), TODAY), study.habit(full(*range(1, 6)), TODAY)

    assert (four.freezes, four.next_freeze_in) == (0, 1)
    assert (five.freezes, five.next_freeze_in, five.streak_days) == (1, 5, 5)
    assert study.replay(full(*range(1, 6)), TODAY).earned == {TODAY - timedelta(days=1)}


def test_br34_d86_at_most_two_freezes_and_the_counter_still_restarts() -> None:
    habit = study.habit(full(*range(1, 16)), TODAY)

    assert (habit.freezes, habit.next_freeze_in, habit.streak_days) == (2, 5, 15)
    assert len(study.replay(full(*range(1, 16)), TODAY).earned) == 2


def test_br34_light_days_keep_the_streak_but_do_not_earn() -> None:
    days = {**full(8, 7, 6, 5), **light(4, 3, 2), **full(1)}

    habit = study.habit(days, TODAY)

    assert (habit.streak_days, habit.freezes, habit.next_freeze_in) == (8, 1, 5)
    assert study.habit(light(*range(1, 11)), TODAY).freezes == 0


def test_br34_t2_one_missed_day_is_frozen_and_the_streak_keeps_its_number() -> None:
    days = full(7, 6, 5, 4, 3, 1)

    habit = study.habit(days, TODAY)

    assert (habit.streak_days, habit.freezes) == (6, 0)
    assert habit.frozen == [False] * 11 + [True, False, False]
    assert habit.strip[-3:] == [False, True, False]


def test_br34_two_missed_days_use_two_freezes_and_a_third_breaks_the_streak() -> None:
    kept = study.habit(full(*range(13, 3, -1), 1), TODAY)
    broken = study.habit(full(*range(14, 4, -1), 1), TODAY)

    assert (kept.streak_days, kept.freezes, present(kept.frozen)[-4:]) == (11, 0, [True, True, False, False])
    assert (broken.streak_days, broken.freezes) == (1, 0)
    assert present(broken.frozen)[-5:] == [True, True, False, False, False]


def test_br34_d86_a_freeze_is_spent_on_the_first_missed_day_even_if_a_later_one_breaks() -> None:
    played = study.replay(full(7, 6, 5, 4, 3), TODAY)

    assert (played.streak, played.freezes, played.frozen) == (0, 0, frozenset(back(2)))


def test_br34_d86_freeze_progress_survives_a_broken_streak() -> None:
    habit = study.habit({**full(10, 9, 8), **full(1)}, TODAY)

    assert (habit.streak_days, habit.freezes, habit.next_freeze_in) == (1, 0, 1)


def test_br34_br26_today_is_pending_until_it_is_counted() -> None:
    days = full(5, 4, 3, 2, 1)

    pending, counted = study.habit(days, TODAY), study.habit({**days, TODAY: True}, TODAY)

    assert (pending.streak_days, present(pending.frozen)[-1], counted.streak_days) == (5, False, 6)
    assert study.welcome(days, TODAY, study.replay(days, TODAY)) is None


def test_br34_a_missed_day_without_a_streak_uses_no_freeze() -> None:
    days = {**full(20, 19, 18, 17, 16), **full(10)}

    played = study.replay(days, TODAY)

    assert (played.streak, played.freezes) == (0, 0)
    assert played.frozen == set(back(15))


def test_br34_history_older_than_730_days_is_not_read() -> None:
    old = full(*range(735, 730, -1))

    assert study.replay(old, TODAY) == study.replay({}, TODAY)
    assert study.replay(full(*range(731, 725, -1)), TODAY).earned == set()


def test_br34_t2_welcome_back_says_which_happened() -> None:
    kept_days = full(6, 5, 4, 3, 2)
    new_days = full(10, 9)

    kept = study.welcome(kept_days, TODAY, study.replay(kept_days, TODAY))
    fresh = study.welcome(new_days, TODAY, study.replay(new_days, TODAY))

    assert kept == WelcomeBack(kind="freeze_kept", streak_days=5, missed_days=1)
    assert fresh == WelcomeBack(kind="new_streak", streak_days=0, missed_days=8)
    assert study.welcome({}, TODAY, study.replay({}, TODAY)) is None
    assert study.welcome({**new_days, TODAY: False}, TODAY, study.replay(new_days, TODAY)) is None
    assert study.welcome(full(1), TODAY, study.replay(full(1), TODAY)) is None


histories = st.dictionaries(
    st.integers(min_value=0, max_value=120).map(lambda offset: TODAY - timedelta(days=offset)),
    st.booleans(),
    max_size=90,
)


@given(days=histories)
def test_br34_freezes_stay_in_range_and_never_cover_a_counted_day(days: dict[date, bool]) -> None:
    played = study.replay(days, TODAY)
    habit = study.habit(days, TODAY, played)

    assert 0 <= played.freezes <= study.MAX_FREEZES
    assert not played.frozen & set(days)
    assert all(day < TODAY for day in played.frozen)
    assert played.streak <= len(days)
    assert 1 <= present(habit.next_freeze_in) <= study.FREEZE_EVERY
    assert len(present(habit.frozen)) == len(habit.strip) == 14
    assert not any(
        frozen and counted for frozen, counted in zip(present(habit.frozen), habit.strip, strict=True)
    )
    assert played.earned <= {day for day, is_full in days.items() if is_full}


@given(
    length=st.integers(min_value=1, max_value=40),
    kinds=st.lists(st.booleans(), min_size=40, max_size=40),
    today_counted=st.booleans(),
)
def test_br34_with_no_missed_day_the_streak_is_the_spec_003_streak(
    length: int, kinds: list[bool], today_counted: bool
) -> None:
    end = TODAY if today_counted else TODAY - timedelta(days=1)
    days = {end - timedelta(days=offset): kinds[offset] for offset in range(length)}

    played = study.replay(days, TODAY)

    assert played.streak == length
    assert played.frozen == set()
