"""Test the exact query from API"""
import psycopg2

conn = psycopg2.connect(host='103.14.123.44', port=5432, database='mydb', user='sql_developer', password='Dev@123')
cursor = conn.cursor()

cursor.execute("""
    SELECT id, task_id, task_name, task_type, user_id, user_name,
           start_time, end_time, automation_duration_seconds,
           estimated_manual_minutes, time_saved_minutes,
           status, entries_processed, created_at
    FROM automation_logs
    ORDER BY created_at DESC
    LIMIT 50
""")

rows = cursor.fetchall()
print(f"Found {len(rows)} rows")

for row in rows:
    print(f"Row has {len(row)} columns")
    print(f"  id: {row[0]}")
    print(f"  task_id: {row[1]}")
    print(f"  task_name: {row[2]}")
    print(f"  start_time: {row[6]}")
    print(f"  created_at: {row[13]}")

cursor.close()
conn.close()
