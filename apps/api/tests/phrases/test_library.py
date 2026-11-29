from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from app.core.container import Container
from app.modules.phrases import service as phrases
from tests.conftest import client_with
from tests.phrases.conftest import set_card
from tests.support import (
    OTHER_EMAIL,
    finish_session,
    onboard,
    phrase_library,
    phrase_queue,
    production,
    rate_phrase,
)

PACK_TOPICS = [
    "Team and roles",
    "Daily work",
    "Bugs and testing",
    "Meetings",
    "Testing and bugs",
    "Deploys and releases",
    "Meetings and planning",
    "Priorities and follow-up",
    "Estimates and risk",
    "Architecture talk",
    "Strategy and stakeholders",
    "Incidents and postmortems",
]


def by_item(library: dict[str, object]) -> dict[str, dict[str, object]]:
    words = library["words"]
    assert isinstance(words, list)
    return {word["item_id"]: word for word in words}


def test_ac04_4_ac04_2_the_library_lists_every_word_with_its_fields(learner: TestClient) -> None:
    library = phrase_library(learner)

    assert (library["total"], library["started"], library["due"], library["paused"]) == (96, 0, 0, 0)
    assert library["more"] is False
    assert [topic["name"] for topic in library["topics"]] == PACK_TOPICS
    assert {(topic["words"], topic["due"]) for topic in library["topics"]} == {(8, 0)}
    first = library["words"][0]
    assert first == {
        "item_id": "A1-W-T1-01",
        "topic": "Team and roles",
        "level": "A1",
        "term": "developer",
        "pos": "noun",
        "meaning_vi": "lập trình viên",
        "example": "Two developers joined our team.",
        "collocations": ["frontend developer", "backend developer"],
        "register": "neutral",
        "source": "starter",
        "state": "new",
        "card_id": None,
        "strength": None,
        "next_review_days": None,
        "seen": 0,
        "lapses": 0,
    }
    assert [word["item_id"] for word in library["words"]][15:17] == ["A1-W-T2-08", "A2-W-T1-01"]


def test_ac04_4_states_follow_the_learner_s_cards(
    learner: TestClient, db: Session, evening: FixedClock
) -> None:
    finish_session(learner)
    tonight = by_item(phrase_library(learner))
    evening.advance(timedelta(days=2))
    set_card(db, "A2-W-T2-02", suspended_at=evening.now(), lapses=6)

    later = phrase_library(learner)
    words = by_item(later)

    first = tonight["A2-W-T1-01"]
    assert (first["state"], first["strength"], first["next_review_days"], first["seen"]) == (
        "learning",
        2,
        2,
        1,
    )
    assert first["card_id"] is not None
    assert (later["total"], later["started"], later["due"], later["paused"]) == (96, 10, 9, 1)
    assert (words["A2-W-T1-01"]["state"], words["A2-W-T1-01"]["next_review_days"]) == ("due", 0)
    assert (words["A2-W-T2-02"]["state"], words["A2-W-T2-02"]["next_review_days"]) == ("paused", None)
    assert words["A2-W-T2-02"]["lapses"] == 6
    assert words["A2-W-T2-03"]["state"] == "new"
    topics = {topic["name"]: topic["due"] for topic in later["topics"]}
    assert (topics["Bugs and testing"], topics["Meetings"]) == (8, 1)
    assert later["due"] == phrase_queue(learner)["due_total"]


def test_d84_words_below_the_start_level_are_listed_and_stay_new(learner: TestClient) -> None:
    finish_session(learner)

    words = phrase_library(learner)["words"]

    assert {word["state"] for word in words if word["level"] == "A1"} == {"new"}
    assert len([word for word in words if word["level"] == "A1"]) == 16


def test_an_introduced_card_not_yet_rated_is_learning_without_strength(learner: TestClient) -> None:
    learner.post("/api/study/sessions", json={})

    word = by_item(phrase_library(learner))["A2-W-T1-01"]

    assert (word["state"], word["strength"], word["next_review_days"], word["seen"]) == (
        "learning",
        None,
        None,
        0,
    )


def test_a_rating_outside_moves_the_word_out_of_due(learner: TestClient, evening: FixedClock) -> None:
    finish_session(learner)
    evening.advance(timedelta(days=2))
    card = phrase_queue(learner)["cards"][0]

    rate_phrase(learner, card["id"], "easy")
    word = by_item(phrase_library(learner))[card["item_id"]]

    assert (word["state"], word["seen"]) == ("learning", 2)
    assert word["next_review_days"] == card["intervals"]["easy"]


def test_br14_retired_words_are_hidden_and_production_shows_only_approved(
    container: Container, db: Session, evening: FixedClock
) -> None:
    db.execute(text("UPDATE content_words SET status = 'retired' WHERE id = 'A1-W-T1-01'"))
    db.execute(text("UPDATE content_words SET status = 'approved' WHERE id = 'B1-W-T1-01'"))
    db.commit()
    sender = MemorySender()
    prod = client_with(container, production(), evening, sender, base_url="https://testserver")
    onboard(prod, db, sender)

    library = phrase_library(prod)

    assert [word["item_id"] for word in library["words"]] == ["B1-W-T1-01"]
    assert [topic["name"] for topic in library["topics"]] == ["Testing and bugs"]
    assert library["total"] == 1


def test_br14_production_with_the_draft_pack_shows_an_empty_library(
    container: Container, db: Session, evening: FixedClock
) -> None:
    sender = MemorySender()
    prod = client_with(container, production(), evening, sender, base_url="https://testserver")
    onboard(prod, db, sender)

    library = phrase_library(prod)

    assert (library["total"], library["topics"], library["words"], library["more"]) == (0, [], [], False)


def test_the_library_stops_at_its_cap_and_says_there_is_more(
    learner: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(phrases, "LIBRARY_MAX", 10)

    library = phrase_library(learner)

    assert (library["total"], len(library["words"]), library["more"]) == (10, 10, True)


def test_nfr08_the_library_shows_only_the_learner_s_own_cards(
    learner: TestClient, other_client: TestClient, db: Session, sender: MemorySender
) -> None:
    finish_session(learner)
    onboard(other_client, db, sender, OTHER_EMAIL)

    library = phrase_library(other_client)

    assert (library["started"], {word["state"] for word in library["words"]}) == (0, {"new"})
