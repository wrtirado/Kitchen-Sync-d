from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict, Field


class StorageLocationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    household_id: uuid.UUID
    parent_location_id: uuid.UUID | None
    name: str
    sort_order: int
    active: bool
    created_at: datetime
    updated_at: datetime


class StorageLocationTreeNode(StorageLocationRead):
    children: list["StorageLocationTreeNode"] = Field(default_factory=list)


StorageLocationTreeNode.model_rebuild()


class StorageLocationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    parent_location_id: uuid.UUID | None = None
    sort_order: int | None = None
    active: bool = True


class StorageLocationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    parent_location_id: uuid.UUID | None = None
    sort_order: int | None = None
    active: bool | None = None
