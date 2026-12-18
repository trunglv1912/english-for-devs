import logging
import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from starlette.routing import BaseRoute

from app.core.config import Settings
from app.core.errors import ErrorCode, error_json

log = logging.getLogger("app.request")

UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
}
# WHY: the Next.js static export bootstraps with inline scripts; hashes or nonces arrive with the Worker.
HTML_CSP = (
    "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; "
    "base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
)

Handler = Callable[[Request], Awaitable[Response]]


def is_same_origin(request: Request, app_origin: str) -> bool:
    fetch_site = request.headers.get("sec-fetch-site")
    if fetch_site is not None:
        return fetch_site == "same-origin"
    return request.headers.get("origin") == app_origin


def _route_template(request: Request) -> str:
    route = request.scope.get("route")
    return route.path if isinstance(route, BaseRoute) and hasattr(route, "path") else "-"


def install_middleware(app: FastAPI, settings: Settings) -> None:
    @app.middleware("http")
    async def unhandled_errors(request: Request, call_next: Handler) -> Response:
        try:
            return await call_next(request)
        except Exception as error:
            request.state.error = type(error).__name__
            return error_json(500, ErrorCode.INTERNAL_ERROR, "internal error")

    @app.middleware("http")
    async def csrf(request: Request, call_next: Handler) -> Response:
        if request.method in UNSAFE_METHODS and not is_same_origin(request, settings.origin):
            return error_json(403, ErrorCode.CSRF_REJECTED, "cross-site request rejected")
        return await call_next(request)

    @app.middleware("http")
    async def security_headers(request: Request, call_next: Handler) -> Response:
        response = await call_next(request)
        response.headers.update(SECURITY_HEADERS)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        elif response.headers.get("content-type", "").startswith("text/html"):
            response.headers["Content-Security-Policy"] = HTML_CSP
        return response

    @app.middleware("http")
    async def request_log(request: Request, call_next: Handler) -> Response:
        started = time.perf_counter()
        request.state.user_id = None
        request.state.error = None
        response = await call_next(request)
        fields = {
            "request_id": uuid.uuid4().hex,
            "method": request.method,
            "route": _route_template(request),
            "status": response.status_code,
            "ms": round((time.perf_counter() - started) * 1000, 1),
            "user": str(request.state.user_id) if request.state.user_id else None,
            "error": request.state.error,
        }
        log.info(
            "request id=%s method=%s route=%s status=%s ms=%.1f user=%s error=%s",
            *fields.values(),
            extra=fields,
        )
        return response
