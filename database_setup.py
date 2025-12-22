"""
Database Setup Script for Selenium Automation
This script creates the necessary tables in PostgreSQL to store automation data
"""

import psycopg2
from psycopg2 import sql


def create_database_and_tables():
    """
    Creates the automation_data table in the mydb database
    """
    # Database connection parameters
    DB_CONFIG = {
        'host': '103.14.123.44',
        'port': 5432,
        'database': 'mydb',
        'user': 'sql_developer',
        'password': 'Dev@123'
    }
    
    try:
        # Connect to PostgreSQL
        print("Connecting to PostgreSQL database...")
        conn = psycopg2.connect(**DB_CONFIG)
        conn.autocommit = True
        cursor = conn.cursor()
        
        # Create the automation_entries table
        print("Creating automation_entries table...")
        create_table_query = """
        CREATE TABLE IF NOT EXISTS automation_entries (
            id SERIAL PRIMARY KEY,
            entry_name VARCHAR(100) NOT NULL,
            website_url VARCHAR(500) NOT NULL,
            username VARCHAR(255),
            password VARCHAR(255),
            xpath_username VARCHAR(500),
            xpath_password VARCHAR(500),
            xpath_submit VARCHAR(500),
            additional_data JSONB,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        cursor.execute(create_table_query)
        print("✅ Table 'automation_entries' created successfully!")
        
        # Insert KSS Roadways data
        print("Inserting KSS Roadways login data...")
        
        # Prepare the additional data as a proper Python dict
        additional_data = {
            "masters_xpath": "/html/body/div[1]/div[9]/div/section/div/a[1]",
            "general_master_xpath": '//*[@id="side-menu"]/li[3]/a',
            "vehicle_xpath": '//*[@id="side-menu"]/li[3]/ul/li/a'
        }
        
        import json
        
        insert_query = """
        INSERT INTO automation_entries (
            entry_name, 
            website_url, 
            username, 
            password, 
            xpath_username, 
            xpath_password, 
            xpath_submit,
            additional_data
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb)
        ON CONFLICT DO NOTHING;
        """
        
        cursor.execute(insert_query, (
            'KSS Roadways Login',
            'https://kssroadwaystest.lozics.com/',
            'ashraf.ali@workboosterai.com',
            'Welcome@123',
            '//*[@id="UserName"]',
            '//*[@id="Password"]',
            '//*[@id="btnSubmit"]',
            json.dumps(additional_data)
        ))
        print("✅ KSS Roadways data inserted successfully!")
        
        # Close connection
        cursor.close()
        conn.close()
        print("\n✅ Database setup complete!")
        print("You can now view the table in pgAdmin under: mydb → Schemas → public → Tables → automation_entries")
        
    except psycopg2.Error as e:
        print(f"❌ Database error: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    print("="*60)
    print("KSS Roadways Automation - Database Setup")
    print("="*60)
    print("\n⚠️  IMPORTANT: Before running this script, update the DB_CONFIG")
    print("   with your actual PostgreSQL password!\n")
    create_database_and_tables()
