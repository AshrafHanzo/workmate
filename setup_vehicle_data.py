"""Create vehicle_data table and add sample data"""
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

print("Creating vehicle_data table...")

# Create table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS vehicle_data (
        id SERIAL PRIMARY KEY,
        vehicle_number VARCHAR(20) NOT NULL,
        vehicle_type VARCHAR(50),
        owner_name VARCHAR(100),
        owner_mobile VARCHAR(15),
        owner_address VARCHAR(500),
        load_capacity VARCHAR(20),
        manufacturing_year INTEGER,
        registration_date DATE,
        insurance_expiry DATE,
        puc_expiry DATE,
        fitness_expiry DATE,
        is_processed BOOLEAN DEFAULT FALSE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
""")

print("Table created! Adding sample data...")

# Add sample vehicle data
cursor.execute("""
    INSERT INTO vehicle_data (vehicle_number, vehicle_type, owner_name, owner_mobile, 
        owner_address, load_capacity, manufacturing_year, registration_date,
        insurance_expiry, puc_expiry, fitness_expiry, is_processed)
    VALUES 
        ('TN09AB1234', 'Truck - 16 Wheeler', 'Suresh Transport', '9876543210', 
         '123 Main Road, Chennai', '30 Ton', 2021, '2021-06-15',
         '2026-06-15', '2025-12-31', '2026-03-31', FALSE),
        ('MH12CD5678', 'Container Truck', 'Rajan Logistics', '9988776655',
         '456 Industrial Area, Mumbai', '25 Ton', 2020, '2020-04-20',
         '2025-04-20', '2025-06-30', '2025-12-31', FALSE)
    ON CONFLICT DO NOTHING
""")

conn.commit()
print("Sample vehicle data added!")

# Show data
cursor.execute("SELECT * FROM vehicle_data")
vehicles = cursor.fetchall()
print(f"\nVehicles in database: {len(vehicles)}")
for v in vehicles:
    print(f"  - {v[1]}: {v[3]} (Type: {v[2]})")

cursor.close()
conn.close()
print("\nDone!")
