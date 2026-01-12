"""
Party Data Setup Script
Creates a table for party form data and inserts sample records
Includes TDS tab fields (PAN, Name as per PAN)
"""

import psycopg2
import os

# Database connection parameters
DB_CONFIG = {
    'host': '103.14.123.44',
    'port': 5432,
    'database': 'mydb',
    'user': 'sql_developer',
    'password': 'Dev@123'
}

# Project uploads folder
UPLOADS_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')


def setup_party_table():
    """
    Creates party_entries table and inserts sample data
    """
    try:
        print("Connecting to PostgreSQL database...")
        conn = psycopg2.connect(**DB_CONFIG)
        conn.autocommit = True
        cursor = conn.cursor()
        
        # Drop existing table to recreate with new schema
        print("Dropping existing party_entries table if exists...")
        cursor.execute("DROP TABLE IF EXISTS party_entries CASCADE")
        
        # Create party_entries table with all required fields including TDS
        print("Creating party_entries table with extended schema (including TDS)...")
        create_table_query = """
        CREATE TABLE IF NOT EXISTS party_entries (
            id SERIAL PRIMARY KEY,
            -- Contact tab fields
            party_type VARCHAR(50) NOT NULL,
            name VARCHAR(200) NOT NULL,
            address VARCHAR(500),
            city VARCHAR(100),
            pin VARCHAR(20),
            state VARCHAR(100),
            country VARCHAR(100),
            contact_person VARCHAR(200),
            mobile VARCHAR(20),
            email VARCHAR(200),
            -- Correspondence Address tab fields
            same_as_permanent BOOLEAN DEFAULT TRUE,
            corr_address VARCHAR(500),
            corr_pin VARCHAR(20),
            corr_city VARCHAR(100),
            corr_state VARCHAR(100),
            corr_country VARCHAR(100),
            -- GST tab fields
            registration_type VARCHAR(100),
            gstin VARCHAR(20),
            -- TDS tab fields
            pan VARCHAR(20),
            name_as_per_pan VARCHAR(200),
            tds_declaration BOOLEAN DEFAULT FALSE,
            tds_valid_upto VARCHAR(20),
            -- File references (stored in uploads folder, not in DB)
            pan_image_filename VARCHAR(200),
            tds_declaration_filename VARCHAR(200),
            -- General Detail tab fields
            payment_base VARCHAR(50),
            payment_terms INTEGER,
            -- Bank Detail tab fields
            bank_name VARCHAR(200),
            branch_name VARCHAR(200),
            bank_account VARCHAR(50),
            beneficiary_name VARCHAR(200),
            ifsc_code VARCHAR(20),
            bank_mobile VARCHAR(20),
            bank_email VARCHAR(100),
            cheque_image_filename VARCHAR(200),
            -- Processing status
            is_processed BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        cursor.execute(create_table_query)
        print("[OK] Table 'party_entries' created successfully!")
        
        # Insert sample party data - ALL TRANSPORTERS as requested
        print("Inserting sample party data (TRANSPORTER type)...")
        
        parties = [
            {
                'party_type': 'TRANSPORTER',
                'name': 'RAJAN LOGISTICS CHENNAI',
                'address': '45, Industrial Estate, Ambattur',
                'city': 'Chennai',
                'pin': '600053',
                'state': 'Tamil Nadu',
                'country': 'INDIA',
                'contact_person': 'Rajan Kumar',
                'mobile': '9876543210',
                'email': 'rajan.logistics@gmail.com',
                'same_as_permanent': True,
                'corr_address': '',
                'corr_pin': '',
                'corr_city': '',
                'corr_state': '',
                'corr_country': '',
                'registration_type': 'Registered- Regular',
                'gstin': '33ALRPP7372E2ZP',
                # TDS tab fields
                'pan': 'ALRPP7372E',
                'name_as_per_pan': 'RAJAN LOGISTICS PRIVATE LIMITED',
                'tds_declaration': True,
                'tds_valid_upto': '31/03/2026',
                'pan_image_filename': 'Pan_Card_Kailash.jpeg',
                'tds_declaration_filename': 'kss_tds_decleration.jpeg',
                # General Detail tab fields
                'payment_base': 'VEHICLE HIRE',
                'payment_terms': 7,
                # Bank Detail tab fields
                'bank_name': 'KOTAK MAHINDRA BANK',
                'branch_name': 'FORT MUMBAI',
                'bank_account': '50100254789612',
                'beneficiary_name': 'RAJAN LOGISTICS PRIVATE LIMITED',
                'ifsc_code': 'KKBK0000472',
                'bank_mobile': '9876543210',
                'bank_email': 'accounts@rajanlogistics.com',
                'cheque_image_filename': 'Bank_Details.jpeg'
            },
            {
                'party_type': 'TRANSPORTER',
                'name': 'VIJAY TRANSPORT BANGALORE',
                'address': '12, Peenya Industrial Area, Phase 2',
                'city': 'Bangalore',
                'pin': '560058',
                'state': 'Karnataka',
                'country': 'INDIA',
                'contact_person': 'Vijay Sharma',
                'mobile': '9988776655',
                'email': 'vijay.transport@outlook.com',
                'same_as_permanent': True,
                'corr_address': '',
                'corr_pin': '',
                'corr_city': '',
                'corr_state': '',
                'corr_country': '',
                'registration_type': 'Registered- Regular',
                'gstin': '29AABCV5678G1ZX',
                # TDS tab fields
                'pan': 'AABCV5678G',
                'name_as_per_pan': 'VIJAY TRANSPORT SERVICES',
                'tds_declaration': True,
                'tds_valid_upto': '31/03/2026',
                'pan_image_filename': 'Pan_Card_Kailash.jpeg',
                'tds_declaration_filename': 'kss_tds_decleration.jpeg',
                # General Detail tab fields
                'payment_base': 'MANIFEST',
                'payment_terms': 15,
                # Bank Detail tab fields
                'bank_name': 'ICICI BANK',
                'branch_name': 'PEENYA BRANCH',
                'bank_account': '012345678912',
                'beneficiary_name': 'VIJAY TRANSPORT SERVICES',
                'ifsc_code': 'ICIC0005678',
                'bank_mobile': '9988776655',
                'bank_email': 'vijay.accounts@outlook.com',
                'cheque_image_filename': 'Bank_Details.jpeg'
            },
            {
                'party_type': 'TRANSPORTER',
                'name': 'KRISHNA CARRIERS HYDERABAD',
                'address': '78, Begumpet Main Road',
                'city': 'Hyderabad',
                'pin': '500016',
                'state': 'TELANGANA',
                'country': 'INDIA',
                'contact_person': 'Krishna Reddy',
                'mobile': '9123456789',
                'email': 'krishna.carriers@yahoo.com',
                'same_as_permanent': True,
                'corr_address': '',
                'corr_pin': '',
                'corr_city': '',
                'corr_state': '',
                'corr_country': '',
                'registration_type': 'Registered- Regular',
                'gstin': '36AADCK9012H1ZY',
                # TDS tab fields
                'pan': 'AADCK9012H',
                'name_as_per_pan': 'KRISHNA CARRIERS PVT LTD',
                'tds_declaration': True,
                'tds_valid_upto': '31/03/2026',
                'pan_image_filename': 'Pan_Card_Kailash.jpeg',
                'tds_declaration_filename': 'kss_tds_decleration.jpeg',
                # General Detail tab fields
                'payment_base': 'BOTH',
                'payment_terms': 30,
                # Bank Detail tab fields
                'bank_name': 'STATE BANK OF INDIA',
                'branch_name': 'BEGUMPET BRANCH',
                'bank_account': '38912345678',
                'beneficiary_name': 'KRISHNA CARRIERS PVT LTD',
                'ifsc_code': 'SBIN0009012',
                'bank_mobile': '9123456789',
                'bank_email': 'krishna.finance@yahoo.com',
                'cheque_image_filename': 'Bank_Details.jpeg'
            }
        ]
        
        insert_query = """
        INSERT INTO party_entries (
            party_type, name, address, city, pin, state, country,
            contact_person, mobile, email,
            same_as_permanent, corr_address, corr_pin, corr_city, corr_state, corr_country,
            registration_type, gstin,
            pan, name_as_per_pan, tds_declaration, tds_valid_upto, pan_image_filename, tds_declaration_filename,
            payment_base, payment_terms,
            bank_name, branch_name, bank_account, beneficiary_name, ifsc_code, bank_mobile, bank_email, cheque_image_filename
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        for party in parties:
            cursor.execute(insert_query, (
                party['party_type'],
                party['name'],
                party['address'],
                party['city'],
                party['pin'],
                party['state'],
                party['country'],
                party['contact_person'],
                party['mobile'],
                party['email'],
                party['same_as_permanent'],
                party['corr_address'],
                party['corr_pin'],
                party['corr_city'],
                party['corr_state'],
                party['corr_country'],
                party['registration_type'],
                party['gstin'],
                party['pan'],
                party['name_as_per_pan'],
                party['tds_declaration'],
                party['tds_valid_upto'],
                party['pan_image_filename'],
                party['tds_declaration_filename'],
                party['payment_base'],
                party['payment_terms'],
                party['bank_name'],
                party['branch_name'],
                party['bank_account'],
                party['beneficiary_name'],
                party['ifsc_code'],
                party['bank_mobile'],
                party['bank_email'],
                party['cheque_image_filename']
            ))
        
        print(f"[OK] Inserted {len(parties)} TRANSPORTER party records!")
        
        # Verify the data
        cursor.execute("SELECT COUNT(*) FROM party_entries")
        count = cursor.fetchone()[0]
        print(f"[OK] Total records in party_entries: {count}")
        
        # Display inserted records
        print("\n[INFO] Inserted Party Records:")
        print("-" * 120)
        cursor.execute("""
            SELECT id, party_type, name, city, pan, name_as_per_pan, tds_declaration, pan_image_filename
            FROM party_entries
        """)
        for row in cursor.fetchall():
            tds_decl = "Yes" if row[6] else "No"
            print(f"  ID: {row[0]} | Type: {row[1]} | Name: {row[2]} | City: {row[3]}")
            print(f"       PAN: {row[4]} | Name as per PAN: {row[5]}")
            print(f"       TDS Declaration: {tds_decl} | PAN Image: {row[7]}")
        
        cursor.close()
        conn.close()
        
        # Create uploads folder if not exists
        os.makedirs(UPLOADS_FOLDER, exist_ok=True)
        print(f"\n[INFO] Uploads folder: {UPLOADS_FOLDER}")
        print("       Place PAN images and TDS declaration images in this folder.")
        
        # Create placeholder text files as image placeholders
        print("\nCreating placeholder files for images...")
        for party in parties:
            # Create placeholder for PAN image
            pan_placeholder = os.path.join(UPLOADS_FOLDER, party['pan_image_filename'])
            if not os.path.exists(pan_placeholder):
                # Create a simple placeholder (in real use, these would be actual images)
                with open(pan_placeholder.replace('.png', '.txt'), 'w') as f:
                    f.write(f"Placeholder for PAN image: {party['pan']}\n")
                    f.write(f"Party: {party['name']}\n")
                print(f"       Created placeholder: {party['pan_image_filename'].replace('.png', '.txt')}")
            
            # Create placeholder for TDS declaration
            tds_placeholder = os.path.join(UPLOADS_FOLDER, party['tds_declaration_filename'])
            if not os.path.exists(tds_placeholder):
                with open(tds_placeholder.replace('.png', '.txt'), 'w') as f:
                    f.write(f"Placeholder for TDS Declaration\n")
                    f.write(f"Party: {party['name']}\n")
                print(f"       Created placeholder: {party['tds_declaration_filename'].replace('.png', '.txt')}")
        
        print("\n[OK] Party data setup complete!")
        print("\n[IMPORTANT] Replace the placeholder .txt files with actual .png images in the uploads folder.")
        
    except psycopg2.Error as e:
        print(f"[ERROR] Database error: {e}")
    except Exception as e:
        print(f"[ERROR] Error: {e}")


if __name__ == "__main__":
    print("="*60)
    print("Party Data Setup - TRANSPORTER Demo with TDS")
    print("="*60)
    setup_party_table()
