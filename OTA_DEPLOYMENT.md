# WorkMate OTA Deployment Guide

## 📁 Files to Upload to Server via WinSCP

Based on your server at `/root/Workmate/`:

---

## 🔴 NEW FILES (Must Create/Upload)

### Backend - Automations API
| Local | Upload To |
|-------|-----------|
| `WORKMATE\backend\routes\automations.py` | `/root/Workmate/routes/automations.py` |
| `WORKMATE\backend\automations\` (folder) | `/root/Workmate/automations/` |

### Create this folder structure on server:
```
/root/Workmate/automations/
├── kss/
│   ├── party_transporter/
│   │   ├── manifest.json
│   │   └── automation.py
│   └── vehicle_creation/
│       ├── manifest.json
│       └── automation.py
```

---

## 🟡 FILES TO REPLACE

| Local | Replace On Server |
|-------|-------------------|
| `WORKMATE\backend\main.py` | `/root/Workmate/main.py` |
| `WORKMATE\backend\routes\auth.py` | `/root/Workmate/routes/auth.py` |
| `WORKMATE\backend\routes\notifications.py` | `/root/Workmate/routes/notifications.py` |
| `WORKMATE\backend\routes\websocket.py` | `/root/Workmate/routes/websocket.py` |

---

## 🟢 FRONTEND (task-management)

Upload and rebuild:
```bash
# Upload entire task-management folder
# Then on server:
cd /root/Workmate/task-management
npm install
npm run build
```

---

## 📋 Quick WinSCP Checklist

1. ☐ Create `/root/Workmate/routes/` folder if not exists
2. ☐ Upload `routes/automations.py` (NEW)
3. ☐ Upload `routes/auth.py` 
4. ☐ Upload `routes/notifications.py`
5. ☐ Upload `routes/websocket.py`
6. ☐ Upload `routes/__init__.py`
7. ☐ Replace `main.py`
8. ☐ Create `/root/Workmate/automations/` folder
9. ☐ Upload `automations/kss/` subfolder with scripts
10. ☐ Restart server

---

## 🎛️ Managing Automations

### Where is the Automations Manager UI?
The `AutomationsTab.jsx` component is created. To access it:

**Option A: Add a route** (I can do this for you)
**Option B: Direct API access** via curl or Postman
**Option C: Direct file upload** to `/root/Workmate/automations/`

---

## 🤖 Build New Agent

```bash
cd C:\Users\abcom\Desktop\office\selenium
pyinstaller TaskAutomationAgent.spec
# Output: dist\TaskAutomationAgent.exe
```
