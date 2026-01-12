"""
Script to add test data for automation testing
"""
import psycopg2

DB_CONFIG = {
    'host': '103.14.123.44',
    'port': 5432,
    'database': 'mydb',
    'user': 'sql_developer',
    'password': 'Dev@123'
}

def add_party_data():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    
    # Check existing columns
    cur.execute("""
        SELECT column_name FROM information_schema.columns 
        WHERE table_name = 'party_entries' ORDER BY ordinal_position
    """)
    columns = [r[0] for r in cur.fetchall()]
    print(f"Party_entries columns: {columns}")
    
    # Add party entries with only the essential columns
    parties = [
        {
            'party_type': 'Transporter',
            'name': 'Krishna Logistics Pvt Ltd',
            'address': '45 Industrial Area, Sector 5',
            'city': 'Mumbai',
            'pin': '400001',
            'state': 'Maharashtra',
            'country': 'India',
            'contact_person': 'Vijay Mehta',
            'mobile': '9876543210',
            'email': 'vijay@krishnalogistics.com',
            'same_as_permanent': True,
            'registration_type': 'Registered',
            'gstin': '27AABCK1234M1ZH',
            'pan': 'AABCK1234M',
            'name_as_per_pan': 'Krishna Logistics Pvt Ltd',
            'is_processed': False
        },
        {
            'party_type': 'Consignor',
            'name': 'Shree Ram Industries',
            'address': '78 GIDC Estate',
            'city': 'Ahmedabad',
            'pin': '380015',
            'state': 'Gujarat',
            'country': 'India',
            'contact_person': 'Dinesh Shah',
            'mobile': '9988776655',
            'email': 'dinesh@shreeram.in',
            'same_as_permanent': True,
            'registration_type': 'Registered',
            'gstin': '24AALCS5678N1ZK',
            'pan': 'AALCS5678N',
            'name_as_per_pan': 'Shree Ram Industries',
            'is_processed': False
        },
        {
            'party_type': 'Consignee',
            'name': 'Metro Trading Co',
            'address': '23 Market Complex',
            'city': 'Delhi',
            'pin': '110001',
            'state': 'Delhi',
            'country': 'India',
            'contact_person': 'Anil Gupta',
            'mobile': '9123456789',
            'email': 'anil@metrotrading.com',
            'same_as_permanent': False,
            'corr_address': '56 Warehouse Zone',
            'corr_pin': '110020',
            'corr_city': 'New Delhi',
            'corr_state': 'Delhi',
            'corr_country': 'India',
            'registration_type': 'Unregistered',
            'pan': 'BOPPM1234K',
            'name_as_per_pan': 'Metro Trading Co',
            'is_processed': False
        },
        {
            'party_type': 'Transporter',
            'name': 'Fast Track Movers',
            'address': '12 Transport Nagar',
            'city': 'Jaipur',
            'pin': '302001',
            'state': 'Rajasthan',
            'country': 'India',
            'contact_person': 'Rakesh Jain',
            'mobile': '9456123789',
            'email': 'rakesh@fasttrack.co.in',
            'same_as_permanent': True,
            'registration_type': 'Registered',
            'gstin': '08AADCF9012P1ZM',
            'pan': 'AADCF9012P',
            'name_as_per_pan': 'Fast Track Movers',
            'is_processed': False
        },
    ]
    
    for p in parties:
        cols = ', '.join(p.keys())
        placeholders = ', '.join(['%s'] * len(p))
        values = list(p.values())
        
        cur.execute(f"INSERT INTO party_entries ({cols}) VALUES ({placeholders})", values)
        print(f"Added party: {p['name']}")
    
    conn.commit()
    
    # Count totals
    cur.execute("SELECT COUNT(*) FROM party_entries WHERE is_processed = FALSE")
    print(f"\nTotal unprocessed parties: {cur.fetchone()[0]}")
    
    cur.close()
    conn.close()
    print("Done!")

if __name__ == "__main__":
    add_party_data()
