"""Check companies and users table structure"""
import psycopg2

conn = psycopg2.connect(
    host='103.14.123.44', port=5432, database='mydb',
    user='sql_developer', password='Dev@123'
)
cur = conn.cursor()

print("=== COMPANIES TABLE COLUMNS ===")
cur.execute("SELECT column_name, data_type FROM information_schema.columns WHERE table_name = 'companies'")
for r in cur.fetchall():
    print(r)

print("\n=== USERS TABLE COLUMNS ===")
cur.execute("SELECT column_name, data_type FROM information_schema.columns WHERE table_name = 'users'")
for r in cur.fetchall():
    print(r)

print("\n=== ALL COMPANIES ===")
cur.execute("SELECT * FROM companies")
for r in cur.fetchall():
    print(r)

print("\n=== SAMPLE USERS WITH COMPANY ===")
cur.execute("SELECT id, username, company_id FROM users WHERE company_id IS NOT NULL LIMIT 5")
for r in cur.fetchall():
    print(r)

cur.close()
conn.close()
