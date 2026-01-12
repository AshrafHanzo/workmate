import psycopg2

conn = psycopg2.connect(
    host='103.14.123.44', 
    port=5432, 
    database='mydb', 
    user='sql_developer', 
    password='Dev@123'
)
cur = conn.cursor()

cur.execute("""
    SELECT table_name 
    FROM information_schema.tables 
    WHERE table_schema = 'public' 
    ORDER BY table_name
""")
tables = [t[0] for t in cur.fetchall()]

print("=" * 60)
print("DATABASE TABLES")
print("=" * 60)

for t in tables:
    print(f"\n=== {t} ===")
    cur.execute(f"""
        SELECT column_name, data_type 
        FROM information_schema.columns 
        WHERE table_name = %s 
        ORDER BY ordinal_position
    """, (t,))
    cols = cur.fetchall()
    for c in cols:
        print(f"  {c[0]}: {c[1]}")
    
    cur.execute(f"SELECT COUNT(*) FROM {t}")
    count = cur.fetchone()[0]
    print(f"  [Rows: {count}]")

cur.close()
conn.close()
