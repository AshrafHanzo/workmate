"""
Task management API routes.
Includes departments, task types, users, tasks, and automation logs.
"""
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional, List
from datetime import date, datetime, timedelta
import json
import os
import hashlib
from jose import JWTError, jwt

from database import get_connection

router = APIRouter(prefix="/api", tags=["tasks"])
security = HTTPBearer(auto_error=False)

# Config
SECRET_KEY = "your-super-secret-key-change-in-production-make-it-long-and-random"
ALGORITHM = "HS256"
UPLOADS_FOLDER = "/root/Workmate/uploads"

# =============================================================================
# AUTH HELPERS
# =============================================================================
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

class ScheduleStart(BaseModel):
    interval_minutes: int = 60

# =============================================================================
# DEPARTMENTS
# =============================================================================
@router.get("/departments")
async def get_departments(current_user: dict = Depends(get_current_user)):
    """Get all departments for the user's company."""
    async with get_connection() as conn:
        company_id = current_user.get("company_id")
        if company_id:
            departments = await conn.fetch("""
                SELECT dept_id, dept_name 
                FROM departments 
                WHERE company_id = $1
                ORDER BY dept_name
            """, company_id)
        else:
            departments = await conn.fetch(
                "SELECT dept_id, dept_name FROM departments ORDER BY dept_name"
            )
        return {"departments": [dict(d) for d in departments]}

# =============================================================================
# TASK TYPES
# =============================================================================
@router.get("/task-types")
async def get_task_types():
    """Get all task types."""
    async with get_connection() as conn:
        task_types = await conn.fetch("""
            SELECT type_id, type_name, category, description 
            FROM task_types 
            ORDER BY category, type_name
        """)
        return {"task_types": [dict(t) for t in task_types]}


@router.get("/task-types-for-company")
async def get_task_types_for_company(current_user: dict = Depends(get_current_user)):
    """
    Get task types that have automations for the user's company.
    Returns only task types from company-specific automation manifests.
    """
    import os
    import json
    
    company_id = current_user.get("company_id")
    
    # Base automation directory (relative to routes folder)
    automations_base = os.path.join(os.path.dirname(__file__), "..", "automations")
    
    if not company_id:
        # Fallback: return all task types from database
        async with get_connection() as conn:
            task_types = await conn.fetch("""
                SELECT type_id, type_name, category, description 
                FROM task_types 
                ORDER BY category, type_name
            """)
            return {"task_types": [dict(t) for t in task_types]}
    
    # Look up company_code from company_id (folder names use company_code, not ID)
    async with get_connection() as conn:
        company = await conn.fetchrow(
            "SELECT company_code FROM companies WHERE company_id = $1",
            company_id
        )
    
    if not company or not company["company_code"]:
        return {"task_types": [], "message": f"Company not found for ID {company_id}"}
    
    company_code = company["company_code"].lower()  # Folder names are lowercase
    
    # Get company's automation folder
    company_dir = os.path.join(automations_base, company_code)
    
    if not os.path.exists(company_dir):
        return {"task_types": [], "message": f"No automations found for company {company_code}"}
    
    # Read automation manifests for this company
    task_types = []
    for auto_id in os.listdir(company_dir):
        auto_path = os.path.join(company_dir, auto_id)
        if os.path.isdir(auto_path):
            manifest_path = os.path.join(auto_path, "manifest.json")
            if os.path.exists(manifest_path):
                try:
                    with open(manifest_path, 'r') as f:
                        manifest = json.load(f)
                    task_types.append({
                        "type_id": auto_id,
                        "type_name": manifest.get("name", auto_id),
                        "task_type": manifest.get("task_type", auto_id),
                        "category": "Automations",
                        "description": manifest.get("description", ""),
                        "has_automation": True
                    })
                except Exception as e:
                    print(f"Error reading manifest for {auto_id}: {e}")
    
    return {"task_types": task_types}


