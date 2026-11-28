from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

from app.core.errors import ErrorDetail
from app.core.schemas import Input, NormalizedEmail


class LinkRequest(Input):
    email: NormalizedEmail


class TokenIn(Input):
    token: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class OkOut(BaseModel):
    ok: Literal[True] = True


class PreviewOut(BaseModel):
    email: str
    state: Literal["valid"] = "valid"


class LinkInvalidOut(BaseModel):
    error: ErrorDetail
    email: str | None


class ConfirmOut(BaseModel):
    next: Literal["onboarding", "today"]


class DeletionScheduledOut(BaseModel):
    requested_at: datetime
    due_at: datetime
