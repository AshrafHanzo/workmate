"""Check table structure - full"""
import psycopg2

conn = psycopg2.connect(host='103.14.123.44', port=5432, database='mydb', user='sql_developer', password='Dev@123')
cursor = conn.cursor()

# Check table columns
cursor.execute("""
    SELECT column_name, data_type 
    FROM information_schema.columns 
    WHERE table_name = 'automation_logs'
    ORDER BY ordinal_position
""")
columns = cursor.fetchall()
print(f'Total columns: {len(columns)}')
for i, row in enumerate(columns):
    print(f'  {i}: {row[0]} ({row[1]})')

cursor.close()
conn.close()
