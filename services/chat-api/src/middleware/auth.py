"""
JWT authentication middleware for Chat API service.
Validates JWT tokens and enforces user authentication.
"""
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel

from ..config import settings
from ..utils.logging import get_logger

logger = get_logger(__name__)

security = HTTPBearer()


class TokenData(BaseModel):
    """JWT token payload data."""
    user_id: str
    username: Optional[str] = None
    email: Optional[str] = None


class CurrentUser(BaseModel):
    """Current authenticated user."""
    user_id: str
    username: Optional[str] = None
    email: Optional[str] = None


async def verify_token(token: str) -> TokenData:
    """
    Verify JWT token and extract user data.
    
    Args:
        token: JWT token string
    
    Returns:
        TokenData with user information
    
    Raises:
        HTTPException: If token is invalid or expired
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        
        user_id: str = payload.get("sub")
        if user_id is None:
            logger.warning("token_missing_user_id")
            raise credentials_exception
        
        token_data = TokenData(
            user_id=user_id,
            username=payload.get("username"),
            email=payload.get("email"),
        )
        
        return token_data
    
    except JWTError as e:
        logger.warning("token_validation_failed", error=str(e))
        raise credentials_exception


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> CurrentUser:
    """
    Dependency to get current authenticated user.
    
    Args:
        credentials: HTTP Bearer credentials
    
    Returns:
        CurrentUser with user information
    
    Raises:
        HTTPException: If authentication fails
    """
    token = credentials.credentials
    token_data = await verify_token(token)
    
    current_user = CurrentUser(
        user_id=token_data.user_id,
        username=token_data.username,
        email=token_data.email,
    )
    
    logger.debug("user_authenticated", user_id=current_user.user_id)
    
    return current_user


async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
) -> Optional[CurrentUser]:
    """
    Dependency to get current user if authenticated, None otherwise.
    
    Args:
        credentials: Optional HTTP Bearer credentials
    
    Returns:
        CurrentUser if authenticated, None otherwise
    """
    if credentials is None:
        return None
    
    try:
        return await get_current_user(credentials)
    except HTTPException:
        return None
