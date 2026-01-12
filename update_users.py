"""Update existing users 1, 2, 3 to ensure they work"""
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

print("Updating users 1, 2, 3...\n")

# Check if users exist
cursor.execute("SELECT user_id FROM user_Workpilot WHERE user_id IN (1, 2, 3) ORDER BY user_id")
existing = [row[0] for row in cursor.fetchall()]
print(f"Existing users: {existing}")

# Update or insert each user
users = [
    (1, 'Rahul Sharma', 'rahul@workboosterai.com', 3),
    (2, 'Priya Patel', 'priya@workboosterai.com', 2),
    (3, 'Anjali Reddy', 'anjali@workboosterai.com', 1)
]

for user_id, name, email, dept in users:
    if user_id in existing:
        # Update
        cursor.execute("""
            UPDATE user_Workpilot 
            SET user_name = %s, email = %s, dept_id = %s, is_active = TRUE
            WHERE user_id = %s
        """, (name, email, dept, user_id))
        print(f"✅ Updated User ID {user_id}: {name}")
    else:
        # Insert
        cursor.execute("""
            INSERT INTO user_Workpilot (user_id, user_name, email, dept_id, is_active)
            VALUES (%s, %s, %s, %s, TRUE)
        """, (user_id, name, email, dept))
        print(f"✅ Created User ID {user_id}: {name}")

conn.commit()

# Verify all 3 users
print("\n" + "=" * 60)
print("FINAL USER LIST (IDs 1, 2, 3)")
print("=" * 60 + "\n")

cursor.execute("""
    SELECT user_id, user_name, email, dept_id, is_active 
    FROM user_Workpilot 
    WHERE user_id IN (1, 2, 3)
    ORDER BY user_id
""")

users = cursor.fetchall()

if len(users) == 3:
    for user in users:
        print(f"✅ User ID: {user[0]}")
        print(f"   Username: {user[1]}")
        print(f"   Email: {user[2]}")
        print(f"   Dept ID: {user[3]}")
        print(f"   Active: {user[4]}")
        print()
    print("✅ All 3 users are ready!")
else:
    print(f"⚠️ Only {len(users)} users found!")

cursor.close()
conn.close()
