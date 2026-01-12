"""Check all users in the database"""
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
print("USERS IN DATABASE")
print("=" * 60)

cursor.execute("""
    SELECT user_id, user_name, email, dept_id, is_active 
    FROM user_Workpilot 
    ORDER BY user_id
""")

users = cursor.fetchall()

if not users:
    print("No users found!")
else:
    print(f"\nFound {len(users)} users:\n")
    for user in users:
        status = "✅ ACTIVE" if user[4] else "❌ INACTIVE"
        print(f"User ID: {user[0]}")
        print(f"  Name: {user[1]}")
        print(f"  Email: {user[2]}")
        print(f"  Dept ID: {user[3]}")
        print(f"  Status: {status}")
        print("-" * 40)

cursor.close()
conn.close()
