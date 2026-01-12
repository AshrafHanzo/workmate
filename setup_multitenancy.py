"""
Multi-Tenancy Database Setup Script
Creates companies table, super_admins table, and modifies existing tables for multi-tenant support
"""

import psycopg2
from psycopg2.extras import RealDictCursor
import hashlib

# Database connection
DB_CONFIG = {
    'host': '103.14.123.44',
    'port': 5432,
    'database': 'mydb',
    'user': 'sql_developer',
    'password': 'Dev@123'
}

def hash_password(password: str) -> str:
    """Simple SHA256 hash for passwords"""
    return hashlib.sha256(password.encode()).hexdigest()


def setup_multitenancy():
    """Setup multi-tenancy tables and initial data"""
    
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()
    
    print("=" * 60)
    print("Multi-Tenancy Database Setup")
    print("=" * 60)
    
    # 1. Create companies table
    print("\n[1] Creating companies table...")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS companies (
            company_id SERIAL PRIMARY KEY,
            company_name VARCHAR(100) NOT NULL UNIQUE,
            company_code VARCHAR(20) NOT NULL UNIQUE,
            company_email VARCHAR(100),
            is_active BOOLEAN DEFAULT TRUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    print("    ✅ companies table created")
    
    # 2. Create super_admins table
    print("\n[2] Creating super_admins table...")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS super_admins (
            admin_id SERIAL PRIMARY KEY,
            username VARCHAR(50) NOT NULL UNIQUE,
            email VARCHAR(100) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            is_active BOOLEAN DEFAULT TRUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    print("    ✅ super_admins table created")
    
    # 3. Modify user_Workpilot table - add new columns if they don't exist
    print("\n[3] Modifying user_Workpilot table...")
    
    # Check and add company_id column
    cursor.execute("""
        SELECT column_name FROM information_schema.columns 
        WHERE table_name = 'user_workpilot' AND column_name = 'company_id'
    """)
    if not cursor.fetchone():
        cursor.execute("ALTER TABLE user_Workpilot ADD COLUMN company_id INTEGER")
        print("    ✅ Added company_id column")
    else:
        print("    ⏭️  company_id column already exists")
    
    # Check and add password_hash column
    cursor.execute("""
        SELECT column_name FROM information_schema.columns 
        WHERE table_name = 'user_workpilot' AND column_name = 'password_hash'
    """)
    if not cursor.fetchone():
        cursor.execute("ALTER TABLE user_Workpilot ADD COLUMN password_hash VARCHAR(255)")
        print("    ✅ Added password_hash column")
    else:
        print("    ⏭️  password_hash column already exists")
    
    # Check and add role column
    cursor.execute("""
        SELECT column_name FROM information_schema.columns 
        WHERE table_name = 'user_workpilot' AND column_name = 'role'
    """)
    if not cursor.fetchone():
        cursor.execute("ALTER TABLE user_Workpilot ADD COLUMN role VARCHAR(20) DEFAULT 'user'")
        print("    ✅ Added role column")
    else:
        print("    ⏭️  role column already exists")
    
    conn.commit()
    
    # 4. Modify departments table - add company_id
    print("\n[4] Modifying departments table...")
    cursor.execute("""
        SELECT column_name FROM information_schema.columns 
        WHERE table_name = 'departments' AND column_name = 'company_id'
    """)
    if not cursor.fetchone():
        cursor.execute("ALTER TABLE departments ADD COLUMN company_id INTEGER")
        print("    ✅ Added company_id column to departments")
    else:
        print("    ⏭️  company_id column already exists in departments")
    conn.commit()
    
    # 5. Modify tasks table - add company_id
    print("\n[5] Modifying tasks table...")
    cursor.execute("""
        SELECT column_name FROM information_schema.columns 
        WHERE table_name = 'tasks' AND column_name = 'company_id'
    """)
    if not cursor.fetchone():
        cursor.execute("ALTER TABLE tasks ADD COLUMN company_id INTEGER")
        print("    ✅ Added company_id column to tasks")
    else:
        print("    ⏭️  company_id column already exists in tasks")
    conn.commit()
    
    # 6. Insert Super Admin
    print("\n[6] Creating Super Admin account...")
    super_admin_email = "ashrafdamzz12@gmail.com"
    super_admin_password = "ashraff@123"
    super_admin_hash = hash_password(super_admin_password)
    
    cursor.execute("SELECT admin_id FROM super_admins WHERE email = %s", (super_admin_email,))
    if not cursor.fetchone():
        cursor.execute("""
            INSERT INTO super_admins (username, email, password_hash)
            VALUES (%s, %s, %s)
        """, ("superadmin", super_admin_email, super_admin_hash))
        print(f"    ✅ Super Admin created: {super_admin_email}")
    else:
        print(f"    ⏭️  Super Admin already exists: {super_admin_email}")
    conn.commit()
    
    # 7. Create KSS Roadways company
    print("\n[7] Creating KSS Roadways company...")
    cursor.execute("SELECT company_id FROM companies WHERE company_code = 'KSS'")
    kss_company = cursor.fetchone()
    
    if not kss_company:
        cursor.execute("""
            INSERT INTO companies (company_name, company_code, company_email)
            VALUES (%s, %s, %s)
            RETURNING company_id
        """, ("KSS Roadways", "KSS", "kssroadways@gmail.com"))
        kss_company_id = cursor.fetchone()[0]
        print(f"    ✅ KSS Roadways company created (ID: {kss_company_id})")
    else:
        kss_company_id = kss_company[0]
        print(f"    ⏭️  KSS Roadways already exists (ID: {kss_company_id})")
    conn.commit()
    
    # 8. Create KSS Admin user
    print("\n[8] Creating KSS Roadways Admin user...")
    kss_admin_email = "kssroadways@gmail.com"
    kss_admin_password = "kssroadways@123"
    kss_admin_hash = hash_password(kss_admin_password)
    
    cursor.execute("SELECT user_id FROM user_Workpilot WHERE email = %s", (kss_admin_email,))
    if not cursor.fetchone():
        cursor.execute("""
            INSERT INTO user_Workpilot (user_name, email, password_hash, role, company_id, is_active)
            VALUES (%s, %s, %s, %s, %s, TRUE)
        """, ("KSS Admin", kss_admin_email, kss_admin_hash, "admin", kss_company_id))
        print(f"    ✅ KSS Admin created: {kss_admin_email}")
    else:
        # Update existing user with password and company_id
        cursor.execute("""
            UPDATE user_Workpilot 
            SET password_hash = %s, role = %s, company_id = %s 
            WHERE email = %s
        """, (kss_admin_hash, "admin", kss_company_id, kss_admin_email))
        print(f"    ⏭️  KSS Admin updated: {kss_admin_email}")
    conn.commit()
    
    # 9. Update existing data to belong to KSS Roadways
    print("\n[9] Migrating existing data to KSS Roadways...")
    
    # Update departments without company_id
    cursor.execute("""
        UPDATE departments SET company_id = %s WHERE company_id IS NULL
    """, (kss_company_id,))
    dept_count = cursor.rowcount
    print(f"    ✅ Updated {dept_count} departments")
    
    # Update users without company_id
    cursor.execute("""
        UPDATE user_Workpilot SET company_id = %s WHERE company_id IS NULL
    """, (kss_company_id,))
    user_count = cursor.rowcount
    print(f"    ✅ Updated {user_count} users")
    
    # Update tasks without company_id
    cursor.execute("""
        UPDATE tasks SET company_id = %s WHERE company_id IS NULL
    """, (kss_company_id,))
    task_count = cursor.rowcount
    print(f"    ✅ Updated {task_count} tasks")
    
    conn.commit()
    
    # Summary
    print("\n" + "=" * 60)
    print("SETUP COMPLETE!")
    print("=" * 60)
    print("\n📋 Summary:")
    print(f"   • Super Admin: ashrafdamzz12@gmail.com")
    print(f"   • KSS Roadways Admin: kssroadways@gmail.com")
    print(f"   • Migrated: {dept_count} depts, {user_count} users, {task_count} tasks")
    print("\n🔐 Login URLs:")
    print("   • Super Admin: http://localhost:5173/adminmanage")
    print("   • Company Login: http://localhost:5173/login")
    
    cursor.close()
    conn.close()

if __name__ == "__main__":
    setup_multitenancy()
