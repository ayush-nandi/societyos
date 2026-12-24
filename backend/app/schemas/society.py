from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


SocietyName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
SocietyAddress = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
SocietyCity = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
SocietyPincode = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10)]


class SocietyBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: SocietyName
    address: SocietyAddress
    city: SocietyCity
    pincode: SocietyPincode


class SocietyCreate(SocietyBase):
    pass


class SocietyUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: SocietyName | None = None
    address: SocietyAddress | None = None
    city: SocietyCity | None = None
    pincode: SocietyPincode | None = None

    @model_validator(mode="after")
    def reject_null_for_supplied_fields(self) -> "SocietyUpdate":
        null_fields = [
            field
            for field in ("name", "address", "city", "pincode")
            if field in self.model_fields_set and getattr(self, field) is None
        ]
        if null_fields:
            raise ValueError(f"Fields cannot be null: {', '.join(null_fields)}")
        return self


class SocietyRead(SocietyBase):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: int = Field(gt=0)
