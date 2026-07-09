from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from app.models.follow_up import FollowUp
from app.schemas.follow_up import FollowUpCreate, FollowUpUpdate


def get_follow_up(db: Session, follow_up_id: UUID) -> Optional[FollowUp]:
    """Retrieve follow-up by ID."""
    return db.query(FollowUp).filter(FollowUp.id == follow_up_id).first()


def get_follow_ups(
    db: Session, 
    skip: int = 0, 
    limit: int = 100, 
    user_id: Optional[UUID] = None,
    hcp_id: Optional[UUID] = None,
    status: Optional[str] = None
) -> List[FollowUp]:
    """Retrieve multiple follow-ups, filtered optionally by user, HCP, or status."""
    query = db.query(FollowUp)
    if user_id:
        query = query.filter(FollowUp.user_id == user_id)
    if hcp_id:
        query = query.filter(FollowUp.hcp_id == hcp_id)
    if status:
        query = query.filter(FollowUp.status == status)
    return query.order_by(FollowUp.due_date.asc()).offset(skip).limit(limit).all()


def create_follow_up(db: Session, obj_in: FollowUpCreate, user_id: UUID) -> FollowUp:
    """Create a follow-up associated with a user and optional HCP."""
    db_obj = FollowUp(
        title=obj_in.title,
        description=obj_in.description,
        due_date=obj_in.due_date,
        status=obj_in.status,
        priority=obj_in.priority,
        hcp_id=obj_in.hcp_id,
        user_id=user_id,
    )
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def update_follow_up(db: Session, db_obj: FollowUp, obj_in: FollowUpUpdate) -> FollowUp:
    """Update a follow-up record."""
    update_data = obj_in.model_dump(exclude_unset=True)
    for field in update_data:
        setattr(db_obj, field, update_data[field])
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def delete_follow_up(db: Session, follow_up_id: UUID) -> Optional[FollowUp]:
    """Delete a follow-up record."""
    follow_up = db.query(FollowUp).filter(FollowUp.id == follow_up_id).first()
    if follow_up:
        db.delete(follow_up)
        db.commit()
    return follow_up


# Alias mappings for backward compatibility with tasks routing
get_task = get_follow_up
get_tasks = get_follow_ups
create_task = create_follow_up
update_task = update_follow_up
delete_task = delete_follow_up
