import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Any, Literal

import pytest
from fastapi.testclient import TestClient
from hypothesis import given
from hypothesis import strategies as st
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from app.modules.phrases import service as phrases
from app.modules.phrases.models import SrsCard
from app.modules.phrases.scheduler import RATINGS
from tests.phrases.conftest import card_of, set_card
from tests.support import (
    OTHER_EMAIL,
    complete,
    onboard,
    phrase_library,
    phrase_queue,
    rate,
    rate_all,
    rate_phrase,
    resume_card,
    start_session,
    warm_up,
)

NOW = datetime(2026, 11, 28, 14, 30, tzinfo=UTC)
UNTIL = NOW + timedelta(hours=6)
AGAIN, GOOD = 1, 3
LEECH = "A2-W-T1-01"
Action = Literal["again", "hard", "good", "easy", "resume"]
actions = st.lists(st.sampled_from([*RATINGS, "resume"]), max_size=60)


def new_card() -> SrsCard:
    return SrsCard(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        item_kind="word",
        item_id=LEECH,
        introduced_on=date(2026, 11, 28),
        due_at=NOW,
        state=1,
        step=None,
        stability=None,
        difficulty=None,
        last_review_at=None,
        reps=0,
        lapses=0,
        suspended_at=None,
    )


@pytest.mark.parametrize(("lapses", "paused"), [(5, True), (11, True), (17, True), (6, False), (9, False)])
def test_br33_every_6th_lapse_pauses_and_none_between(lapses: int, paused: bool) -> None:
    assert phrases.leech_step(lapses, reps=10, rating=AGAIN) == (lapses + 1, paused)


def test_br33_a_first_sight_again_and_a_good_are_not_lapses() -> None:
    assert phrases.leech_step(5, reps=0, rating=AGAIN) == (5, False)
    assert phrases.leech_step(5, reps=4, rating=GOOD) == (5, False)


def test_word_state_follows_the_card_fields() -> None:
    card = new_card()

    assert phrases.word_state(None, UNTIL) == "new"
    assert phrases.word_state(card, UNTIL) == "learning"
    card.reps = 1
    assert phrases.word_state(card, UNTIL) == "due"
    card.due_at = UNTIL
    assert phrases.word_state(card, UNTIL) == "learning"
    card.suspended_at = NOW
    assert phrases.word_state(card, UNTIL) == "paused"


@given(steps=actions)
def test_br33_property_pause_exactly_on_a_6th_lapse_and_resume_restarts_the_count(
    steps: list[Action],
) -> None:
    card, now = new_card(), NOW
    for action in steps:
        lapses_before, reps_before = card.lapses, card.reps
        if action == "resume":
            phrases.unpause(card, now)
            assert card.suspended_at is None
            assert card.lapses == lapses_before
            continue
        if card.suspended_at is not None:
            continue
        phrases.apply_rating(card, action, now)
        lapse = action == "again" and reps_before > 0
        assert card.lapses == lapses_before + lapse
        assert (card.suspended_at is not None) == (lapse and card.lapses % phrases.LEECH_LAPSES == 0)
        if card.suspended_at is not None:
            assert card.suspended_at == now
            assert not phrases.is_due(card, card.due_at + timedelta(days=400))
            assert phrases.word_state(card, card.due_at + timedelta(days=400)) == "paused"
        now = max(now, card.due_at) + timedelta(hours=1)


@given(extra=st.integers(min_value=1, max_value=5))
def test_br33_property_resume_then_6_more_lapses_pauses_again(extra: int) -> None:
    card, now = new_card(), NOW
    phrases.apply_rating(card, "good", now)
    for _ in range(phrases.LEECH_LAPSES):
        now = card.due_at
        phrases.apply_rating(card, "again", now)
    assert card.suspended_at == now
    phrases.unpause(card, now)
    for _ in range(phrases.LEECH_LAPSES - 1):
        now = card.due_at
        phrases.apply_rating(card, "again", now)
        assert card.suspended_at is None
    for _ in range(extra):
        now = card.due_at
        phrases.apply_rating(card, "good", now)
    now = card.due_at
    phrases.apply_rating(card, "again", now)

    assert (card.lapses, card.suspended_at) == (12, now)


@pytest.fixture
def leech(studied: TestClient, db: Session) -> dict[str, Any]:
    set_card(db, LEECH, lapses=5)
    return next(card for card in phrase_queue(studied)["cards"] if card["item_id"] == LEECH)


def test_l7_br33_a_6th_lapse_outside_the_session_pauses_the_card(
    studied: TestClient, db: Session, evening: FixedClock, leech: dict[str, Any]
) -> None:
    review_id = str(uuid.uuid4())

    queue = rate_phrase(studied, leech["id"], "again", review_id).json()
    replay = rate_phrase(studied, leech["id"], "again", review_id).json()

    paused = {"card_id": leech["id"], "term": leech["term"], "lapses": 6}
    assert (queue["paused"], replay["paused"]) == (paused, paused)
    assert (queue["due_total"], leech["id"] in {card["id"] for card in queue["cards"]}) == (9, False)
    row = card_of(db, LEECH)
    assert (row["suspended_at"], row["lapses"]) == (evening.now(), 6)
    word = next(word for word in phrase_library(studied)["words"] if word["item_id"] == LEECH)
    assert (word["state"], word["lapses"]) == ("paused", 6)
    again = rate_phrase(studied, leech["id"], "good")
    assert (again.status_code, again.json()["error"]["code"]) == (409, "card_not_due")


def test_l7_a_rating_that_does_not_pause_carries_no_notice(
    studied: TestClient, leech: dict[str, Any]
) -> None:
    assert rate_phrase(studied, leech["id"], "good").json()["paused"] is None


