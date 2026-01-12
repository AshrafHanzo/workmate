-- ============================================================================
-- Real-Time Task Notification System - ONLY Notifications Table + Trigger
-- Run this on your existing database (mydb)
-- Does NOT modify your existing tasks table
-- ============================================================================

-- ============================================================================
-- 1. NOTIFICATIONS TABLE
-- ============================================================================
CREATE TABLE IF NOT EXISTS notifications (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,                    -- allocated_to_user from tasks
    task_id INTEGER NOT NULL,                    -- Reference to tasks.id
    title VARCHAR(255) NOT NULL,                 -- Notification title
    message TEXT NOT NULL,                       -- Notification message
    is_read BOOLEAN DEFAULT FALSE,               -- Read status
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Index for fast lookup by user
CREATE INDEX IF NOT EXISTS idx_notifications_user_unread 
ON notifications(user_id, is_read) 
WHERE is_read = FALSE;

-- Index for fetching notifications by task
CREATE INDEX IF NOT EXISTS idx_notifications_task_id 
ON notifications(task_id);

-- ============================================================================
-- 2. TRIGGER FUNCTION
-- Creates notification when a new task is inserted
-- Uses allocated_to_user as the notification recipient
-- ============================================================================
CREATE OR REPLACE FUNCTION notify_task_assigned()
RETURNS TRIGGER AS $$
DECLARE
    notification_id INTEGER;
    payload JSON;
BEGIN
    -- Only create notification if allocated_to_user is not null
    IF NEW.allocated_to_user IS NOT NULL THEN
        -- Insert notification record (using task_id as primary key)
        INSERT INTO notifications (user_id, task_id, title, message)
        VALUES (
            NEW.allocated_to_user,
            NEW.task_id,
            'New Task Assigned',
            'New task assigned: ' || COALESCE(NEW.task_name, 'Untitled Task')
        )
        RETURNING id INTO notification_id;
        
        -- Prepare JSON payload for WebSocket broadcast
        payload := json_build_object(
            'type', 'TASK_ASSIGNED',
            'notification_id', notification_id,
            'user_id', NEW.allocated_to_user,
            'task_id', NEW.task_id,
            'title', 'New Task Assigned',
            'message', 'New task assigned: ' || COALESCE(NEW.task_name, 'Untitled Task'),
            'created_at', CURRENT_TIMESTAMP
        );
        
        -- Send notification to listening backends via pg_notify
        PERFORM pg_notify('task_notifications', payload::text);
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- 3. TRIGGER ON TASKS TABLE
-- ============================================================================
DROP TRIGGER IF EXISTS task_insert_trigger ON tasks;

CREATE TRIGGER task_insert_trigger
AFTER INSERT ON tasks
FOR EACH ROW
EXECUTE FUNCTION notify_task_assigned();

-- ============================================================================
-- VERIFICATION: Test by inserting a task
-- ============================================================================
-- INSERT INTO tasks (task_name, allocated_to_user, allocated_to_dept, assigned_from_user, assigned_from_dept, assigned_date, status, priority)
-- VALUES ('Test Notification Task', 7, 3, 1, 2, CURRENT_DATE, 'Pending', 'High');
-- 
-- SELECT * FROM notifications ORDER BY id DESC LIMIT 1;