# =============================================================================
# USERS
# =============================================================================
@router.get("/users")
async def get_users(dept_id: Optional[int] = None, current_user: dict = Depends(get_current_user)):
    """Get users, optionally filtered by department."""
    async with get_connection() as conn:
        company_id = current_user.get("company_id")
        
        if dept_id:
            if company_id:
                users = await conn.fetch("""
                    SELECT u.user_id, u.user_name, u.email, u.dept_id, d.dept_name
                    FROM user_Workpilot u
                    LEFT JOIN departments d ON u.dept_id = d.dept_id
                    WHERE u.dept_id = $1 AND u.is_active = TRUE AND u.company_id = $2
                    ORDER BY u.user_name
                """, dept_id, company_id)
            else:
                users = await conn.fetch("""
                    SELECT u.user_id, u.user_name, u.email, u.dept_id, d.dept_name
                    FROM user_Workpilot u
                    LEFT JOIN departments d ON u.dept_id = d.dept_id
                    WHERE u.dept_id = $1 AND u.is_active = TRUE
                    ORDER BY u.user_name
                """, dept_id)
        else:
            if company_id:
                users = await conn.fetch("""
                    SELECT u.user_id, u.user_name, u.email, u.dept_id, d.dept_name
                    FROM user_Workpilot u
                    LEFT JOIN departments d ON u.dept_id = d.dept_id
                    WHERE u.is_active = TRUE AND u.company_id = $1
                    ORDER BY d.dept_name, u.user_name
                """, company_id)
            else:
                users = await conn.fetch("""
                    SELECT u.user_id, u.user_name, u.email, u.dept_id, d.dept_name
                    FROM user_Workpilot u
                    LEFT JOIN departments d ON u.dept_id = d.dept_id
                    WHERE u.is_active = TRUE
                    ORDER BY d.dept_name, u.user_name
                """)
        
        return {"users": [dict(u) for u in users]}

