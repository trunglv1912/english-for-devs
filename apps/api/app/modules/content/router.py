from fastapi import APIRouter

from app.core.deps import DbDep, SettingsDep
from app.core.errors import error_responses
from app.modules.auth.service import CurrentPrincipal
from app.modules.content import service
from app.modules.content.schemas import LevelOut, SummaryOut, UnitOut

router = APIRouter(prefix="/api/content", tags=["content"], responses=error_responses(401, 404))


@router.get("/summary", operation_id="getContentSummary")
def summary(_: CurrentPrincipal, db: DbDep, settings: SettingsDep) -> SummaryOut:
    return service.summary(db, settings.is_production)


@router.get("/levels", operation_id="listContentLevels")
def levels(_: CurrentPrincipal, db: DbDep, settings: SettingsDep) -> list[LevelOut]:
    return service.levels(db, settings.is_production)


@router.get("/units/{unit_id}", operation_id="getContentUnit")
def unit(_: CurrentPrincipal, unit_id: str, db: DbDep, settings: SettingsDep) -> UnitOut:
    return service.unit(db, unit_id, settings.is_production)
