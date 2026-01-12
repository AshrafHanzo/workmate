"""Fix automation_logs table - drop and recreate"""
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

print("Dropping old table...")
cursor.execute("DROP TABLE IF EXISTS automation_logs CASCADE")

print("Creating new table with correct columns...")
cursor.execute("""
    CREATE TABLE automation_logs (
        id SERIAL PRIMARY KEY,
        task_id INTEGER,
        task_name VARCHAR(255),
        task_type VARCHAR(100),
        user_id INTEGER,
        user_name VARCHAR(100),
        start_time TIMESTAMP,
        end_time TIMESTAMP,
        automation_duration_seconds INTEGER,
        estimated_manual_minutes INTEGER DEFAULT 15,
        time_saved_minutes DECIMAL(10,2),
        status VARCHAR(50) DEFAULT 'completed',
        entries_processed INTEGER DEFAULT 1,
        error_message TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
""")

print("Creating indexes...")
cursor.execute("CREATE INDEX idx_automation_logs_created_at ON automation_logs(created_at)")

print("Adding sample data...")
from datetime import datetime, timedelta
now = datetime.now()
cursor.execute("""
    INSERT INTO automation_logs (task_id, task_name, task_type, user_id, user_name,
        start_time, end_time, automation_duration_seconds, estimated_manual_minutes,
        time_saved_minutes, status, entries_processed)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
""", (16, 'Vehicle Creation', 'vehicle_creation', 2, 'Priya Patel',
      now - timedelta(hours=1), now - timedelta(minutes=58), 120, 10, 8.0, 'completed', 1))

cursor.execute("""
    INSERT INTO automation_logs (task_id, task_name, task_type, user_id, user_name,
        start_time, end_time, automation_duration_seconds, estimated_manual_minutes,
        time_saved_minutes, status, entries_processed)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
""", (17, 'Party-Transporter', 'party_transporter', 2, 'Priya Patel',
      now - timedelta(hours=2), now - timedelta(hours=1, minutes=57), 180, 15, 12.0, 'completed', 1))

conn.commit()

print("\nVerifying columns:")
cursor.execute("""
    SELECT column_name 
    FROM information_schema.columns 
    WHERE table_name = 'automation_logs'
    ORDER BY ordinal_position
""")
for r in cursor.fetchall():
    print(f"  - {r[0]}")

print(f"\nTotal rows: ", end="")
cursor.execute("SELECT COUNT(*) FROM automation_logs")
print(cursor.fetchone()[0])

cursor.close()
conn.close()
print("\n✅ Table fixed!")
