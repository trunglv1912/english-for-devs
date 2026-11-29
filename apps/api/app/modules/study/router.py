import uuid

from fastapi import APIRouter, Depends, Response

from app.core.deps import ClockDep, DbDep, SettingsDep
from app.core.errors import ApiError, ErrorCode, error_responses
from app.modules.account import service as account
from app.modules.auth.service import CurrentPrincipal
from app.modules.phrases.schemas import ReviewIn, WarmUpOut
from app.modules.study import service
from app.modules.study.schemas import SessionOut, StartIn, TodayOut


def require_onboarded(principal: CurrentPrincipal, db: DbDep) -> None:
    if not account.identity(db, principal.user_id).onboarded:
        raise ApiError(403, ErrorCode.ONBOARDING_REQUIRED, "finish onboarding first")


router = APIRouter(
    prefix="/api/study",
    tags=["study"],
    responses=error_responses(401, 403),
    dependencies=[Depends(require_onboarded)],
)
SESSION_ERRORS = error_responses(404, 409)


@router.get("/today", operation_id="getToday")
def get_today(principal: CurrentPrincipal, db: DbDep, settings: SettingsDep, clock: ClockDep) -> TodayOut:
    return service.today(db, principal.user_id, settings.is_production, clock.now())


@router.post(
    "/sessions",
    status_code=201,
    operation_id="startStudySession",
    responses={**error_responses(409), 200: {"model": SessionOut}},
)
def start_session(
    principal: CurrentPrincipal,
    body: StartIn,
    response: Response,
    db: DbDep,
    settings: SettingsDep,
    clock: ClockDep,
) -> SessionOut:
    session, created = service.start(db, principal.user_id, settings.is_production, body.restart, clock.now())
    if not created:
        response.status_code = 200
    return session


@router.get("/sessions/{session_id}/warm-up", operation_id="getWarmUp", responses=SESSION_ERRORS)
def get_warm_up(
    principal: CurrentPrincipal, session_id: uuid.UUID, db: DbDep, settings: SettingsDep, clock: ClockDep
) -> WarmUpOut:
    return service.warm_up(db, principal.user_id, session_id, settings.is_production, clock.now())


@router.post(
    "/sessions/{session_id}/warm-up/reviews", operation_id="reviewWarmUpCard", responses=SESSION_ERRORS
)
def review_card(
    principal: CurrentPrincipal,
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
    principal: CurrentPrincipal,
    session_id: uuid.UUID,
    position: int,
    db: DbDep,
    settings: SettingsDep,
    clock: ClockDep,
) -> SessionOut:
    return service.complete_step(
        db, principal.user_id, session_id, position, settings.is_production, clock.now()
    )
