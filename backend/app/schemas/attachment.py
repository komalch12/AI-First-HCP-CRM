from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict


class AttachmentBase(BaseModel):
    file_name: str
    file_path: str
    file_size: Optional[int] = None
    mime_type: Optional[str] = None


class AttachmentCreate(AttachmentBase):
    interaction_id: UUID


class AttachmentResponse(AttachmentBase):
    id: UUID
    interaction_id: UUID
    uploaded_at: datetime

    model_config = ConfigDict(from_attributes=True)
