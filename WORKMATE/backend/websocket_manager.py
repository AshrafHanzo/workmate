"""
WebSocket connection manager for real-time notifications.
Maintains a mapping of user_id -> active WebSocket connections.
"""
import json
from typing import Dict, List
from fastapi import WebSocket

class WebSocketManager:
    """
    Manages WebSocket connections for real-time notifications.
    
    Maintains an in-memory mapping of user_id to their active connections.
    A user can have multiple connections (e.g., multiple browser tabs).
    """
    
    def __init__(self):
        # user_id -> List of active WebSocket connections
        self.active_connections: Dict[int, List[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, user_id: int):
        """
        Accept and register a new WebSocket connection for a user.
        
        Args:
            websocket: The WebSocket connection
            user_id: The user's ID
        """
        await websocket.accept()
        
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        
        self.active_connections[user_id].append(websocket)
        print(f"✅ WebSocket connected: user_id={user_id}, total connections for user: {len(self.active_connections[user_id])}")
    
    def disconnect(self, websocket: WebSocket, user_id: int):
        """
        Remove a WebSocket connection when it disconnects.
        
        Args:
            websocket: The WebSocket connection
            user_id: The user's ID
        """
        if user_id in self.active_connections:
            if websocket in self.active_connections[user_id]:
                self.active_connections[user_id].remove(websocket)
                print(f"🔌 WebSocket disconnected: user_id={user_id}")
            
            # Clean up empty user entries
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
    
    async def send_to_user(self, user_id: int, message: dict):
        """
        Send a message to all active connections of a specific user.
        
        Args:
            user_id: The target user's ID
            message: The message dict to send
        """
        if user_id not in self.active_connections:
            print(f"⚠️ No active connections for user_id={user_id}")
            return
        
        disconnected = []
        
        for websocket in self.active_connections[user_id]:
            try:
                await websocket.send_json(message)
                print(f"📤 Sent to user_id={user_id}: {message}")
            except Exception as e:
                print(f"❌ Error sending to user_id={user_id}: {e}")
                disconnected.append(websocket)
        
        # Remove disconnected sockets
        for ws in disconnected:
            self.disconnect(ws, user_id)
    
    async def broadcast_notification(self, notification_data: dict):
        """
        Broadcast a notification to the appropriate user.
        Called by the pg_notify listener.
        
        Args:
            notification_data: The notification payload from PostgreSQL
        """
        user_id = notification_data.get("user_id")
        
        if user_id is None:
            print("⚠️ Notification missing user_id")
            return
        
        # Format the WebSocket message
        ws_message = {
            "type": notification_data.get("type", "TASK_ASSIGNED"),
            "notification_id": notification_data.get("notification_id"),
            "task_id": notification_data.get("task_id"),
            "title": notification_data.get("title", "New Task Assigned"),
            "message": notification_data.get("message", "You have a new task assigned"),
            "created_at": str(notification_data.get("created_at", ""))
        }
        
        await self.send_to_user(user_id, ws_message)
    
    def get_connection_count(self, user_id: int = None) -> int:
        """Get the number of active connections."""
        if user_id:
            return len(self.active_connections.get(user_id, []))
        return sum(len(conns) for conns in self.active_connections.values())
    
    def get_connected_users(self) -> List[int]:
        """Get list of user IDs with active connections."""
        return list(self.active_connections.keys())

# Global WebSocket manager instance
ws_manager = WebSocketManager()
