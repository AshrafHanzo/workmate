"""
Setup script to add action tracking columns to tasks table
"""
import psycopg2

DB_CONFIG = {
    'host': '103.14.123.44',
    'port': 5432,
    'database': 'mydb',
    'user': 'sql_developer',
    'password': 'Dev@123'
}

def setup_task_actions():
    """Add action tracking columns to tasks table"""
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()
    
    print("=" * 60)
    print("Task Actions - Database Setup")
    print("=" * 60)
    
    # Add action_type column
    print("\nAdding action_type column...")
    try:
        cursor.execute("""
            ALTER TABLE tasks ADD COLUMN IF NOT EXISTS 
            action_type VARCHAR(20) DEFAULT NULL
        """)
        conn.commit()
        print("[OK] action_type column added")
    except Exception as e:
        print(f"[INFO] action_type: {e}")
        conn.rollback()
    
    # Add reminder_time column
    print("Adding reminder_time column...")
    try:
        cursor.execute("""
            ALTER TABLE tasks ADD COLUMN IF NOT EXISTS 
            reminder_time TIMESTAMP DEFAULT NULL
        """)
        conn.commit()
        print("[OK] reminder_time column added")
    except Exception as e:
        print(f"[INFO] reminder_time: {e}")
        conn.rollback()
    
    # Add automation_status column
    print("Adding automation_status column...")
    try:
        cursor.execute("""
            ALTER TABLE tasks ADD COLUMN IF NOT EXISTS 
            automation_status VARCHAR(50) DEFAULT NULL
        """)
        conn.commit()
        print("[OK] automation_status column added")
    except Exception as e:
        print(f"[INFO] automation_status: {e}")
        conn.rollback()
    
    # Show updated table structure
    print("\n" + "=" * 60)
    print("Updated tasks table columns:")
    print("=" * 60)
    cursor.execute("""
        SELECT column_name, data_type 
        FROM information_schema.columns 
        WHERE table_name = 'tasks'
        ORDER BY ordinal_position
    """)
    for row in cursor.fetchall():
        print(f"  - {row[0]}: {row[1]}")
    
    cursor.close()
    conn.close()
    print("\n[OK] Task actions setup complete!")

if __name__ == "__main__":
    setup_task_actions()
