"""
Task Management System - Unified FastAPI Backend
Combines Task Management API + Chrome Extension Notification System
All routes on single port 8000
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Depends, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional, List, Dict
import psycopg2
from psycopg2.extras import RealDictCursor
import json
import os
import shutil
import hashlib
from datetime import date, datetime, timedelta
import uvicorn

# JWT Authentication
from jose import JWTError, jwt
from passlib.context import CryptContext

# ==================== CONFIGURATION ====================
DB_CONFIG = {
    'host': '103.14.123.44',
    'port': 5432,
    'database': 'mydb',
    'user': 'sql_developer',
    'password': 'Dev@123'
}

# JWT Config
SECRET_KEY = "your-super-secret-key-change-in-production-make-it-long-and-random"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

# Paths
UPLOADS_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer(auto_error=False)

# ==================== PYDANTIC MODELS ====================
class TaskCreate(BaseModel):
    task_name: str
    assigned_from_dept: int
    assigned_from_user: int
    assigned_date: Optional[str] = None
    completion_date: Optional[str] = None
    allocated_to_dept: int
    allocated_to_user: int
    task_data: Optional[dict] = None
    status: Optional[str] = "Pending"
    priority: Optional[str] = "Medium"

class LoginRequest(BaseModel):
    email: str
    password: str

class AdminLoginRequest(BaseModel):
    email: str
    password: str

class CreateCompanyRequest(BaseModel):
    company_name: str
    company_code: str
    company_email: str
    admin_name: str
    admin_email: str
    admin_password: str

class TokenTestRequest(BaseModel):
    user_id: int
    username: str

class MarkReadRequest(BaseModel):
    notification_id: int


# ==================== JWT AUTH UTILITIES ====================
def hash_password(password: str) -> str:
    """Simple SHA256 hash for passwords"""
    return hashlib.sha256(password.encode()).hexdigest()

def create_access_token(user_id: int, username: str, company_id: int = None, role: str = "user", is_super_admin: bool = False) -> str:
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

def decode_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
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

def validate_websocket_token(token: str) -> Optional[int]:
    payload = decode_token(token)
    return payload.get("user_id") if payload else None


# ==================== WEBSOCKET MANAGER ====================
class WebSocketManager:
    def __init__(self):
        self.active_connections: Dict[int, List[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, user_id: int):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)
        print(f"✅ WebSocket connected: user_id={user_id}")
    
    def disconnect(self, websocket: WebSocket, user_id: int):
        if user_id in self.active_connections:
            if websocket in self.active_connections[user_id]:
                self.active_connections[user_id].remove(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
    
    async def send_to_user(self, user_id: int, message: dict):
        if user_id not in self.active_connections:
            return
        for websocket in self.active_connections[user_id]:
            try:
                await websocket.send_json(message)
            except:
                pass
    
    def get_connection_count(self) -> int:
        return sum(len(conns) for conns in self.active_connections.values())
    
    def get_connected_users(self) -> List[int]:
        return list(self.active_connections.keys())

ws_manager = WebSocketManager()


# ==================== DATABASE ====================
def get_db_connection():
    return psycopg2.connect(**DB_CONFIG, cursor_factory=RealDictCursor)


# ==================== CREATE FASTAPI APP ====================
app = FastAPI(title="Task Management System + Extension API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files
app.mount("/uploads", StaticFiles(directory=UPLOADS_FOLDER), name="uploads")


# ==================== ROOT & HEALTH ====================
@app.get("/")
async def root():
    return {
        "status": "running",
        "service": "Task Management + Extension API",
        "version": "2.0.0"
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "websocket_connections": ws_manager.get_connection_count(),
        "connected_users": ws_manager.get_connected_users()
    }


# ==================== AUTH ROUTES ====================
@app.post("/auth/test-token")
async def generate_test_token(request: TokenTestRequest):
    """Generate JWT token - validates user exists in user_Workpilot table"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Verify user exists in user_Workpilot table
    cursor.execute("""
        SELECT user_id, user_name, email, dept_id 
        FROM user_Workpilot 
        WHERE user_id = %s AND user_name = %s AND is_active = TRUE
    """, (request.user_id, request.username))
    
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid user ID or username")
    
    access_token = create_access_token(user['user_id'], user['user_name'])
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": user['user_id'],
        "username": user['user_name'],
        "dept_id": user['dept_id']
    }


