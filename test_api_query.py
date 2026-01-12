"""Test API query directly"""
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

print("Testing automation logs query...")

try:
    cursor.execute("""
        SELECT 
            COUNT(*) as total_runs,
            COALESCE(SUM(entries_processed), 0) as total_entries,
            COALESCE(SUM(automation_duration_seconds), 0) as total_automation_seconds,
            COALESCE(SUM(estimated_manual_minutes), 0) as total_manual_minutes,
            COALESCE(SUM(time_saved_minutes), 0) as total_saved_minutes,
            COUNT(CASE WHEN status = 'completed' THEN 1 END) as successful,
            COUNT(CASE WHEN status = 'failed' THEN 1 END) as failed
        FROM automation_logs
        WHERE created_at >= CURRENT_DATE - INTERVAL '30 days'
    """)
    row = cursor.fetchone()
    print(f"✅ Query works!")
    print(f"   total_runs: {row[0]}")
    print(f"   total_entries: {row[1]}")
    print(f"   time_saved: {row[4]}")
    
except Exception as e:
    print(f"❌ Error: {e}")

cursor.close()
conn.close()
