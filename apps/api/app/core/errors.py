from enum import StrEnum
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException


class ErrorCode(StrEnum):
    INVALID_REQUEST = "invalid_request"
    NOT_AUTHENTICATED = "not_authenticated"
    CSRF_REJECTED = "csrf_rejected"
    NOT_FOUND = "not_found"
    METHOD_NOT_ALLOWED = "method_not_allowed"
    LINK_INVALID = "link_invalid"
    TEACHER_EXISTS = "teacher_exists"
    ONBOARDING_STEP_LOCKED = "onboarding_step_locked"
    ONBOARDING_REQUIRED = "onboarding_required"
    NOTHING_TO_STUDY = "nothing_to_study"
    SESSION_NOT_ACTIVE = "session_not_active"
    STEP_NOT_FINISHED = "step_not_finished"
    STEP_OUT_OF_ORDER = "step_out_of_order"
    CARD_NOT_IN_QUEUE = "card_not_in_queue"
    REVIEW_CONFLICT = "review_conflict"
    CARD_NOT_DUE = "card_not_due"
    UNIT_LOCKED = "unit_locked"
    RUN_NOT_ACTIVE = "run_not_active"
    ITEM_NOT_IN_RUN = "item_not_in_run"
    ANSWER_CONFLICT = "answer_conflict"
    NOTHING_TO_PRACTISE = "nothing_to_practise"
    REMINDER_LINK_INVALID = "reminder_link_invalid"
    RATE_LIMITED = "rate_limited"
    SERVICE_UNAVAILABLE = "service_unavailable"
    HTTP_ERROR = "http_error"
    INTERNAL_ERROR = "internal_error"


class ErrorDetail(BaseModel):
    code: ErrorCode
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


class ApiError(Exception):
    def __init__(self, status: int, code: ErrorCode, message: str, extra: dict[str, Any] | None = None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.extra = extra or {}


HTTP_CODES = {
    404: ErrorCode.NOT_FOUND,
    405: ErrorCode.METHOD_NOT_ALLOWED,
}


def error_json(
    status: int, code: ErrorCode, message: str, extra: dict[str, Any] | None = None
) -> JSONResponse:
    body = {"error": {"code": code.value, "message": message}, **(extra or {})}
    return JSONResponse(body, status_code=status)


def error_responses(*statuses: int) -> dict[int | str, dict[str, Any]]:
    return {status: {"model": ErrorResponse} for status in (*statuses, 422)}


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    def api_error(_: Request, exc: ApiError) -> JSONResponse:
        return error_json(exc.status, exc.code, exc.message, exc.extra)

    @app.exception_handler(StarletteHTTPException)
    def http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = HTTP_CODES.get(exc.status_code, ErrorCode.HTTP_ERROR)
        return error_json(exc.status_code, code, str(exc.detail))

    @app.exception_handler(OperationalError)
    def database_unavailable(request: Request, exc: OperationalError) -> JSONResponse:
        request.state.error = type(exc.orig).__name__ if exc.orig is not None else type(exc).__name__
        return error_json(503, ErrorCode.SERVICE_UNAVAILABLE, "database busy or unreachable")

    @app.exception_handler(RequestValidationError)
    def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        fields = sorted({".".join(str(part) for part in err["loc"]) for err in exc.errors()})
        return error_json(422, ErrorCode.INVALID_REQUEST, f"invalid fields: {', '.join(fields)}")
