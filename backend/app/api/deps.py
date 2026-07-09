from typing import Generator
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import verify_token
from app.models.user import User

# Define the OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/auth/login"
)


def get_current_user(
    db: Session = Depends(get_db), 
    token: str = Depends(oauth2_scheme)
) -> User:
    """
    FastAPI dependency that decodes a JWT token, verifies its signature,
    and returns the database User record. Raises 401 if unauthorized.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    # Verify token payload and retrieve subject
    token_sub = verify_token(token)
    if token_sub is None:
        raise credentials_exception
        
    import uuid
    
    # Query database for user
    user = None
    try:
        user_uuid = uuid.UUID(token_sub)
        user = db.query(User).filter(User.id == user_uuid).first()
    except ValueError:
        pass
        
    if user is None:
        # Fallback to check if subject is email instead of id
        user = db.query(User).filter(User.email == token_sub).first()
        
    if user is None or not user.is_active:
        raise credentials_exception
        
    return user


def check_role(allowed_roles: list[str]):
    """
    Dependency generator to check if the current user belongs to allowed roles.
    """
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource"
            )
        return current_user
    return role_checker
