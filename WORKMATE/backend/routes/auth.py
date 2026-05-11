"""
Authentication routes for login and token generation.
Uses SHA256 hashing to match existing database.
"""
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from typing import Optional
import hashlib

from database import get_connection

router = APIRouter(prefix="/auth", tags=["authentication"])

# =============================================================================
# UTILITIES (matching old task_api.py)
# =============================================================================
SECRET_KEY = "your-super-secret-key-change-in-production-make-it-long-and-random"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

def hash_password(password: str) -> str:
    """Simple SHA256 hash for passwords - matches existing database"""
    return hashlib.sha256(password.encode()).hexdigest()

def create_access_token(user_id: int, username: str, company_id: int = None, role: str = "user", is_super_admin: bool = False) -> str:
    from datetime import datetime, timedelta
    from jose import jwt
    
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode = {
        "sub": str(user_id),
        "username": username,
        "user_id": user_id,
        "company_id": company_id,
        "role": role,
        "is_super_admin": is_super_admin,
        "exp": expire,
        "iat": datetime.utcnow()
    }
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# =============================================================================
# PYDANTIC MODELS
# =============================================================================
class LoginRequest(BaseModel):
    """Login request model."""
    email: str
    password: str

class LoginResponse(BaseModel):
    """Login response with JWT token."""
    access_token: str
    token_type: str
    user_id: int
    username: str
    email: str
    role: Optional[str] = None
    company_id: Optional[int] = None
    company_name: Optional[str] = None
    company_code: Optional[str] = None
    dept_id: Optional[int] = None

class TokenTestRequest(BaseModel):
    """Request for generating a test token."""
    user_id: int
    username: str

# =============================================================================
# POST /auth/login
# Company user login - uses user_Workpilot table
# =============================================================================
@router.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """
    Authenticate company user with email and password.
    Uses user_Workpilot table (matching existing database).
    """
    async with get_connection() as conn:
        # Fetch user with company info from user_Workpilot
        user = await conn.fetchrow(
            """
            SELECT u.user_id, u.user_name, u.email, u.password_hash, u.role,
                   u.company_id, u.dept_id, c.company_name, c.company_code
            FROM user_Workpilot u
            LEFT JOIN companies c ON u.company_id = c.company_id
            WHERE u.email = $1 AND u.is_active = TRUE
            """,
            request.email
        )
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Verify password using SHA256
    if not user["password_hash"] or user["password_hash"] != hash_password(request.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Generate JWT token
    access_token = create_access_token(
        user["user_id"], 
        user["user_name"],
        company_id=user["company_id"],
        role=user["role"] or "user"
    )
    
    return LoginResponse(
        access_token=access_token,
        token_type="bearer",
        user_id=user["user_id"],
        username=user["user_name"],
        email=user["email"],
        role=user["role"],
        company_id=user["company_id"],
        company_name=user["company_name"],
        company_code=user["company_code"],
        dept_id=user["dept_id"]
    )

# =============================================================================
# POST /auth/test-token
# Generate a test token for a specific user_id (FOR TESTING ONLY)
# =============================================================================
@router.post("/test-token")
async def generate_test_token(request: TokenTestRequest):
    """
    Generate a test JWT token for a specific user_id.
    Validates user exists in user_Workpilot table.
    """
    async with get_connection() as conn:
        user = await conn.fetchrow(
            """
            SELECT user_id, user_name, email, dept_id
            FROM user_Workpilot
            WHERE user_id = $1 AND user_name = $2 AND is_active = TRUE
            """,
            request.user_id, request.username
        )
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid user ID or username")
    
    access_token = create_access_token(user["user_id"], user["user_name"])
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": user["user_id"],
        "username": user["user_name"],
        "dept_id": user["dept_id"]
    }
