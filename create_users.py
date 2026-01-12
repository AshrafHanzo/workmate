"""Create 3 working user accounts with IDs 1, 2, 3"""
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

print("Creating/Updating users 1, 2, 3...\n")

# Delete existing users 1, 2, 3 if they exist
cursor.execute("DELETE FROM user_Workpilot WHERE user_id IN (1, 2, 3)")
print("Cleared users 1, 2, 3")

# Insert fresh users
users = [
    (1, 'Rahul Sharma', 'rahul@workboosterai.com', 3, True),
    (2, 'Priya Patel', 'priya@workboosterai.com', 2, True),
    (3, 'Anjali Reddy', 'anjali@workboosterai.com', 1, True)
]

for user_id, name, email, dept, active in users:
    cursor.execute("""
        INSERT INTO user_Workpilot (user_id, user_name, email, dept_id, is_active)
        VALUES (%s, %s, %s, %s, %s)
    """, (user_id, name, email, dept, active))
    print(f"✅ Created User ID {user_id}: {name}")

conn.commit()

# Verify
print("\nVerifying users:\n")
cursor.execute("""
    SELECT user_id, user_name, email, dept_id, is_active 
    FROM user_Workpilot 
    WHERE user_id IN (1, 2, 3)
    ORDER BY user_id
""")

users = cursor.fetchall()
for user in users:
    print(f"User ID: {user[0]}")
    print(f"  Username: {user[1]}")
    print(f"  Email: {user[2]}")
    print(f"  Dept: {user[3]}")
    print(f"  Active: {user[4]}")
    print()

cursor.close()
conn.close()

print("✅ Done! All 3 users ready.")
