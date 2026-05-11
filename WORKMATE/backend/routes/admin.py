"""
Admin routes for super admin access to manage companies and users.
Uses super_admins table and user_Workpilot table (matching existing database).
"""
from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional, List
import hashlib
from jose import JWTError, jwt

from database import get_connection

router = APIRouter(prefix="/admin", tags=["admin"])
security = HTTPBearer(auto_error=False)

# =============================================================================
# UTILITIES
# =============================================================================
SECRET_KEY = "your-super-secret-key-change-in-production-make-it-long-and-random"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

def hash_password(password: str) -> str:
    """Simple SHA256 hash - matches existing database"""
    return hashlib.sha256(password.encode()).hexdigest()

def create_access_token(user_id: int, username: str, company_id: int = None, role: str = "user", is_super_admin: bool = False) -> str:
    from datetime import datetime, timedelta
    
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

def decode_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError as e:
        print(f"JWT decode error: {e}")
        return None

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = decode_token(credentials.credentials)
    if payload is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return {
        "user_id": payload.get("user_id"),
        "username": payload.get("username"),
        "company_id": payload.get("company_id"),
        "role": payload.get("role"),
        "is_super_admin": payload.get("is_super_admin", False)
    }

# =============================================================================
# PYDANTIC MODELS
# =============================================================================
class AdminLoginRequest(BaseModel):
    email: str
    password: str

class CompanyCreate(BaseModel):
    company_name: str
    company_code: str
    company_email: str
    admin_name: str
    admin_email: str
    admin_password: str

class CompanyUpdate(BaseModel):
    company_name: Optional[str] = None
    company_code: Optional[str] = None
    company_email: Optional[str] = None

class UserCreate(BaseModel):
    user_name: str
    email: str
    password: str
    role: str = "user"
    dept_id: Optional[int] = None

class UserUpdate(BaseModel):
    user_name: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = None
    dept_id: Optional[int] = None
    is_active: Optional[bool] = None

class DepartmentCreate(BaseModel):
    dept_name: str

class PasswordReset(BaseModel):
    new_password: str

