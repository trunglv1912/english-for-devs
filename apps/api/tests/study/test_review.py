import json
import uuid
from datetime import datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from tests.support import (
    OTHER_EMAIL,
    complete,
    do_tense_step,
    finish_session,
    onboard,
    phrase_queue,
    rate,
    rate_all,
    rate_phrase,
    start_session,
    warm_up,
)

DUE_CARDS = 200


def card_row(db: Session, card_id: str) -> dict[str, object]:
    row = db.execute(text("SELECT * FROM srs_cards WHERE id = :id"), {"id": card_id}).mappings().one()
    db.rollback()
    return dict(row)


def review_count(db: Session) -> int:
    count = db.scalar(text("SELECT count(*) FROM srs_reviews"))
    db.rollback()
    return int(count or 0)


def test_ac04_3_each_rating_schedules_the_interval_on_its_button(
    learner: TestClient, db: Session, evening: FixedClock
) -> None:
    session = start_session(learner)
    cards = warm_up(learner, session["id"])["cards"][:4]

    for card, rating in zip(cards, ("again", "hard", "good", "easy"), strict=True):
        assert rate(learner, session["id"], card["id"], rating).status_code == 200
        row = card_row(db, card["id"])
        assert row["due_at"] == evening.now() + timedelta(days=card["intervals"][rating])
        assert (row["reps"], row["lapses"], row["state"]) == (1, 0, 2)
    assert cards[0]["intervals"] == {"again": 1, "hard": 1, "good": 2, "easy": 8}


def test_br24_ac04_4_ac04_2_first_sight_recognises_then_produces(learner: TestClient) -> None:
    session = start_session(learner)
    card = warm_up(learner, session["id"])["cards"][0]

    returned = rate(learner, session["id"], card["id"], "again").json()["cards"][-1]

    assert (card["direction"], card["seen"], card["source"], card["returns"]) == (
        "recognise",
        0,
        "starter",
        False,
    )
    assert (card["item_id"], card["topic"]) == ("A2-W-T1-01", "Bugs and testing")
    assert set(card) >= {"term", "pos", "meaning_vi", "example", "collocations", "register"}
    assert all(card[field] for field in ("term", "pos", "meaning_vi", "example", "collocations", "register"))
    assert (returned["id"], returned["direction"], returned["seen"]) == (card["id"], "produce", 1)


def test_br23_again_returns_the_card_once_at_the_end(learner: TestClient) -> None:
    session = start_session(learner)
    first, second = warm_up(learner, session["id"])["cards"][:2]

    after_again = rate(learner, session["id"], first["id"], "again").json()
    after_next = rate(learner, session["id"], second["id"], "good").json()
    rate_all(learner, session["id"], "again")
    returning = warm_up(learner, session["id"])
    rate_all(learner, session["id"], "again")
    after_all = warm_up(learner, session["id"])

    assert (after_again["total"], after_again["done"], len(after_again["cards"])) == (10, 0, 10)
    assert after_again["cards"][-1] == {**after_again["cards"][-1], "id": first["id"], "returns": True}
    assert [card["returns"] for card in after_again["cards"]] == [False] * 9 + [True]
    assert after_next["done"] == 1
    assert len(returning["cards"]) == 8
    assert all(card["returns"] for card in returning["cards"])
    assert after_all == {"total": 10, "done": 10, "cards": [], "paused": None}


def test_x6_the_same_review_id_twice_changes_nothing(learner: TestClient, db: Session) -> None:
    session = start_session(learner)
    card = warm_up(learner, session["id"])["cards"][0]
    review_id = str(uuid.uuid4())

    first = rate(learner, session["id"], card["id"], "good", review_id)
    before = card_row(db, card["id"])
    repeat = rate(learner, session["id"], card["id"], "good", review_id)

    assert first.status_code == repeat.status_code == 200
    assert repeat.json() == first.json()
    assert card_row(db, card["id"]) == before
    assert review_count(db) == 1