def test_l7_br33_a_6th_lapse_in_the_warm_up_pauses_and_the_card_does_not_return(
    studied: TestClient, db: Session
) -> None:
    set_card(db, LEECH, lapses=5)
    session = start_session(studied)
    cards = warm_up(studied, session["id"])["cards"]
    card = next(card for card in cards if card["item_id"] == LEECH)
    review_id = str(uuid.uuid4())

    after = rate(studied, session["id"], card["id"], "again", review_id).json()
    replay = rate(studied, session["id"], card["id"], "again", review_id).json()

    assert after["paused"] == {"card_id": card["id"], "term": card["term"], "lapses": 6}
    assert replay["paused"] == after["paused"]
    assert card["id"] not in {item["id"] for item in after["cards"]}
    assert (after["total"], after["done"], len(after["cards"])) == (len(cards), 1, len(cards) - 1)
    assert warm_up(studied, session["id"])["paused"] is None
    refused = rate(studied, session["id"], card["id"], "good")
    assert (refused.status_code, refused.json()["error"]["code"]) == (409, "card_not_in_queue")


def test_l7_br33_a_card_paused_tonight_stays_out_of_the_warm_up_after_resume(
    studied: TestClient, db: Session
) -> None:
    set_card(db, LEECH, lapses=5)
    session = start_session(studied)
    card = next(card for card in warm_up(studied, session["id"])["cards"] if card["item_id"] == LEECH)
    rate(studied, session["id"], card["id"], "again")
    rate_all(studied, session["id"])
    assert complete(studied, session["id"]).status_code == 200

    assert resume_card(studied, card["id"]).status_code == 200
    after = warm_up(studied, session["id"])
    rated_again = rate(studied, session["id"], card["id"], "good")

    assert (after["done"], after["total"], after["cards"]) == (after["total"], after["total"], [])
    assert (rated_again.status_code, rated_again.json()["error"]["code"]) == (409, "card_not_in_queue")
    assert card["id"] in {item["id"] for item in phrase_queue(studied)["cards"]}


def test_br33_resume_keeps_the_strength_shown_in_the_library(
    studied: TestClient, db: Session, evening: FixedClock, leech: dict[str, Any]
) -> None:
    set_card(db, LEECH, stability=60.0)
    rate_phrase(studied, leech["id"], "again")
    paused = next(word for word in phrase_library(studied)["words"] if word["item_id"] == LEECH)
    evening.advance(timedelta(hours=12))

    resumed = resume_card(studied, leech["id"]).json()

    assert paused["state"] == "paused"
    assert paused["strength"] >= 2
    assert resumed["strength"] == paused["strength"]


def test_l7_a_paused_card_leaves_today_s_count_and_a_new_warm_up(
    studied: TestClient, db: Session, evening: FixedClock
) -> None:
    set_card(db, LEECH, suspended_at=evening.now(), lapses=6)

    plan = studied.get("/api/study/today").json()["plan"]["steps"][0]
    session = start_session(studied)

    assert (plan["due"], plan["count"]) == (9, 19)
    assert LEECH not in {card["item_id"] for card in warm_up(studied, session["id"])["cards"]}


def test_l7_bring_it_back_makes_the_card_due_today_and_keeps_its_lapses(
    studied: TestClient, db: Session, evening: FixedClock, leech: dict[str, Any]
) -> None:
    rate_phrase(studied, leech["id"], "again")
    evening.advance(timedelta(hours=1))

    first = resume_card(studied, leech["id"])
    second = resume_card(studied, leech["id"])

    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()
    word = first.json()
    assert (word["state"], word["card_id"], word["lapses"], word["next_review_days"]) == (
        "due",
        leech["id"],
        6,
        0,
    )
    row = card_of(db, LEECH)
    assert (row["suspended_at"], row["due_at"], row["lapses"]) == (None, evening.now(), 6)
    assert leech["id"] in {card["id"] for card in phrase_queue(studied)["cards"]}


def test_l7_resume_of_an_active_card_returns_it_as_it_is(
    studied: TestClient, db: Session, leech: dict[str, Any]
) -> None:
    before = card_of(db, LEECH)

    response = resume_card(studied, leech["id"])

    assert (response.status_code, response.json()["state"]) == (200, "due")
    assert card_of(db, LEECH) == before


def test_l7_after_resume_the_12th_lapse_pauses_again(
    studied: TestClient, db: Session, leech: dict[str, Any]
) -> None:
    rate_phrase(studied, leech["id"], "again")
    resume_card(studied, leech["id"])
    set_card(db, LEECH, lapses=11)

    queue = rate_phrase(studied, leech["id"], "again").json()

    assert queue["paused"] == {"card_id": leech["id"], "term": leech["term"], "lapses": 12}


def test_nfr08_another_learner_cannot_resume_a_card(
    studied: TestClient, other_client: TestClient, db: Session, sender: MemorySender, leech: dict[str, Any]
) -> None:
    rate_phrase(studied, leech["id"], "again")
    onboard(other_client, db, sender, OTHER_EMAIL)

    response = resume_card(other_client, leech["id"])

    assert (response.status_code, response.json()["error"]["code"]) == (404, "not_found")
    assert card_of(db, LEECH)["suspended_at"] is not None
    assert resume_card(studied, str(uuid.uuid4())).status_code == 404


def test_nfr05_the_export_carries_the_pause(
    studied: TestClient, evening: FixedClock, leech: dict[str, Any]
) -> None:
    rate_phrase(studied, leech["id"], "again")

    exported = {row["id"]: row for row in studied.get("/api/me/export").json()["srs_cards"]}

    assert exported[leech["id"]]["suspended_at"] is not None
    assert datetime.fromisoformat(exported[leech["id"]]["suspended_at"]) == evening.now()
