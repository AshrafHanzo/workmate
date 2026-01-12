"""
Authentication routes for login and token generation.
"""
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from auth import create_access_token, verify_password
from database import get_connection

router = APIRouter(prefix="/auth", tags=["authentication"])

# =============================================================================
# PYDANTIC MODELS
# =============================================================================
class LoginRequest(BaseModel):
    """Login request model."""
    username: str
    password: str

class LoginResponse(BaseModel):
    """Login response with JWT token."""
    access_token: str
    token_type: str
    user_id: int
    username: str

class TokenTestRequest(BaseModel):
    """Request for generating a test token."""
    user_id: int
    username: str

# =============================================================================
# POST /auth/login
# Authenticate user and return JWT token
# =============================================================================
@router.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """
    Authenticate user with username and password.
    Returns JWT token on success.
    """
    async with get_connection() as conn:
        # Check if users table exists and fetch user
        user = await conn.fetchrow(
            """
            SELECT id, username, password_hash
            FROM users
            WHERE username = $1
            """,
            request.username
        )
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )
    
    # Verify password
    if not verify_password(request.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )
    
    # Generate JWT token
    access_token = create_access_token(user["id"], user["username"])
    
    return LoginResponse(
        access_token=access_token,
        token_type="bearer",
        user_id=user["id"],
        username=user["username"]
    )

# =============================================================================
# POST /auth/test-token
# Generate a test token for a specific user_id (FOR TESTING ONLY)
# Remove this endpoint in production!
# =============================================================================
@router.post("/test-token", response_model=LoginResponse)
async def generate_test_token(request: TokenTestRequest):
    """
    Generate a test JWT token for a specific user_id.
    
    ⚠️ WARNING: This is for testing only! Remove in production!
    """
    access_token = create_access_token(request.user_id, request.username)
    
    return LoginResponse(
        access_token=access_token,
        token_type="bearer",
        user_id=request.user_id,
        username=request.username
    )
