"""
FastAPI Main Application - Real-Time Task Notification System

This is the main entry point for the FastAPI backend.
It sets up:
- CORS for Chrome Extension access
- REST API routes for notifications
- WebSocket endpoint for real-time updates
- PostgreSQL pg_notify listener for database triggers
"""
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import create_pool, close_pool, notification_listener
from websocket_manager import ws_manager
from routes import notifications, websocket, auth, automations, admin, tasks

# =============================================================================
# APPLICATION LIFESPAN
# Manages database connections and pg_notify listener
# =============================================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    - Creates database pool on startup
    - Starts pg_notify listener for real-time notifications
    - Cleans up on shutdown
    """
    # Startup
    print("🚀 Starting Task Notification API...")
    
    # Create database connection pool
    await create_pool()
    
    # Start listening for pg_notify events
    # When a notification comes in, broadcast it via WebSocket
    await notification_listener.start(ws_manager.broadcast_notification)
    
    print("✅ API ready!")
    
    yield
    
    # Shutdown
    print("🛑 Shutting down...")
    await notification_listener.stop()
    await close_pool()
    print("✅ Shutdown complete")

# =============================================================================
# CREATE FASTAPI APP
# =============================================================================
app = FastAPI(
    title="Task Notification API",
    description="Real-time task notification system with WebSocket support",
    version="1.0.0",
    lifespan=lifespan
)

# =============================================================================
# CORS CONFIGURATION
# Allow Chrome Extension to access the API
# =============================================================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your extension's origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =============================================================================
# INCLUDE ROUTERS
# =============================================================================
app.include_router(auth.router)
app.include_router(notifications.router)
app.include_router(websocket.router)
app.include_router(automations.router)
app.include_router(admin.router)
app.include_router(tasks.router)

# =============================================================================
# ROOT ENDPOINT
# =============================================================================
@app.get("/")
async def root():
    """Root endpoint - API health check."""
    return {
        "status": "running",
        "service": "Task Notification API",
        "version": "1.0.0",
        "endpoints": {
            "auth": "/auth/login, /auth/test-token",
            "notifications": "/notifications/unread, /notifications/mark_read, /notifications/count",
            "websocket": "/ws?token=<JWT>",
            "automations": "/api/automations/list, /api/automations/check-updates, /api/automations/upload"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "websocket_connections": ws_manager.get_connection_count(),
        "connected_users": ws_manager.get_connected_users()
    }

# =============================================================================
# RUN WITH UVICORN (for development)
# =============================================================================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