# ==================== SUPER ADMIN AUTH ====================
@app.post("/admin/login")
async def admin_login(request: AdminLoginRequest):
    """Super Admin login endpoint"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT admin_id, username, email, password_hash 
        FROM super_admins 
        WHERE email = %s AND is_active = TRUE
    """, (request.email,))
    
    admin = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if not admin:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Verify password
    if admin['password_hash'] != hash_password(request.password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    access_token = create_access_token(
        admin['admin_id'], 
        admin['username'], 
        company_id=None, 
        role="super_admin", 
        is_super_admin=True
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "admin_id": admin['admin_id'],
        "username": admin['username'],
        "email": admin['email'],
        "is_super_admin": True
    }


# ==================== COMPANY USER AUTH ====================
@app.post("/auth/login")
async def company_login(request: LoginRequest):
    """Company user login endpoint"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT u.user_id, u.user_name, u.email, u.password_hash, u.role, 
               u.company_id, u.dept_id, c.company_name, c.company_code
        FROM user_Workpilot u
        LEFT JOIN companies c ON u.company_id = c.company_id
        WHERE u.email = %s AND u.is_active = TRUE
    """, (request.email,))
    
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Verify password
    if not user['password_hash'] or user['password_hash'] != hash_password(request.password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    access_token = create_access_token(
        user['user_id'], 
        user['user_name'], 
        company_id=user['company_id'], 
        role=user['role'] or 'user'
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": user['user_id'],
        "username": user['user_name'],
        "email": user['email'],
        "role": user['role'],
        "company_id": user['company_id'],
        "company_name": user['company_name'],
        "company_code": user['company_code'],
        "dept_id": user['dept_id']
    }


# ==================== SUPER ADMIN - COMPANY MANAGEMENT ====================
@app.get("/admin/companies")
async def get_all_companies(current_user: dict = Depends(get_current_user)):
    """Get all companies (Super Admin only)"""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT c.company_id, c.company_name, c.company_code, c.company_email, 
               c.is_active, c.created_at,
               (SELECT COUNT(*) FROM user_Workpilot u WHERE u.company_id = c.company_id) as user_count,
               (SELECT COUNT(*) FROM tasks t WHERE t.company_id = c.company_id) as task_count
        FROM companies c
        ORDER BY c.company_name
    """)
    
    companies = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return {"companies": companies}


@app.post("/admin/companies")
async def create_company(request: CreateCompanyRequest, current_user: dict = Depends(get_current_user)):
    """Create a new company with admin user (Super Admin only)"""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Create company
        cursor.execute("""
            INSERT INTO companies (company_name, company_code, company_email)
            VALUES (%s, %s, %s)
            RETURNING company_id
        """, (request.company_name, request.company_code, request.company_email))
        
        company_id = cursor.fetchone()['company_id']
        
        # Create admin user for the company
        password_hash = hash_password(request.admin_password)
        cursor.execute("""
            INSERT INTO user_Workpilot (user_name, email, password_hash, role, company_id, is_active)
            VALUES (%s, %s, %s, 'admin', %s, TRUE)
            RETURNING user_id
        """, (request.admin_name, request.admin_email, password_hash, company_id))
        
        admin_user_id = cursor.fetchone()['user_id']
        
        # Create default departments for the company
        default_depts = ['IT', 'Finance', 'HR', 'Operations']
        for dept in default_depts:
            cursor.execute("""
                INSERT INTO departments (dept_name, company_id)
                VALUES (%s, %s)
            """, (dept, company_id))
        
        conn.commit()
        
        return {
            "message": "Company created successfully",
            "company_id": company_id,
            "admin_user_id": admin_user_id
        }
        
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cursor.close()
        conn.close()


@app.get("/admin/companies/{company_id}")
async def get_company_details(company_id: int, current_user: dict = Depends(get_current_user)):
    """Get company details with users (Super Admin only)"""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get company
    cursor.execute("""
        SELECT company_id, company_name, company_code, company_email, is_active, created_at
        FROM companies WHERE company_id = %s
    """, (company_id,))
    company = cursor.fetchone()
    
    if not company:
        cursor.close()
        conn.close()
        raise HTTPException(status_code=404, detail="Company not found")
    
    # Get users
    cursor.execute("""
        SELECT user_id, user_name, email, role, is_active, created_at
        FROM user_Workpilot WHERE company_id = %s
        ORDER BY role, user_name
    """, (company_id,))
    users = cursor.fetchall()
    
    # Get departments
    cursor.execute("""
        SELECT dept_id, dept_name
        FROM departments WHERE company_id = %s
        ORDER BY dept_name
    """, (company_id,))
    departments = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return {
        "company": company,
        "users": users,
        "departments": departments
    }


@app.delete("/admin/companies/{company_id}")
async def delete_company(company_id: int, current_user: dict = Depends(get_current_user)):
    """Delete a company (Super Admin only)"""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Delete in order due to foreign keys
        cursor.execute("DELETE FROM tasks WHERE company_id = %s", (company_id,))
        cursor.execute("DELETE FROM user_Workpilot WHERE company_id = %s", (company_id,))
        cursor.execute("DELETE FROM departments WHERE company_id = %s", (company_id,))
        cursor.execute("DELETE FROM companies WHERE company_id = %s", (company_id,))
        
        conn.commit()
        return {"message": "Company deleted successfully"}
        
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cursor.close()
        conn.close()


# ==================== ADMIN - EDIT COMPANY ====================
class UpdateCompanyRequest(BaseModel):
    company_name: Optional[str] = None
    company_code: Optional[str] = None
    company_email: Optional[str] = None

@app.put("/admin/companies/{company_id}")
async def update_company(company_id: int, request: UpdateCompanyRequest, current_user: dict = Depends(get_current_user)):
    """Update company details (Super Admin only)"""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        updates = []
        values = []
        
        if request.company_name:
            updates.append("company_name = %s")
            values.append(request.company_name)
        if request.company_code:
            updates.append("company_code = %s")
            values.append(request.company_code)
        if request.company_email:
            updates.append("company_email = %s")
            values.append(request.company_email)
        
        if updates:
            values.append(company_id)
            cursor.execute(f"""
                UPDATE companies SET {', '.join(updates)}
                WHERE company_id = %s
            """, tuple(values))
            conn.commit()
        
        return {"message": "Company updated successfully"}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cursor.close()
        conn.close()


@app.patch("/admin/companies/{company_id}/toggle")
async def toggle_company_status(company_id: int, current_user: dict = Depends(get_current_user)):
    """Toggle company active status (Super Admin only)"""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            UPDATE companies SET is_active = NOT is_active
            WHERE company_id = %s
            RETURNING is_active
        """, (company_id,))
        result = cursor.fetchone()
        conn.commit()
        
        return {"message": "Status updated", "is_active": result['is_active']}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cursor.close()
        conn.close()


# ==================== ADMIN - USER MANAGEMENT ====================
class AddUserRequest(BaseModel):
    user_name: str
    email: str
    password: str
    role: str = "user"
    dept_id: Optional[int] = None

class UpdateUserRequest(BaseModel):
    user_name: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = None
    dept_id: Optional[int] = None
    is_active: Optional[bool] = None