def test_x6_the_same_review_id_with_another_rating_is_a_conflict(learner: TestClient, db: Session) -> None:
    session = start_session(learner)
    first, second = warm_up(learner, session["id"])["cards"][:2]
    review_id = str(uuid.uuid4())
    rate(learner, session["id"], first["id"], "good", review_id)

    other_rating = rate(learner, session["id"], first["id"], "easy", review_id)
    other_card = rate(learner, session["id"], second["id"], "good", review_id)

    assert [other_rating.status_code, other_card.status_code] == [409, 409]
    assert {other_rating.json()["error"]["code"], other_card.json()["error"]["code"]} == {"review_conflict"}
    assert review_count(db) == 1


def test_x6_a_finished_card_is_not_in_the_queue(learner: TestClient) -> None:
    session = start_session(learner)
    card = warm_up(learner, session["id"])["cards"][0]
    rate(learner, session["id"], card["id"], "good")

    response = rate(learner, session["id"], card["id"], "good")

    assert (response.status_code, response.json()["error"]["code"]) == (409, "card_not_in_queue")


def test_x6_a_card_reviewed_twice_after_again_is_finished(learner: TestClient) -> None:
    session = start_session(learner)
    card = warm_up(learner, session["id"])["cards"][0]
    rate(learner, session["id"], card["id"], "again")
    rate(learner, session["id"], card["id"], "hard")

    response = rate(learner, session["id"], card["id"], "good")

    assert response.json()["error"]["code"] == "card_not_in_queue"


def test_nfr08_another_learner_s_review_id_and_card_are_refused(
    learner: TestClient, other_client: TestClient, db: Session, sender: MemorySender
) -> None:
    session = start_session(learner)
    card = warm_up(learner, session["id"])["cards"][0]
    review_id = str(uuid.uuid4())
    rate(learner, session["id"], card["id"], "good", review_id)
    onboard(other_client, db, sender, OTHER_EMAIL)
    own = start_session(other_client)
    own_card = warm_up(other_client, own["id"])["cards"][0]

    foreign_card = rate(other_client, own["id"], card["id"], "good")
    foreign_id = rate(other_client, own["id"], own_card["id"], "good", review_id)

    assert foreign_card.status_code == 404
    assert (foreign_id.status_code, foreign_id.json()["error"]["code"]) == (409, "review_conflict")
    assert review_count(db) == 1


def test_t1_a_rating_after_4am_expires_the_session(
    learner: TestClient, db: Session, evening: FixedClock
) -> None:
    session = start_session(learner)
    card = warm_up(learner, session["id"])["cards"][0]
    evening.advance(timedelta(hours=7))

    response = rate(learner, session["id"], card["id"], "good")

    assert (response.status_code, response.json()["error"]["code"]) == (409, "session_not_active")
    assert db.scalar(text("SELECT status FROM study_sessions")) == "expired"
    assert complete(learner, session["id"]).json()["error"]["code"] == "session_not_active"


def test_review_body_is_validated(learner: TestClient) -> None:
    session = start_session(learner)
    card = warm_up(learner, session["id"])["cards"][0]
    body = {"id": str(uuid.uuid4()), "card_id": card["id"], "rating": "perfect"}

    response = learner.post(f"/api/study/sessions/{session['id']}/warm-up/reviews", json=body)

    assert (response.status_code, response.json()["error"]["code"]) == (422, "invalid_request")


