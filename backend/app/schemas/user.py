from datetime import datetime
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    model_validator,
)

from app.models.user import UserRole


FullName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
PhoneNumber = Annotated[str, StringConstraints(strip_whitespace=True, max_length=20)]
Password = Annotated[str, StringConstraints(min_length=8)]


class UserBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: FullName
    email: EmailStr = Field(max_length=255)
    phone: PhoneNumber | None = None


class UserCreate(UserBase):
    password: Password


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: FullName | None = None
    phone: PhoneNumber | None = None

    @model_validator(mode="after")
    def reject_null_for_supplied_name(self) -> "UserUpdate":
        if "full_name" in self.model_fields_set and self.full_name is None:
            raise ValueError("full_name cannot be null")
        return self


class UserRead(UserBase):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: int = Field(gt=0)
    role: UserRole
    created_at: datetime
