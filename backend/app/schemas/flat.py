from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.models.flat import FlatStatus


FlatNumber = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]


class FlatBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    flat_number: FlatNumber
    status: FlatStatus = FlatStatus.EMPTY


class FlatCreate(FlatBase):
    block_id: int = Field(gt=0)


class FlatUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    flat_number: FlatNumber | None = None
    status: FlatStatus | None = None

    @model_validator(mode="after")
    def reject_null_for_supplied_fields(self) -> "FlatUpdate":
        null_fields = [
            field
            for field in ("flat_number", "status")
            if field in self.model_fields_set and getattr(self, field) is None
        ]
        if null_fields:
            raise ValueError(f"Fields cannot be null: {', '.join(null_fields)}")
        return self


class FlatRead(FlatBase):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: int = Field(gt=0)
    block_id: int = Field(gt=0)
