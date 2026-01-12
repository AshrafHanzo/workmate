"""
WebSocket route for real-time notifications.
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query

from auth import validate_websocket_token
from websocket_manager import ws_manager

router = APIRouter(tags=["websocket"])

# =============================================================================
# WEBSOCKET ENDPOINT: /ws
# Authenticates using JWT token in query parameter
# =============================================================================
@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str = Query(..., description="JWT token for authentication")
):
    """
    WebSocket endpoint for real-time notifications.
    
    Connect with: wss://<domain>/ws?token=<JWT>
    
    Messages sent to client:
    {
        "type": "TASK_ASSIGNED",
        "notification_id": 1,
        "task_id": 1,
        "title": "New Task Assigned",
        "message": "New task assigned: master table creation",
        "created_at": "2025-12-29T10:30:00"
    }
    """
    # Validate JWT token
    user_id = validate_websocket_token(token)
    
    if user_id is None:
        await websocket.close(code=4001, reason="Invalid or expired token")
        return
    
    # Connect and register the WebSocket
    await ws_manager.connect(websocket, user_id)
    
    try:
        # Send a welcome message
        await websocket.send_json({
            "type": "CONNECTED",
            "message": f"Connected successfully. Listening for notifications.",
            "user_id": user_id
        })
        
        # Keep connection alive and handle incoming messages
        while True:
            # Wait for any client messages (ping/pong, etc.)
            data = await websocket.receive_text()
            
            # Handle ping from client
            if data == "ping":
                await websocket.send_json({"type": "PONG"})
            
    except WebSocketDisconnect:
        print(f"WebSocket disconnected for user_id={user_id}")
    except Exception as e:
        print(f"WebSocket error for user_id={user_id}: {e}")
    finally:
        ws_manager.disconnect(websocket, user_id)
