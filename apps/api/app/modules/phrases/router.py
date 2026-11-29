import uuid
from datetime import datetime
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Query
from sqlalchemy.orm import Session

from app.core.deps import ClockDep, DbDep, SettingsDep
from app.core.errors import error_responses
from app.core.studyday import day_end, study_day
from app.modules.account import service as account
from app.modules.auth.service import OnboardedPrincipal
from app.modules.content import service as content
from app.modules.phrases import service
from app.modules.phrases.schemas import LibraryOut, LibraryWord, ReviewIn, ReviewQueueOut

router = APIRouter(prefix="/api/phrases", tags=["phrases"], responses=error_responses(401, 403))
Topic = Annotated[str | None, Query(max_length=64)]


def _until(db: Session, user_id: uuid.UUID, now: datetime) -> datetime:
    zone = ZoneInfo(account.settings_of(db, user_id).timezone)
    return day_end(study_day(now, zone), zone)


@router.get("/library", operation_id="getPhraseLibrary")
def get_library(
    principal: OnboardedPrincipal, db: DbDep, settings: SettingsDep, clock: ClockDep
) -> LibraryOut:
    until = _until(db, principal.user_id, clock.now())
    return service.library(db, content.catalog(db, settings.is_production), principal.user_id, until)


@router.get("/review", operation_id="getPhraseReview")
def get_review(
    principal: OnboardedPrincipal, db: DbDep, settings: SettingsDep, clock: ClockDep, topic: Topic = None
) -> ReviewQueueOut:
    now = clock.now()
    catalog = content.catalog(db, settings.is_production)
    until = _until(db, principal.user_id, now)
    return service.review_queue(db, catalog, principal.user_id, topic, until, now)


@router.post("/review/ratings", operation_id="ratePhraseCard", responses=error_responses(404, 409))
def rate_card(
    principal: OnboardedPrincipal,
    body: ReviewIn,
    db: DbDep,
    settings: SettingsDep,
    clock: ClockDep,
    topic: Topic = None,
) -> ReviewQueueOut:
    now = clock.now()
    catalog = content.catalog(db, settings.is_production)
    until = _until(db, principal.user_id, now)
    return service.rate(db, catalog, principal.user_id, body, topic, until, now)


@router.post("/cards/{card_id}/resume", operation_id="resumePhraseCard", responses=error_responses(404))
def resume_card(
    principal: OnboardedPrincipal, card_id: uuid.UUID, db: DbDep, settings: SettingsDep, clock: ClockDep
) -> LibraryWord:
    now = clock.now()
    catalog = content.catalog(db, settings.is_production)
    until = _until(db, principal.user_id, now)
    return service.resume(db, catalog, principal.user_id, card_id, until, now)
