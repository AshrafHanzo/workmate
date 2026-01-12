---
description: Start the Task Management System and Chrome Extension
---

# Start Task Management System

This workflow starts all components of the Task Management System in a structured way.

## Prerequisites
- Python 3.x with required packages installed
- Node.js with npm
- Chrome browser (for the extension)

## Step 1: Start the Backend API

// turbo
```bash
cd c:\Users\abcom\Desktop\office\selenium
python task_api.py
```

This starts the unified FastAPI backend on **http://localhost:8000** which includes:
- Task Management API (`/api/*`)
- Chrome Extension Auth (`/auth/*`)
- Notifications (`/notifications/*`)
- WebSocket (`/ws`)

## Step 2: Start the Frontend (React)

// turbo
```bash
cd c:\Users\abcom\Desktop\office\selenium\task-management
npm run dev
```

This starts the Vite dev server on **http://localhost:5173**

## Step 3: Load Chrome Extension (One-time setup)

1. Open Chrome and go to `chrome://extensions/`
2. Enable **"Developer mode"** (toggle in top-right)
3. Click **"Load unpacked"**
4. Select folder: `c:\Users\abcom\Desktop\office\selenium\WORKMATE\chrome-extension`

## Step 4: Use the Extension

1. Click the extension icon in Chrome toolbar
2. Login with User ID and Username
3. View task notifications in real-time

## API Documentation

Open http://localhost:8000/docs to view the interactive API documentation.
