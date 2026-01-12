"""
Database connection and pg_notify listener for real-time notifications.
"""
import asyncio
import json
import asyncpg
from typing import Optional, Callable
from contextlib import asynccontextmanager

# =============================================================================
# DATABASE CONFIGURATION - Using your existing database
# =============================================================================
DATABASE_CONFIG = {
    "host": "103.14.123.44",
    "port": 5432,
    "database": "mydb",
    "user": "sql_developer",
    "password": "Dev@123"
}

# Global connection pool
pool: Optional[asyncpg.Pool] = None

# =============================================================================
# CONNECTION POOL MANAGEMENT
# =============================================================================
async def create_pool():
    """Create the database connection pool."""
    global pool
    pool = await asyncpg.create_pool(
        host=DATABASE_CONFIG["host"],
        port=DATABASE_CONFIG["port"],
        database=DATABASE_CONFIG["database"],
        user=DATABASE_CONFIG["user"],
        password=DATABASE_CONFIG["password"],
        min_size=2,
        max_size=10
    )
    print("✅ Database pool created")
    return pool

async def close_pool():
    """Close the database connection pool."""
    global pool
    if pool:
        await pool.close()
        print("✅ Database pool closed")

@asynccontextmanager
async def get_connection():
    """Get a connection from the pool."""
    async with pool.acquire() as conn:
        yield conn

# =============================================================================
# PG_NOTIFY LISTENER
# Listens for notifications from PostgreSQL trigger and broadcasts to WebSocket
# =============================================================================
class NotificationListener:
    """Listens to PostgreSQL NOTIFY events and broadcasts to WebSocket manager."""
    
    def __init__(self, channel: str = "task_notifications"):
        self.channel = channel
        self.connection: Optional[asyncpg.Connection] = None
        self.callback: Optional[Callable] = None
        self.running = False
    
    async def start(self, callback: Callable):
        """Start listening for notifications."""
        self.callback = callback
        self.running = True
        
        # Create a dedicated connection for listening
        self.connection = await asyncpg.connect(
            host=DATABASE_CONFIG["host"],
            port=DATABASE_CONFIG["port"],
            database=DATABASE_CONFIG["database"],
            user=DATABASE_CONFIG["user"],
            password=DATABASE_CONFIG["password"]
        )
        
        # Add listener
        await self.connection.add_listener(self.channel, self._handle_notification)
        print(f"✅ Listening for notifications on channel: {self.channel}")
    
    async def _handle_notification(self, connection, pid, channel, payload):
        """Handle incoming notification from PostgreSQL."""
        try:
            data = json.loads(payload)
            print(f"📨 Received notification: {data}")
            
            if self.callback:
                await self.callback(data)
        except json.JSONDecodeError as e:
            print(f"❌ Error parsing notification payload: {e}")
        except Exception as e:
            print(f"❌ Error handling notification: {e}")
    
    async def stop(self):
        """Stop listening for notifications."""
        self.running = False
        if self.connection:
            await self.connection.remove_listener(self.channel, self._handle_notification)
            await self.connection.close()
            print(f"✅ Stopped listening on channel: {self.channel}")

# Global listener instance
notification_listener = NotificationListener()
