from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.flat_membership import MembershipType


class FlatMembershipCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    flat_id: int = Field(gt=0)
    user_id: int = Field(gt=0)
    membership_type: MembershipType


class FlatMembershipRead(FlatMembershipCreate):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: int = Field(gt=0)


class FlatMembershipUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    membership_type: MembershipType | None = None

    @model_validator(mode="after")
    def reject_null_membership_type(self) -> "FlatMembershipUpdate":
        if "membership_type" in self.model_fields_set and self.membership_type is None:
            raise ValueError("membership_type cannot be null")
        return self
