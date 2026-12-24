from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


BlockName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]


class BlockBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: BlockName
    society_id: int = Field(gt=0)


class BlockCreate(BlockBase):
    pass


class BlockUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: BlockName | None = None

    @model_validator(mode="after")
    def reject_null_for_supplied_name(self) -> "BlockUpdate":
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("name cannot be null")
        return self


class BlockRead(BlockBase):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: int = Field(gt=0)
