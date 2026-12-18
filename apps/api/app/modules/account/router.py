import uuid

from fastapi import APIRouter, Request

from app.core.deps import ClockDep, DbDep, SettingsDep
from app.core.errors import error_responses
from app.core.security import client_ip
from app.modules.account import service
from app.modules.account.schemas import (
    MeOut,
    OnboardingUpdate,
    ReminderChangeIn,
    ReminderLinkIn,
    ReminderLinkOut,
    SettingsOut,
    SettingsUpdate,
    TeacherIn,
    TeacherOut,
    TeacherUpdate,
)
from app.modules.auth.service import CurrentPrincipal, by_address

router = APIRouter(prefix="/api/me", tags=["account"], responses=error_responses(401, 403))
public = APIRouter(prefix="/api/account", tags=["account"], responses=error_responses(400, 403))
NOT_FOUND = error_responses(404)
CONFLICT = error_responses(409)


@router.get("", operation_id="getMe")
def get_me(principal: CurrentPrincipal, db: DbDep) -> MeOut:
    return service.me(db, principal.user_id)


@router.patch("/onboarding", operation_id="saveOnboardingStep", responses=CONFLICT)
def save_onboarding(principal: CurrentPrincipal, body: OnboardingUpdate, db: DbDep, clock: ClockDep) -> MeOut:
    return service.save_onboarding(db, principal.user_id, body, clock.now())


@router.patch("/settings", operation_id="updateSettings")
def update_settings(
    principal: CurrentPrincipal, body: SettingsUpdate, db: DbDep, clock: ClockDep
) -> SettingsOut:
    return service.update_settings(db, principal.user_id, body, clock.now())


@router.get("/teachers", operation_id="listTeachers")
def list_teachers(principal: CurrentPrincipal, db: DbDep) -> list[TeacherOut]:
    return service.list_teachers(db, principal.user_id)


@router.post("/teachers", status_code=201, operation_id="addTeacher", responses=CONFLICT)
def add_teacher(principal: CurrentPrincipal, body: TeacherIn, db: DbDep, clock: ClockDep) -> TeacherOut:
    return service.add_teacher(db, principal.user_id, body, clock.now())


@router.patch("/teachers/{teacher_id}", operation_id="updateTeacher", responses={**NOT_FOUND, **CONFLICT})
def update_teacher(
    principal: CurrentPrincipal, teacher_id: uuid.UUID, body: TeacherUpdate, db: DbDep
) -> TeacherOut:
    return service.update_teacher(db, principal.user_id, teacher_id, body)


@router.delete("/teachers/{teacher_id}", status_code=204, operation_id="removeTeacher", responses=NOT_FOUND)
def remove_teacher(principal: CurrentPrincipal, teacher_id: uuid.UUID, db: DbDep) -> None:
    service.remove_teacher(db, principal.user_id, teacher_id)


@router.delete("/deletion", status_code=204, operation_id="cancelAccountDeletion")
def cancel_deletion(principal: CurrentPrincipal, db: DbDep) -> None:
    service.cancel_deletion(db, principal.user_id)


@public.post("/reminder-link/read", operation_id="readReminderLink")
def read_reminder_link(
    body: ReminderLinkIn, request: Request, db: DbDep, settings: SettingsDep, clock: ClockDep
) -> ReminderLinkOut:
    now, key = clock.now(), settings.reminder_link_key.get_secret_value()
    return by_address(
        db,
        settings.auth_hash_key.get_secret_value(),
        client_ip(request, settings.trust_proxy_secret.get_secret_value()),
        now,
        lambda: service.read_reminder_link(db, key, body.token, now),
        service.reminder_link_invalid,
    )


@public.post("/reminder-link/change", operation_id="changeReminderByLink")
def change_reminder_by_link(
    body: ReminderChangeIn, request: Request, db: DbDep, settings: SettingsDep, clock: ClockDep
) -> ReminderLinkOut:
    now, key = clock.now(), settings.reminder_link_key.get_secret_value()
    return by_address(
        db,
        settings.auth_hash_key.get_secret_value(),
        client_ip(request, settings.trust_proxy_secret.get_secret_value()),
        now,
        lambda: service.change_by_link(db, key, body, now),
        service.reminder_link_invalid,
    )