@app.post("/admin/companies/{company_id}/users")
async def add_company_user(company_id: int, request: AddUserRequest, current_user: dict = Depends(get_current_user)):
    """Add a new user to a company (Super Admin only)"""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        password_hash = hash_password(request.password)
        cursor.execute("""
            INSERT INTO user_Workpilot (user_name, email, password_hash, role, company_id, dept_id, is_active)
            VALUES (%s, %s, %s, %s, %s, %s, TRUE)
            RETURNING user_id
        """, (request.user_name, request.email, password_hash, request.role, company_id, request.dept_id))
        
        user_id = cursor.fetchone()['user_id']
        conn.commit()
        
        return {"message": "User added successfully", "user_id": user_id}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cursor.close()
        conn.close()


@app.put("/admin/companies/{company_id}/users/{user_id}")
async def update_company_user(company_id: int, user_id: int, request: UpdateUserRequest, current_user: dict = Depends(get_current_user)):
    """Update a user in a company (Super Admin only)"""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        updates = []
        values = []
        
        if request.user_name:
            updates.append("user_name = %s")
            values.append(request.user_name)
        if request.email:
            updates.append("email = %s")
            values.append(request.email)
        if request.role:
            updates.append("role = %s")
            values.append(request.role)
        if request.dept_id is not None:
            updates.append("dept_id = %s")
            values.append(request.dept_id)
        if request.is_active is not None:
            updates.append("is_active = %s")
            values.append(request.is_active)
        
        if updates:
            values.extend([user_id, company_id])
            cursor.execute(f"""
                UPDATE user_Workpilot SET {', '.join(updates)}
                WHERE user_id = %s AND company_id = %s
            """, tuple(values))
            conn.commit()
        
        return {"message": "User updated successfully"}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cursor.close()
        conn.close()


@app.delete("/admin/companies/{company_id}/users/{user_id}")
async def delete_company_user(company_id: int, user_id: int, current_user: dict = Depends(get_current_user)):
    """Delete a user from a company (Super Admin only)"""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            DELETE FROM user_Workpilot 
            WHERE user_id = %s AND company_id = %s
        """, (user_id, company_id))
        conn.commit()
        
        return {"message": "User deleted successfully"}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cursor.close()
        conn.close()


class ResetPasswordRequest(BaseModel):
    new_password: str

@app.post("/admin/companies/{company_id}/users/{user_id}/reset-password")
async def reset_user_password(company_id: int, user_id: int, request: ResetPasswordRequest, current_user: dict = Depends(get_current_user)):
    """Reset a user's password (Super Admin only)"""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        password_hash = hash_password(request.new_password)
        cursor.execute("""
            UPDATE user_Workpilot SET password_hash = %s
            WHERE user_id = %s AND company_id = %s
        """, (password_hash, user_id, company_id))
        conn.commit()
        
        return {"message": "Password reset successfully"}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cursor.close()
        conn.close()


# ==================== ADMIN - DEPARTMENT MANAGEMENT ====================
class AddDepartmentRequest(BaseModel):
    dept_name: str

@app.post("/admin/companies/{company_id}/departments")
async def add_company_department(company_id: int, request: AddDepartmentRequest, current_user: dict = Depends(get_current_user)):
    """Add a new department to a company (Super Admin only)"""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO departments (dept_name, company_id)
            VALUES (%s, %s)
            RETURNING dept_id
        """, (request.dept_name, company_id))
        
        dept_id = cursor.fetchone()['dept_id']
        conn.commit()
        
        return {"message": "Department added successfully", "dept_id": dept_id}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cursor.close()
        conn.close()


@app.delete("/admin/companies/{company_id}/departments/{dept_id}")
async def delete_company_department(company_id: int, dept_id: int, current_user: dict = Depends(get_current_user)):
    """Delete a department from a company (Super Admin only)"""
    if not current_user.get("is_super_admin"):
        raise HTTPException(status_code=403, detail="Super Admin access required")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # First update any users in this department to have no department
        cursor.execute("""
            UPDATE user_Workpilot SET dept_id = NULL
            WHERE dept_id = %s AND company_id = %s
        """, (dept_id, company_id))
        
        # Then delete the department
        cursor.execute("""
            DELETE FROM departments 
            WHERE dept_id = %s AND company_id = %s
        """, (dept_id, company_id))
        conn.commit()
        
        return {"message": "Department deleted successfully"}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cursor.close()
        conn.close()


# ==================== DEPARTMENTS ====================
@app.get("/api/departments")
async def get_departments(current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    company_id = current_user.get("company_id")
    if company_id:
        cursor.execute("""
            SELECT dept_id, dept_name 
            FROM departments 
            WHERE company_id = %s
            ORDER BY dept_name
        """, (company_id,))
    else:
        cursor.execute("SELECT dept_id, dept_name FROM departments ORDER BY dept_name")
    
    departments = cursor.fetchall()
    cursor.close()
    conn.close()
    return {"departments": departments}


# ==================== TASK TYPES ====================
@app.get("/api/task-types")
async def get_task_types():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT type_id, type_name, category, description 
        FROM task_types 
        ORDER BY category, type_name
    """)
    task_types = cursor.fetchall()
    cursor.close()
    conn.close()
    return {"task_types": task_types}


