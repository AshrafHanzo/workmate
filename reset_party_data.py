"""Reset party_entries to allow automation to find unprocessed data"""
import psycopg2

DB_CONFIG = {
    'host': '103.14.123.44',
    'port': 5432,
    'database': 'mydb',
    'user': 'sql_developer',
    'password': 'Dev@123'
}

conn = psycopg2.connect(**DB_CONFIG)
cur = conn.cursor()

# Check current status
print("=" * 60)
print("Checking party_entries table...")
print("=" * 60)

cur.execute("SELECT id, name, is_processed FROM party_entries ORDER BY id")
rows = cur.fetchall()

if not rows:
    print("NO PARTY ENTRIES FOUND! Run party_data_setup.py first.")
else:
    print(f"Found {len(rows)} party entries:")
    for row in rows:
        status = "PROCESSED" if row[2] else "UNPROCESSED"
        print(f"  ID {row[0]}: {row[1]} - {status}")
    
    # Reset first entry to unprocessed
    print("\n" + "=" * 60)
    print("Resetting first entry to UNPROCESSED...")
    cur.execute("UPDATE party_entries SET is_processed = FALSE WHERE id = (SELECT MIN(id) FROM party_entries)")
    conn.commit()
    print("DONE! First party entry is now available for automation.")

cur.close()
conn.close()
