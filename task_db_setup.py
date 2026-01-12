"""
Task Management System - Database Setup
Creates tables: departments, user_Workpilot, tasks, task_additional_docs
"""

import psycopg2
from psycopg2.extras import RealDictCursor

# Database connection parameters (same as other scripts)
DB_CONFIG = {
    'host': '103.14.123.44',
    'port': 5432,
    'database': 'mydb',
    'user': 'sql_developer',
    'password': 'Dev@123'
}

def create_tables():
    """Create all tables for Task Management System"""
    
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()
    
    print("=" * 60)
    print("Task Management System - Database Setup")
    print("=" * 60)
    
    # Drop existing tables (in correct order due to foreign keys)
    print("\nDropping existing tables if they exist...")
    cursor.execute("DROP TABLE IF EXISTS task_additional_docs CASCADE")
    cursor.execute("DROP TABLE IF EXISTS tasks CASCADE")
    cursor.execute("DROP TABLE IF EXISTS user_Workpilot CASCADE")
    cursor.execute("DROP TABLE IF EXISTS departments CASCADE")
    conn.commit()
    print("[OK] Existing tables dropped")
    
    # Create departments table
    print("\nCreating departments table...")
    cursor.execute("""
        CREATE TABLE departments (
            dept_id SERIAL PRIMARY KEY,
            dept_name VARCHAR(50) NOT NULL UNIQUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    print("[OK] departments table created")
    
    # Create user_Workpilot table with department foreign key
    print("Creating user_Workpilot table...")
    cursor.execute("""
        CREATE TABLE user_Workpilot (
            user_id SERIAL PRIMARY KEY,
            user_name VARCHAR(100) NOT NULL,
            email VARCHAR(100),
            dept_id INTEGER REFERENCES departments(dept_id),
            is_active BOOLEAN DEFAULT TRUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    print("[OK] user_Workpilot table created")
    
    # Create tasks table with all fields
    print("Creating tasks table...")
    cursor.execute("""
        CREATE TABLE tasks (
            task_id SERIAL PRIMARY KEY,
            task_name VARCHAR(255) NOT NULL,
            assigned_from_dept INTEGER REFERENCES departments(dept_id),
            assigned_from_user INTEGER REFERENCES user_Workpilot(user_id),
            assigned_date DATE DEFAULT CURRENT_DATE,
            completion_date DATE,
            allocated_to_dept INTEGER REFERENCES departments(dept_id),
            allocated_to_user INTEGER REFERENCES user_Workpilot(user_id),
            task_data JSONB,
            status VARCHAR(50) DEFAULT 'Pending',
            priority VARCHAR(20) DEFAULT 'Medium',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    print("[OK] tasks table created")
    
    # Create task_additional_docs table (child table for file references)
    print("Creating task_additional_docs table...")
    cursor.execute("""
        CREATE TABLE task_additional_docs (
            doc_id SERIAL PRIMARY KEY,
            task_id INTEGER REFERENCES tasks(task_id) ON DELETE CASCADE,
            doc_name VARCHAR(255) NOT NULL,
            doc_path VARCHAR(500) NOT NULL,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    print("[OK] task_additional_docs table created")
    
    # Insert sample departments
    print("\nInserting sample departments...")
    departments = ['IT', 'Finance', 'HR']
    for dept in departments:
        cursor.execute(
            "INSERT INTO departments (dept_name) VALUES (%s)",
            (dept,)
        )
    conn.commit()
    print(f"[OK] Inserted {len(departments)} departments: {', '.join(departments)}")
    
    # Insert sample users per department
    print("\nInserting sample users...")
    users_data = [
        # IT Department
        ('Rahul Sharma', 'rahul.sharma@company.com', 'IT'),
        ('Priya Patel', 'priya.patel@company.com', 'IT'),
        ('Amit Kumar', 'amit.kumar@company.com', 'IT'),
        # Finance Department
        ('Sneha Gupta', 'sneha.gupta@company.com', 'Finance'),
        ('Vikram Singh', 'vikram.singh@company.com', 'Finance'),
        ('Anjali Reddy', 'anjali.reddy@company.com', 'Finance'),
        # HR Department
        ('Deepika Nair', 'deepika.nair@company.com', 'HR'),
        ('Arjun Menon', 'arjun.menon@company.com', 'HR'),
        ('Kavitha Iyer', 'kavitha.iyer@company.com', 'HR'),
    ]
    
    for user_name, email, dept_name in users_data:
        cursor.execute("""
            INSERT INTO user_Workpilot (user_name, email, dept_id)
            SELECT %s, %s, dept_id FROM departments WHERE dept_name = %s
        """, (user_name, email, dept_name))
    conn.commit()
    print(f"[OK] Inserted {len(users_data)} users")
    
    # Display summary
    print("\n" + "=" * 60)
    print("DATABASE SETUP COMPLETE!")
    print("=" * 60)
    
    # Show departments with users
    cursor.execute("""
        SELECT d.dept_name, u.user_name, u.email
        FROM departments d
        LEFT JOIN user_Workpilot u ON d.dept_id = u.dept_id
        ORDER BY d.dept_name, u.user_name
    """)
    
    results = cursor.fetchall()
    current_dept = None
    for dept_name, user_name, email in results:
        if dept_name != current_dept:
            print(f"\n[{dept_name}]")
            current_dept = dept_name
        if user_name:
            print(f"  - {user_name} ({email})")
    
    cursor.close()
    conn.close()
    
    print("\n[OK] Setup complete! Ready for Task Management System.")

if __name__ == "__main__":
    create_tables()
