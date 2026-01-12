"""
Task Automation Agent - Desktop App
A standalone Windows app that runs automation when tasks are accepted.
Users just need to run this .exe, login, and it will handle automation.

FEATURES:
- Auto-downloads ChromeDriver if not installed
- GUI with login, start/stop, activity log
- Polls server for accepted tasks
- Runs automation on user's PC
"""

import requests
import time
import os
import sys
import json
import threading
import tkinter as tk
from tkinter import ttk, messagebox

# ========== CONFIGURATION ==========
# For local testing, use localhost. For production, use the deployed URL.
# SERVER_URL = "http://localhost:8003"  # Local server for testing
SERVER_URL = "https://workmate.ai.workboosterai.com"  # Production server
POLL_INTERVAL = 5  # Check every 5 seconds
CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".taskagent_config.json")

# Database config
DB_CONFIG = {
    'host': '103.14.123.44',
    'port': 5432,
    'database': 'mydb',
    'user': 'sql_developer',
    'password': 'Dev@123'
}


def log_automation_run(task_id, task_name, task_type, user_id, user_name, 
                        start_time, end_time, status='completed', 
                        entries_processed=1, error_message=None):
    """Log automation run to database with timing data"""
    import psycopg2
    from datetime import datetime
    
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # Calculate duration
        duration_seconds = int((end_time - start_time).total_seconds())
        
        # Get estimated manual time for this task type
        cursor.execute("""
            SELECT estimated_manual_minutes 
            FROM task_time_estimates 
            WHERE task_type = %s
        """, (task_type,))
        result = cursor.fetchone()
        estimated_manual_minutes = result[0] if result else 15  # Default 15 mins
        
        # Calculate time saved
        automation_minutes = duration_seconds / 60
        time_saved_minutes = estimated_manual_minutes - automation_minutes
        
        # Insert log entry
        cursor.execute("""
            INSERT INTO automation_logs (
                task_id, task_name, task_type, user_id, user_name,
                start_time, end_time, automation_duration_seconds,
                estimated_manual_minutes, time_saved_minutes,
                status, entries_processed, error_message
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            task_id, task_name, task_type, user_id, user_name,
            start_time, end_time, duration_seconds,
            estimated_manual_minutes, round(time_saved_minutes, 2),
            status, entries_processed, error_message
        ))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print(f"📊 Logged: {duration_seconds}s automation, saved {time_saved_minutes:.1f} mins")
        return True
        
    except Exception as e:
        print(f"⚠️ Could not log automation: {e}")
        return False

# ========== SELENIUM AUTOMATION WITH AUTO CHROMEDRIVER ==========
def get_chrome_driver():
    """Get Chrome WebDriver with automatic ChromeDriver management"""
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from webdriver_manager.chrome import ChromeDriverManager
    
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")  # Run invisible in background
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    # Add real user agent
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    # Auto-download ChromeDriver if needed
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    
    # Extra: remove webdriver flag
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    return driver


def run_party_automation(log_callback=None):
    """Run Party automation by calling the full parties_automation script"""
    import subprocess
    import sys
    
    def log(msg):
        if log_callback:
            log_callback(msg)
        print(msg)
    
    try:
        log("🚀 Starting full Party automation...")
        
        # Import the actual parties_automation module
        try:
            from parties_automation import run_parties_automation
            log("📦 Loaded parties_automation module")
        except ImportError as e:
            log(f"❌ Could not import parties_automation: {e}")
            return False
        
        # Run the actual automation
        log("🌐 Running party form automation...")
        run_parties_automation()
        
        log("✅ Party automation completed!")
        return True
        
    except Exception as e:
        log(f"❌ Automation error: {e}")
        return False


def run_vehicle_automation(log_callback=None):
    """Run Vehicle automation by calling the full login_automation_db script"""
    
    def log(msg):
        if log_callback:
            log_callback(msg)
        print(msg)
    
    try:
        log("🚀 Starting full Vehicle automation...")
        
        # Import the actual vehicle automation module
        try:
            from login_automation_db import run_automation
            log("📦 Loaded vehicle automation module")
        except ImportError as e:
            log(f"❌ Could not import login_automation_db: {e}")
            return False
        
        # Run the actual automation
        log("🌐 Running vehicle form automation...")
        run_automation()
        
        log("✅ Vehicle automation completed!")
        return True
        
    except Exception as e:
        log(f"❌ Automation error: {e}")
        return False


# ========== AGENT APP GUI ==========
class TaskAgentApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Task Automation Agent")
        self.root.geometry("450x550")
        self.root.resizable(False, False)
        
        # Set icon if available
        try:
            self.root.iconbitmap("icon.ico")
        except:
            pass
        
        self.token = None
        self.user_id = None
        self.username = None
        self.running = False
        
        self.setup_ui()
        self.load_config()
        
    def setup_ui(self):
        # Style
        style = ttk.Style()
        style.configure("TButton", padding=10)
        style.configure("TLabel", padding=5)
        style.configure("Green.TLabel", foreground="green")
        style.configure("Red.TLabel", foreground="red")
        
        # Main frame
        main_frame = ttk.Frame(self.root, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title = ttk.Label(main_frame, text="🤖 Task Automation Agent", font=("Arial", 16, "bold"))
        title.pack(pady=10)
        
        subtitle = ttk.Label(main_frame, text="Runs automation when you accept tasks", font=("Arial", 9))
        subtitle.pack()
        
        # Login frame
        self.login_frame = ttk.LabelFrame(main_frame, text="Login", padding=15)
        self.login_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(self.login_frame, text="User ID:").pack(anchor=tk.W)
        self.user_id_entry = ttk.Entry(self.login_frame, width=45)
        self.user_id_entry.pack(fill=tk.X, pady=5)
        
        ttk.Label(self.login_frame, text="Username:").pack(anchor=tk.W)
        self.username_entry = ttk.Entry(self.login_frame, width=45)
        self.username_entry.pack(fill=tk.X, pady=5)
        
        self.login_btn = ttk.Button(self.login_frame, text="🔐 Login", command=self.login)
        self.login_btn.pack(pady=10)
        
        # Status frame
        self.status_frame = ttk.LabelFrame(main_frame, text="Status", padding=15)
        self.status_frame.pack(fill=tk.X, pady=10)
        
        self.status_label = ttk.Label(self.status_frame, text="⚪ Not connected", style="Red.TLabel")
        self.status_label.pack()
        
        self.user_label = ttk.Label(self.status_frame, text="")
        self.user_label.pack()
        
        self.agent_status = ttk.Label(self.status_frame, text="")
        self.agent_status.pack()
        
        # Control buttons
        self.control_frame = ttk.Frame(main_frame)
        self.control_frame.pack(fill=tk.X, pady=10)
        
        self.start_btn = ttk.Button(self.control_frame, text="▶ Start Agent", command=self.start_agent, state=tk.DISABLED)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = ttk.Button(self.control_frame, text="⏹ Stop", command=self.stop_agent, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        self.logout_btn = ttk.Button(self.control_frame, text="🚪 Logout", command=self.logout, state=tk.DISABLED)
        self.logout_btn.pack(side=tk.RIGHT, padx=5)
        
        # Log frame
        log_frame = ttk.LabelFrame(main_frame, text="Activity Log", padding=10)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(log_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.log_text = tk.Text(log_frame, height=12, width=50, state=tk.DISABLED, yscrollcommand=scrollbar.set)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.log_text.yview)
        
        # Footer
        footer_frame = ttk.Frame(main_frame)
        footer_frame.pack(fill=tk.X)
        
        footer = ttk.Label(footer_frame, text=f"Server: {SERVER_URL}", font=("Arial", 8))
        footer.pack(side=tk.LEFT)
        
        version = ttk.Label(footer_frame, text="v1.0", font=("Arial", 8))
        version.pack(side=tk.RIGHT)
        
    def log(self, message):
        def update():
            self.log_text.config(state=tk.NORMAL)
            self.log_text.insert(tk.END, f"{time.strftime('%H:%M:%S')} - {message}\n")
            self.log_text.see(tk.END)
            self.log_text.config(state=tk.DISABLED)
        self.root.after(0, update)
        
    def save_config(self):
        config = {"user_id": self.user_id, "username": self.username}
        try:
            with open(CONFIG_FILE, "w") as f:
                json.dump(config, f)
        except:
            pass
            
    def load_config(self):
        try:
            if os.path.exists(CONFIG_FILE):
                with open(CONFIG_FILE, "r") as f:
                    config = json.load(f)
                    self.user_id_entry.insert(0, str(config.get("user_id", "")))
                    self.username_entry.insert(0, config.get("username", ""))
        except:
            pass
                
    def login(self):
        try:
            user_id = int(self.user_id_entry.get())
            username = self.username_entry.get().strip()
            
            if not username:
                messagebox.showerror("Error", "Please enter username")
                return
            
            self.log("Connecting to server...")
            
            response = requests.post(f"{SERVER_URL}/auth/test-token", json={
                "user_id": user_id,
                "username": username
            }, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                self.token = data["access_token"]
                self.user_id = user_id
                self.username = username
                
                self.save_config()
                
                self.status_label.config(text="🟢 Connected", style="Green.TLabel")
                self.user_label.config(text=f"👤 Logged in as: {username}")
                
                self.login_frame.pack_forget()
                self.start_btn.config(state=tk.NORMAL)
                self.logout_btn.config(state=tk.NORMAL)
                
                self.log(f"✅ Logged in as {username}")
            else:
                error = response.json().get("detail", "Invalid credentials")
                messagebox.showerror("Login Failed", error)
                self.log(f"❌ Login failed: {error}")
                
        except requests.exceptions.RequestException as e:
            messagebox.showerror("Connection Error", f"Cannot connect to server")
            self.log(f"❌ Connection error: {e}")
        except ValueError:
            messagebox.showerror("Error", "User ID must be a number")
            
    def logout(self):
        self.stop_agent()
        self.token = None
        self.status_label.config(text="⚪ Not connected", style="Red.TLabel")
        self.user_label.config(text="")
        self.agent_status.config(text="")
        self.login_frame.pack(fill=tk.X, pady=10, before=self.status_frame)
        self.start_btn.config(state=tk.DISABLED)
        self.logout_btn.config(state=tk.DISABLED)
        self.log("🚪 Logged out")
        
    def start_agent(self):
        self.running = True
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.agent_status.config(text="🔄 Agent running - watching for tasks...")
        self.log("▶ Agent started - watching for accepted tasks...")
        
        thread = threading.Thread(target=self.poll_tasks, daemon=True)
        thread.start()
        
    def stop_agent(self):
        self.running = False
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.agent_status.config(text="⏹ Agent stopped")
        self.log("⏹ Agent stopped")
        
    def poll_tasks(self):
        while self.running:
            try:
                headers = {"Authorization": f"Bearer {self.token}"}
                # Use dedicated automation-queue endpoint that returns accepted tasks pending automation
                response = requests.get(f"{SERVER_URL}/api/automation-queue", headers=headers, timeout=10)
                
                if response.status_code == 200:
                    tasks = response.json().get("tasks", [])
                    # Tasks from automation-queue are already filtered by server
                    for task in tasks:
                        self.run_automation(task)
                        
            except Exception as e:
                self.log(f"⚠️ Poll error: {e}")
                
            time.sleep(POLL_INTERVAL)
            
    def run_automation(self, task):
        from datetime import datetime
        
        task_name = task["task_name"]
        task_id = task["task_id"]
        
        self.log(f"[Task #{task_id}] 🚀 Starting automation: {task_name}")
        
        # Record start time
        start_time = datetime.now()
        
        # Update automation_status to 'running' in database directly
        # (Don't call /run-automation API - it runs automation too, causing double browsers!)
        try:
            import psycopg2
            conn = psycopg2.connect(**DB_CONFIG)
            cursor = conn.cursor()
            cursor.execute("UPDATE tasks SET automation_status = 'running' WHERE task_id = %s", (task_id,))
            conn.commit()
            cursor.close()
            conn.close()
        except Exception as e:
            self.log(f"⚠️ Could not update status: {e}")
        
        # Determine task type for logging
        task_lower = task_name.lower()
        if "party" in task_lower or "transporter" in task_lower:
            task_type = "party_transporter"
        elif "vehicle" in task_lower:
            task_type = "vehicle_creation"
        else:
            task_type = "unknown"
        
        # Run automation based on task type
        try:
            if "party" in task_lower or "transporter" in task_lower:
                self.log(f"[Task #{task_id}] Running Party/Transporter automation...")
                success = run_party_automation(log_callback=self.log)
            elif "vehicle" in task_lower:
                self.log(f"[Task #{task_id}] Running Vehicle automation...")
                success = run_vehicle_automation(log_callback=self.log)
            else:
                self.log(f"[Task #{task_id}] ⚠️ No automation for task type: {task_name}")
                success = False
            
            # Record end time
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            if success:
                self.log(f"[Task #{task_id}] ✅ COMPLETED in {duration:.1f}s: {task_name}")
                # Mark task as Completed so it disappears from extension
                try:
                    import psycopg2
                    conn = psycopg2.connect(**DB_CONFIG)
                    cursor = conn.cursor()
                    cursor.execute("UPDATE tasks SET status = 'Completed', automation_status = 'completed' WHERE task_id = %s", (task_id,))
                    conn.commit()
                    cursor.close()
                    conn.close()
                    self.log(f"[Task #{task_id}] 📋 Status updated to Completed")
                except Exception as e:
                    self.log(f"[Task #{task_id}] ⚠️ Could not update task status: {e}")
                
                # Log automation run with timing data
                log_automation_run(
                    task_id=task_id,
                    task_name=task_name,
                    task_type=task_type,
                    user_id=self.user_id,
                    user_name=self.username,
                    start_time=start_time,
                    end_time=end_time,
                    status='completed',
                    entries_processed=1
                )
            else:
                self.log(f"[Task #{task_id}] ❌ FAILED in {duration:.1f}s: {task_name}")
                # Mark task as failed in database
                try:
                    import psycopg2
                    conn = psycopg2.connect(**DB_CONFIG)
                    cursor = conn.cursor()
                    cursor.execute("UPDATE tasks SET automation_status = 'failed' WHERE task_id = %s", (task_id,))
                    conn.commit()
                    cursor.close()
                    conn.close()
                    self.log(f"[Task #{task_id}] 📋 Status updated to Failed")
                except Exception as e:
                    self.log(f"[Task #{task_id}] ⚠️ Could not update task status: {e}")
                
                # Log failed run
                log_automation_run(
                    task_id=task_id,
                    task_name=task_name,
                    task_type=task_type,
                    user_id=self.user_id,
                    user_name=self.username,
                    start_time=start_time,
                    end_time=end_time,
                    status='failed'
                )
                
        except Exception as e:
            self.log(f"[Task #{task_id}] ❌ Automation error: {e}")
            # Also mark as failed in database on exception
            try:
                import psycopg2
                conn = psycopg2.connect(**DB_CONFIG)
                cursor = conn.cursor()
                cursor.execute("UPDATE tasks SET automation_status = 'failed' WHERE task_id = %s", (task_id,))
                conn.commit()
                cursor.close()
                conn.close()
            except:
                pass
            
    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = TaskAgentApp()
    app.run()
