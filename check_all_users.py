"""Check what users actually exist"""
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

print("Checking all users in database...\n")

cursor.execute("""
    SELECT user_id, user_name, email, dept_id, is_active 
    FROM user_Workpilot 
    ORDER BY user_id
""")

users = cursor.fetchall()

if not users:
    print("NO USERS FOUND!")
else:
    print(f"Total users: {len(users)}\n")
    for user in users:
        print(f"ID: {user[0]} | Name: {user[1]} | Active: {user[4]}")

cursor.close()
conn.close()
