from datetime import datetime
from typing import Optional, Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict


class FollowUpBase(BaseModel):
    title: str
    description: Optional[str] = None
    due_date: datetime
    status: Literal["Pending", "Completed", "Deferred"] = "Pending"
    priority: Literal["Low", "Medium", "High"] = "Medium"


class FollowUpCreate(FollowUpBase):
    hcp_id: Optional[UUID] = None


class FollowUpUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    status: Optional[Literal["Pending", "Completed", "Deferred"]] = None
    priority: Optional[Literal["Low", "Medium", "High"]] = None
    hcp_id: Optional[UUID] = None


class FollowUpResponse(FollowUpBase):
    id: UUID
    user_id: UUID
    hcp_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
