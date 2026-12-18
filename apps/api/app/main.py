import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import SAFE_TO_RELAX, Settings
from app.core.container import Container, build_container
from app.core.errors import install_error_handlers
from app.core.logs import configure_logging
from app.core.middleware import install_middleware
from app.core.web_export import WebExport
from app.export import router as export_router
from app.modules.account.router import public as account_public_router
from app.modules.account.router import router as account_router
from app.modules.auth.router import router as auth_router
from app.modules.content.router import router as content_router
from app.modules.meta.router import router as meta_router
from app.modules.phrases.router import router as phrases_router
from app.modules.practice.router import router as practice_router
from app.modules.study.router import router as study_router
from app.modules.tenses.router import router as tenses_router
from app.worker import router as events_router


def create_app(container: Container | None = None) -> FastAPI:
    if container is None:
        settings = Settings()
        container = build_container(settings.for_jobs() if settings.jobs_endpoint else settings)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        container.close()

    docs = container.settings.app_env in SAFE_TO_RELAX
    app = FastAPI(
        title="English for Devs API",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/api/docs" if docs else None,
        openapi_url="/api/openapi.json" if docs else None,
        redoc_url=None,
    )
    app.state.container = container
    for router in (
        meta_router,
        auth_router,
        account_router,
        account_public_router,
        export_router,
        content_router,
        study_router,
        phrases_router,
        tenses_router,
        practice_router,
    ):
        app.include_router(router)
    if container.settings.jobs_endpoint:
        app.include_router(events_router)
    install_error_handlers(app)
    install_middleware(app, container.settings)
    if container.settings.web_dist is not None:
        app.mount("/", WebExport(directory=container.settings.web_dist, html=True), name="web")
    configure_logging()
    # WHY: uvicorn's access log prints full URLs; the confirm page URL carries the sign-in token.
    logging.getLogger("uvicorn.access").disabled = True
    return app


app = create_app()
