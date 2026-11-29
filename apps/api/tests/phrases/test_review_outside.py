import uuid
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from app.core.container import Container
from app.modules.content import service as content
from app.modules.phrases import repo as phrases_repo
from app.modules.phrases import service as phrases
from app.modules.phrases.models import SrsCard
from app.modules.phrases.schemas import ReviewIn
from tests.conftest import client_with
from tests.phrases.conftest import card_of, cards, reviews
from tests.study.test_review import seed_due_cards
from tests.support import (
    OTHER_EMAIL,
    finish_session,
    onboard,
    phrase_queue,
    production,
    rate,
    rate_phrase,
    start_session,
    warm_up,
)

BUGS = "Bugs and testing"
MEETINGS = "Meetings"


def test_ac04_5_the_queue_serves_due_cards_oldest_then_weakest_in_batches(
    learner: TestClient, db: Session, evening: FixedClock
) -> None:
    order = seed_due_cards(db, evening.now())

    queue = phrase_queue(learner)

    assert (queue["topic"], queue["due"], queue["due_total"]) == (None, 200, 200)
    assert [card["item_id"] for card in queue["cards"]] == order[:10]
    assert all(card["direction"] == "produce" and not card["returns"] for card in queue["cards"])
    assert (queue["suggestion"], queue["next_due_days"], queue["paused"]) == (None, None, None)


def test_ac04_3_ac04_4_the_queue_filters_by_topic_and_shows_the_session_intervals(
    studied: TestClient,
) -> None:
    everything = phrase_queue(studied)
    meetings = phrase_queue(studied, MEETINGS)

    assert (everything["due"], everything["due_total"], len(everything["cards"])) == (10, 10, 10)
    assert (meetings["topic"], meetings["due"], meetings["due_total"]) == (MEETINGS, 2, 10)
    assert {card["topic"] for card in meetings["cards"]} == {MEETINGS}
    assert all(set(card["intervals"]) == {"again", "hard", "good", "easy"} for card in meetings["cards"])
    assert meetings["cards"][0]["source"] == "starter"


def test_ac04_3_a_rating_updates_the_card_and_writes_a_review_without_a_session(
    studied: TestClient, db: Session, evening: FixedClock
) -> None:
    card = phrase_queue(studied)["cards"][0]
    sessions_before = db.execute(text("SELECT id, status, steps FROM study_sessions")).all()
    db.rollback()
    cards_before = len(cards(db))

    response = rate_phrase(studied, card["id"], "good")

    assert response.status_code == 200, response.text
    queue = response.json()
    row = card_of(db, card["item_id"])
    assert row["due_at"] == evening.now() + timedelta(days=card["intervals"]["good"])
    assert (row["reps"], row["lapses"], row["suspended_at"]) == (2, 0, None)
    review = reviews(db)[-1]
    assert (review["session_id"], review["card_id"], review["rating"]) == (None, uuid.UUID(card["id"]), 3)
    assert (queue["due"], card["id"] in {item["id"] for item in queue["cards"]}) == (9, False)
    assert len(cards(db)) == cards_before
    assert db.execute(text("SELECT id, status, steps FROM study_sessions")).all() == sessions_before


def test_d81_an_again_outside_the_session_is_due_tomorrow_and_does_not_return(
    studied: TestClient, db: Session, evening: FixedClock
) -> None:
    card = phrase_queue(studied)["cards"][0]

    queue = rate_phrase(studied, card["id"], "again").json()

    assert card["id"] not in {item["id"] for item in queue["cards"]}
    row = card_of(db, card["item_id"])
    assert (row["lapses"], row["due_at"]) == (1, evening.now() + timedelta(days=1))


def test_br21_no_new_cards_come_from_the_queue(learner: TestClient, db: Session) -> None:
    queue = phrase_queue(learner)

    assert (queue["due"], queue["due_total"], queue["cards"]) == (0, 0, [])
    assert (queue["suggestion"], queue["next_due_days"]) == (None, None)
    assert cards(db) == []


