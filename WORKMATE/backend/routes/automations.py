"""
Automation Management API Routes
Handles automation package CRUD operations for WorkMate OTA updates.
"""
import os
import json
import shutil
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.responses import FileResponse
from pydantic import BaseModel

from auth import get_current_user
from database import get_connection

router = APIRouter(prefix="/api/automations", tags=["automations"])

# =============================================================================
# CONFIGURATION
# =============================================================================
# Base directory for storing automation packages (relative to backend folder)
AUTOMATIONS_BASE_DIR = os.path.join(os.path.dirname(__file__), "..", "automations")

# Ensure base directory exists
os.makedirs(AUTOMATIONS_BASE_DIR, exist_ok=True)


# =============================================================================
# PYDANTIC MODELS
# =============================================================================
class AutomationInfo(BaseModel):
    """Automation metadata from manifest.json"""
    id: str
    name: str
    version: str
    company_id: str
    description: str
    task_type: str  # e.g., "party_transporter", "vehicle_creation"
    size_bytes: int
    updated_at: str


class AutomationListResponse(BaseModel):
    """Response for listing automations"""
    automations: List[AutomationInfo]


class CheckUpdatesRequest(BaseModel):
    """Request to check for automation updates"""
    company_id: str
    installed: dict  # {"automation_id": "version", ...}
    installed_sizes: Optional[dict] = None  # {"automation_id": size_bytes, ...}


class UpdateAvailable(BaseModel):
    """Info about an available update"""
    id: str
    name: str
    current_version: str
    new_version: str
    size_bytes: int


class CheckUpdatesResponse(BaseModel):
    """Response with available updates"""
    updates_available: List[UpdateAvailable]


class AutomationUploadResponse(BaseModel):
    """Response after uploading automation"""
    success: bool
    message: str
    automation_id: str


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================
def get_manifest_path(company_id: str, automation_id: str) -> str:
    """Get the path to an automation's manifest.json"""
    return os.path.join(AUTOMATIONS_BASE_DIR, company_id, automation_id, "manifest.json")


def get_automation_dir(company_id: str, automation_id: str) -> str:
    """Get the directory for an automation"""
    return os.path.join(AUTOMATIONS_BASE_DIR, company_id, automation_id)


def load_manifest(company_id: str, automation_id: str) -> Optional[dict]:
    """Load manifest.json for an automation"""
    manifest_path = get_manifest_path(company_id, automation_id)
    if os.path.exists(manifest_path):
        with open(manifest_path, 'r') as f:
            return json.load(f)
    return None


def get_automation_size(company_id: str, automation_id: str) -> int:
    """Calculate total size of automation files in bytes"""
    automation_dir = get_automation_dir(company_id, automation_id)
    total_size = 0
    for root, dirs, files in os.walk(automation_dir):
        for file in files:
            file_path = os.path.join(root, file)
            total_size += os.path.getsize(file_path)
    return total_size


def list_companies() -> List[str]:
    """List all company directories"""
    if not os.path.exists(AUTOMATIONS_BASE_DIR):
        return []
    return [d for d in os.listdir(AUTOMATIONS_BASE_DIR) 
            if os.path.isdir(os.path.join(AUTOMATIONS_BASE_DIR, d))]


def list_automation_ids(company_id: str) -> List[str]:
    """List all automation IDs for a company"""
    company_dir = os.path.join(AUTOMATIONS_BASE_DIR, company_id)
    if not os.path.exists(company_dir):
        return []
    return [d for d in os.listdir(company_dir) 
            if os.path.isdir(os.path.join(company_dir, d))]


# =============================================================================
# API ENDPOINTS
# =============================================================================

@router.get("/list", response_model=AutomationListResponse)
async def list_automations(
    company_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    List all available automations.
    If company_id is provided, filter by company.
    """
    automations = []
    
    # If company_id specified, only look in that directory
    companies = [company_id] if company_id else list_companies()
    
    for comp_id in companies:
        for auto_id in list_automation_ids(comp_id):
            manifest = load_manifest(comp_id, auto_id)
            if manifest:
                automations.append(AutomationInfo(
                    id=auto_id,
                    name=manifest.get("name", auto_id),
                    version=manifest.get("version", "1.0.0"),
                    company_id=comp_id,
                    description=manifest.get("description", ""),
                    task_type=manifest.get("task_type", "unknown"),
                    size_bytes=get_automation_size(comp_id, auto_id),
                    updated_at=manifest.get("updated_at", "")
                ))
    
    return AutomationListResponse(automations=automations)


@router.get("/{company_id}/{automation_id}")
async def get_automation_details(
    company_id: str,
    automation_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get details about a specific automation"""
    manifest = load_manifest(company_id, automation_id)
    if not manifest:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Automation {automation_id} not found for company {company_id}"
        )
    
    return {
        "id": automation_id,
        "company_id": company_id,
        "manifest": manifest,
        "size_bytes": get_automation_size(company_id, automation_id)
    }


