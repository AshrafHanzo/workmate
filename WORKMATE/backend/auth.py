"""
JWT Authentication utilities for the notification system.
"""
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

# =============================================================================
# CONFIGURATION
# =============================================================================
# IMPORTANT: Change this secret key in production!
SECRET_KEY = "your-super-secret-key-change-in-production-make-it-long-and-random"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# HTTP Bearer security scheme
security = HTTPBearer()

# =============================================================================
# PASSWORD UTILITIES
# =============================================================================
def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    """Hash a password."""
    return pwd_context.hash(password)

# =============================================================================
# JWT TOKEN UTILITIES
# =============================================================================
def create_access_token(user_id: int, username: str, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token containing user_id.
    
    Args:
        user_id: The user's ID to encode in the token
        username: The username
        expires_delta: Optional custom expiration time
    
    Returns:
        Encoded JWT token string
    """
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode = {
        "sub": str(user_id),  # Subject is the user_id
        "username": username,
        "user_id": user_id,
        "exp": expire,
        "iat": datetime.utcnow()
    }
    
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def decode_token(token: str) -> Optional[dict]:
    """
    Decode and validate a JWT token.
    
    Args:
        token: The JWT token string
    
    Returns:
        Decoded token payload or None if invalid
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError as e:
        print(f"JWT decode error: {e}")
        return None

def get_user_id_from_token(token: str) -> Optional[int]:
    """
    Extract user_id from a JWT token.
    
    Args:
        token: The JWT token string
    
    Returns:
        User ID or None if token is invalid
    """
    payload = decode_token(token)
    if payload:
        return payload.get("user_id")
    return None

# =============================================================================
# FASTAPI DEPENDENCY - For REST API authentication
# =============================================================================
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """
    FastAPI dependency to get the current authenticated user from JWT.
    
    Raises:
        HTTPException: If token is invalid or expired
    """
    token = credentials.credentials
    payload = decode_token(token)
    
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    return {
        "user_id": payload.get("user_id"),
        "username": payload.get("username")
    }

# =============================================================================
# WEBSOCKET TOKEN VALIDATION
# =============================================================================
def validate_websocket_token(token: str) -> Optional[int]:
    """
    Validate a token for WebSocket connection.
    
    Args:
        token: The JWT token from query parameter
    
    Returns:
        User ID if valid, None otherwise
    """
    return get_user_id_from_token(token)