def test_br21_an_introduced_card_not_yet_rated_is_not_due_outside(learner: TestClient, db: Session) -> None:
    learner.post("/api/study/sessions", json={})
    unrated = cards(db)[0]

    response = rate_phrase(learner, str(unrated["id"]), "good")

    assert phrase_queue(learner)["due_total"] == 0
    assert (response.status_code, response.json()["error"]["code"]) == (409, "card_not_due")


def test_x6_the_same_review_id_twice_changes_nothing(studied: TestClient, db: Session) -> None:
    card = phrase_queue(studied)["cards"][0]
    review_id = str(uuid.uuid4())

    first = rate_phrase(studied, card["id"], "good", review_id)
    before = card_of(db, card["item_id"])
    repeat = rate_phrase(studied, card["id"], "good", review_id)

    assert first.status_code == repeat.status_code == 200
    assert repeat.json() == first.json()
    assert card_of(db, card["item_id"]) == before
    assert len(reviews(db)) == 11


def test_x6_the_same_review_id_with_other_values_is_a_conflict(studied: TestClient, db: Session) -> None:
    first, second = phrase_queue(studied)["cards"][:2]
    review_id = str(uuid.uuid4())
    rate_phrase(studied, first["id"], "good", review_id)

    other_rating = rate_phrase(studied, first["id"], "easy", review_id)
    other_card = rate_phrase(studied, second["id"], "good", review_id)

    assert [other_rating.status_code, other_card.status_code] == [409, 409]
    assert {other_rating.json()["error"]["code"], other_card.json()["error"]["code"]} == {"review_conflict"}
    assert len(reviews(db)) == 11


def test_x6_a_warm_up_review_id_is_a_conflict_outside(learner: TestClient, db: Session) -> None:
    session = learner.post("/api/study/sessions", json={}).json()
    card_id = str(cards(db)[0]["id"])
    review_id = str(uuid.uuid4())
    warm = {"id": review_id, "card_id": card_id, "rating": "good"}
    assert learner.post(f"/api/study/sessions/{session['id']}/warm-up/reviews", json=warm).status_code == 200

    response = rate_phrase(learner, card_id, "good", review_id)

    assert (response.status_code, response.json()["error"]["code"]) == (409, "review_conflict")


def test_x6_a_card_rated_in_another_tab_is_no_longer_due(studied: TestClient) -> None:
    card = phrase_queue(studied)["cards"][0]
    assert rate_phrase(studied, card["id"], "good").status_code == 200

    second_tab = rate_phrase(studied, card["id"], "easy")

    assert (second_tab.status_code, second_tab.json()["error"]["code"]) == (409, "card_not_due")


def test_nfr08_another_learner_s_card_and_review_id_are_refused(
    studied: TestClient, other_client: TestClient, db: Session, sender: MemorySender
) -> None:
    card = phrase_queue(studied)["cards"][0]
    review_id = str(uuid.uuid4())
    rate_phrase(studied, card["id"], "good", review_id)
    onboard(other_client, db, sender, OTHER_EMAIL)

    foreign_card = rate_phrase(other_client, card["id"], "good")
    foreign_id = rate_phrase(other_client, phrase_queue(studied)["cards"][0]["id"], "good", review_id)
    queue = phrase_queue(other_client)

    assert (foreign_card.status_code, foreign_card.json()["error"]["code"]) == (404, "not_found")
    assert foreign_id.status_code == 404
    assert (queue["due_total"], queue["cards"]) == (0, [])
    assert len(reviews(db)) == 11


def test_l8_a_topic_with_nothing_due_suggests_the_topic_with_most_due(
    studied: TestClient, db: Session
) -> None:
    for card in phrase_queue(studied, MEETINGS)["cards"]:
        rate_phrase(studied, card["id"], "good")

    meetings = phrase_queue(studied, MEETINGS)
    unknown = phrase_queue(studied, "Not a topic")

    assert (meetings["due"], meetings["due_total"], meetings["cards"]) == (0, 8, [])
    assert (meetings["suggestion"], meetings["next_due_days"]) == (BUGS, None)
    assert (unknown["topic"], unknown["suggestion"]) == ("Not a topic", BUGS)


