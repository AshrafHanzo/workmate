"""
Notification REST API routes.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from datetime import datetime

from auth import get_current_user
from database import get_connection

router = APIRouter(prefix="/notifications", tags=["notifications"])

# =============================================================================
# PYDANTIC MODELS
# =============================================================================
class NotificationResponse(BaseModel):
    """Response model for a notification."""
    id: int
    user_id: int
    task_id: int
    title: str
    message: str
    is_read: bool
    created_at: datetime

class MarkReadRequest(BaseModel):
    """Request model for marking notification as read."""
    notification_id: int

class MarkReadResponse(BaseModel):
    """Response model for mark read operation."""
    success: bool
    message: str

# =============================================================================
# GET /notifications/unread
# Returns all unread notifications for the logged-in user
# =============================================================================
@router.get("/unread", response_model=List[NotificationResponse])
async def get_unread_notifications(current_user: dict = Depends(get_current_user)):
    """
    Get all unread notifications for the authenticated user.
    
    Returns:
        List of unread notifications ordered by created_at descending
    """
    user_id = current_user["user_id"]
    
    async with get_connection() as conn:
        rows = await conn.fetch(
            """
            SELECT id, user_id, task_id, title, message, is_read, created_at
            FROM notifications
            WHERE user_id = $1 AND is_read = FALSE
            ORDER BY created_at DESC
            """,
            user_id
        )
    
    notifications = [
        NotificationResponse(
            id=row["id"],
            user_id=row["user_id"],
            task_id=row["task_id"],
            title=row["title"],
            message=row["message"],
            is_read=row["is_read"],
            created_at=row["created_at"]
        )
        for row in rows
    ]
    
    return notifications

# =============================================================================
# POST /notifications/mark_read
# Marks a specific notification as read
# =============================================================================
@router.post("/mark_read", response_model=MarkReadResponse)
async def mark_notification_read(
    request: MarkReadRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Mark a notification as read.
    
    Only the owner of the notification can mark it as read.
    """
    user_id = current_user["user_id"]
    
    async with get_connection() as conn:
        # Verify the notification belongs to this user
        notification = await conn.fetchrow(
            """
            SELECT id, user_id FROM notifications
            WHERE id = $1
            """,
            request.notification_id
        )
        
        if not notification:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notification not found"
            )
        
        if notification["user_id"] != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot mark another user's notification as read"
            )
        
        # Mark as read
        await conn.execute(
            """
            UPDATE notifications
            SET is_read = TRUE
            WHERE id = $1
            """,
            request.notification_id
        )
    
    return MarkReadResponse(
        success=True,
        message="Notification marked as read"
    )

# =============================================================================
# GET /notifications/count
# Returns the count of unread notifications (for badge)
# =============================================================================
@router.get("/count")
async def get_unread_count(current_user: dict = Depends(get_current_user)):
    """Get the count of unread notifications for the authenticated user."""
    user_id = current_user["user_id"]
    
    async with get_connection() as conn:
        result = await conn.fetchval(
            """
            SELECT COUNT(*) FROM notifications
            WHERE user_id = $1 AND is_read = FALSE
            """,
            user_id
        )
    
    return {"count": result}
