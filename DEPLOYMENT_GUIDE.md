# 🚀 Server Deployment Guide - Task Management System

## Files to Upload to Server

### Backend (upload to `/var/www/workmate/backend/`)
```
task_api.py              # Main FastAPI backend
requirements.txt         # Python dependencies
parties_automation.py    # Party automation script
login_automation_db.py   # Vehicle automation script
setup_task_types.py      # Task types setup
party_data_setup.py      # Party data setup
uploads/                 # Upload folder (create empty)
```

### Frontend (upload to `/var/www/workmate/dist/`)
Upload entire `task-management/dist/` folder contents.

### Config Files (from `deploy/` folder)
```
nginx.conf       → /etc/nginx/sites-available/workmate.ai.workboosterai.com
workmate.service → /etc/systemd/system/workmate.service
```

---

## Server Setup Steps

### Step 1: Create Directories
```bash
sudo mkdir -p /var/www/workmate/backend
sudo mkdir -p /var/www/workmate/dist
sudo mkdir -p /var/www/workmate/backend/uploads
```

### Step 2: Upload Files
Upload backend files and dist folder to server.

### Step 3: Setup Python Virtual Environment
```bash
cd /var/www/workmate
python3 -m venv venv
source venv/bin/activate
pip install -r backend/requirements.txt
```

### Step 4: Install Systemd Service
```bash
sudo cp /var/www/workmate/backend/deploy/workmate.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable workmate
sudo systemctl start workmate
```

### Step 5: Configure Nginx
```bash
sudo cp /var/www/workmate/backend/deploy/nginx.conf /etc/nginx/sites-available/workmate.ai.workboosterai.com
sudo ln -s /etc/nginx/sites-available/workmate.ai.workboosterai.com /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### Step 6: SSL Certificate (if not exists)
```bash
sudo certbot --nginx -d workmate.ai.workboosterai.com
```

---

## Test the Deployment

1. **Check backend:** `curl https://workmate.ai.workboosterai.com/health`
2. **Open frontend:** `https://workmate.ai.workboosterai.com`
3. **Load extension:** Load `WORKMATE/chrome-extension` folder in Chrome

---

## Chrome Extension

The extension folder `WORKMATE/chrome-extension/` is ready for distribution.
Users can load it in Chrome → Extensions → Developer Mode → Load Unpacked.

It connects to: `https://workmate.ai.workboosterai.com`
