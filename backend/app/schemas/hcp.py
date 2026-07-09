from datetime import datetime
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, EmailStr, ConfigDict, Field


class HCPBase(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    phone: Optional[str] = None
    specialty: str
    npi: str = Field(..., min_length=10, max_length=10, pattern=r"^\d{10}$", description="National Provider Identifier (10 digits)")
    license_number: Optional[str] = None
    state: Optional[str] = None
    institution: Optional[str] = None
    status: str = "active"


class HCPCreate(HCPBase):
    pass


class HCPUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    specialty: Optional[str] = None
    npi: Optional[str] = Field(None, min_length=10, max_length=10, pattern=r"^\d{10}$")
    license_number: Optional[str] = None
    state: Optional[str] = None
    institution: Optional[str] = None
    status: Optional[str] = None


class HCPResponse(HCPBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class HCPPaginationMeta(BaseModel):
    total: int
    page: int
    size: int
    pages: int


class HCPPaginatedResponse(BaseModel):
    items: List[HCPResponse]
    meta: HCPPaginationMeta

