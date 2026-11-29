import uuid

from fastapi import APIRouter, Response

from app.core.deps import ClockDep, DbDep, SettingsDep
from app.core.errors import error_responses
from app.modules.auth.service import OnboardedPrincipal
from app.modules.phrases.schemas import ReviewIn, WarmUpOut
from app.modules.practice.schemas import RunOut
from app.modules.study import service
from app.modules.study.schemas import SessionOut, StartIn, TodayOut

router = APIRouter(
    prefix="/api/study",
    tags=["study"],
    responses=error_responses(401, 403),
)
SESSION_ERRORS = error_responses(404, 409)


@router.get("/today", operation_id="getToday")
def get_today(principal: OnboardedPrincipal, db: DbDep, settings: SettingsDep, clock: ClockDep) -> TodayOut:
    return service.today(db, principal.user_id, settings.is_production, clock.now())


@router.post(
    "/sessions",
    status_code=201,
    operation_id="startStudySession",
    responses={**error_responses(409), 200: {"model": SessionOut}},
)
def start_session(
    principal: OnboardedPrincipal,
    body: StartIn,
    response: Response,
    db: DbDep,
    settings: SettingsDep,
    clock: ClockDep,
) -> SessionOut:
    session, created = service.start(
        db, principal.user_id, settings.is_production, body.restart, clock.now(), body.kind or service.FULL
    )
    if not created:
        response.status_code = 200
    return session


@router.get("/sessions/{session_id}/warm-up", operation_id="getWarmUp", responses=SESSION_ERRORS)
def get_warm_up(
    principal: OnboardedPrincipal, session_id: uuid.UUID, db: DbDep, settings: SettingsDep, clock: ClockDep
) -> WarmUpOut:
    return service.warm_up(db, principal.user_id, session_id, settings.is_production, clock.now())


@router.post(
    "/sessions/{session_id}/warm-up/reviews", operation_id="reviewWarmUpCard", responses=SESSION_ERRORS
)
def review_card(
    principal: OnboardedPrincipal,
    session_id: uuid.UUID,
    body: ReviewIn,
    db: DbDep,
    settings: SettingsDep,
    clock: ClockDep,
) -> WarmUpOut:
    return service.review(db, principal.user_id, session_id, body, settings.is_production, clock.now())


@router.post(
    "/sessions/{session_id}/steps/{position}/complete",
    operation_id="completeStudyStep",
    responses=SESSION_ERRORS,
)
def complete_step(
    principal: OnboardedPrincipal,
    session_id: uuid.UUID,
    position: int,
    db: DbDep,
    settings: SettingsDep,
    clock: ClockDep,
) -> SessionOut:
    return service.complete_step(
        db, principal.user_id, session_id, position, settings.is_production, clock.now()
    )


@router.post(
    "/sessions/{session_id}/practice",
    status_code=201,
    operation_id="startSessionPractice",
    responses={**SESSION_ERRORS, 200: {"model": RunOut}},
)
def start_practice(
    principal: OnboardedPrincipal,
    session_id: uuid.UUID,
    response: Response,
    db: DbDep,
    settings: SettingsDep,
    clock: ClockDep,
) -> RunOut:
    run, created = service.start_practice(
        db, principal.user_id, session_id, settings.is_production, clock.now()
    )
    if not created:
        response.status_code = 200
    return run
