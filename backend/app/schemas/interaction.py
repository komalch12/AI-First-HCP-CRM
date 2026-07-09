from datetime import datetime
from typing import Optional, Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict


class InteractionBase(BaseModel):
    type: Literal["Call", "Email", "In-Person", "Virtual", "Scientific Exchange"]
    status: Literal["Planned", "Completed", "Cancelled"] = "Completed"
    date: datetime
    summary: str
    details: Optional[str] = None


class InteractionCreate(InteractionBase):
    hcp_id: UUID


class InteractionUpdate(BaseModel):
    type: Optional[Literal["Call", "Email", "In-Person", "Virtual", "Scientific Exchange"]] = None
    status: Optional[Literal["Planned", "Completed", "Cancelled"]] = None
    date: Optional[datetime] = None
    summary: Optional[str] = None
    details: Optional[str] = None
    hcp_id: Optional[UUID] = None


class InteractionResponse(InteractionBase):
    id: UUID
    hcp_id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