# ==================== USERS ====================
@app.get("/api/users")
async def get_users(dept_id: Optional[int] = None, current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    company_id = current_user.get("company_id")
    
    if dept_id:
        if company_id:
            cursor.execute("""
                SELECT u.user_id, u.user_name, u.email, u.dept_id, d.dept_name
                FROM user_Workpilot u
                JOIN departments d ON u.dept_id = d.dept_id
                WHERE u.dept_id = %s AND u.is_active = TRUE AND u.company_id = %s
                ORDER BY u.user_name
            """, (dept_id, company_id))
        else:
            cursor.execute("""
                SELECT u.user_id, u.user_name, u.email, u.dept_id, d.dept_name
                FROM user_Workpilot u
                JOIN departments d ON u.dept_id = d.dept_id
                WHERE u.dept_id = %s AND u.is_active = TRUE
                ORDER BY u.user_name
            """, (dept_id,))
    else:
        if company_id:
            cursor.execute("""
                SELECT u.user_id, u.user_name, u.email, u.dept_id, d.dept_name
                FROM user_Workpilot u
                JOIN departments d ON u.dept_id = d.dept_id
                WHERE u.is_active = TRUE AND u.company_id = %s
                ORDER BY d.dept_name, u.user_name
            """, (company_id,))
        else:
            cursor.execute("""
                SELECT u.user_id, u.user_name, u.email, u.dept_id, d.dept_name
                FROM user_Workpilot u
                JOIN departments d ON u.dept_id = d.dept_id
                WHERE u.is_active = TRUE
                ORDER BY d.dept_name, u.user_name
            """)
    
    users = cursor.fetchall()
    cursor.close()
    conn.close()
    return {"users": users}


# ==================== TASKS ====================
@app.get("/api/tasks")
async def get_tasks(date: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    company_id = current_user.get("company_id")
    
    if date:
        if company_id:
            cursor.execute("""
                SELECT 
                    t.task_id, t.task_name,
                    t.assigned_from_dept, d1.dept_name as assigned_from_dept_name,
                    t.assigned_from_user, u1.user_name as assigned_from_user_name,
                    t.assigned_date, t.completion_date,
                    t.allocated_to_dept, d2.dept_name as allocated_to_dept_name,
                    t.allocated_to_user, u2.user_name as allocated_to_user_name,
                    t.task_data, t.status, t.priority, t.created_at
                FROM tasks t
                LEFT JOIN departments d1 ON t.assigned_from_dept = d1.dept_id
                LEFT JOIN user_Workpilot u1 ON t.assigned_from_user = u1.user_id
                LEFT JOIN departments d2 ON t.allocated_to_dept = d2.dept_id
                LEFT JOIN user_Workpilot u2 ON t.allocated_to_user = u2.user_id
                WHERE t.assigned_date = %s AND t.company_id = %s
                ORDER BY t.created_at DESC
            """, (date, company_id))
        else:
            cursor.execute("""
                SELECT 
                    t.task_id, t.task_name,
                    t.assigned_from_dept, d1.dept_name as assigned_from_dept_name,
                    t.assigned_from_user, u1.user_name as assigned_from_user_name,
                    t.assigned_date, t.completion_date,
                    t.allocated_to_dept, d2.dept_name as allocated_to_dept_name,
                    t.allocated_to_user, u2.user_name as allocated_to_user_name,
                    t.task_data, t.status, t.priority, t.created_at
                FROM tasks t
                LEFT JOIN departments d1 ON t.assigned_from_dept = d1.dept_id
                LEFT JOIN user_Workpilot u1 ON t.assigned_from_user = u1.user_id
                LEFT JOIN departments d2 ON t.allocated_to_dept = d2.dept_id
                LEFT JOIN user_Workpilot u2 ON t.allocated_to_user = u2.user_id
                WHERE t.assigned_date = %s
                ORDER BY t.created_at DESC
            """, (date,))
    else:
        if company_id:
            cursor.execute("""
                SELECT 
                    t.task_id, t.task_name,
                    t.assigned_from_dept, d1.dept_name as assigned_from_dept_name,
                    t.assigned_from_user, u1.user_name as assigned_from_user_name,
                    t.assigned_date, t.completion_date,
                    t.allocated_to_dept, d2.dept_name as allocated_to_dept_name,
                    t.allocated_to_user, u2.user_name as allocated_to_user_name,
                    t.task_data, t.status, t.priority, t.created_at
                FROM tasks t
                LEFT JOIN departments d1 ON t.assigned_from_dept = d1.dept_id
                LEFT JOIN user_Workpilot u1 ON t.assigned_from_user = u1.user_id
                LEFT JOIN departments d2 ON t.allocated_to_dept = d2.dept_id
                LEFT JOIN user_Workpilot u2 ON t.allocated_to_user = u2.user_id
                WHERE t.company_id = %s
                ORDER BY t.created_at DESC
            """, (company_id,))
        else:
            cursor.execute("""
                SELECT 
                    t.task_id, t.task_name,
                    t.assigned_from_dept, d1.dept_name as assigned_from_dept_name,
                    t.assigned_from_user, u1.user_name as assigned_from_user_name,
                    t.assigned_date, t.completion_date,
                    t.allocated_to_dept, d2.dept_name as allocated_to_dept_name,
                    t.allocated_to_user, u2.user_name as allocated_to_user_name,
                    t.task_data, t.status, t.priority, t.created_at
                FROM tasks t
                LEFT JOIN departments d1 ON t.assigned_from_dept = d1.dept_id
                LEFT JOIN user_Workpilot u1 ON t.assigned_from_user = u1.user_id
                LEFT JOIN departments d2 ON t.allocated_to_dept = d2.dept_id
                LEFT JOIN user_Workpilot u2 ON t.allocated_to_user = u2.user_id
                ORDER BY t.created_at DESC
            """)
    
    tasks = cursor.fetchall()
    
    for task in tasks:
        cursor.execute("""
            SELECT doc_id, doc_name, doc_path, uploaded_at
            FROM task_additional_docs
            WHERE task_id = %s
        """, (task['task_id'],))
        task['documents'] = cursor.fetchall()
    
    cursor.close()
    conn.close()
    return {"tasks": tasks}


@app.post("/api/tasks")
async def create_task(task: TaskCreate, current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    company_id = current_user.get("company_id")
    
    cursor.execute("""
        INSERT INTO tasks (
            task_name, assigned_from_dept, assigned_from_user,
            assigned_date, completion_date, allocated_to_dept,
            allocated_to_user, task_data, status, priority, company_id
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING task_id
    """, (
        task.task_name,
        task.assigned_from_dept,
        task.assigned_from_user,
        task.assigned_date or date.today().isoformat(),
        task.completion_date,
        task.allocated_to_dept,
        task.allocated_to_user,
        json.dumps(task.task_data) if task.task_data else None,
        task.status,
        task.priority,
        company_id
    ))
    
    task_id = cursor.fetchone()['task_id']
    
    # Create notification for the assigned user
    if task.allocated_to_user:
        cursor.execute("""
            INSERT INTO notifications (user_id, task_id, title, message, is_read)
            VALUES (%s, %s, %s, %s, FALSE)
        """, (
            task.allocated_to_user,
            task_id,
            f"New Task Assigned: {task.task_name}",
            f"You have been assigned a new {task.priority} priority task"
        ))
    
    conn.commit()
    
    # Send real-time notification via WebSocket
    if task.allocated_to_user:
        await ws_manager.send_to_user(task.allocated_to_user, {
            "type": "TASK_ASSIGNED",
            "task_id": task_id,
            "title": f"New Task: {task.task_name}",
            "message": f"You have been assigned a {task.priority} priority task",
            "priority": task.priority
        })
    
    cursor.close()
    conn.close()
    
    return {"message": "Task created successfully", "task_id": task_id}


@app.put("/api/tasks/{task_id}")
async def update_task(task_id: int, task: TaskCreate):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get current task status to check if completing
    cursor.execute("SELECT status, task_name, allocated_to_user FROM tasks WHERE task_id = %s", (task_id,))
    current_task = cursor.fetchone()
    old_status = current_task['status'] if current_task else None
    
    cursor.execute("""
        UPDATE tasks SET
            task_name = %s, assigned_from_dept = %s, assigned_from_user = %s,
            assigned_date = %s, completion_date = %s, allocated_to_dept = %s,
            allocated_to_user = %s, task_data = %s, status = %s, priority = %s,
            updated_at = CURRENT_TIMESTAMP
        WHERE task_id = %s
    """, (
        task.task_name, task.assigned_from_dept, task.assigned_from_user,
        task.assigned_date, task.completion_date, task.allocated_to_dept,
        task.allocated_to_user, json.dumps(task.task_data) if task.task_data else None,
        task.status, task.priority, task_id
    ))
    
    # If task is being marked as Completed and wasn't completed before, create a log
    if task.status == 'Completed' and old_status != 'Completed':
        # Get user info for the log
        user_id = task.allocated_to_user
        cursor.execute("SELECT user_name FROM user_Workpilot WHERE user_id = %s", (user_id,))
        user_row = cursor.fetchone()
        user_name = user_row['user_name'] if user_row else 'Unknown'
        
        # Determine task type from task name
        task_type = 'manual'
        task_name_lower = task.task_name.lower()
        if 'party' in task_name_lower or 'transporter' in task_name_lower:
            task_type = 'party_transporter'
        elif 'vehicle' in task_name_lower:
            task_type = 'vehicle_creation'
        
        # Check if automation log already exists for this task
        cursor.execute("SELECT id FROM automation_logs WHERE task_id = %s", (task_id,))
        existing_log = cursor.fetchone()
        
        if not existing_log:
            # Create manual completion log
            cursor.execute("""
                INSERT INTO automation_logs (
                    task_id, task_name, task_type, user_id, user_name,
                    start_time, end_time, automation_duration_seconds,
                    estimated_manual_minutes, time_saved_minutes,
                    status, entries_processed, error_message
                ) VALUES (%s, %s, %s, %s, %s, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 0, 0, 0, %s, 1, NULL)
            """, (task_id, task.task_name, task_type, user_id, user_name, 'manual'))
    
    conn.commit()
    cursor.close()
    conn.close()
    
    return {"message": "Task updated successfully"}


@app.delete("/api/tasks/{task_id}")
async def delete_task(task_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT doc_path FROM task_additional_docs WHERE task_id = %s", (task_id,))
    docs = cursor.fetchall()
    
    cursor.execute("DELETE FROM tasks WHERE task_id = %s", (task_id,))
    conn.commit()
    
    for doc in docs:
        file_path = os.path.join(UPLOADS_FOLDER, doc['doc_path'])
        if os.path.exists(file_path):
            os.remove(file_path)
    
    cursor.close()
    conn.close()
    
    return {"message": "Task deleted successfully"}


# ==================== FILE UPLOADS ====================
@app.post("/api/upload/{task_id}")
async def upload_files(task_id: int, files: List[UploadFile] = File(...)):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    uploaded_files = []
    
    for file in files:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"task_{task_id}_{timestamp}_{file.filename}"
        file_path = os.path.join(UPLOADS_FOLDER, filename)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        cursor.execute("""
            INSERT INTO task_additional_docs (task_id, doc_name, doc_path)
            VALUES (%s, %s, %s)
            RETURNING doc_id
        """, (task_id, file.filename, filename))
        
        doc_id = cursor.fetchone()['doc_id']
        uploaded_files.append({"doc_id": doc_id, "doc_name": file.filename, "doc_path": filename})
    
    conn.commit()
    cursor.close()
    conn.close()
    
    return {"message": f"Uploaded {len(files)} file(s)", "files": uploaded_files}


@app.delete("/api/documents/{doc_id}")
async def delete_document(doc_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT doc_path FROM task_additional_docs WHERE doc_id = %s", (doc_id,))
    doc = cursor.fetchone()
    
    if doc:
        cursor.execute("DELETE FROM task_additional_docs WHERE doc_id = %s", (doc_id,))
        conn.commit()
        
        file_path = os.path.join(UPLOADS_FOLDER, doc['doc_path'])
        if os.path.exists(file_path):
            os.remove(file_path)
    
    cursor.close()
    conn.close()
    
    return {"message": "Document deleted successfully"}


# ==================== NOTIFICATIONS (for Extension) ====================
@app.get("/notifications/unread")
async def get_unread_notifications(current_user: dict = Depends(get_current_user)):
    """Get unread notifications for the logged-in user (Chrome Extension)"""
    user_id = current_user["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, user_id, task_id, title, message, is_read, created_at
        FROM notifications
        WHERE user_id = %s AND is_read = FALSE
        ORDER BY created_at DESC
    """, (user_id,))
    
    notifications = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return notifications


@app.post("/notifications/mark_read")
async def mark_notification_read(request: MarkReadRequest, current_user: dict = Depends(get_current_user)):
    """Mark a notification as read"""
    user_id = current_user["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("UPDATE notifications SET is_read = TRUE WHERE id = %s AND user_id = %s", 
                   (request.notification_id, user_id))
    conn.commit()
    cursor.close()
    conn.close()
    
    return {"success": True, "message": "Notification marked as read"}


@app.get("/notifications/count")
async def get_unread_count(current_user: dict = Depends(get_current_user)):
    """Get count of unread notifications"""
    user_id = current_user["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) as count FROM notifications WHERE user_id = %s AND is_read = FALSE", (user_id,))
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    
    return {"count": result['count']}


# ==================== WEBSOCKET (for Real-time Notifications) ====================
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str = Query(...)):
    """WebSocket endpoint for real-time notifications"""
    user_id = validate_websocket_token(token)
    
    if user_id is None:
        await websocket.close(code=4001, reason="Invalid or expired token")
        return
    
    await ws_manager.connect(websocket, user_id)
    
    try:
        await websocket.send_json({
            "type": "CONNECTED",
            "message": "Connected successfully. Listening for notifications.",
            "user_id": user_id
        })
        
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_json({"type": "PONG"})
    
    except WebSocketDisconnect:
        print(f"WebSocket disconnected for user_id={user_id}")
    finally:
        ws_manager.disconnect(websocket, user_id)


# ==================== MY TASKS (For Extension) ====================
@app.get("/api/my-tasks")
async def get_my_tasks(current_user: dict = Depends(get_current_user)):
    """Get tasks assigned TO the current user (for Chrome Extension)
    Only shows tasks that are Pending and haven't been acted upon"""
    user_id = current_user["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT 
            t.task_id, t.task_name,
            t.assigned_from_dept, d1.dept_name as assigned_from_dept_name,
            t.assigned_from_user, u1.user_name as assigned_from_user_name,
            t.assigned_date, t.completion_date,
            t.allocated_to_dept, d2.dept_name as allocated_to_dept_name,
            t.allocated_to_user, u2.user_name as allocated_to_user_name,
            t.task_data, t.status, t.priority, t.created_at,
            t.action_type, t.reminder_time, t.automation_status
        FROM tasks t
        LEFT JOIN departments d1 ON t.assigned_from_dept = d1.dept_id
        LEFT JOIN user_Workpilot u1 ON t.assigned_from_user = u1.user_id
        LEFT JOIN departments d2 ON t.allocated_to_dept = d2.dept_id
        LEFT JOIN user_Workpilot u2 ON t.allocated_to_user = u2.user_id
        WHERE t.allocated_to_user = %s
        AND t.status = 'Pending'
        AND (t.action_type IS NULL OR t.action_type = '')
        AND (t.reminder_time IS NULL OR t.reminder_time <= CURRENT_TIMESTAMP)
        ORDER BY t.created_at DESC
    """, (user_id,))
    
    tasks = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return {"tasks": tasks}


# ==================== AUTOMATION QUEUE (For Agent) ====================
@app.get("/api/automation-queue")
async def get_automation_queue(current_user: dict = Depends(get_current_user)):
    """Get tasks pending automation for the agent to process.
    Returns tasks that have been accepted and are waiting for automation."""
    user_id = current_user["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT 
            t.task_id, t.task_name,
            t.assigned_from_dept, d1.dept_name as assigned_from_dept_name,
            t.assigned_from_user, u1.user_name as assigned_from_user_name,
            t.assigned_date, t.completion_date,
            t.allocated_to_dept, d2.dept_name as allocated_to_dept_name,
            t.allocated_to_user, u2.user_name as allocated_to_user_name,
            t.task_data, t.status, t.priority, t.created_at,
            t.action_type, t.reminder_time, t.automation_status
        FROM tasks t
        LEFT JOIN departments d1 ON t.assigned_from_dept = d1.dept_id
        LEFT JOIN user_Workpilot u1 ON t.assigned_from_user = u1.user_id
        LEFT JOIN departments d2 ON t.allocated_to_dept = d2.dept_id
        LEFT JOIN user_Workpilot u2 ON t.allocated_to_user = u2.user_id
        WHERE t.allocated_to_user = %s
        AND t.action_type = 'accept'
        AND t.automation_status = 'pending'
        ORDER BY t.created_at DESC
    """, (user_id,))
    
    tasks = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return {"tasks": tasks}


# ==================== TASK ACTIONS (For Extension) ====================
class TaskActionResponse(BaseModel):
    success: bool
    message: str
    task_id: int
    action: str
    automation_triggered: bool = False


@app.post("/api/tasks/{task_id}/accept")
async def accept_task(task_id: int, current_user: dict = Depends(get_current_user)):
    """Accept a task - triggers automation based on task type"""
    user_id = current_user["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Verify task is assigned to this user
    cursor.execute("""
        SELECT task_id, task_name, allocated_to_user, status 
        FROM tasks WHERE task_id = %s
    """, (task_id,))
    task = cursor.fetchone()
    
    if not task:
        cursor.close()
        conn.close()
        raise HTTPException(status_code=404, detail="Task not found")
    
    if task['allocated_to_user'] != user_id:
        cursor.close()
        conn.close()
        raise HTTPException(status_code=403, detail="Task not assigned to you")
    
    # Update task status
    cursor.execute("""
        UPDATE tasks SET 
            status = 'In Progress',
            action_type = 'accept',
            automation_status = 'pending',
            updated_at = CURRENT_TIMESTAMP
        WHERE task_id = %s
    """, (task_id,))
    conn.commit()
    cursor.close()
    conn.close()
    
    # Determine automation to run based on task_name
    automation_triggered = False
    task_name = task['task_name'].lower()
    
    # Map task types to automations (will be executed by automation runner)
    automation_type = None
    if 'party' in task_name or 'transporter' in task_name:
        automation_type = 'parties'
        automation_triggered = True
    elif 'vehicle' in task_name:
        automation_type = 'vehicle'
        automation_triggered = True
    
    return {
        "success": True,
        "message": f"Task accepted. {'Automation queued.' if automation_triggered else 'No automation mapped.'}",
        "task_id": task_id,
        "action": "accept",
        "automation_triggered": automation_triggered,
        "automation_type": automation_type
    }


@app.post("/api/tasks/{task_id}/deny")
async def deny_task(task_id: int, current_user: dict = Depends(get_current_user)):
    """Deny/Reject a task"""
    user_id = current_user["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Verify task is assigned to this user
    cursor.execute("SELECT allocated_to_user FROM tasks WHERE task_id = %s", (task_id,))
    task = cursor.fetchone()
    
    if not task:
        cursor.close()
        conn.close()
        raise HTTPException(status_code=404, detail="Task not found")
    
    if task['allocated_to_user'] != user_id:
        cursor.close()
        conn.close()
        raise HTTPException(status_code=403, detail="Task not assigned to you")
    
    cursor.execute("""
        UPDATE tasks SET 
            status = 'Rejected',
            action_type = 'deny',
            updated_at = CURRENT_TIMESTAMP
        WHERE task_id = %s
    """, (task_id,))
    conn.commit()
    cursor.close()
    conn.close()
    
    return {
        "success": True,
        "message": "Task rejected",
        "task_id": task_id,
        "action": "deny",
        "automation_triggered": False
    }


@app.post("/api/tasks/{task_id}/later")
async def later_task(task_id: int, current_user: dict = Depends(get_current_user)):
    """Snooze task for 30 minutes"""
    user_id = current_user["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Verify task is assigned to this user
    cursor.execute("SELECT allocated_to_user FROM tasks WHERE task_id = %s", (task_id,))
    task = cursor.fetchone()
    
    if not task:
        cursor.close()
        conn.close()
        raise HTTPException(status_code=404, detail="Task not found")
    
    if task['allocated_to_user'] != user_id:
        cursor.close()
        conn.close()
        raise HTTPException(status_code=403, detail="Task not assigned to you")
    
    cursor.execute("""
        UPDATE tasks SET 
            action_type = 'later',
            reminder_time = CURRENT_TIMESTAMP + INTERVAL '30 minutes',
            updated_at = CURRENT_TIMESTAMP
        WHERE task_id = %s
    """, (task_id,))
    conn.commit()
    cursor.close()
    conn.close()
    
    return {
        "success": True,
        "message": "Task snoozed for 30 minutes",
        "task_id": task_id,
        "action": "later",
        "automation_triggered": False
    }


@app.post("/api/tasks/{task_id}/myself")
async def myself_task(task_id: int, current_user: dict = Depends(get_current_user)):
    """Mark task as manual - no automation"""
    user_id = current_user["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Verify task is assigned to this user
    cursor.execute("SELECT allocated_to_user FROM tasks WHERE task_id = %s", (task_id,))
    task = cursor.fetchone()
    
    if not task:
        cursor.close()
        conn.close()
        raise HTTPException(status_code=404, detail="Task not found")
    
    if task['allocated_to_user'] != user_id:
        cursor.close()
        conn.close()
        raise HTTPException(status_code=403, detail="Task not assigned to you")
    
    cursor.execute("""
        UPDATE tasks SET 
            status = 'In Progress',
            action_type = 'myself',
            automation_status = 'manual',
            updated_at = CURRENT_TIMESTAMP
        WHERE task_id = %s
    """, (task_id,))
    conn.commit()
    cursor.close()
    conn.close()
    
    return {
        "success": True,
        "message": "Task marked for manual completion",
        "task_id": task_id,
        "action": "myself",
        "automation_triggered": False
    }


@app.post("/api/tasks/{task_id}/run-automation")
async def run_task_automation(task_id: int, current_user: dict = Depends(get_current_user)):
    """Trigger automation for an accepted task"""
    import subprocess
    import threading
    
    user_id = current_user["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT task_id, task_name, allocated_to_user, action_type, automation_status 
        FROM tasks WHERE task_id = %s
    """, (task_id,))
    task = cursor.fetchone()
    
    if not task:
        cursor.close()
        conn.close()
        raise HTTPException(status_code=404, detail="Task not found")
    
    if task['allocated_to_user'] != user_id:
        cursor.close()
        conn.close()
        raise HTTPException(status_code=403, detail="Task not assigned to you")
    
    task_name = task['task_name'].lower()
    script_to_run = None
    
    # Map task type to automation script
    if 'party' in task_name or 'transporter' in task_name:
        script_to_run = 'parties_automation.py'
    elif 'vehicle' in task_name:
        script_to_run = 'login_automation_db.py'
    
    if not script_to_run:
        cursor.close()
        conn.close()
        return {"success": False, "message": "No automation mapped for this task type"}
    
    # Update status to running
    cursor.execute("""
        UPDATE tasks SET 
            automation_status = 'running',
            updated_at = CURRENT_TIMESTAMP
        WHERE task_id = %s
    """, (task_id,))
    conn.commit()
    cursor.close()
    conn.close()
    
    # Run automation in background thread
    def run_automation():
        try:
            subprocess.run(['python', script_to_run], cwd=os.path.dirname(os.path.abspath(__file__)))
            # Update status to completed
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE tasks SET 
                    automation_status = 'completed',
                    status = 'Completed',
                    updated_at = CURRENT_TIMESTAMP
                WHERE task_id = %s
            """, (task_id,))
            conn.commit()
            cursor.close()
            conn.close()
        except Exception as e:
            # Update status to failed
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE tasks SET 
                    automation_status = 'failed',
                    updated_at = CURRENT_TIMESTAMP
                WHERE task_id = %s
            """, (task_id,))
            conn.commit()
            cursor.close()
            conn.close()
    
    thread = threading.Thread(target=run_automation)
    thread.start()
    
    return {
        "success": True,
        "message": f"Automation started: {script_to_run}",
        "task_id": task_id,
        "script": script_to_run
    }


# ==================== AUTOMATION LOGS ====================
@app.get("/api/automation-logs")
async def get_automation_logs(limit: int = 50, user_id: Optional[int] = None, date: Optional[str] = None):
    """Get automation run logs with time savings data"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if date:
        # Filter by specific date
        cursor.execute("""
            SELECT id, task_id, task_name, task_type, user_id, user_name,
                   start_time, end_time, automation_duration_seconds,
                   estimated_manual_minutes, time_saved_minutes,
                   status, entries_processed, created_at
            FROM automation_logs
            WHERE DATE(created_at) = %s
            ORDER BY created_at DESC
            LIMIT %s
        """, (date, limit))
    elif user_id:
        cursor.execute("""
            SELECT id, task_id, task_name, task_type, user_id, user_name,
                   start_time, end_time, automation_duration_seconds,
                   estimated_manual_minutes, time_saved_minutes,
                   status, entries_processed, created_at
            FROM automation_logs
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT %s
        """, (user_id, limit))
    else:
        cursor.execute("""
            SELECT id, task_id, task_name, task_type, user_id, user_name,
                   start_time, end_time, automation_duration_seconds,
                   estimated_manual_minutes, time_saved_minutes,
                   status, entries_processed, created_at
            FROM automation_logs
            ORDER BY created_at DESC
            LIMIT %s
        """, (limit,))
    
    logs = []
    for row in cursor.fetchall():
        logs.append({
            "id": row["id"],
            "task_id": row["task_id"],
            "task_name": row["task_name"],
            "task_type": row["task_type"],
            "user_id": row["user_id"],
            "user_name": row["user_name"],
            "start_time": row["start_time"].isoformat() if row["start_time"] else None,
            "end_time": row["end_time"].isoformat() if row["end_time"] else None,
            "automation_duration_seconds": row["automation_duration_seconds"],
            "estimated_manual_minutes": row["estimated_manual_minutes"],
            "time_saved_minutes": float(row["time_saved_minutes"]) if row["time_saved_minutes"] else 0,
            "status": row["status"],
            "entries_processed": row["entries_processed"],
            "created_at": row["created_at"].isoformat() if row["created_at"] else None
        })
    
    cursor.close()
    conn.close()
    
    return {"logs": logs, "total": len(logs)}


@app.get("/api/automation-logs/summary")
async def get_automation_summary(days: int = 30, date: Optional[str] = None):
    """Get summary statistics of automation runs"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Build WHERE clause based on parameters
    if date:
        date_filter = f"WHERE DATE(created_at) = '{date}'"
    else:
        date_filter = "WHERE created_at >= CURRENT_DATE - INTERVAL '30 days'"
    
    # Total stats
    cursor.execute(f"""
        SELECT 
            COUNT(*) as total_runs,
            COALESCE(SUM(entries_processed), 0) as total_entries,
            COALESCE(SUM(automation_duration_seconds), 0) as total_automation_seconds,
            COALESCE(SUM(estimated_manual_minutes), 0) as total_manual_minutes,
            COALESCE(SUM(time_saved_minutes), 0) as total_saved_minutes,
            COUNT(CASE WHEN status = 'completed' THEN 1 END) as successful,
            COUNT(CASE WHEN status = 'failed' THEN 1 END) as failed
        FROM automation_logs
        {date_filter}
    """)
    
    stats_row = cursor.fetchone()
    
    # Per user stats
    cursor.execute(f"""
        SELECT user_name, COUNT(*) as runs, COALESCE(SUM(time_saved_minutes), 0) as saved
        FROM automation_logs
        {date_filter}
        GROUP BY user_name
        ORDER BY saved DESC
    """)
    
    user_rows = cursor.fetchall()
    by_user = []
    for r in user_rows:
        by_user.append({"user_name": r["user_name"], "runs": r["runs"], "time_saved": float(r["saved"]) if r["saved"] else 0})
    
    # Per task type stats
    cursor.execute(f"""
        SELECT task_type, COUNT(*) as runs, COALESCE(SUM(time_saved_minutes), 0) as saved
        FROM automation_logs
        {date_filter}
        GROUP BY task_type
        ORDER BY runs DESC
    """)
    
    type_rows = cursor.fetchall()
    by_type = []
    for r in type_rows:
        by_type.append({"task_type": r["task_type"], "runs": r["runs"], "time_saved": float(r["saved"]) if r["saved"] else 0})
    
    cursor.close()
    conn.close()
    
    total_runs = stats_row["total_runs"] or 0
    total_saved = float(stats_row["total_saved_minutes"]) if stats_row["total_saved_minutes"] else 0
    successful = stats_row["successful"] or 0
    
    return {
        "period_days": days,
        "selected_date": date,
        "total_runs": total_runs,
        "total_entries_processed": stats_row["total_entries"] or 0,
        "total_automation_seconds": stats_row["total_automation_seconds"] or 0,
        "total_manual_minutes_saved": total_saved,
        "total_hours_saved": round(total_saved / 60, 1) if total_saved else 0,
        "successful_runs": successful,
        "failed_runs": stats_row["failed"] or 0,
        "success_rate": round(successful / (total_runs or 1) * 100, 1),
        "by_user": by_user,
        "by_task_type": by_type
    }

# ==================== RUN SERVER ====================
if __name__ == "__main__":
    print("=" * 60)
    print("Task Management + Extension API - Unified Backend")
    print("=" * 60)
    print(f"Uploads folder: {UPLOADS_FOLDER}")
    print("\nStarting server on http://localhost:8003")
    print("API docs at http://localhost:8003/docs")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=8003)

