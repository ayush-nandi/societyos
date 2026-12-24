from pydantic import BaseModel, ConfigDict, Field

from app.models.flat_membership import MembershipType


class FlatMembershipCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    flat_id: int = Field(gt=0)
    user_id: int = Field(gt=0)
    membership_type: MembershipType


class FlatMembershipRead(FlatMembershipCreate):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: int = Field(gt=0)
