import uuid
from typing import Annotated

from fastapi import APIRouter, Path, Response

from app.core.deps import ClockDep, DbDep, SettingsDep
from app.core.errors import error_responses
from app.modules.auth.service import OnboardedPrincipal
from app.modules.content import service as content
from app.modules.practice import service
from app.modules.practice.schemas import AnswerIn, AnswerOut, PracticeSetsOut, RunOut, SelfCheckIn

router = APIRouter(prefix="/api/practice", tags=["practice"], responses=error_responses(401, 403, 404))
CONFLICT = error_responses(409)
SetId = Annotated[str, Path(pattern=r"^[A-Za-z0-9]{1,8}$")]


@router.get("/sets", operation_id="listPracticeSets")
def list_sets(
    principal: OnboardedPrincipal, db: DbDep, settings: SettingsDep, clock: ClockDep
) -> PracticeSetsOut:
    catalog = content.catalog(db, settings.is_production)
    return service.list_sets(db, catalog, principal.user_id, clock.now())


@router.post(
    "/sets/{set_id}/runs",
    status_code=201,
    operation_id="startPracticeSet",
    responses={**CONFLICT, 200: {"model": RunOut}},
)
def start_set(
    principal: OnboardedPrincipal,
    set_id: SetId,
    response: Response,
    db: DbDep,
    settings: SettingsDep,
    clock: ClockDep,
) -> RunOut:
    catalog = content.catalog(db, settings.is_production)
    run, created = service.start_set(db, catalog, principal.user_id, set_id, clock.now())
    if not created:
        response.status_code = 200
    return run


@router.get("/runs/{run_id}", operation_id="getPracticeRun")
def get_run(
    principal: OnboardedPrincipal, run_id: uuid.UUID, db: DbDep, settings: SettingsDep, clock: ClockDep
) -> RunOut:
    catalog = content.catalog(db, settings.is_production)
    return service.run_out(db, catalog, principal.user_id, run_id, clock.now())


@router.post("/runs/{run_id}/answers", operation_id="answerPracticeItem", responses=CONFLICT)
def answer(
    principal: OnboardedPrincipal,
    run_id: uuid.UUID,
    body: AnswerIn,
    db: DbDep,
    settings: SettingsDep,
    clock: ClockDep,
) -> AnswerOut:
    catalog = content.catalog(db, settings.is_production)
    return service.answer(db, catalog, principal.user_id, run_id, body, clock.now())


@router.post(
    "/runs/{run_id}/answers/{answer_id}/self-check",
    operation_id="selfCheckPracticeAnswer",
    responses=CONFLICT,
)
def self_check(
    principal: OnboardedPrincipal,
    run_id: uuid.UUID,
    answer_id: uuid.UUID,
    body: SelfCheckIn,
    db: DbDep,
    settings: SettingsDep,
    clock: ClockDep,
) -> AnswerOut:
    catalog = content.catalog(db, settings.is_production)
    return service.self_check(db, catalog, principal.user_id, run_id, answer_id, body.right, clock.now())