def test_l8_ties_go_to_the_topic_first_in_pack_order(studied: TestClient) -> None:
    for card in phrase_queue(studied, BUGS)["cards"][:6]:
        rate_phrase(studied, card["id"], "good")

    queue = phrase_queue(studied, "Not a topic")

    assert (queue["due_total"], queue["suggestion"]) == (4, BUGS)


def test_l8_nothing_due_anywhere_gives_the_days_to_the_next_review(
    learner: TestClient, db: Session, evening: FixedClock
) -> None:
    finish_session(learner)

    queue = phrase_queue(learner, BUGS)
    evening.advance(timedelta(days=1))
    tomorrow = phrase_queue(learner)

    assert (queue["due_total"], queue["suggestion"], queue["next_due_days"]) == (0, None, 2)
    assert tomorrow["next_due_days"] == 1


def test_d80_the_learner_may_review_past_40_cards_in_a_night(
    learner: TestClient, db: Session, evening: FixedClock
) -> None:
    seed_due_cards(db, evening.now())

    rated = 0
    queue = phrase_queue(learner)
    while rated < 45:
        response = rate_phrase(learner, queue["cards"][0]["id"], "easy")
        assert response.status_code == 200, response.text
        queue, rated = response.json(), rated + 1

    assert (queue["due"], len(queue["cards"])) == (155, 10)


def test_br14_production_shows_an_empty_queue_with_the_draft_pack(
    container: Container, db: Session, evening: FixedClock, sender: MemorySender
) -> None:
    prod = client_with(container, production(), evening, sender, base_url="https://testserver")
    onboard(prod, db, sender)

    queue = phrase_queue(prod)

    assert (queue["due_total"], queue["cards"], queue["next_due_days"]) == (0, [], None)


def test_topic_longer_than_64_characters_is_refused(learner: TestClient) -> None:
    response = learner.get("/api/phrases/review", params={"topic": "x" * 65})

    assert (response.status_code, response.json()["error"]["code"]) == (422, "invalid_request")


def test_the_routes_need_a_session(client: TestClient) -> None:
    assert client.get("/api/phrases/review").status_code == 401
    assert client.get("/api/phrases/library").status_code == 401


def rate_first_in_another_connection(
    monkeypatch: pytest.MonkeyPatch, container: Container, now: datetime, review_id: uuid.UUID
) -> None:
    real_lock = phrases_repo.lock_card

    def racing_lock(db: Session, user_id: uuid.UUID, card_id: uuid.UUID) -> SrsCard | None:
        monkeypatch.setattr(phrases_repo, "lock_card", real_lock)
        with container.session_factory() as other:
            body = ReviewIn(id=review_id, card_id=card_id, rating="good")
            catalog = content.catalog(other, False)
            phrases.rate(other, catalog, user_id, body, None, now + timedelta(hours=1), now)
        return real_lock(db, user_id, card_id)

    monkeypatch.setattr(phrases_repo, "lock_card", racing_lock)


def test_x6_a_warm_up_rating_racing_one_outside_is_refused(
    studied: TestClient,
    db: Session,
    container: Container,
    evening: FixedClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session = start_session(studied)
    card = next(card for card in warm_up(studied, session["id"])["cards"] if card["direction"] == "produce")
    rate_first_in_another_connection(monkeypatch, container, evening.now(), uuid.uuid4())

    response = rate(studied, session["id"], card["id"], "again")

    assert (response.status_code, response.json()["error"]["code"]) == (409, "card_not_in_queue")
    assert len(reviews(db)) == 11
    assert (card_of(db, card["item_id"])["reps"], card_of(db, card["item_id"])["lapses"]) == (2, 0)


def test_x6_two_posts_of_one_review_id_at_once_both_succeed(
    studied: TestClient,
    db: Session,
    container: Container,
    evening: FixedClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    card = phrase_queue(studied)["cards"][0]
    review_id = uuid.uuid4()
    rate_first_in_another_connection(monkeypatch, container, evening.now(), review_id)

    response = rate_phrase(studied, card["id"], "good", str(review_id))

    assert response.status_code == 200, response.text
    assert card["id"] not in {item["id"] for item in response.json()["cards"]}
    assert len(reviews(db)) == 11
    assert card_of(db, card["item_id"])["reps"] == 2
