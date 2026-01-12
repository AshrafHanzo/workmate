# Task Management System - Distribution Guide

## 📦 Files to Distribute

You only need to give users **2 things**:

1. **TaskAutomationAgent.exe** - Located in `dist/TaskAutomationAgent.exe`
2. **chrome-extension/** folder - The entire folder from `WORKMATE/chrome-extension/`

---

## 🚀 User Setup Instructions

### 1. Install Chrome Extension

1. Open Chrome and go to `chrome://extensions/`
2. Enable **Developer mode** (toggle in top-right)
3. Click **Load unpacked**
4. Select the `chrome-extension` folder
5. Extension icon should appear in Chrome toolbar

### 2. Run Task Automation Agent

1. Double-click `TaskAutomationAgent.exe`
2. Enter your credentials:
   - **User ID:** (get from admin)
   - **Username:** (your name from system)
3. Click **Login**
4. Click **Start Agent**

### 3. Accept Tasks

1. Click the extension icon in Chrome
2. You'll see your assigned tasks
3. Click **Accept** on any task
4. Automation runs automatically in background
5. Task disappears when complete (auto-refresh every 10 seconds)

---

## ✅ What's Included in the .exe

The standalone executable includes:
- All automation logic for Party and Vehicle forms
- Database connection handling
- Chrome WebDriver auto-download
- Browser automation (runs minimized in taskbar)
- Task status updates

**No additional Python files needed!**

---

## 🔧 Requirements

- **Windows 10/11**
- **Chrome browser** (any recent version)
- **Internet connection** (for ChromeDriver download on first run)

---

## 📝 Available Users

| User ID | Username | Use For |
|---------|----------|---------|
| 1 | Rahul Sharma | Testing |
| 2 | Priya Patel | Production |
| 3 | Anjali Reddy | Testing |

---

## 🛠️ Troubleshooting

**Extension shows "Not connected":**
- Check server is running: `https://workmate.ai.workboosterai.com`
- Verify user credentials are correct

**Agent shows "Invalid user ID or username":**
- Use exact User ID and Username from database
- Case-sensitive!

**Automation not starting:**
- Check Activity Log in agent app for errors
- Make sure `automation_data` table has login credentials
- Verify party/vehicle data exists in database

---

## 🎯 For Admins

### Add New Users
```sql
INSERT INTO user_Workpilot (user_id, user_name, email, dept_id, is_active)
VALUES (4, 'New User', 'user@example.com', 2, TRUE);
```

### Reset Task Data
```bash
# On server
python3 -c "
import psycopg2
conn = psycopg2.connect(host='103.14.123.44', port=5432, database='mydb', user='sql_developer', password='Dev@123')
cur = conn.cursor()
cur.execute('UPDATE tasks SET automation_status = %s, action_type = NULL', ('pending',))
cur.execute('UPDATE party_entries SET is_processed = FALSE')
cur.execute('UPDATE vehicle_entries SET is_processed = FALSE')
conn.commit()
print('Reset complete!')
"
```

---

## 📊 System Architecture

```
User's PC:
├── TaskAutomationAgent.exe (Standalone)
├── Chrome Extension
└── Chrome Browser

Server:
├── FastAPI Backend (task_api.py)
├── PostgreSQL Database
└── React Frontend
```

---

**Ready for production deployment!** 🚀
