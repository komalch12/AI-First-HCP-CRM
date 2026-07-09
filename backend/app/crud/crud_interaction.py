from typing import List, Optional
from uuid import UUID
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.models.interaction import Interaction
from app.schemas.interaction import InteractionCreate, InteractionUpdate


def get_interaction(db: Session, interaction_id: UUID) -> Optional[Interaction]:
    """Retrieve scientific interaction log by ID."""
    return db.query(Interaction).filter(Interaction.id == interaction_id).first()


def get_interactions(
    db: Session, 
    skip: int = 0, 
    limit: int = 100, 
    hcp_id: Optional[UUID] = None,
    user_id: Optional[UUID] = None
) -> List[Interaction]:
    """Retrieve multiple interactions, optionally filtered by HCP or User."""
    query = db.query(Interaction)
    if hcp_id:
        query = query.filter(Interaction.hcp_id == hcp_id)
    if user_id:
        query = query.filter(Interaction.user_id == user_id)
    return query.order_by(Interaction.date.desc()).offset(skip).limit(limit).all()


def create_interaction(db: Session, obj_in: InteractionCreate, user_id: UUID) -> Interaction:
    """Log a new interaction associated with a User and an HCP."""
    db_obj = Interaction(
        hcp_id=obj_in.hcp_id,
        user_id=user_id,
        type=obj_in.type,
        status=obj_in.status,
        date=obj_in.date,
        summary=obj_in.summary,
        details=obj_in.details,
    )
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def delete_interaction(db: Session, interaction_id: UUID) -> Optional[Interaction]:
    """Delete an interaction log."""
    db_obj = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if db_obj:
        db.delete(db_obj)
        db.commit()
    return db_obj


def update_interaction(db: Session, db_obj: Interaction, obj_in: InteractionUpdate) -> Interaction:
    """Update an interaction log."""
    update_data = obj_in.model_dump(exclude_unset=True)
    for field in update_data:
        setattr(db_obj, field, update_data[field])
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def search_interactions(
    db: Session,
    q: str,
    skip: int = 0,
    limit: int = 100,
    hcp_id: Optional[UUID] = None,
    user_id: Optional[UUID] = None
) -> List[Interaction]:
    """Search interaction logs by keyword in summary or details, with filters."""
    query = db.query(Interaction)
    if q and q.strip():
        search_filter = or_(
            Interaction.summary.ilike(f"%{q}%"),
            Interaction.details.ilike(f"%{q}%"),
            Interaction.type.ilike(f"%{q}%")
        )
        query = query.filter(search_filter)
    if hcp_id:
        query = query.filter(Interaction.hcp_id == hcp_id)
    if user_id:
        query = query.filter(Interaction.user_id == user_id)
    return query.order_by(Interaction.date.desc()).offset(skip).limit(limit).all()
