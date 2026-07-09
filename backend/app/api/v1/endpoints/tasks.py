from typing import Any, List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api import deps
from app.crud import crud_follow_up as crud_task, crud_hcp
from app.schemas.follow_up import FollowUpCreate as TaskCreate, FollowUpResponse as TaskResponse, FollowUpUpdate as TaskUpdate
from app.models.user import User

router = APIRouter()


@router.get("/", response_model=List[TaskResponse])
def read_tasks(
    db: Session = Depends(deps.get_db),
    skip: int = 0,
    limit: int = 100,
    hcp_id: Optional[UUID] = None,
    status: Optional[str] = None,
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Retrieve task items. Defaults to retrieving tasks assigned to the current user.
    """
    # Unless user is admin, restrict query to the user's tasks
    user_filter_id = None if current_user.role == "admin" else current_user.id
    tasks = crud_task.get_tasks(
        db, skip=skip, limit=limit, user_id=user_filter_id, hcp_id=hcp_id, status=status
    )
    return tasks


@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_new_task(
    *,
    db: Session = Depends(deps.get_db),
    task_in: TaskCreate,
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Create a new task / follow-up item.
    """
    # If hcp_id is provided, verify it exists
    if task_in.hcp_id:
        hcp = crud_hcp.get_hcp(db, hcp_id=task_in.hcp_id)
        if not hcp:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Target Healthcare Professional profile not found"
            )
            
    task = crud_task.create_task(db, obj_in=task_in, user_id=current_user.id)
    return task


@router.get("/{task_id}", response_model=TaskResponse)
def read_task_by_id(
    task_id: UUID,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Get detailed information of a task.
    """
    task = crud_task.get_task(db, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task record not found"
        )
        
    # Guard access: only admin or owner can read task
    if task.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this task"
        )
        return task
    return task


@router.put("/{task_id}", response_model=TaskResponse)
def update_task_record(
    *,
    db: Session = Depends(deps.get_db),
    task_id: UUID,
    task_in: TaskUpdate,
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Update a task record details, priority, or status.
    """
    task = crud_task.get_task(db, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task record not found"
        )
        
    # Guard permissions: only admin or owner can update task
    if task.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to update this task"
        )
        
    # If changing hcp_id, verify it exists
    if task_in.hcp_id:
        hcp = crud_hcp.get_hcp(db, hcp_id=task_in.hcp_id)
        if not hcp:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Target Healthcare Professional profile not found"
            )
            
    updated = crud_task.update_task(db, db_obj=task, obj_in=task_in)
    return updated


@router.delete("/{task_id}", response_model=TaskResponse)
def delete_task_record(
    task_id: UUID,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    """
    Delete a task.
    """
    task = crud_task.get_task(db, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task record not found"
        )
        
    # Guard permissions: only admin or owner can delete task
    if task.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this task"
        )
        
    deleted = crud_task.delete_task(db, task_id)
    return deleted
