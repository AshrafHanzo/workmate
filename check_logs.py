"""Check automation logs and add sample data"""
import psycopg2
from datetime import datetime, timedelta

DB_CONFIG = {
    'host': '103.14.123.44',
    'port': 5432,
    'database': 'mydb',
    'user': 'sql_developer',
    'password': 'Dev@123'
}

conn = psycopg2.connect(**DB_CONFIG)
cursor = conn.cursor()

print("Checking automation_logs table...")

# Get existing task IDs
cursor.execute("SELECT task_id, task_name FROM tasks LIMIT 3")
tasks = cursor.fetchall()
print(f"Found tasks: {tasks}")

cursor.execute("SELECT COUNT(*) FROM automation_logs")
count = cursor.fetchone()[0]
print(f"Current logs: {count}")

if count == 0 and tasks:
    print("\nNo logs! Adding sample data...")
    
    now = datetime.now()
    
    for i, (task_id, task_name) in enumerate(tasks):
        task_type = 'party_transporter' if 'party' in task_name.lower() else 'vehicle_creation'
        duration = 90 + (i * 30)
        manual_mins = 15 if 'party' in task_name.lower() else 10
        saved = manual_mins - (duration / 60)
        
        cursor.execute("""
            INSERT INTO automation_logs (
                task_id, task_name, task_type, user_id, user_name,
                start_time, end_time, automation_duration_seconds,
                estimated_manual_minutes, time_saved_minutes,
                status, entries_processed
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (task_id, task_name, task_type, 2, 'Priya Patel',
              now - timedelta(hours=i+1), now - timedelta(hours=i) - timedelta(seconds=duration),
              duration, manual_mins, round(saved, 2), 'completed', 1))
        print(f"  Added log for: {task_name}")
    
    conn.commit()
    print("✅ Sample logs added!")

# Show current logs
cursor.execute("""
    SELECT task_name, user_name, automation_duration_seconds, time_saved_minutes, status
    FROM automation_logs
    ORDER BY created_at DESC
    LIMIT 5
""")

print("\nCurrent automation logs:")
for row in cursor.fetchall():
    print(f"  {row[0]} | {row[1]} | {row[2]}s | +{row[3]} min | {row[4]}")

cursor.close()
conn.close()
print("\n✅ Done! Refresh dashboard now.")
