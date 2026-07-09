from typing import Any, List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api import deps
from app.crud import crud_hcp
import math
from app.schemas.hcp import HCPCreate, HCPResponse, HCPUpdate, HCPPaginatedResponse
from app.models.user import User

router = APIRouter()


@router.get("/", response_model=HCPPaginatedResponse)
def read_hcps(
    db: Session = Depends(deps.get_db),
    skip: int = 0,
    limit: int = 20,
    specialty: Optional[str] = None,
    state: Optional[str] = None,
    institution: Optional[str] = None,
    status: Optional[str] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Retrieve Healthcare Professional profiles. Optionally filter by specialty, state, institution, and status.
    """
    total_count, hcps = crud_hcp.get_hcps(
        db,
        skip=skip,
        limit=limit,
        specialty=specialty,
        state=state,
        institution=institution,
        status=status,
        sort_by=sort_by,
        sort_order=sort_order
    )
    pages = math.ceil(total_count / limit) if limit > 0 else 1
    page = (skip // limit) + 1 if limit > 0 else 1
    
    return {
        "items": hcps,
        "meta": {
            "total": total_count,
            "page": page,
            "size": limit,
            "pages": pages
        }
    }


@router.get("/search", response_model=HCPPaginatedResponse)
def search_hcps(
    db: Session = Depends(deps.get_db),
    q: Optional[str] = None,
    state: Optional[str] = None,
    status: Optional[str] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Search Healthcare Professional profiles.
    """
    total_count, hcps = crud_hcp.search_hcps(
        db,
        q=q or "",
        skip=skip,
        limit=limit,
        state=state,
        status=status,
        sort_by=sort_by,
        sort_order=sort_order
    )
    pages = math.ceil(total_count / limit) if limit > 0 else 1
    page = (skip // limit) + 1 if limit > 0 else 1
    
    return {
        "items": hcps,
        "meta": {
            "total": total_count,
            "page": page,
            "size": limit,
            "pages": pages
        }
    }


@router.post("/", response_model=HCPResponse, status_code=status.HTTP_201_CREATED)
def create_new_hcp(
    *,
    db: Session = Depends(deps.get_db),
    hcp_in: HCPCreate,
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Register a new Healthcare Professional (HCP).
    """
    # Check if NPI already exists
    existing = crud_hcp.get_hcp_by_npi(db, npi=hcp_in.npi)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"HCP profile with NPI {hcp_in.npi} already exists."
        )
    hcp = crud_hcp.create_hcp(db, obj_in=hcp_in)
    return hcp


@router.get("/{hcp_id}", response_model=HCPResponse)
def read_hcp_by_id(
    hcp_id: UUID,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Get detailed profile of an HCP by UUID.
    """
    hcp = crud_hcp.get_hcp(db, hcp_id=hcp_id)
    if not hcp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Healthcare Professional profile not found"
        )
    return hcp


@router.put("/{hcp_id}", response_model=HCPResponse)
def update_hcp_profile(
    *,
    db: Session = Depends(deps.get_db),
    hcp_id: UUID,
    hcp_in: HCPUpdate,
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Update details of an HCP profile.
    """
    hcp = crud_hcp.get_hcp(db, hcp_id=hcp_id)
    if not hcp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Healthcare Professional profile not found"
        )
    
    # If NPI is changing, verify the new NPI is not already taken
    if hcp_in.npi and hcp_in.npi != hcp.npi:
        existing = crud_hcp.get_hcp_by_npi(db, npi=hcp_in.npi)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"HCP profile with NPI {hcp_in.npi} already exists."
            )
            
    updated = crud_hcp.update_hcp(db, db_obj=hcp, obj_in=hcp_in)
    return updated


@router.delete("/{hcp_id}", response_model=HCPResponse)
def delete_hcp_profile(
    *,
    db: Session = Depends(deps.get_db),
    hcp_id: UUID,
    # Only Admin or Medical Science Liaisons are allowed to delete profiles
    current_user: User = Depends(deps.check_role(["admin", "msl"]))
) -> Any:
    """
    Remove an HCP profile from the system. (Admin and MSL roles only)
    """
    hcp = crud_hcp.get_hcp(db, hcp_id=hcp_id)
    if not hcp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Healthcare Professional profile not found"
        )
    deleted = crud_hcp.delete_hcp(db, hcp_id=hcp_id)
    return deleted
