from typing import Any, List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api import deps
from app.crud import crud_interaction, crud_hcp
from app.schemas.interaction import InteractionCreate, InteractionResponse, InteractionUpdate
from app.models.user import User

router = APIRouter()


@router.get("/", response_model=List[InteractionResponse])
def read_interactions(
    db: Session = Depends(deps.get_db),
    skip: int = 0,
    limit: int = 100,
    hcp_id: Optional[UUID] = None,
    user_id: Optional[UUID] = None,
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Retrieve logged interactions. Optionally filter by HCP or User.
    """
    interactions = crud_interaction.get_interactions(
        db, skip=skip, limit=limit, hcp_id=hcp_id, user_id=user_id
    )
    return interactions


@router.post("/", response_model=InteractionResponse, status_code=status.HTTP_201_CREATED)
def log_interaction(
    *,
    db: Session = Depends(deps.get_db),
    interaction_in: InteractionCreate,
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Log a new interaction (Scientific Exchange, Meeting, call, email) with an HCP.
    """
    # Verify target HCP exists
    hcp = crud_hcp.get_hcp(db, hcp_id=interaction_in.hcp_id)
    if not hcp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Target Healthcare Professional profile not found"
        )
        
    logged = crud_interaction.create_interaction(
        db, obj_in=interaction_in, user_id=current_user.id
    )
    return logged


@router.get("/search", response_model=List[InteractionResponse])
def search_interactions(
    db: Session = Depends(deps.get_db),
    q: Optional[str] = None,
    hcp_id: Optional[UUID] = None,
    user_id: Optional[UUID] = None,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Search logged interactions.
    """
    interactions = crud_interaction.search_interactions(
        db, q=q or "", skip=skip, limit=limit, hcp_id=hcp_id, user_id=user_id
    )
    return interactions


@router.get("/{interaction_id}", response_model=InteractionResponse)
def read_interaction_by_id(
    interaction_id: UUID,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Get detailed logs of an interaction.
    """
    interaction = crud_interaction.get_interaction(db, interaction_id=interaction_id)
    if not interaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interaction record not found"
        )
    return interaction


@router.delete("/{interaction_id}", response_model=InteractionResponse)
def remove_interaction(
    interaction_id: UUID,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Delete an interaction log. Only the user who logged the interaction or an Admin can delete it.
    """
    interaction = crud_interaction.get_interaction(db, interaction_id=interaction_id)
    if not interaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interaction record not found"
        )
        
    # Ownership guard
    if interaction.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this interaction log"
        )
        
    deleted = crud_interaction.delete_interaction(db, interaction_id=interaction_id)
    return deleted


@router.put("/{interaction_id}", response_model=InteractionResponse)
def update_interaction(
    *,
    db: Session = Depends(deps.get_db),
    interaction_id: UUID,
    interaction_in: InteractionUpdate,
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Update an interaction log. Only the user who logged the interaction or an Admin can edit it.
    """
    interaction = crud_interaction.get_interaction(db, interaction_id=interaction_id)
    if not interaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interaction record not found"
        )
        
    # Ownership guard
    if interaction.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to edit this interaction log"
        )
        
    # If hcp_id is updated, verify the new HCP exists
    if interaction_in.hcp_id:
        hcp = crud_hcp.get_hcp(db, hcp_id=interaction_in.hcp_id)
        if not hcp:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Target Healthcare Professional profile not found"
            )
            
    updated = crud_interaction.update_interaction(
        db, db_obj=interaction, obj_in=interaction_in
    )
    return updated
