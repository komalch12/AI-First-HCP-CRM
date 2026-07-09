from typing import List, Optional, Tuple
from uuid import UUID
from sqlalchemy import or_, desc, asc
from sqlalchemy.orm import Session
from app.models.hcp import HCP
from app.schemas.hcp import HCPCreate, HCPUpdate


def get_hcp(db: Session, hcp_id: UUID) -> Optional[HCP]:
    """Retrieve HCP by ID."""
    return db.query(HCP).filter(HCP.id == hcp_id).first()


def get_hcp_by_npi(db: Session, npi: str) -> Optional[HCP]:
    """Retrieve HCP by NPI (National Provider Identifier)."""
    return db.query(HCP).filter(HCP.npi == npi).first()


def get_hcp_by_email(db: Session, email: str) -> Optional[HCP]:
    """Retrieve HCP by Email."""
    return db.query(HCP).filter(HCP.email == email).first()


def get_hcps(
    db: Session, 
    skip: int = 0, 
    limit: int = 100, 
    specialty: Optional[str] = None,
    state: Optional[str] = None,
    institution: Optional[str] = None,
    status: Optional[str] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc"
) -> Tuple[int, List[HCP]]:
    """Retrieve multiple HCPs, filtered and sorted dynamically, returning (total_count, items)."""
    query = db.query(HCP)
    if specialty:
        query = query.filter(HCP.specialty.ilike(f"%{specialty}%"))
    if state:
        query = query.filter(HCP.state.ilike(f"%{state}%"))
    if institution:
        query = query.filter(HCP.institution.ilike(f"%{institution}%"))
    if status:
        query = query.filter(HCP.status == status)
        
    total_count = query.count()
    
    allowed_sort_fields = {
        "first_name": HCP.first_name,
        "last_name": HCP.last_name,
        "specialty": HCP.specialty,
        "npi": HCP.npi,
        "institution": HCP.institution,
        "state": HCP.state,
        "status": HCP.status,
        "created_at": HCP.created_at,
        "updated_at": HCP.updated_at
    }
    
    sort_col = allowed_sort_fields.get(sort_by, HCP.created_at)
    if sort_order.lower() == "asc":
        query = query.order_by(asc(sort_col))
    else:
        query = query.order_by(desc(sort_col))
        
    items = query.offset(skip).limit(limit).all()
    return total_count, items


def create_hcp(db: Session, obj_in: HCPCreate) -> HCP:
    """Register a new HCP."""
    db_obj = HCP(
        first_name=obj_in.first_name,
        last_name=obj_in.last_name,
        email=obj_in.email,
        phone=obj_in.phone,
        specialty=obj_in.specialty,
        npi=obj_in.npi,
        license_number=obj_in.license_number,
        state=obj_in.state,
        institution=obj_in.institution,
        status=obj_in.status,
    )
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def update_hcp(db: Session, db_obj: HCP, obj_in: HCPUpdate) -> HCP:
    """Update an HCP profile."""
    update_data = obj_in.model_dump(exclude_unset=True)
    for field in update_data:
        setattr(db_obj, field, update_data[field])
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def delete_hcp(db: Session, hcp_id: UUID) -> Optional[HCP]:
    """Remove an HCP."""
    hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
    if hcp:
        db.delete(hcp)
        db.commit()
    return hcp


def search_hcps(
    db: Session,
    q: str,
    skip: int = 0,
    limit: int = 100,
    state: Optional[str] = None,
    status: Optional[str] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc"
) -> Tuple[int, List[HCP]]:
    """
    Search HCP profiles across name, specialty, institution, NPI, and state.
    Returns (total_count, items).
    """
    query = db.query(HCP)
    if q and q.strip():
        search_filter = or_(
            HCP.first_name.ilike(f"%{q}%"),
            HCP.last_name.ilike(f"%{q}%"),
            HCP.specialty.ilike(f"%{q}%"),
            HCP.institution.ilike(f"%{q}%"),
            HCP.npi.ilike(f"%{q}%"),
            HCP.state.ilike(f"%{q}%")
        )
        query = query.filter(search_filter)
        
    if state:
        query = query.filter(HCP.state.ilike(f"%{state}%"))
    if status:
        query = query.filter(HCP.status == status)
        
    total_count = query.count()
    
    allowed_sort_fields = {
        "first_name": HCP.first_name,
        "last_name": HCP.last_name,
        "specialty": HCP.specialty,
        "npi": HCP.npi,
        "institution": HCP.institution,
        "state": HCP.state,
        "status": HCP.status,
        "created_at": HCP.created_at,
        "updated_at": HCP.updated_at
    }
    
    sort_col = allowed_sort_fields.get(sort_by, HCP.created_at)
    if sort_order.lower() == "asc":
        query = query.order_by(asc(sort_col))
    else:
        query = query.order_by(desc(sort_col))
        
    items = query.offset(skip).limit(limit).all()
    return total_count, items

