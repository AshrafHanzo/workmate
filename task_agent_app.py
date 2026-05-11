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

# Import dynamic automation loader
try:
    from automation_loader import AutomationLoader, get_company_id_for_user
except ImportError:
    AutomationLoader = None
    get_company_id_for_user = None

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
        self.email = None  # Store email for login
        self.company_id = "kss"  # Default, will be updated on login
        self.running = False
        self.automation_loader = None  # Dynamic loader
        self.pending_updates = []  # Updates waiting for approval
        self.running_automations = set()  # Track currently running scheduled automations
        self.running_tasks = set()  # Track currently running event-based tasks
        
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
        
        ttk.Label(self.login_frame, text="Email:").pack(anchor=tk.W)
        self.email_entry = ttk.Entry(self.login_frame, width=45)
        self.email_entry.pack(fill=tk.X, pady=5)
        
        ttk.Label(self.login_frame, text="Password:").pack(anchor=tk.W)
        self.password_entry = ttk.Entry(self.login_frame, width=45, show="*")
        self.password_entry.pack(fill=tk.X, pady=5)
        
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
        
        version = ttk.Label(footer_frame, text="v2.0 (OTA)", font=("Arial", 8))
        version.pack(side=tk.RIGHT)
        
    def log(self, message):
        def update():
            self.log_text.config(state=tk.NORMAL)
            self.log_text.insert(tk.END, f"{time.strftime('%H:%M:%S')} - {message}\n")
            self.log_text.see(tk.END)
            self.log_text.config(state=tk.DISABLED)
        self.root.after(0, update)
        
    def save_config(self):
        config = {"email": self.email, "user_id": self.user_id, "username": self.username}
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
                    self.email_entry.insert(0, config.get("email", ""))
        except:
            pass
                
    def login(self):
        try:
            email = self.email_entry.get().strip()
            password = self.password_entry.get()
            
            if not email or not password:
                messagebox.showerror("Error", "Please enter email and password")
                return
            
            self.log("Connecting to server...")
            
            response = requests.post(f"{SERVER_URL}/auth/login", json={
                "email": email,
                "password": password
            }, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                self.token = data["access_token"]
                self.user_id = data.get("user_id")
                self.username = data.get("username", email)
                self.email = email
                # Get company_code from login response (lowercase for folder matching)
                company_code = data.get("company_code", "").lower() if data.get("company_code") else None
                
                self.save_config()
                
                self.status_label.config(text="🟢 Connected", style="Green.TLabel")
                self.user_label.config(text=f"👤 Logged in as: {self.username}")
                
                self.login_frame.pack_forget()
                self.start_btn.config(state=tk.NORMAL)
                self.logout_btn.config(state=tk.NORMAL)
                
                self.log(f"✅ Logged in as {self.username}")
                if company_code:
                    self.log(f"🏢 Company: {company_code.upper()}")
                
                # Initialize automation loader if available
                if AutomationLoader:
                    self.log("📦 Initializing automation loader...")
                    # Use company_code from login response
                    self.company_id = company_code or "unknown"
                    self.automation_loader = AutomationLoader(
                        server_url=SERVER_URL,
                        token=self.token,
                        company_id=self.company_id,
                        log_callback=self.log
                    )
                    
                    # Check for automation updates
                    self.log("🔍 Checking for automation updates...")
                    self.check_for_updates()
            else:
                error = response.json().get("detail", "Invalid credentials")
                messagebox.showerror("Login Failed", error)
                self.log(f"❌ Login failed: {error}")
                
        except requests.exceptions.RequestException as e:
            messagebox.showerror("Connection Error", f"Cannot connect to server")
            self.log(f"❌ Connection error: {e}")
        except Exception as e:
            messagebox.showerror("Error", str(e))
            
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
    
    def check_for_updates(self):
        """Check for automation updates and show approval popup if available"""
        if not self.automation_loader:
            return
        
        try:
            updates = self.automation_loader.check_for_updates()
            if updates:
                self.pending_updates = updates
                # Show popup in main thread
                self.root.after(100, lambda: self.show_update_popup(updates))
            else:
                self.log("✅ All automations are up to date")
        except Exception as e:
            self.log(f"⚠️ Error checking updates: {e}")
    
    def show_update_popup(self, updates):
        """Show approval popup for pending updates"""
        # Create popup window
        popup = tk.Toplevel(self.root)
        popup.title("📦 Automation Updates Available")
        popup.geometry("400x300")
        popup.resizable(False, False)
        popup.transient(self.root)
        popup.grab_set()
        
        # Center on parent
        popup.geometry(f"+{self.root.winfo_x() + 25}+{self.root.winfo_y() + 100}")
        
        # Content frame
        content = ttk.Frame(popup, padding=20)
        content.pack(fill=tk.BOTH, expand=True)
        
        # Title
        ttk.Label(content, text="📦 Updates Available", font=("Arial", 14, "bold")).pack(pady=(0, 10))
        ttk.Label(content, text="The following automations have updates:", font=("Arial", 10)).pack()
        
        # Updates list
        list_frame = ttk.Frame(content)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        for update in updates:
            item_frame = ttk.Frame(list_frame)
            item_frame.pack(fill=tk.X, pady=2)
            
            ttk.Label(item_frame, text=f"• {update['name']}", font=("Arial", 10, "bold")).pack(side=tk.LEFT)
            ttk.Label(item_frame, text=f"  {update['current_version']} → {update['new_version']}", 
                     font=("Arial", 9), foreground="gray").pack(side=tk.LEFT)
            
            size_kb = update.get('size_bytes', 0) / 1024
            ttk.Label(item_frame, text=f"({size_kb:.1f} KB)", font=("Arial", 8), foreground="gray").pack(side=tk.RIGHT)
        
        # Buttons
        btn_frame = ttk.Frame(content)
        btn_frame.pack(fill=tk.X, pady=(10, 0))
        
        def approve_all():
            popup.destroy()
            self.log("✅ Approved updates - downloading...")
            for update in updates:
                self.automation_loader.download_automation(update['id'])
            self.log("✅ All updates installed!")
            messagebox.showinfo("Updates Installed", f"Successfully installed {len(updates)} automation update(s)")
        
        def skip_updates():
            popup.destroy()
            self.log("⏭️ Skipped updates for now")
        
        ttk.Button(btn_frame, text="⏭️ Skip for Now", command=skip_updates).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="✅ Download & Install", command=approve_all).pack(side=tk.RIGHT, padx=5)
        
        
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
        # Clear running sets so they don't block on restart
        self.running_automations.clear()
        self.running_tasks.clear()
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
                        task_id = task.get("task_id")
                        # Skip if this task is already running
                        if task_id in self.running_tasks:
                            continue
                        self.run_automation(task)
                
                # Also check for scheduled automations that are due
                self.check_scheduled_automations(headers)
                        
            except Exception as e:
                self.log(f"⚠️ Poll error: {e}")
                
            time.sleep(POLL_INTERVAL)
    
    def check_scheduled_automations(self, headers):
        """Check for scheduled automations that need to run."""
        try:
            response = requests.get(f"{SERVER_URL}/api/scheduled-automations/due", headers=headers, timeout=10)
            
            if response.status_code == 200:
                automations = response.json().get("automations", [])
                for auto in automations:
                    automation_id = auto['id']
                    
                    # Skip if this automation is already running
                    if automation_id in self.running_automations:
                        self.log(f"⏰ [Scheduled] {auto['name']} still running, skipping this trigger")
                        # Update next_run_at to extend the deadline
                        try:
                            requests.post(
                                f"{SERVER_URL}/api/scheduled-automations/{automation_id}/completed",
                                headers=headers,
                                timeout=10
                            )
                        except:
                            pass
                        continue
                    
                    self.log(f"⏰ Running scheduled automation: {auto['name']}")
                    # Create a task-like object for the automation
                    scheduled_task = {
                        "task_id": f"scheduled_{automation_id}",
                        "task_name": auto['name'],
                        "task_type": auto['task_type'],
                        "is_scheduled": True,
                        "automation_id": automation_id
                    }
                    self.run_scheduled_automation(scheduled_task)
        except Exception as e:
            # Silently fail - endpoint might not exist yet
            pass
    
    def run_scheduled_automation(self, task):
        """Run a scheduled automation."""
        from datetime import datetime
        
        task_name = task["task_name"]
        task_type = task.get("task_type", task_name.lower().replace(" ", "_"))
        automation_id = task.get("automation_id")
        
        # Add to running set
        if automation_id:
            self.running_automations.add(automation_id)
        
        self.log(f"⏰ [Scheduled] Starting: {task_name}")
        
        # IMPORTANT: Update next_run_at FIRST to prevent duplicate runs
        # This moves the next run time BEFORE we start the automation
        if automation_id:
            try:
                requests.post(
                    f"{SERVER_URL}/api/scheduled-automations/{automation_id}/completed",
                    headers={"Authorization": f"Bearer {self.token}"},
                    timeout=10
                )
                self.log(f"⏰ [Scheduled] Next run time updated")
            except Exception as e:
                self.log(f"⏰ [Scheduled] Could not update next run: {e}")
        
        start_time = datetime.now()
        
        try:
            success = False
            if self.automation_loader:
                self.log(f"⏰ [Scheduled] Using dynamic loader for {task_type}...")
                success = self.automation_loader.run_automation(task_type)
            
            duration = (datetime.now() - start_time).total_seconds()
            
            if success:
                self.log(f"⏰ [Scheduled] ✅ Completed in {duration:.1f}s")
            else:
                self.log(f"⏰ [Scheduled] ⚠️ Failed after {duration:.1f}s")
        except Exception as e:
            self.log(f"⏰ [Scheduled] ❌ Error: {e}")
        finally:
            # Remove from running set when done
            if automation_id and automation_id in self.running_automations:
                self.running_automations.discard(automation_id)
                self.log(f"⏰ [Scheduled] Lock released for {task_name}")

            
    def run_automation(self, task):
        from datetime import datetime
        
        task_name = task["task_name"]
        task_id = task["task_id"]
        
        # Add to running set immediately to prevent duplicate pick-up
        self.running_tasks.add(task_id)
        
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
        
        # Determine task type - use task_type from server if available
        task_type = task.get("task_type")  # From automation-queue endpoint
        
        if not task_type:
            # Fallback: try to extract from task_data
            task_data = task.get("task_data")
            if task_data:
                if isinstance(task_data, str):
                    import json as json_mod
                    try:
                        task_data = json_mod.loads(task_data)
                    except:
                        task_data = {}
                task_type = task_data.get("task_type")
        
        if not task_type:
            # Last fallback: derive from task name
            task_type = task_name.lower().replace(" ", "_")
        
        self.log(f"[Task #{task_id}] Task type: {task_type}")
        
        # Run automation based on task type
        try:
            success = False
            
            # Try dynamic loader first (OTA-updated scripts)
            if self.automation_loader:
                self.log(f"[Task #{task_id}] Using dynamic loader for {task_type}...")
                success = self.automation_loader.run_automation(task_type)
            
            # Fallback to hardcoded imports if dynamic loader fails or not available
            if not success:
                self.log(f"[Task #{task_id}] Falling back to built-in automation...")
                task_lower = task_type.lower() if task_type else task_name.lower()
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
        finally:
            # Always remove from running set when done
            self.running_tasks.discard(task_id)
    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = TaskAgentApp()
    app.run()
