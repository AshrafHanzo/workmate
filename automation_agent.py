"""
Local Automation Agent for Task Management System
This script runs on each user's PC and executes automations locally.

HOW IT WORKS:
1. User logs into extension and clicks "Accept" on a task
2. This agent (running on user's PC) polls the server for accepted tasks
3. When it finds an accepted task, it runs the automation locally
4. Updates task status on server when done
"""

import requests
import time
import subprocess
import os
import sys

# ========== CONFIGURATION ==========
SERVER_URL = "https://workmate.ai.workboosterai.com"
POLL_INTERVAL = 10  # Check every 10 seconds

# Your login credentials (change these)
USER_ID = 1
USERNAME = "Rahul Sharma"

# Automation scripts directory
SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))

# ========== DO NOT EDIT BELOW ==========

def login():
    """Login and get JWT token"""
    print(f"🔐 Logging in as {USERNAME}...")
    response = requests.post(f"{SERVER_URL}/auth/test-token", json={
        "user_id": USER_ID,
        "username": USERNAME
    })
    
    if response.status_code == 200:
        token = response.json()["access_token"]
        print("✅ Login successful!")
        return token
    else:
        print(f"❌ Login failed: {response.text}")
        return None


def get_pending_automations(token):
    """Get tasks that are accepted and need automation"""
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{SERVER_URL}/api/my-tasks", headers=headers)
    
    if response.status_code == 200:
        tasks = response.json().get("tasks", [])
        # Filter tasks that are accepted and have pending automation
        pending = [t for t in tasks if t.get("action_type") == "accept" 
                   and t.get("automation_status") == "pending"]
        return pending
    return []


def run_automation(task, token):
    """Run the appropriate automation script"""
    task_id = task["task_id"]
    task_name = task["task_name"].lower()
    
    print(f"\n🚀 Running automation for: {task['task_name']}")
    
    # Determine which script to run
    script = None
    if "party" in task_name or "transporter" in task_name:
        script = "parties_automation.py"
    elif "vehicle" in task_name:
        script = "login_automation_db.py"
    
    if not script:
        print(f"⚠️ No automation script for task type: {task_name}")
        return False
    
    script_path = os.path.join(SCRIPTS_DIR, script)
    
    if not os.path.exists(script_path):
        print(f"❌ Script not found: {script_path}")
        return False
    
    # Update status to running
    headers = {"Authorization": f"Bearer {token}"}
    requests.post(f"{SERVER_URL}/api/tasks/{task_id}/run-automation", headers=headers)
    
    # Run the automation script
    print(f"📜 Executing: {script}")
    try:
        result = subprocess.run([sys.executable, script_path], 
                               cwd=SCRIPTS_DIR, 
                               capture_output=True, 
                               text=True)
        
        if result.returncode == 0:
            print(f"✅ Automation completed successfully!")
            return True
        else:
            print(f"❌ Automation failed: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ Error running automation: {e}")
        return False


def main():
    print("=" * 50)
    print("🤖 Task Automation Agent")
    print("=" * 50)
    print(f"Server: {SERVER_URL}")
    print(f"User: {USERNAME} (ID: {USER_ID})")
    print(f"Poll interval: {POLL_INTERVAL} seconds")
    print("=" * 50)
    
    # Login
    token = login()
    if not token:
        print("Cannot continue without login. Exiting.")
        return
    
    print(f"\n👀 Watching for accepted tasks... (Press Ctrl+C to stop)\n")
    
    try:
        while True:
            tasks = get_pending_automations(token)
            
            if tasks:
                print(f"\n📋 Found {len(tasks)} task(s) ready for automation")
                for task in tasks:
                    run_automation(task, token)
            
            time.sleep(POLL_INTERVAL)
            
    except KeyboardInterrupt:
        print("\n\n👋 Agent stopped.")


if __name__ == "__main__":
    main()
