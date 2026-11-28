from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field

from app.core.security import normalize_email

MAX_EMAIL_LENGTH = 254
NormalizedEmail = Annotated[EmailStr, Field(max_length=MAX_EMAIL_LENGTH), AfterValidator(normalize_email)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")
