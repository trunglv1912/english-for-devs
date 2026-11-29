import uuid

from fastapi import APIRouter, Request, Response

from app.core.deps import ClockDep, DbDep, SettingsDep
from app.core.errors import error_responses
from app.core.security import client_ip
from app.modules.account import service
from app.modules.account.schemas import (
    ExportOut,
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
from app.modules.auth.service import list_sessions as auth_sessions
from app.modules.phrases import service as phrases
from app.modules.practice import service as practice
from app.modules.study import service as study
from app.modules.tenses import service as tenses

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


@router.get("/export", operation_id="exportMyData")
def export_my_data(principal: CurrentPrincipal, response: Response, db: DbDep, clock: ClockDep) -> ExportOut:
    now = clock.now()
    response.headers["Content-Disposition"] = f'attachment; filename="my-data-{now:%Y-%m-%d}.json"'
    user_id = principal.user_id
    rows = service.OwnedRows(
        sessions=auth_sessions(db, user_id),
        study_sessions=study.export_rows(db, user_id),
        srs_cards=phrases.export_cards(db, user_id),
        srs_reviews=phrases.export_reviews(db, user_id),
        unit_progress=tenses.export_rows(db, user_id),
        practice_runs=practice.export_runs(db, user_id),
        practice_attempts=practice.export_attempts(db, user_id),
        study_reminders=study.export_reminders(db, user_id),
    )
    return service.export(db, user_id, rows, now)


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