# =============================================================================
# SUPER ADMIN LOGIN
# =============================================================================
@router.post("/login")
async def admin_login(request: AdminLoginRequest):
    """Super Admin login - uses super_admins table."""
    async with get_connection() as conn:
        admin = await conn.fetchrow(
            """
            SELECT admin_id, username, email, password_hash
            FROM super_admins
            WHERE email = $1 AND is_active = TRUE
            """,
            request.email
        )
    
    if not admin:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Verify password using SHA256
    if admin["password_hash"] != hash_password(request.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    access_token = create_access_token(
        admin["admin_id"],
        admin["username"],
        company_id=None,
        role="super_admin",
        is_super_admin=True
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "admin_id": admin["admin_id"],
        "username": admin["username"],
        "email": admin["email"],
        "is_super_admin": True
    }

# =============================================================================
# COMPANIES
# =============================================================================
@router.get("/companies")
async def list_companies(current_user: dict = Depends(get_current_user)):
    """List all companies (Super Admin only)."""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    async with get_connection() as conn:
        companies = await conn.fetch("""
            SELECT c.company_id, c.company_name, c.company_code, c.company_email, 
                   c.is_active, c.created_at,
                   (SELECT COUNT(*) FROM user_Workpilot u WHERE u.company_id = c.company_id) as user_count,
                   (SELECT COUNT(*) FROM tasks t WHERE t.company_id = c.company_id) as task_count
            FROM companies c
            ORDER BY c.company_name
        """)
        
        return {"companies": [dict(c) for c in companies]}

@router.post("/companies")
async def create_company(company: CompanyCreate, current_user: dict = Depends(get_current_user)):
    """Create a new company with admin user."""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    async with get_connection() as conn:
        async with conn.transaction():
            # Create company
            result = await conn.fetchrow("""
                INSERT INTO companies (company_name, company_code, company_email)
                VALUES ($1, $2, $3)
                RETURNING company_id
            """, company.company_name, company.company_code, company.company_email)
            
            company_id = result["company_id"]
            
            # Create admin user for company
            password_hash = hash_password(company.admin_password)
            await conn.execute("""
                INSERT INTO user_Workpilot (user_name, email, password_hash, role, company_id, is_active)
                VALUES ($1, $2, $3, 'admin', $4, TRUE)
            """, company.admin_name, company.admin_email, password_hash, company_id)
            
            # Create default departments
            default_depts = ['IT', 'Finance', 'HR', 'Operations']
            for dept in default_depts:
                await conn.execute("""
                    INSERT INTO departments (dept_name, company_id)
                    VALUES ($1, $2)
                """, dept, company_id)
            
            return {"message": "Company created successfully", "company_id": company_id}

@router.get("/companies/{company_id}")
async def get_company(company_id: int, current_user: dict = Depends(get_current_user)):
    """Get company details with users and departments."""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    async with get_connection() as conn:
        company = await conn.fetchrow("""
            SELECT company_id, company_name, company_code, company_email, is_active, created_at
            FROM companies WHERE company_id = $1
        """, company_id)
        
        if not company:
            raise HTTPException(status_code=404, detail="Company not found")
        
        users = await conn.fetch("""
            SELECT user_id, user_name, email, role, is_active, created_at
            FROM user_Workpilot WHERE company_id = $1
            ORDER BY role, user_name
        """, company_id)
        
        departments = await conn.fetch("""
            SELECT dept_id, dept_name FROM departments WHERE company_id = $1
            ORDER BY dept_name
        """, company_id)
        
        return {
            "company": dict(company),
            "users": [dict(u) for u in users],
            "departments": [dict(d) for d in departments]
        }

@router.put("/companies/{company_id}")
async def update_company(company_id: int, company: CompanyUpdate, current_user: dict = Depends(get_current_user)):
    """Update company details."""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    async with get_connection() as conn:
        updates = []
        values = []
        i = 1
        
        if company.company_name:
            updates.append(f"company_name = ${i}")
            values.append(company.company_name)
            i += 1
        if company.company_code:
            updates.append(f"company_code = ${i}")
            values.append(company.company_code)
            i += 1
        if company.company_email:
            updates.append(f"company_email = ${i}")
            values.append(company.company_email)
            i += 1
        
        if updates:
            values.append(company_id)
            await conn.execute(f"""
                UPDATE companies SET {', '.join(updates)}
                WHERE company_id = ${i}
            """, *values)
        
        return {"message": "Company updated"}

@router.delete("/companies/{company_id}")
async def delete_company(company_id: int, current_user: dict = Depends(get_current_user)):
    """Delete a company and all its data."""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    async with get_connection() as conn:
        async with conn.transaction():
            # Delete in order due to foreign keys
            await conn.execute("DELETE FROM tasks WHERE company_id = $1", company_id)
            await conn.execute("DELETE FROM user_Workpilot WHERE company_id = $1", company_id)
            await conn.execute("DELETE FROM departments WHERE company_id = $1", company_id)
            await conn.execute("DELETE FROM companies WHERE company_id = $1", company_id)
            
            return {"message": "Company deleted"}

@router.patch("/companies/{company_id}/toggle")
async def toggle_company(company_id: int, current_user: dict = Depends(get_current_user)):
    """Toggle company active status."""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    async with get_connection() as conn:
        result = await conn.fetchrow("""
            UPDATE companies SET is_active = NOT is_active
            WHERE company_id = $1
            RETURNING is_active
        """, company_id)
        return {"message": "Status updated", "is_active": result["is_active"]}

# =============================================================================
# USERS
# =============================================================================
@router.post("/companies/{company_id}/users")
async def create_user(company_id: int, user: UserCreate, current_user: dict = Depends(get_current_user)):
    """Create a new user in a company."""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    async with get_connection() as conn:
        password_hash = hash_password(user.password)
        result = await conn.fetchrow("""
            INSERT INTO user_Workpilot (user_name, email, password_hash, role, dept_id, company_id, is_active)
            VALUES ($1, $2, $3, $4, $5, $6, TRUE)
            RETURNING user_id
        """, user.user_name, user.email, password_hash, user.role, user.dept_id, company_id)
        
        return {"message": "User created", "user_id": result["user_id"]}

@router.put("/companies/{company_id}/users/{user_id}")
async def update_user(company_id: int, user_id: int, user: UserUpdate, current_user: dict = Depends(get_current_user)):
    """Update user details."""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    async with get_connection() as conn:
        updates = []
        values = []
        i = 1
        
        if user.user_name:
            updates.append(f"user_name = ${i}")
            values.append(user.user_name)
            i += 1
        if user.email:
            updates.append(f"email = ${i}")
            values.append(user.email)
            i += 1
        if user.role:
            updates.append(f"role = ${i}")
            values.append(user.role)
            i += 1
        if user.dept_id is not None:
            updates.append(f"dept_id = ${i}")
            values.append(user.dept_id if user.dept_id > 0 else None)
            i += 1
        if user.is_active is not None:
            updates.append(f"is_active = ${i}")
            values.append(user.is_active)
            i += 1
        
        if updates:
            values.extend([user_id, company_id])
            await conn.execute(f"""
                UPDATE user_Workpilot SET {', '.join(updates)}
                WHERE user_id = ${i} AND company_id = ${i+1}
            """, *values)
        
        return {"message": "User updated"}

@router.delete("/companies/{company_id}/users/{user_id}")
async def delete_user(company_id: int, user_id: int, current_user: dict = Depends(get_current_user)):
    """Delete a user."""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    async with get_connection() as conn:
        await conn.execute("""
            DELETE FROM user_Workpilot WHERE user_id = $1 AND company_id = $2
        """, user_id, company_id)
        return {"message": "User deleted"}

@router.post("/companies/{company_id}/users/{user_id}/reset-password")
async def reset_user_password(company_id: int, user_id: int, reset: PasswordReset, current_user: dict = Depends(get_current_user)):
    """Reset user password."""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    async with get_connection() as conn:
        password_hash = hash_password(reset.new_password)
        await conn.execute("""
            UPDATE user_Workpilot SET password_hash = $1 WHERE user_id = $2 AND company_id = $3
        """, password_hash, user_id, company_id)
        return {"message": "Password reset successful"}

# =============================================================================
# DEPARTMENTS
# =============================================================================
@router.post("/companies/{company_id}/departments")
async def create_department(company_id: int, dept: DepartmentCreate, current_user: dict = Depends(get_current_user)):
    """Create a new department."""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    async with get_connection() as conn:
        result = await conn.fetchrow("""
            INSERT INTO departments (dept_name, company_id)
            VALUES ($1, $2)
            RETURNING dept_id
        """, dept.dept_name, company_id)
        return {"message": "Department created", "dept_id": result["dept_id"]}

@router.delete("/companies/{company_id}/departments/{dept_id}")
async def delete_department(company_id: int, dept_id: int, current_user: dict = Depends(get_current_user)):
    """Delete a department."""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    async with get_connection() as conn:
        async with conn.transaction():
            # Set users' dept_id to null first
            await conn.execute("""
                UPDATE user_Workpilot SET dept_id = NULL WHERE dept_id = $1 AND company_id = $2
            """, dept_id, company_id)
            await conn.execute("""
                DELETE FROM departments WHERE dept_id = $1 AND company_id = $2
            """, dept_id, company_id)
            return {"message": "Department deleted"}
