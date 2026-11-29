from fastapi import APIRouter, Response

from app.core.deps import ClockDep, DbDep, SettingsDep
from app.core.errors import error_responses
from app.modules.auth.service import OnboardedPrincipal
from app.modules.content import service as content
from app.modules.practice.schemas import RunOut
from app.modules.tenses import service
from app.modules.tenses.schemas import AckStep, PathOut, TenseUnitOut

router = APIRouter(prefix="/api/tenses", tags=["tenses"], responses=error_responses(401, 403))
UNIT_ERRORS = error_responses(404, 409)


@router.get("/path", operation_id="getTensePath")
def get_path(principal: OnboardedPrincipal, db: DbDep, settings: SettingsDep) -> PathOut:
    return service.path(db, content.catalog(db, settings.is_production), principal.user_id)


@router.get("/units/{unit_id}", operation_id="getTenseUnit", responses=UNIT_ERRORS)
def get_unit(
    principal: OnboardedPrincipal, unit_id: str, db: DbDep, settings: SettingsDep, clock: ClockDep
) -> TenseUnitOut:
    catalog = content.catalog(db, settings.is_production)
    return service.unit(db, catalog, principal.user_id, unit_id, clock.now())


@router.post("/units/{unit_id}/steps/{n}/complete", operation_id="completeTenseStep", responses=UNIT_ERRORS)
def complete_step(
    principal: OnboardedPrincipal, unit_id: str, n: AckStep, db: DbDep, settings: SettingsDep, clock: ClockDep
) -> TenseUnitOut:
    catalog = content.catalog(db, settings.is_production)
    return service.complete_step(db, catalog, principal.user_id, unit_id, n, clock.now())


@router.post(
    "/units/{unit_id}/practice",
    status_code=201,
    operation_id="startTensePractice",
    responses={**UNIT_ERRORS, 200: {"model": RunOut}},
)
def start_practice(
    principal: OnboardedPrincipal,
    unit_id: str,
    response: Response,
    db: DbDep,
    settings: SettingsDep,
    clock: ClockDep,
) -> RunOut:
    catalog = content.catalog(db, settings.is_production)
    run, created = service.start_practice(db, catalog, principal.user_id, unit_id, clock.now())
    if not created:
        response.status_code = 200
    return run
