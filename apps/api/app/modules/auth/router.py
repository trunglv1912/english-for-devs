from fastapi import APIRouter, Request, Response

from app.core.deps import ClockDep, DbDep, SettingsDep
from app.core.errors import error_responses
from app.core.security import clear_session_cookie, client_ip, session_cookie_name, set_session_cookie
from app.modules.auth import service
from app.modules.auth.schemas import (
    ConfirmOut,
    DeletionScheduledOut,
    LinkInvalidOut,
    LinkRequest,
    OkOut,
    PreviewOut,
    TokenIn,
)
from app.modules.emails.service import DrainLater

router = APIRouter(prefix="/api", tags=["auth"], responses=error_responses(403))
AUTHED = error_responses(401, 403)
LINK_GONE = error_responses(410)


@router.post("/auth/link", status_code=202, operation_id="requestSignInLink")
def request_link(
    body: LinkRequest, request: Request, db: DbDep, settings: SettingsDep, clock: ClockDep, drain: DrainLater
) -> OkOut:
    ip = client_ip(request, settings.trust_proxy_secret.get_secret_value())
    hash_key = settings.auth_hash_key.get_secret_value()
    service.request_link(db, hash_key, settings.origin, body.email, ip, clock.now())
    drain()
    return OkOut()


@router.post(
    "/auth/confirm/preview", operation_id="previewSignInLink", responses={410: {"model": LinkInvalidOut}}
)
def preview_link(body: TokenIn, db: DbDep, clock: ClockDep) -> PreviewOut:
    return service.preview_link(db, body.token, "sign_in", clock.now())


@router.post("/auth/confirm", operation_id="confirmSignInLink", responses=LINK_GONE)
def confirm_link(
    body: TokenIn, request: Request, response: Response, db: DbDep, settings: SettingsDep, clock: ClockDep
) -> ConfirmOut:
    presented = request.cookies.get(session_cookie_name(settings))
    user_agent = request.headers.get("user-agent")
    result = service.confirm_sign_in(db, body.token, user_agent, presented, clock.now())
    set_session_cookie(response, settings, result.session_token)
    return ConfirmOut(next=result.next)


@router.post("/auth/sign-out", status_code=204, operation_id="signOut", responses=AUTHED)
def sign_out(
    principal: service.CurrentPrincipal, response: Response, db: DbDep, settings: SettingsDep
) -> None:
    service.sign_out(db, principal)
    clear_session_cookie(response, settings)


@router.post("/auth/sign-out-everywhere", status_code=204, operation_id="signOutEverywhere", responses=AUTHED)
def sign_out_everywhere(
    principal: service.CurrentPrincipal, response: Response, db: DbDep, settings: SettingsDep
) -> None:
    service.sign_out_everywhere(db, principal.user_id)
    clear_session_cookie(response, settings)


@router.post("/me/deletion", status_code=202, operation_id="requestAccountDeletion", responses=AUTHED)
def request_deletion(
    principal: service.CurrentPrincipal, db: DbDep, settings: SettingsDep, clock: ClockDep, drain: DrainLater
) -> OkOut:
    service.request_deletion(db, settings.origin, principal.user_id, clock.now())
    drain()
    return OkOut()


@router.post(
    "/me/deletion/confirm/preview",
    operation_id="previewAccountDeletion",
    responses={410: {"model": LinkInvalidOut}},
)
def preview_deletion(body: TokenIn, db: DbDep, clock: ClockDep) -> PreviewOut:
    return service.preview_link(db, body.token, "delete_account", clock.now())


@router.post("/me/deletion/confirm", operation_id="confirmAccountDeletion", responses=LINK_GONE)
def confirm_deletion(
    body: TokenIn, response: Response, db: DbDep, settings: SettingsDep, clock: ClockDep
) -> DeletionScheduledOut:
    state = service.confirm_deletion(db, body.token, clock.now())
    clear_session_cookie(response, settings)
    return state