# =============================================================================
# TASKS
# =============================================================================
@router.get("/tasks")
async def get_tasks(date: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    """Get all tasks, optionally filtered by date."""
    async with get_connection() as conn:
        company_id = current_user.get("company_id")
        
        base_query = """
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
        """
        
        if date and company_id:
            tasks = await conn.fetch(
                base_query + " WHERE t.assigned_date = $1 AND t.company_id = $2 ORDER BY t.created_at DESC",
                date, company_id
            )
        elif date:
            tasks = await conn.fetch(
                base_query + " WHERE t.assigned_date = $1 ORDER BY t.created_at DESC",
                date
            )
        elif company_id:
            tasks = await conn.fetch(
                base_query + " WHERE t.company_id = $1 ORDER BY t.created_at DESC",
                company_id
            )
        else:
            tasks = await conn.fetch(base_query + " ORDER BY t.created_at DESC")
        
        result = []
        for task in tasks:
            task_dict = dict(task)
            # Get documents for this task
            docs = await conn.fetch("""
                SELECT doc_id, doc_name, doc_path, uploaded_at
                FROM task_additional_docs
                WHERE task_id = $1
            """, task["task_id"])
            task_dict["documents"] = [dict(d) for d in docs]
            result.append(task_dict)
        
        return {"tasks": result}

@router.get("/my-tasks")
async def get_my_tasks(current_user: dict = Depends(get_current_user)):
    """Get tasks assigned to the current user (for Chrome extension)."""
    user_id = current_user.get("user_id")
    
    if not user_id:
        return {"tasks": [], "error": "User ID not found in token"}
    
    async with get_connection() as conn:
        tasks = await conn.fetch("""
            SELECT 
                t.task_id, t.task_name,
                t.assigned_from_dept, d1.dept_name as assigned_from_dept_name,
                t.assigned_from_user, u1.user_name as assigned_from_user_name,
                t.assigned_date, t.completion_date,
                t.allocated_to_dept, d2.dept_name as allocated_to_dept_name,
                t.allocated_to_user, u2.user_name as allocated_to_user_name,
                t.task_data, t.status, t.priority, t.created_at,
                t.automation_status
            FROM tasks t
            LEFT JOIN departments d1 ON t.assigned_from_dept = d1.dept_id
            LEFT JOIN user_Workpilot u1 ON t.assigned_from_user = u1.user_id
            LEFT JOIN departments d2 ON t.allocated_to_dept = d2.dept_id
            LEFT JOIN user_Workpilot u2 ON t.allocated_to_user = u2.user_id
            WHERE t.allocated_to_user = $1 
              AND t.status NOT IN ('Completed', 'Rejected')
            ORDER BY t.created_at DESC
        """, user_id)
        
        return {"tasks": [dict(t) for t in tasks]}

@router.get("/automation-queue")
async def get_automation_queue(current_user: dict = Depends(get_current_user)):
    """Get tasks pending automation for the current user (for desktop Agent)."""
    user_id = current_user.get("user_id")
    
    if not user_id:
        return {"tasks": [], "error": "User ID not found in token"}
    
    async with get_connection() as conn:
        # Get tasks that are accepted and pending automation
        tasks = await conn.fetch("""
            SELECT 
                t.task_id, t.task_name,
                t.task_data, t.status, t.priority,
                t.automation_status, t.created_at
            FROM tasks t
            WHERE t.allocated_to_user = $1 
              AND t.status = 'In Progress'
              AND t.automation_status = 'Pending'
            ORDER BY t.created_at ASC
        """, user_id)
        
        result = []
        for task in tasks:
            task_dict = dict(task)
            # Extract task_type from task_data if available
            if task_dict.get("task_data"):
                try:
                    data = json.loads(task_dict["task_data"]) if isinstance(task_dict["task_data"], str) else task_dict["task_data"]
                    task_dict["task_type"] = data.get("task_type", task_dict["task_name"].lower().replace("/", "_").replace("-", "_").replace(" ", "_"))
                except:
                    task_dict["task_type"] = task_dict["task_name"].lower().replace("/", "_").replace("-", "_").replace(" ", "_")
            else:
                task_dict["task_type"] = task_dict["task_name"].lower().replace("/", "_").replace("-", "_").replace(" ", "_")
            result.append(task_dict)
        
        return {"tasks": result}

@router.post("/tasks")
async def create_task(task: TaskCreate, current_user: dict = Depends(get_current_user)):
    """Create a new task."""
    async with get_connection() as conn:
        company_id = current_user.get("company_id")
        
        # Convert date strings to date objects (asyncpg requires date objects, not strings)
        assigned_date_obj = None
        if task.assigned_date:
            try:
                assigned_date_obj = datetime.strptime(task.assigned_date, "%Y-%m-%d").date()
            except ValueError:
                assigned_date_obj = date.today()
        else:
            assigned_date_obj = date.today()
        
        completion_date_obj = None
        if task.completion_date:
            try:
                completion_date_obj = datetime.strptime(task.completion_date, "%Y-%m-%d").date()
            except ValueError:
                completion_date_obj = None
        
        result = await conn.fetchrow("""
            INSERT INTO tasks (
                task_name, assigned_from_dept, assigned_from_user,
                assigned_date, completion_date, allocated_to_dept,
                allocated_to_user, task_data, status, priority, company_id
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            RETURNING task_id
        """,
            task.task_name,
            task.assigned_from_dept,
            task.assigned_from_user,
            assigned_date_obj,
            completion_date_obj,
            task.allocated_to_dept,
            task.allocated_to_user,
            json.dumps(task.task_data) if task.task_data else None,
            task.status,
            task.priority,
            company_id
        )
        
        task_id = result["task_id"]
        
        # Create notification for assigned user
        if task.allocated_to_user:
            await conn.execute("""
                INSERT INTO notifications (user_id, task_id, title, message, is_read)
                VALUES ($1, $2, $3, $4, FALSE)
            """,
                task.allocated_to_user,
                task_id,
                f"New Task Assigned: {task.task_name}",
                f"You have been assigned a new {task.priority} priority task"
            )
        
        return {"message": "Task created successfully", "task_id": task_id}

@router.put("/tasks/{task_id}")
async def update_task(task_id: int, task: TaskCreate):
    """Update a task."""
    async with get_connection() as conn:
        await conn.execute("""
            UPDATE tasks SET
                task_name = $1, assigned_from_dept = $2, assigned_from_user = $3,
                assigned_date = $4, completion_date = $5, allocated_to_dept = $6,
                allocated_to_user = $7, task_data = $8, status = $9, priority = $10,
                updated_at = CURRENT_TIMESTAMP
            WHERE task_id = $11
        """,
            task.task_name, task.assigned_from_dept, task.assigned_from_user,
            task.assigned_date, task.completion_date, task.allocated_to_dept,
            task.allocated_to_user, json.dumps(task.task_data) if task.task_data else None,
            task.status, task.priority, task_id
        )
        
        return {"message": "Task updated successfully"}

@router.post("/tasks/{task_id}/{action}")
async def task_action(task_id: int, action: str, current_user: dict = Depends(get_current_user)):
    """Handle task actions from Chrome extension (accept/deny/later/myself)."""
    allowed_actions = ["accept", "deny", "later", "myself"]
    if action not in allowed_actions:
        return {"success": False, "error": f"Invalid action. Allowed: {allowed_actions}"}
    
    user_id = current_user.get("user_id")
    
    async with get_connection() as conn:
        # Verify task exists and belongs to user
        task = await conn.fetchrow(
            "SELECT task_id, task_name, allocated_to_user, status FROM tasks WHERE task_id = $1",
            task_id
        )
        
        if not task:
            return {"success": False, "error": "Task not found"}
        
        if task["allocated_to_user"] != user_id:
            return {"success": False, "error": "Task not assigned to you"}
        
        automation_triggered = False
        
        if action == "accept":
            # Mark task as In Progress and flag for automation
            await conn.execute("""
                UPDATE tasks SET 
                    status = 'In Progress', 
                    automation_status = 'Pending',
                    updated_at = CURRENT_TIMESTAMP
                WHERE task_id = $1
            """, task_id)
            automation_triggered = True
            
        elif action == "deny":
            # Reject the task
            await conn.execute("""
                UPDATE tasks SET 
                    status = 'Rejected',
                    updated_at = CURRENT_TIMESTAMP
                WHERE task_id = $1
            """, task_id)
            
        elif action == "later":
            # Keep as pending (will be reminded later)
            await conn.execute("""
                UPDATE tasks SET 
                    status = 'Pending',
                    updated_at = CURRENT_TIMESTAMP
                WHERE task_id = $1
            """, task_id)
            
        elif action == "myself":
            # User will handle manually, no automation
            await conn.execute("""
                UPDATE tasks SET 
                    status = 'In Progress',
                    automation_status = 'Manual',
                    updated_at = CURRENT_TIMESTAMP
                WHERE task_id = $1
            """, task_id)
        
        return {
            "success": True,
            "action": action,
            "task_id": task_id,
            "automation_triggered": automation_triggered
        }

@router.delete("/tasks/{task_id}")
async def delete_task(task_id: int):
    """Delete a task."""
    async with get_connection() as conn:
        await conn.execute("DELETE FROM tasks WHERE task_id = $1", task_id)
        return {"message": "Task deleted successfully"}

# =============================================================================
# AUTOMATION LOGS
# =============================================================================
@router.get("/automation-logs")
async def get_automation_logs(
    date: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    """Get automation logs, optionally filtered by date."""
    async with get_connection() as conn:
        if date:
            logs = await conn.fetch("""
                SELECT id, task_id, task_name, task_type, user_id, user_name,
                       start_time, end_time, automation_duration_seconds,
                       estimated_manual_minutes, time_saved_minutes,
                       status, entries_processed, error_message, created_at
                FROM automation_logs
                WHERE DATE(start_time) = $1
                ORDER BY start_time DESC
            """, date)
        else:
            logs = await conn.fetch("""
                SELECT id, task_id, task_name, task_type, user_id, user_name,
                       start_time, end_time, automation_duration_seconds,
                       estimated_manual_minutes, time_saved_minutes,
                       status, entries_processed, error_message, created_at
                FROM automation_logs
                ORDER BY start_time DESC
                LIMIT 100
            """)
        
        return {"logs": [dict(log) for log in logs]}

# =============================================================================
# FILE UPLOAD
# =============================================================================
@router.post("/upload/{task_id}")
async def upload_files(task_id: int, files: List[UploadFile] = File(...)):
    """Upload files for a task."""
    async with get_connection() as conn:
        uploaded_files = []
        
        for file in files:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"task_{task_id}_{timestamp}_{file.filename}"
            file_path = os.path.join(UPLOADS_FOLDER, filename)
            
            # Ensure uploads folder exists
            os.makedirs(UPLOADS_FOLDER, exist_ok=True)
            
            with open(file_path, "wb") as buffer:
                content = await file.read()
                buffer.write(content)
            
            await conn.execute("""
                INSERT INTO task_additional_docs (task_id, doc_name, doc_path)
                VALUES ($1, $2, $3)
            """, task_id, file.filename, filename)
            
            uploaded_files.append({"filename": file.filename, "path": filename})
        
        return {"message": "Files uploaded", "files": uploaded_files}

# =============================================================================
# SCHEDULED AUTOMATIONS
# =============================================================================
@router.get("/scheduled-automations")
async def get_scheduled_automations(current_user: dict = Depends(get_current_user)):
    """Get all schedule-mode automations available for the user's company."""
    company_id = current_user.get("company_id")
    user_id = current_user.get("user_id")
    
    if not company_id:
        return {"automations": []}
    
    # Get company code for automation folder
    async with get_connection() as conn:
        company = await conn.fetchrow(
            "SELECT company_code FROM companies WHERE company_id = $1",
            company_id
        )
        
        if not company or not company["company_code"]:
            return {"automations": []}
        
        company_code = company["company_code"].lower()
    
    # Read automations from file system
    automations_base = os.path.join(os.path.dirname(__file__), "..", "automations")
    company_dir = os.path.join(automations_base, company_code)
    
    if not os.path.exists(company_dir):
        return {"automations": []}
    
    automations = []
    
    # Get user's schedule status from database
    async with get_connection() as conn:
        user_schedules = await conn.fetch(
            "SELECT automation_id, interval_minutes, next_run_at, is_running FROM user_schedules WHERE user_id = $1",
            user_id
        )
        schedules_dict = {s["automation_id"]: s for s in user_schedules}
    
    for auto_id in os.listdir(company_dir):
        auto_path = os.path.join(company_dir, auto_id)
        if os.path.isdir(auto_path):
            manifest_path = os.path.join(auto_path, "manifest.json")
            if os.path.exists(manifest_path):
                try:
                    with open(manifest_path, 'r') as f:
                        manifest = json.load(f)
                    
                    # Only include schedule-mode automations
                    if manifest.get("automation_mode") == "schedule":
                        schedule = schedules_dict.get(auto_id, {})
                        automations.append({
                            "id": auto_id,
                            "name": manifest.get("name", auto_id),
                            "description": manifest.get("description", ""),
                            "task_type": manifest.get("task_type", auto_id),
                            "version": manifest.get("version", "1.0.0"),
                            "interval_minutes": schedule.get("interval_minutes"),
                            "next_run_at": schedule.get("next_run_at").isoformat() if schedule.get("next_run_at") else None,
                            "is_running": schedule.get("is_running", False)
                        })
                except:
                    pass
    
    return {"automations": automations}


@router.post("/scheduled-automations/{automation_id}/start")
async def start_scheduled_automation(
    automation_id: str,
    body: ScheduleStart,
    current_user: dict = Depends(get_current_user)
):
    """Start a scheduled automation for the current user."""
    user_id = current_user.get("user_id")
    interval_minutes = body.interval_minutes if body.interval_minutes >= 1 else 1
    
    # Set next_run to NOW so the first run happens immediately
    # After the first run completes, the agent will update next_run to (now + interval)
    next_run = datetime.now()
    
    async with get_connection() as conn:
        # Upsert user schedule
        await conn.execute("""
            INSERT INTO user_schedules (user_id, automation_id, interval_minutes, next_run_at, is_running)
            VALUES ($1, $2, $3, $4, TRUE)
            ON CONFLICT (user_id, automation_id) 
            DO UPDATE SET interval_minutes = $3, next_run_at = $4, is_running = TRUE
        """, user_id, automation_id, interval_minutes, next_run)
    
    return {"success": True, "message": f"Schedule started. Running now, then every {interval_minutes} minutes."}


@router.post("/scheduled-automations/{automation_id}/stop")
async def stop_scheduled_automation(
    automation_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Stop a scheduled automation for the current user."""
    user_id = current_user.get("user_id")
    
    async with get_connection() as conn:
        await conn.execute("""
            UPDATE user_schedules SET is_running = FALSE
            WHERE user_id = $1 AND automation_id = $2
        """, user_id, automation_id)
    
    return {"success": True, "message": "Schedule stopped"}


@router.get("/scheduled-automations/due")
async def get_due_scheduled_automations(current_user: dict = Depends(get_current_user)):
    """Get scheduled automations that are due to run (for agent polling)."""
    user_id = current_user.get("user_id")
    company_id = current_user.get("company_id")
    
    if not user_id or not company_id:
        return {"automations": []}
    
    now = datetime.now()
    
    async with get_connection() as conn:
        # Get schedules that are running and due (next_run_at <= now)
        due_schedules = await conn.fetch("""
            SELECT automation_id, interval_minutes, next_run_at
            FROM user_schedules 
            WHERE user_id = $1 AND is_running = TRUE AND next_run_at <= $2
        """, user_id, now)
        
        if not due_schedules:
            return {"automations": []}
        
        # Get company code for reading manifests
        company = await conn.fetchrow(
            "SELECT company_code FROM companies WHERE company_id = $1",
            company_id
        )
        
        if not company or not company["company_code"]:
            return {"automations": []}
        
        company_code = company["company_code"].lower()
    
    automations_base = os.path.join(os.path.dirname(__file__), "..", "automations")
    company_dir = os.path.join(automations_base, company_code)
    
    result = []
    for schedule in due_schedules:
        auto_id = schedule["automation_id"]
        manifest_path = os.path.join(company_dir, auto_id, "manifest.json")
        
        if os.path.exists(manifest_path):
            try:
                with open(manifest_path, 'r') as f:
                    manifest = json.load(f)
                result.append({
                    "id": auto_id,
                    "name": manifest.get("name", auto_id),
                    "task_type": manifest.get("task_type", auto_id),
                    "interval_minutes": schedule["interval_minutes"]
                })
            except:
                pass
    
    return {"automations": result}


@router.post("/scheduled-automations/{automation_id}/completed")
async def complete_scheduled_automation(
    automation_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Update next_run_at after a scheduled automation completes."""
    user_id = current_user.get("user_id")
    
    async with get_connection() as conn:
        # Get current interval
        schedule = await conn.fetchrow(
            "SELECT interval_minutes FROM user_schedules WHERE user_id = $1 AND automation_id = $2",
            user_id, automation_id
        )
        
        if schedule:
            next_run = datetime.now() + timedelta(minutes=schedule["interval_minutes"])
            await conn.execute("""
                UPDATE user_schedules 
                SET next_run_at = $1, last_run_at = $2
                WHERE user_id = $3 AND automation_id = $4
            """, next_run, datetime.now(), user_id, automation_id)
    
    return {"success": True}
