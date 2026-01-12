"""
Setup Department Users in user_Workpilot table
Creates 4 employees per department (Finance, HR, IT)
"""
import psycopg2

DB_CONFIG = {
    'host': '103.14.123.44',
    'port': 5432,
    'database': 'mydb',
    'user': 'sql_developer',
    'password': 'Dev@123'
}

# Users: (user_id, user_name, Department)
USERS = [
    # Finance (IDs 101-104)
    (101, 'fin_john', 'Finance'),
    (102, 'fin_sarah', 'Finance'),
    (103, 'fin_mike', 'Finance'),
    (104, 'fin_emma', 'Finance'),
    # HR (IDs 201-204)
    (201, 'hr_alex', 'HR'),
    (202, 'hr_lisa', 'HR'),
    (203, 'hr_david', 'HR'),
    (204, 'hr_anna', 'HR'),
    # IT (IDs 301-304)
    (301, 'it_james', 'IT'),
    (302, 'it_kate', 'IT'),
    (303, 'it_ryan', 'IT'),
    (304, 'it_megan', 'IT'),
]

def setup():
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()
    
    # Get department IDs
    print("Getting departments...")
    cursor.execute("SELECT dept_id, dept_name FROM departments")
    dept_map = {row[1]: row[0] for row in cursor.fetchall()}
    print(f"  Found: {dept_map}")
    
    # Create missing departments
    for dept in ['Finance', 'HR', 'IT']:
        if dept not in dept_map:
            cursor.execute("INSERT INTO departments (dept_name) VALUES (%s) RETURNING dept_id", (dept,))
            dept_id = cursor.fetchone()[0]
            dept_map[dept] = dept_id
            print(f"  Created: {dept} (dept_id={dept_id})")
    conn.commit()
    
    # Delete existing test users (IDs 100-399)
    cursor.execute("DELETE FROM user_Workpilot WHERE user_id >= 100 AND user_id < 400")
    print("Cleared old test users from user_Workpilot.")
    
    # Insert users into user_Workpilot table
    print("\nCreating users in user_Workpilot...")
    for uid, username, dept in USERS:
        dept_id = dept_map.get(dept)
        cursor.execute(
            "INSERT INTO user_Workpilot (user_id, user_name, dept_id, is_active) VALUES (%s, %s, %s, TRUE)",
            (uid, username, dept_id)
        )
        print(f"  ✓ ID: {uid:3d} | Username: {username:12s} | {dept}")
    
    conn.commit()
    cursor.close()
    conn.close()
    
    print("\n" + "="*60)
    print("CHROME EXTENSION LOGIN CREDENTIALS")
    print("="*60)
    print("Use User ID + Username to login")
    print("-"*60)
    print(f"{'USER ID':<10} {'USERNAME':<15} {'DEPT'}")
    print("-"*60)
    for uid, username, dept in USERS:
        print(f"{uid:<10} {username:<15} {dept}")
    print("="*60)

if __name__ == "__main__":
    setup()
