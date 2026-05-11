-- Create user_schedules table for storing scheduled automation settings per user
-- Run this SQL on the Workmate database

CREATE TABLE IF NOT EXISTS user_schedules (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES user_Workpilot(user_id),
    automation_id VARCHAR(100) NOT NULL,
    interval_minutes INTEGER NOT NULL DEFAULT 60,
    next_run_at TIMESTAMP,
    last_run_at TIMESTAMP,
    is_running BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, automation_id)
);

-- Add index for efficient queries
CREATE INDEX IF NOT EXISTS idx_user_schedules_due 
ON user_schedules(user_id, is_running, next_run_at);
