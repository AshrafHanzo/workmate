"""
Automation Logs Setup
Creates a table to track automation runs and time savings
"""
import psycopg2

DB_CONFIG = {
    'host': '103.14.123.44',
    'port': 5432,
    'database': 'mydb',
    'user': 'sql_developer',
    'password': 'Dev@123'
}

conn = psycopg2.connect(**DB_CONFIG)
cursor = conn.cursor()

print("=" * 60)
print("CREATING AUTOMATION LOGS TABLE")
print("=" * 60)

# Create automation_logs table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS automation_logs (
        id SERIAL PRIMARY KEY,
        task_id INTEGER REFERENCES tasks(task_id),
        task_name VARCHAR(255),
        task_type VARCHAR(100),
        user_id INTEGER,
        user_name VARCHAR(100),
        
        -- Timing data
        start_time TIMESTAMP,
        end_time TIMESTAMP,
        automation_duration_seconds INTEGER,
        estimated_manual_minutes INTEGER DEFAULT 15,
        time_saved_minutes DECIMAL(10,2),
        
        -- Status
        status VARCHAR(50) DEFAULT 'completed',
        entries_processed INTEGER DEFAULT 1,
        error_message TEXT,
        
        -- Metadata
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
""")

print("✅ automation_logs table created!")

# Create index for faster queries
cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_automation_logs_task_id 
    ON automation_logs(task_id)
""")

cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_automation_logs_user_id 
    ON automation_logs(user_id)
""")

cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_automation_logs_created_at 
    ON automation_logs(created_at)
""")

print("✅ Indexes created!")

conn.commit()

# Define estimated manual times for each task type
print("\nCreating task_time_estimates table...")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS task_time_estimates (
        id SERIAL PRIMARY KEY,
        task_type VARCHAR(100) UNIQUE,
        estimated_manual_minutes INTEGER,
        description TEXT
    )
""")

# Insert default time estimates
estimates = [
    ('party_transporter', 15, 'Creating a new Party/Transporter entry with all tabs'),
    ('vehicle_creation', 10, 'Creating a new Vehicle entry with all fields'),
    ('party_customer', 15, 'Creating a new Party/Customer entry'),
    ('invoice', 20, 'Creating an invoice with line items'),
    ('challan', 12, 'Creating a challan/delivery note')
]

for task_type, minutes, desc in estimates:
    cursor.execute("""
        INSERT INTO task_time_estimates (task_type, estimated_manual_minutes, description)
        VALUES (%s, %s, %s)
        ON CONFLICT (task_type) DO UPDATE 
        SET estimated_manual_minutes = EXCLUDED.estimated_manual_minutes,
            description = EXCLUDED.description
    """, (task_type, minutes, desc))

conn.commit()
print("✅ task_time_estimates table created with defaults!")

# Show current structure
print("\n" + "=" * 60)
print("TABLE STRUCTURE: automation_logs")
print("=" * 60)

cursor.execute("""
    SELECT column_name, data_type, is_nullable
    FROM information_schema.columns
    WHERE table_name = 'automation_logs'
    ORDER BY ordinal_position
""")

for col in cursor.fetchall():
    print(f"  {col[0]}: {col[1]} ({'NULL' if col[2] == 'YES' else 'NOT NULL'})")

cursor.close()
conn.close()

print("\n✅ Automation logs system ready!")
