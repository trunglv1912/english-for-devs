import json
import logging
from typing import Annotated, Any, cast, get_args

from fastapi import APIRouter, Body, Request

from app.core.container import Container
from app.jobs import JOBS, JobName

log = logging.getLogger("app.jobs")

router = APIRouter()
JOB_NAMES: frozenset[str] = frozenset(get_args(JobName.__value__))


def run_job(container: Container, name: object) -> bool:
    if name not in JOB_NAMES:
        log.error("job unknown job=%s", name)
        return False
    job = cast(JobName, name)
    try:
        result = JOBS[job](container)
    except Exception as error:
        log.error("job failed job=%s error=%s", job, type(error).__name__)
        return False
    log.info("job done job=%s", job, extra={"job": job, **result})
    return not result.get("failed")


def _job_of(record: dict[str, Any]) -> object:
    try:
        body = json.loads(record.get("body", ""))
    except ValueError:
        return None
    return body.get("job") if isinstance(body, dict) else None


@router.post("/events", include_in_schema=False)
def events(request: Request, event: Annotated[dict[str, Any], Body()]) -> dict[str, Any]:
    container = cast(Container, request.app.state.container)
    records = event.get("Records")
    if isinstance(records, list):
        failures = [
            {"itemIdentifier": record.get("messageId")}
            for record in records
            if not run_job(container, _job_of(record))
        ]
        return {"batchItemFailures": failures}
    return {"ok": run_job(container, event.get("job"))}
