"""
Vehicle Data Setup Script - Extended Version
Creates a table for vehicle form data with all required fields and inserts sample records
"""

import psycopg2
import json

# Database connection parameters
DB_CONFIG = {
    'host': '103.14.123.44',
    'port': 5432,
    'database': 'mydb',
    'user': 'sql_developer',
    'password': 'Dev@123'
}


def setup_vehicle_table():
    """
    Creates vehicle_entries table with extended fields and inserts sample data
    """
    try:
        print("Connecting to PostgreSQL database...")
        conn = psycopg2.connect(**DB_CONFIG)
        conn.autocommit = True
        cursor = conn.cursor()
        
        # Drop existing table to recreate with new schema
        print("Dropping existing vehicle_entries table if exists...")
        cursor.execute("DROP TABLE IF EXISTS vehicle_entries CASCADE")
        
        # Create vehicle_entries table with all required fields
        print("Creating vehicle_entries table with extended schema...")
        create_table_query = """
        CREATE TABLE IF NOT EXISTS vehicle_entries (
            id SERIAL PRIMARY KEY,
            vehicle_no_1 VARCHAR(20) NOT NULL,
            vehicle_no_2 VARCHAR(30) NOT NULL,
            load_type VARCHAR(100),
            registration_date VARCHAR(20),
            mfg_year VARCHAR(10),
            month VARCHAR(20),
            vehicle_type VARCHAR(50),
            trolley_no VARCHAR(50),
            ownership VARCHAR(50),
            model VARCHAR(100),
            owner_name VARCHAR(200),
            rto_type VARCHAR(50),
            valid_upto VARCHAR(20),
            current_odm VARCHAR(50),
            service_type VARCHAR(50),
            wheels VARCHAR(10),
            is_processed BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        cursor.execute(create_table_query)
        print("✅ Table 'vehicle_entries' created successfully!")
        
        # Insert sample vehicle data with different values
        print("Inserting sample vehicle data...")
        
        # List of sample vehicles to insert
        vehicles = [
            {
                'vehicle_no_1': 'TN38',
                'vehicle_no_2': 'BZ9876',
                'load_type': 'BULKER 35MT',
                'registration_date': '15/06/2022',
                'mfg_year': '2021',
                'month': 'JUN',
                'vehicle_type': 'TRUCK',
                'trolley_no': 'TRL-101',
                'ownership': 'OWNED',
                'model': 'TATA 3518',
                'owner_name': 'KRISHNA TRANSPORT',
                'rto_type': 'COMMERCIAL',
                'valid_upto': '15/06/2032',
                'current_odm': '45000',
                'service_type': 'PAID',
                'wheels': '10'
            },
            {
                'vehicle_no_1': 'AP09',
                'vehicle_no_2': 'TX4521',
                'load_type': 'OPEN BODY 30MT',
                'registration_date': '20/03/2023',
                'mfg_year': '2022',
                'month': 'MAR',
                'vehicle_type': 'TIPPER',
                'trolley_no': 'TRL-202',
                'ownership': 'HIRED',
                'model': 'MAHINDRA BLAZO 49 BULK',
                'owner_name': 'SRINIVAS LOGISTICS PVT LTD',
                'rto_type': 'COMMERCIAL',
                'valid_upto': '20/03/2033',
                'current_odm': '28500',
                'service_type': 'WARRANTY',
                'wheels': '12'
            },
            {
                'vehicle_no_1': 'KA05',
                'vehicle_no_2': 'MN3344',
                'load_type': 'BULKER 25 MT',
                'registration_date': '10/11/2020',
                'mfg_year': '2019',
                'month': 'NOV',
                'vehicle_type': 'CONTAINER',
                'trolley_no': 'TRL-303',
                'ownership': 'ATTACHED',
                'model': 'ASHOK LEYLAND 3718',
                'owner_name': 'BHARATH CARRIERS',
                'rto_type': 'COMMERCIAL',
                'valid_upto': '10/11/2030',
                'current_odm': '125000',
                'service_type': 'UNDER AMC',
                'wheels': '14'
            }
        ]
        
        insert_query = """
        INSERT INTO vehicle_entries (
            vehicle_no_1, vehicle_no_2, load_type, registration_date, mfg_year,
            month, vehicle_type, trolley_no, ownership, model, owner_name,
            rto_type, valid_upto, current_odm, service_type, wheels
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        for vehicle in vehicles:
            cursor.execute(insert_query, (
                vehicle['vehicle_no_1'],
                vehicle['vehicle_no_2'],
                vehicle['load_type'],
                vehicle['registration_date'],
                vehicle['mfg_year'],
                vehicle['month'],
                vehicle['vehicle_type'],
                vehicle['trolley_no'],
                vehicle['ownership'],
                vehicle['model'],
                vehicle['owner_name'],
                vehicle['rto_type'],
                vehicle['valid_upto'],
                vehicle['current_odm'],
                vehicle['service_type'],
                vehicle['wheels']
            ))
        
        print(f"✅ Inserted {len(vehicles)} sample vehicle records!")
        
        # Verify the data
        cursor.execute("SELECT COUNT(*) FROM vehicle_entries")
        count = cursor.fetchone()[0]
        print(f"✅ Total records in vehicle_entries: {count}")
        
        # Display inserted records
        print("\n📋 Inserted Vehicle Records:")
        print("-" * 80)
        cursor.execute("SELECT id, vehicle_no_1, vehicle_no_2, load_type, vehicle_type, owner_name FROM vehicle_entries")
        for row in cursor.fetchall():
            print(f"  ID: {row[0]} | Vehicle: {row[1]}-{row[2]} | Load: {row[3]} | Type: {row[4]} | Owner: {row[5]}")
        
        cursor.close()
        conn.close()
        print("\n✅ Vehicle data setup complete!")
        
    except psycopg2.Error as e:
        print(f"❌ Database error: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    print("="*60)
    print("Vehicle Data Setup - Extended Version")
    print("="*60)
    setup_vehicle_table()
