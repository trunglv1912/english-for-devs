from fastapi import APIRouter, Response

from app.core.deps import ClockDep, DbDep
from app.core.errors import error_responses
from app.modules.account import service as account
from app.modules.account.schemas import ExportOut
from app.modules.auth import service as auth
from app.modules.phrases import service as phrases
from app.modules.practice import service as practice
from app.modules.study import service as study
from app.modules.tenses import service as tenses

router = APIRouter(prefix="/api/me", tags=["account"], responses=error_responses(401, 403))


@router.get("/export", operation_id="exportMyData")
def export_my_data(
    principal: auth.CurrentPrincipal, response: Response, db: DbDep, clock: ClockDep
) -> ExportOut:
    now = clock.now()
    response.headers["Content-Disposition"] = f'attachment; filename="my-data-{now:%Y-%m-%d}.json"'
    user_id = principal.user_id
    rows = account.OwnedRows(
        sessions=auth.list_sessions(db, user_id),
        study_sessions=study.export_rows(db, user_id),
        srs_cards=phrases.export_cards(db, user_id),
        srs_reviews=phrases.export_reviews(db, user_id),
        unit_progress=tenses.export_rows(db, user_id),
        practice_runs=practice.export_runs(db, user_id),
        practice_attempts=practice.export_attempts(db, user_id),
        study_reminders=study.export_reminders(db, user_id),
    )
    return account.export(db, user_id, rows, now)
