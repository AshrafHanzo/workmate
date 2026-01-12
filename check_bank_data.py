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

# Check which party entries have bank data
cur.execute("""
    SELECT id, name, bank_name, bank_account, ifsc_code, is_processed 
    FROM party_entries ORDER BY id
""")
rows = cur.fetchall()
print("All party entries:")
for r in rows:
    name = r[1][:35] if r[1] else "N/A"
    bank = r[2] if r[2] else "MISSING"
    print(f"  ID {r[0]}: {name} | Bank: {bank} | Processed: {r[5]}")

cur.close()
conn.close()
