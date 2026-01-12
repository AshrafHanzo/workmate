"""
Update party entries with bank details
"""
import psycopg2

DB_CONFIG = {
    'host': '103.14.123.44',
    'port': 5432,
    'database': 'mydb',
    'user': 'sql_developer',
    'password': 'Dev@123'
}

# Bank details to add to parties
bank_details = {
    # For parties without bank details
    'Krishna Logistics': {
        'bank_name': 'HDFC BANK',
        'branch_name': 'ANDHERI WEST',
        'bank_account': '50100123456789',
        'beneficiary_name': 'KRISHNA LOGISTICS PVT LTD',
        'ifsc_code': 'HDFC0001234',
        'bank_mobile': '9876543210',
        'bank_email': 'accounts@krishnalogistics.com',
        'cheque_image_filename': 'Bank_Details.jpeg'
    },
    'Shree Ram': {
        'bank_name': 'ICICI BANK',
        'branch_name': 'CG ROAD',
        'bank_account': '098765432109876',
        'beneficiary_name': 'SHREE RAM INDUSTRIES',
        'ifsc_code': 'ICIC0002345',
        'bank_mobile': '9988776655',
        'bank_email': 'finance@shreeram.in',
        'cheque_image_filename': 'Bank_Details.jpeg'
    },
    'Metro Trading': {
        'bank_name': 'STATE BANK OF INDIA',
        'branch_name': 'CONNAUGHT PLACE',
        'bank_account': '55667788990011',
        'beneficiary_name': 'METRO TRADING CO',
        'ifsc_code': 'SBIN0003456',
        'bank_mobile': '9123456789',
        'bank_email': 'payments@metrotrading.com',
        'cheque_image_filename': 'Bank_Details.jpeg'
    },
    'Fast Track': {
        'bank_name': 'AXIS BANK',
        'branch_name': 'MI ROAD JAIPUR',
        'bank_account': '11223344556677',
        'beneficiary_name': 'FAST TRACK MOVERS',
        'ifsc_code': 'UTIB0004567',
        'bank_mobile': '9456123789',
        'bank_email': 'billing@fasttrack.co.in',
        'cheque_image_filename': 'Bank_Details.jpeg'
    }
}

conn = psycopg2.connect(**DB_CONFIG)
cur = conn.cursor()

# Update parties with bank details
for name_part, details in bank_details.items():
    cur.execute("""
        UPDATE party_entries 
        SET bank_name = %s, branch_name = %s, bank_account = %s, 
            beneficiary_name = %s, ifsc_code = %s, bank_mobile = %s, 
            bank_email = %s, cheque_image_filename = %s
        WHERE name LIKE %s AND (bank_name IS NULL OR bank_name = '')
    """, (
        details['bank_name'], details['branch_name'], details['bank_account'],
        details['beneficiary_name'], details['ifsc_code'], details['bank_mobile'],
        details['bank_email'], details['cheque_image_filename'],
        f'%{name_part}%'
    ))
    if cur.rowcount > 0:
        print(f"Updated bank details for: {name_part} ({cur.rowcount} row(s))")

conn.commit()

# Also reset party entries to unprocessed for testing
cur.execute("UPDATE party_entries SET is_processed = FALSE")
print(f"\nReset {cur.rowcount} party entries to unprocessed")

# Show updated data
cur.execute("""
    SELECT id, name, bank_name, bank_account, ifsc_code 
    FROM party_entries WHERE is_processed = FALSE ORDER BY id LIMIT 5
""")
rows = cur.fetchall()
print("\nParty entries ready for automation:")
for r in rows:
    name = r[1][:30] if r[1] else "N/A"
    print(f"  ID {r[0]}: {name} | Bank: {r[2]} | IFSC: {r[4]}")

cur.close()
conn.close()
print("\nDone!")
