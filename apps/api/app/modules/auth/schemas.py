from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, StringConstraints

from app.core.errors import ErrorDetail
from app.core.security import normalize_email


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LinkRequest(Input):
    email: Annotated[EmailStr, AfterValidator(normalize_email)]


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
