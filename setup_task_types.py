"""
Setup script to create task_types table and populate with initial data
"""
import psycopg2
from psycopg2.extras import RealDictCursor

# Database connection parameters
DB_CONFIG = {
    'host': '103.14.123.44',
    'port': 5432,
    'database': 'mydb',
    'user': 'sql_developer',
    'password': 'Dev@123'
}

def setup_task_types():
    """Create task_types table and insert initial data"""
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()
    
    print("=" * 60)
    print("Task Types Setup")
    print("=" * 60)
    
    # Create task_types table
    print("\nCreating task_types table...")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS task_types (
            type_id SERIAL PRIMARY KEY,
            type_name VARCHAR(100) NOT NULL,
            category VARCHAR(50) NOT NULL,
            description VARCHAR(255),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(type_name, category)
        )
    """)
    conn.commit()
    print("[OK] task_types table created/verified")
    
    # Insert task types
    print("\nInserting task types...")
    task_types = [
        # General Master category
        ('Vehicle Creation', 'General Master', 'Create new vehicle entries'),
        ('Vehicle Update', 'General Master', 'Update existing vehicle details'),
        ('Driver Creation', 'General Master', 'Create new driver entries'),
        ('Route Setup', 'General Master', 'Setup new routes'),
        
        # Parties category
        ('Party-Transporter', 'Parties', 'Create/manage transporter parties'),
        ('Party-Consignor', 'Parties', 'Create/manage consignor parties'),
        ('Party-Consignee', 'Parties', 'Create/manage consignee parties'),
        ('Party-Broker', 'Parties', 'Create/manage broker parties'),
        
        # Other categories
        ('Data Entry', 'Operations', 'General data entry tasks'),
        ('Report Generation', 'Operations', 'Generate reports'),
    ]
    
    inserted_count = 0
    for type_name, category, description in task_types:
        try:
            cursor.execute("""
                INSERT INTO task_types (type_name, category, description)
                VALUES (%s, %s, %s)
                ON CONFLICT (type_name, category) DO NOTHING
            """, (type_name, category, description))
            if cursor.rowcount > 0:
                inserted_count += 1
        except Exception as e:
            print(f"  Warning: {e}")
    
    conn.commit()
    print(f"[OK] Inserted {inserted_count} new task types")
    
    # Display all task types
    print("\n" + "=" * 60)
    print("Available Task Types:")
    print("=" * 60)
    
    cursor.execute("""
        SELECT type_id, category, type_name, description 
        FROM task_types 
        ORDER BY category, type_name
    """)
    
    current_category = None
    for row in cursor.fetchall():
        type_id, category, type_name, description = row
        if category != current_category:
            print(f"\n[{category}]")
            current_category = category
        print(f"  {type_id}. {type_name}")
    
    cursor.close()
    conn.close()
    print("\n[OK] Task types setup complete!")

if __name__ == "__main__":
    setup_task_types()
