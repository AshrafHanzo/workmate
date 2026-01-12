"""Check DB Schema"""
import psycopg2

conn = psycopg2.connect(
    host='103.14.123.44', port=5432, database='mydb',
    user='sql_developer', password='Dev@123'
)
cur = conn.cursor()

print("=== DEPARTMENTS TABLE ===")
cur.execute("SELECT column_name, data_type FROM information_schema.columns WHERE table_name = 'departments'")
for r in cur.fetchall():
    print(r)

print("\n=== USERS TABLE ===")
cur.execute("SELECT column_name, data_type FROM information_schema.columns WHERE table_name = 'users'")
for r in cur.fetchall():
    print(r)

print("\n=== EXISTING DEPARTMENTS ===")
cur.execute("SELECT * FROM departments")
for r in cur.fetchall():
    print(r)

print("\n=== EXISTING USERS ===")
cur.execute("SELECT id, username, name, department_id FROM users LIMIT 10")
for r in cur.fetchall():
    print(r)

cur.close()
conn.close()
