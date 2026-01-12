"""Quick check for party automation issues"""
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

print("=" * 50)
print("CHECKING PARTY AUTOMATION DATA")
print("=" * 50)

# Check party_entries
cursor.execute("SELECT COUNT(*) FROM party_entries WHERE is_processed = FALSE")
unprocessed = cursor.fetchone()[0]
print(f"\nUnprocessed party entries: {unprocessed}")

if unprocessed == 0:
    print("❌ NO PARTY DATA - Automation will stop!")
    print("   Need to reset: UPDATE party_entries SET is_processed = FALSE")
    cursor.execute("UPDATE party_entries SET is_processed = FALSE WHERE id = 1")
    conn.commit()
    print("   ✅ Reset party ID 1")
else:
    cursor.execute("SELECT id, name FROM party_entries WHERE is_processed = FALSE LIMIT 1")
    party = cursor.fetchone()
    print(f"   Next party: {party}")

# Check automation logs
print("\n" + "=" * 50)
print("CHECKING AUTOMATION LOGS")
print("=" * 50)

cursor.execute("SELECT COUNT(*) FROM automation_logs")
log_count = cursor.fetchone()[0]
print(f"Total logs: {log_count}")

if log_count > 0:
    cursor.execute("""
        SELECT task_name, automation_duration_seconds, time_saved_minutes 
        FROM automation_logs 
        ORDER BY created_at DESC LIMIT 3
    """)
    for row in cursor.fetchall():
        print(f"  - {row[0]}: {row[1]}s, saved {row[2]} min")

cursor.close()
conn.close()
