import psycopg2

# Database connection parameters
DB_CONFIG = {
    'host': '103.14.123.44',
    'port': 5432,
    'database': 'mydb',
    'user': 'sql_developer',
    'password': 'Dev@123'
}

conn = psycopg2.connect(**DB_CONFIG)
cur = conn.cursor()

# Get all tables
cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='public'")
tables = cur.fetchall()
print("All tables:", [t[0] for t in tables])

# Check user_Workpilot table structure
cur.execute("""
    SELECT column_name, data_type 
    FROM information_schema.columns 
    WHERE table_name = 'user_workpilot' OR table_name = 'user_Workpilot'
    ORDER BY ordinal_position
""")
print("\nuser_Workpilot columns:", cur.fetchall())

# Check if there's a companies table
cur.execute("""
    SELECT column_name, data_type 
    FROM information_schema.columns 
    WHERE table_name = 'companies'
""")
companies_cols = cur.fetchall()
print("\ncompanies table columns:", companies_cols if companies_cols else "Table does not exist")

cur.close()
conn.close()
