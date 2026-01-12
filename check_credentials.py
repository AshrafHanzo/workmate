"""Check what login credentials are stored in the database"""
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
print("CHECKING AUTOMATION_DATA TABLE")
print("=" * 60)

cursor.execute("SELECT * FROM automation_data")
rows = cursor.fetchall()

if not rows:
    print("❌ NO DATA in automation_data table!")
    print("\nYou need to run this SQL to add login credentials:")
    print("""
INSERT INTO automation_data (entry_name, url, username, password) 
VALUES ('KSS Roadways Login', 'https://kssroadwaystest.lozics.com', 'YOUR_USERNAME', 'YOUR_PASSWORD');
    """)
else:
    print(f"Found {len(rows)} entries:\n")
    for row in rows:
        print(f"  ID: {row[0]}")
        print(f"  Entry Name: {row[1]}")
        print(f"  URL: {row[2]}")
        print(f"  Username: {row[3]}")
        print(f"  Password: {'*' * len(row[4]) if row[4] else 'EMPTY!'}")
        print("-" * 40)

cursor.close()
conn.close()
