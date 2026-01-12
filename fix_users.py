"""Check and fix user accounts"""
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
print("CURRENT USERS")
print("=" * 60)

cursor.execute("""
    SELECT user_id, user_name, email, dept_id, is_active 
    FROM user_Workpilot 
    ORDER BY user_id
""")

users = cursor.fetchall()
print(f"\nFound {len(users)} users:\n")
for user in users:
    status = "✅ ACTIVE" if user[4] else "❌ INACTIVE"
    print(f"User ID: {user[0]} | Name: {user[1]} | Email: {user[2]} | Dept: {user[3]} | {status}")

print("\n" + "=" * 60)
print("FIXING/CREATING USERS")
print("=" * 60)

# Update/create 3 working users
users_to_create = [
    (1, 'Rahul Sharma', 'rahul@workboosterai.com', 3, True),
    (2, 'Priya Patel', 'priya@workboosterai.com', 2, True),
    (3, 'Anjali Reddy', 'anjali@workboosterai.com', 1, True)
]

for user_id, name, email, dept, active in users_to_create:
    cursor.execute("""
        INSERT INTO user_Workpilot (user_id, user_name, email, dept_id, is_active)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (user_id) 
        DO UPDATE SET 
            user_name = EXCLUDED.user_name,
            email = EXCLUDED.email,
            dept_id = EXCLUDED.dept_id,
            is_active = EXCLUDED.is_active
    """, (user_id, name, email, dept, active))
    print(f"✅ User ID {user_id}: {name}")

conn.commit()

print("\n" + "=" * 60)
print("UPDATED USERS")
print("=" * 60)

cursor.execute("""
    SELECT user_id, user_name, email, dept_id, is_active 
    FROM user_Workpilot 
    WHERE user_id IN (1, 2, 3)
    ORDER BY user_id
""")

users = cursor.fetchall()
print(f"\n3 Working Login IDs:\n")
for user in users:
    print(f"✅ User ID: {user[0]}")
    print(f"   Username: {user[1]}")
    print(f"   Email: {user[2]}")
    print(f"   Dept ID: {user[3]}")
    print(f"   Active: {'YES' if user[4] else 'NO'}")
    print("-" * 40)

cursor.close()
conn.close()

print("\n✅ All 3 users are now active and working!")
