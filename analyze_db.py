import psycopg2
from psycopg2.extras import RealDictCursor

DB_CONFIG = {
    'host': '103.14.123.44',
    'port': 5432,
    'database': 'mydb',
    'user': 'sql_developer',
    'password': 'Dev@123'
}

conn = psycopg2.connect(**DB_CONFIG)
cur = conn.cursor()

# Get all tables
print("=" * 60)
print("DATABASE SCHEMA ANALYSIS")
print("=" * 60)

cur.execute("""
    SELECT table_name 
    FROM information_schema.tables 
    WHERE table_schema = 'public'
    ORDER BY table_name
""")
tables = [t[0] for t in cur.fetchall()]
print(f"\n📋 TABLES ({len(tables)}):")
for t in tables:
    print(f"   - {t}")

# Get details for each table
for table in tables:
    print(f"\n{'='*60}")
    print(f"📁 TABLE: {table}")
    print("-" * 60)
    
    # Get columns
    cur.execute(f"""
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns 
        WHERE table_name = '{table}'
        ORDER BY ordinal_position
    """)
    columns = cur.fetchall()
    
    print("Columns:")
    for col in columns:
        nullable = "NULL" if col[2] == 'YES' else "NOT NULL"
        default = f" DEFAULT {col[3]}" if col[3] else ""
        print(f"   {col[0]:30} {col[1]:25} {nullable}{default}")
    
    # Get row count
    try:
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        count = cur.fetchone()[0]
        print(f"\n   Row count: {count}")
    except:
        print(f"\n   Row count: (error reading)")

cur.close()
conn.close()
print("\n" + "=" * 60)
print("ANALYSIS COMPLETE")
print("=" * 60)