@router.get("/download/{company_id}/{automation_id}")
async def download_automation(
    company_id: str,
    automation_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Download an automation package.
    Returns the automation.py script file.
    """
    automation_dir = get_automation_dir(company_id, automation_id)
    script_path = os.path.join(automation_dir, "automation.py")
    
    if not os.path.exists(script_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Automation script not found: {automation_id}"
        )
    
    return FileResponse(
        path=script_path,
        filename=f"{automation_id}_automation.py",
        media_type="text/x-python"
    )


@router.get("/download-manifest/{company_id}/{automation_id}")
async def download_manifest(
    company_id: str,
    automation_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Download the manifest.json for an automation"""
    manifest_path = get_manifest_path(company_id, automation_id)
    
    if not os.path.exists(manifest_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Manifest not found for {automation_id}"
        )
    
    return FileResponse(
        path=manifest_path,
        filename="manifest.json",
        media_type="application/json"
    )


@router.post("/check-updates", response_model=CheckUpdatesResponse)
async def check_updates(
    request: CheckUpdatesRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Check if any automations need updating.
    Agent sends its currently installed versions and sizes, server responds with what needs updating.
    """
    updates = []
    
    # Get all automations for this company
    for auto_id in list_automation_ids(request.company_id):
        manifest = load_manifest(request.company_id, auto_id)
        if not manifest:
            continue
        
        server_version = manifest.get("version", "1.0.0")
        server_size = get_automation_size(request.company_id, auto_id)
        
        installed_version = request.installed.get(auto_id)
        installed_size = request.installed_sizes.get(auto_id, 0) if hasattr(request, 'installed_sizes') and request.installed_sizes else 0
        
        # If not installed OR version differs OR size differs, it's an update
        needs_update = (
            installed_version is None or 
            installed_version != server_version or
            (installed_size > 0 and installed_size != server_size)  # Size mismatch = file changed
        )
        
        if needs_update:
            updates.append(UpdateAvailable(
                id=auto_id,
                name=manifest.get("name", auto_id),
                current_version=installed_version or "not installed",
                new_version=server_version,
                size_bytes=server_size
            ))
    
    return CheckUpdatesResponse(updates_available=updates)


@router.post("/upload", response_model=AutomationUploadResponse)
async def upload_automation(
    company_id: str = Form(...),
    automation_id: str = Form(...),
    name: str = Form(...),
    description: str = Form(""),
    task_type: str = Form(...),
    version: str = Form("1.0.0"),
    automation_mode: str = Form("event"),  # 'event' or 'schedule'
    script_file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """
    Upload a new automation or update an existing one.
    Expects:
    - company_id: The company this automation belongs to
    - automation_id: Unique ID for this automation (e.g., "party_transporter")
    - name: Display name
    - description: What this automation does
    - task_type: Type identifier used by agent to match tasks
    - version: Semantic version (e.g., "1.0.0")
    - automation_mode: 'event' (runs once when assigned) or 'schedule' (runs at intervals)
    - script_file: The Python automation script (.py file)
    """
    # Validate automation_mode
    if automation_mode not in ['event', 'schedule']:
        automation_mode = 'event'
    
    # Create automation directory
    automation_dir = get_automation_dir(company_id, automation_id)
    os.makedirs(automation_dir, exist_ok=True)
    
    # Save the automation script
    script_path = os.path.join(automation_dir, "automation.py")
    with open(script_path, "wb") as f:
        content = await script_file.read()
        f.write(content)
    
    # Create/update manifest.json
    manifest = {
        "id": automation_id,
        "name": name,
        "description": description,
        "version": version,
        "task_type": task_type,
        "company_id": company_id,
        "automation_mode": automation_mode,  # 'event' or 'schedule'
        "updated_at": datetime.now().isoformat(),
        "created_by": current_user.get("username", "unknown")
    }
    
    manifest_path = get_manifest_path(company_id, automation_id)
    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2)
    
    return AutomationUploadResponse(
        success=True,
        message=f"Automation '{name}' v{version} ({automation_mode}) uploaded successfully",
        automation_id=automation_id
    )


@router.put("/{company_id}/{automation_id}")
async def update_automation_metadata(
    company_id: str,
    automation_id: str,
    name: Optional[str] = None,
    description: Optional[str] = None,
    version: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Update automation metadata (name, description, version)"""
    manifest = load_manifest(company_id, automation_id)
    if not manifest:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Automation {automation_id} not found"
        )
    
    # Update fields if provided
    if name:
        manifest["name"] = name
    if description:
        manifest["description"] = description
    if version:
        manifest["version"] = version
    
    manifest["updated_at"] = datetime.now().isoformat()
    
    # Save updated manifest
    manifest_path = get_manifest_path(company_id, automation_id)
    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2)
    
    return {"success": True, "message": "Automation updated successfully"}


@router.delete("/{company_id}/{automation_id}")
async def delete_automation(
    company_id: str,
    automation_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete an automation package"""
    automation_dir = get_automation_dir(company_id, automation_id)
    
    if not os.path.exists(automation_dir):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Automation {automation_id} not found"
        )
    
    # Remove the entire directory
    shutil.rmtree(automation_dir)
    
    return {"success": True, "message": f"Automation {automation_id} deleted"}


# =============================================================================
# ADMIN ENDPOINTS (for management UI)
# =============================================================================

@router.get("/admin/companies")
async def list_automation_companies(
    current_user: dict = Depends(get_current_user)
):
    """List all companies that have automations"""
    companies = list_companies()
    result = []
    
    for company_id in companies:
        automation_count = len(list_automation_ids(company_id))
        result.append({
            "company_id": company_id,
            "automation_count": automation_count
        })
    
    return {"companies": result}


@router.get("/admin/stats")
async def get_automation_stats(
    current_user: dict = Depends(get_current_user)
):
    """Get overall automation statistics"""
    total_automations = 0
    total_companies = 0
    
    companies = list_companies()
    total_companies = len(companies)
    
    for company_id in companies:
        total_automations += len(list_automation_ids(company_id))
    
    return {
        "total_companies": total_companies,
        "total_automations": total_automations
    }
