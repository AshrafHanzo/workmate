"""Test automation directly on your PC"""
import requests
import time
import psycopg2
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

SERVER_URL = "https://workmate.ai.workboosterai.com"

DB_CONFIG = {
    'host': '103.14.123.44',
    'port': 5432,
    'database': 'mydb',
    'user': 'sql_developer',
    'password': 'Dev@123'
}

print("=" * 50)
print("STEP 1: Login to server")
print("=" * 50)
r = requests.post(f"{SERVER_URL}/auth/test-token", json={
    "user_id": 1,
    "username": "Rahul Sharma"
})
if r.status_code == 200:
    print("✅ Login successful")
    token = r.json()["access_token"]
else:
    print(f"❌ Login failed: {r.text}")
    exit()

print("\n" + "=" * 50)
print("STEP 2: Check tasks")
print("=" * 50)
headers = {"Authorization": f"Bearer {token}"}
tasks = requests.get(f"{SERVER_URL}/api/my-tasks", headers=headers).json().get("tasks", [])
print(f"Found {len(tasks)} tasks")
for t in tasks:
    print(f"  - {t['task_name']}: action={t.get('action_type')}, auto_status={t.get('automation_status')}")

# Filter for pending automation
pending = [t for t in tasks if t.get("action_type") == "accept" and t.get("automation_status") == "pending"]
print(f"\nPending automation tasks: {len(pending)}")

if not pending:
    print("\n⚠️ No tasks with action_type='accept' AND automation_status='pending'")
    print("The agent only runs automation when BOTH conditions are met.")
    print("\nTo fix, click Accept on a task in the extension.")
    exit()

task = pending[0]
print(f"\nWill run automation for: {task['task_name']}")

print("\n" + "=" * 50)
print("STEP 3: Get party data")
print("=" * 50)
conn = psycopg2.connect(**DB_CONFIG)
cursor = conn.cursor()
cursor.execute("""
    SELECT id, party_type, name, address, city, gstin 
    FROM party_entries WHERE is_processed = FALSE LIMIT 1
""")
party = cursor.fetchone()
if party:
    print(f"✅ Found party: {party[2]}")
else:
    print("❌ No unprocessed party data!")
    print("Run: python party_data_setup.py to create test data")
    cursor.close()
    conn.close()
    exit()

print("\n" + "=" * 50)
print("STEP 4: Get login credentials")
print("=" * 50)
cursor.execute("SELECT url, username, password FROM automation_data WHERE entry_name = 'KSS Roadways Login'")
login_data = cursor.fetchone()
if login_data:
    print(f"✅ Login URL: {login_data[0]}")
else:
    print("❌ No login data in automation_data table!")
    cursor.close()
    conn.close()
    exit()

print("\n" + "=" * 50)
print("STEP 5: Start Chrome browser")
print("=" * 50)
try:
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service)
    print("✅ Chrome started successfully")
    
    print("\nOpening login URL...")
    driver.get(login_data[0])
    time.sleep(3)
    
    print("Filling login form...")
    driver.find_element(By.ID, "txtUserName").send_keys(login_data[1])
    driver.find_element(By.ID, "txtPassword").send_keys(login_data[2])
    driver.find_element(By.ID, "btnLogin").click()
    print("✅ Login submitted")
    
    time.sleep(5)
    print("\n✅ Automation test completed!")
    print("Browser will close in 10 seconds...")
    time.sleep(10)
    driver.quit()
    
except Exception as e:
    print(f"❌ Chrome error: {e}")

cursor.close()
conn.close()
