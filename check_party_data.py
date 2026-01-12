"""Check party data and test form filling"""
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
print("CHECKING PARTY DATA")
print("=" * 60)

# Check if table exists
cursor.execute("""
    SELECT EXISTS (
        SELECT FROM information_schema.tables 
        WHERE table_name = 'party_entries'
    )
""")
table_exists = cursor.fetchone()[0]

if not table_exists:
    print("❌ party_entries table does NOT exist!")
else:
    print("✅ party_entries table exists")
    
    # Count total parties
    cursor.execute("SELECT COUNT(*) FROM party_entries")
    total = cursor.fetchone()[0]
    print(f"Total parties: {total}")
    
    # Count unprocessed
    cursor.execute("SELECT COUNT(*) FROM party_entries WHERE is_processed = FALSE")
    unprocessed = cursor.fetchone()[0]
    print(f"Unprocessed: {unprocessed}")
    
    # Show first unprocessed party
    cursor.execute("""
        SELECT id, name, party_type, city
        FROM party_entries 
        WHERE is_processed = FALSE 
        ORDER BY id 
        LIMIT 1
    """)
    party = cursor.fetchone()
    
    if party:
        print(f"\nNext party to process:")
        print(f"  ID: {party[0]}")
        print(f"  Name: {party[1]}")
        print(f"  Type: {party[2]}")
        print(f"  City: {party[3]}")
    else:
        print("\n❌ No unprocessed parties!")
        print("Run: python party_data_setup.py")

cursor.close()
conn.close()