def seed_due_cards(db: Session, now: datetime) -> list[str]:
    user_id = db.scalar(text("SELECT id FROM users"))
    word = {
        "term": "deploy",
        "pos": "verb",
        "meaning_vi": "triển khai",
        "example": "We deploy on Fridays.",
        "collocations": ["deploy a fix"],
        "register": "neutral",
    }
    for index in range(DUE_CARDS):
        item_id = f"T3-W-{index:03d}"
        db.execute(
            text(
                'INSERT INTO content_words (id, pack, level, topic, "order", status, version, body) '
                "VALUES (:id, 'software', 'B1', 'Releases', :order, 'draft', 1, CAST(:body AS jsonb))"
            ),
            {"id": item_id, "order": 1000 + index, "body": json.dumps({**word, "id": item_id})},
        )
        db.execute(
            text(
                "INSERT INTO srs_cards (user_id, item_kind, item_id, introduced_on, due_at, state, "
                "stability, difficulty, last_review_at, reps) VALUES (:user_id, 'word', :item_id, :day, "
                ":due_at, 2, :stability, 5, :last, 3)"
            ),
            {
                "user_id": user_id,
                "item_id": item_id,
                "day": (now - timedelta(days=30)).date(),
                "due_at": now - timedelta(days=index // 10),
                "stability": float(index % 10 + 1),
                "last": now - timedelta(days=40),
            },
        )
    db.commit()
    expected = sorted(range(DUE_CARDS), key=lambda index: (-(index // 10), index % 10))
    return [f"T3-W-{index:03d}" for index in expected]


def test_ac04_5_t3_200_due_cards_give_40_a_night_oldest_then_weakest(
    learner: TestClient, db: Session, evening: FixedClock
) -> None:
    order = seed_due_cards(db, evening.now())

    tonight = learner.get("/api/study/today").json()
    session = start_session(learner)
    cards = warm_up(learner, session["id"])["cards"]

    assert tonight["catch_up"] == {"due_total": 200, "tonight": 40, "days": 4}
    assert tonight["plan"]["steps"][0] | {"topics": []} == {
        "kind": "warm_up",
        "minutes": 14,
        "count": 40,
        "due": 40,
        "fresh": 0,
        "topics": [],
    }
    assert [card["item_id"] for card in cards] == order[:40]
    assert all(card["direction"] == "produce" for card in cards)

    for card in cards:
        rate(learner, session["id"], card["id"], "easy")
    assert complete(learner, session["id"]).status_code == 200
    evening.advance(timedelta(days=1))

    next_night = learner.get("/api/study/today").json()
    following = start_session(learner)

    assert next_night["catch_up"] == {"due_total": 160, "tonight": 40, "days": 3}
    assert [card["item_id"] for card in warm_up(learner, following["id"])["cards"]] == order[40:80]


def test_d85_ac04_5_a_card_rated_outside_after_the_start_counts_in_the_warm_up(
    learner: TestClient, db: Session, evening: FixedClock
) -> None:
    finish_session(learner)
    evening.advance(timedelta(days=2))
    session = start_session(learner)
    before = warm_up(learner, session["id"])
    outside = phrase_queue(learner)["cards"][0]

    assert rate_phrase(learner, outside["id"], "good").status_code == 200
    after = warm_up(learner, session["id"])
    rate_all(learner, session["id"])
    for step in session["steps"]:
        if step["kind"] == "tense":
            do_tense_step(learner, step)
        done = complete(learner, session["id"], step["position"]).json()

    assert outside["id"] in {card["id"] for card in before["cards"]}
    assert outside["id"] not in {card["id"] for card in after["cards"]}
    assert (after["total"], after["done"]) == (before["total"], 1)
    assert done["summary"]["total"] == before["total"]
    assert db.scalar(text("SELECT count(*) FROM srs_reviews WHERE session_id IS NULL")) == 1


def test_d85_an_again_outside_after_the_start_returns_once_in_the_warm_up(
    learner: TestClient, evening: FixedClock
) -> None:
    finish_session(learner)
    evening.advance(timedelta(days=2))
    session = start_session(learner)
    outside = phrase_queue(learner)["cards"][0]

    rate_phrase(learner, outside["id"], "again")
    returning = warm_up(learner, session["id"])["cards"][-1]

    assert (returning["id"], returning["returns"]) == (outside["id"], True)


def test_d85_a_card_rated_outside_before_the_start_is_not_planned(
    learner: TestClient, evening: FixedClock
) -> None:
    finish_session(learner)
    evening.advance(timedelta(days=2))
    outside = phrase_queue(learner)["cards"][0]
    rate_phrase(learner, outside["id"], "good")

    plan = learner.get("/api/study/today").json()["plan"]["steps"][0]
    session = start_session(learner)

    assert (plan["due"], plan["fresh"]) == (9, 10)
    assert outside["id"] not in {card["id"] for card in warm_up(learner, session["id"])["cards"]}
