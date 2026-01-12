"""Debug script to check task status and reset automation"""
import requests

SERVER_URL = "https://workmate.ai.workboosterai.com"

# Login
r = requests.post(f"{SERVER_URL}/auth/test-token", json={
    "user_id": 1,
    "username": "Rahul Sharma"
})
data = r.json()
token = data["access_token"]
print(f"Logged in as: {data['username']}")

# Get tasks
headers = {"Authorization": f"Bearer {token}"}
tasks_resp = requests.get(f"{SERVER_URL}/api/my-tasks", headers=headers)
tasks = tasks_resp.json().get("tasks", [])

print(f"\nFound {len(tasks)} tasks:\n")
for t in tasks:
    print(f"  ID: {t['task_id']}")
    print(f"  Name: {t['task_name']}")
    print(f"  Status: {t['status']}")
    print(f"  Action Type: {t.get('action_type')}")
    print(f"  Automation Status: {t.get('automation_status')}")
    print("-" * 40)

# The agent polls for: action_type='accept' AND automation_status='pending'
# If automation_status is 'failed' or 'running', it won't pick up the task again
