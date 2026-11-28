from fastapi import APIRouter

from app.modules.meta import service
from app.modules.meta.schemas import HealthOut, OptionsOut

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/health", operation_id="getHealth")
def health() -> HealthOut:
    return HealthOut(status="ok")


@router.get("/meta/options", operation_id="getMetaOptions")
def meta_options() -> OptionsOut:
    return service.options()
