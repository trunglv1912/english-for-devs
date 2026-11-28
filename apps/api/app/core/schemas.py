from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr

from app.core.security import normalize_email

NormalizedEmail = Annotated[EmailStr, AfterValidator(normalize_email)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")
