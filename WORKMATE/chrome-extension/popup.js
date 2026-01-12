/**
 * Chrome Extension Popup Script
 * Shows assigned tasks with Accept/Deny/Later/Myself buttons
 */

// Production server URL
const API_BASE_URL = 'https://workmate.ai.workboosterai.com';

// DOM Elements
const loginSection = document.getElementById('loginSection');
const mainSection = document.getElementById('mainSection');
const connectionStatus = document.getElementById('connectionStatus');
const userIdInput = document.getElementById('userId');
const usernameInput = document.getElementById('username');
const loginBtn = document.getElementById('loginBtn');
const logoutBtn = document.getElementById('logoutBtn');
const refreshBtn = document.getElementById('refreshBtn');
const loginError = document.getElementById('loginError');
const tasksList = document.getElementById('tasksList');
const emptyState = document.getElementById('emptyState');
const usernameDisplay = document.getElementById('usernameDisplay');

// Auto-refresh interval (10 seconds)
let autoRefreshInterval = null;

// Initialize
document.addEventListener('DOMContentLoaded', async () => {
    await checkLoginStatus();
    updateConnectionStatus();

    // Start auto-refresh when popup opens
    startAutoRefresh();
});

// Auto-refresh tasks every 10 seconds
function startAutoRefresh() {
    if (autoRefreshInterval) clearInterval(autoRefreshInterval);
    autoRefreshInterval = setInterval(() => {
        loadTasks(true); // silent refresh
    }, 10000); // 10 seconds
}

// Check login status
async function checkLoginStatus() {
    const result = await chrome.storage.local.get(['jwt_token', 'user_id', 'username']);

    if (result.jwt_token) {
        showMainSection();
        usernameDisplay.textContent = result.username || `User ${result.user_id}`;
        loadTasks();
    } else {
        showLoginSection();
    }
}

function showLoginSection() {
    loginSection.classList.remove('hidden');
    mainSection.classList.add('hidden');
}

function showMainSection() {
    loginSection.classList.add('hidden');
    mainSection.classList.remove('hidden');
}

// Connection status
async function updateConnectionStatus() {
    try {
        const response = await fetch(`${API_BASE_URL}/health`);
        const statusDot = connectionStatus.querySelector('.status-dot');
        const statusText = connectionStatus.querySelector('.status-text');

        if (response.ok) {
            statusDot.className = 'status-dot connected';
            statusText.textContent = 'Connected';
        } else {
            statusDot.className = 'status-dot disconnected';
            statusText.textContent = 'Disconnected';
        }
    } catch (error) {
        const statusDot = connectionStatus.querySelector('.status-dot');
        const statusText = connectionStatus.querySelector('.status-text');
        statusDot.className = 'status-dot disconnected';
        statusText.textContent = 'Offline';
    }
}

// Login handler
loginBtn.addEventListener('click', async () => {
    const userId = parseInt(userIdInput.value);
    const username = usernameInput.value.trim();

    if (!userId || !username) {
        showError('Please enter both User ID and Username');
        return;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/auth/test-token`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: userId, username: username })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Login failed');
        }

        const data = await response.json();

        await chrome.storage.local.set({
            jwt_token: data.access_token,
            user_id: data.user_id,
            username: data.username
        });

        hideError();
        usernameDisplay.textContent = data.username;
        showMainSection();
        loadTasks();
        updateConnectionStatus();
    } catch (error) {
        console.error('Login error:', error);
        showError(error.message || 'Failed to login. Check credentials.');
    }
});

// Logout handler
logoutBtn.addEventListener('click', async () => {
    await chrome.storage.local.clear();
    showLoginSection();
    updateConnectionStatus();
});

// Load tasks
async function loadTasks(silent = false) {
    const result = await chrome.storage.local.get(['jwt_token']);

    if (!result.jwt_token) return;

    // Don't show loading text during silent auto-refresh
    if (!silent) {
        tasksList.innerHTML = '<div class="loading">Loading tasks...</div>';
    }
    emptyState.classList.add('hidden');

    try {
        const response = await fetch(`${API_BASE_URL}/api/my-tasks`, {
            headers: { 'Authorization': `Bearer ${result.jwt_token}` }
        });

        if (!response.ok) {
            if (response.status === 401) {
                await chrome.storage.local.clear();
                showLoginSection();
                return;
            }
            throw new Error('Failed to fetch tasks');
        }

        const data = await response.json();
        const tasks = data.tasks || [];

        if (tasks.length === 0) {
            tasksList.innerHTML = '';
            emptyState.classList.remove('hidden');
        } else {
            displayTasks(tasks);
        }
    } catch (error) {
        console.error('Error loading tasks:', error);
        tasksList.innerHTML = '<div class="error-message">Failed to load tasks</div>';
    }
}

// Display tasks
function displayTasks(tasks) {
    tasksList.innerHTML = tasks.map(task => `
        <div class="task-card" data-task-id="${task.task_id}">
            <div class="task-header">
                <span class="task-type">${escapeHtml(task.task_name)}</span>
                <span class="task-priority priority-${(task.priority || 'medium').toLowerCase()}">${task.priority || 'Medium'}</span>
            </div>
            <div class="task-meta">
                <span>📅 ${task.assigned_date || 'N/A'}</span>
                <span>👤 From: ${escapeHtml(task.assigned_from_user_name || 'Unknown')}</span>
            </div>
            <div class="task-status">Status: <strong>${task.status || 'Pending'}</strong></div>
            <div class="task-actions">
                <button class="action-btn accept" data-action="accept" data-task-id="${task.task_id}">
                    ✓ Accept
                </button>
                <button class="action-btn deny" data-action="deny" data-task-id="${task.task_id}">
                    ✗ Deny
                </button>
                <button class="action-btn later" data-action="later" data-task-id="${task.task_id}">
                    ⏰ Later
                </button>
                <button class="action-btn myself" data-action="myself" data-task-id="${task.task_id}">
                    👤 Myself
                </button>
            </div>
        </div>
    `).join('');

    // Add click handlers
    tasksList.querySelectorAll('.action-btn').forEach(btn => {
        btn.addEventListener('click', handleTaskAction);
    });
}

// Handle task actions
async function handleTaskAction(event) {
    const btn = event.target;
    const taskId = btn.dataset.taskId;
    const action = btn.dataset.action;

    const result = await chrome.storage.local.get(['jwt_token']);
    if (!result.jwt_token) return;

    // Disable all action buttons on this card
    const taskCard = btn.closest('.task-card');
    const allBtns = taskCard.querySelectorAll('.action-btn');
    allBtns.forEach(b => b.disabled = true);
    btn.textContent = '...';

    try {
        const response = await fetch(`${API_BASE_URL}/api/tasks/${taskId}/${action}`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${result.jwt_token}`,
                'Content-Type': 'application/json'
            }
        });

        const data = await response.json();

        if (response.ok && data.success) {
            // Show notification based on action
            if (action === 'accept') {
                if (data.automation_triggered) {
                    showNotification('Task Accepted ✓', `${data.automation_type || 'Automation'} will run on your Task Agent app`);
                } else {
                    showNotification('Task Accepted ✓', 'Task marked as In Progress');
                }
                // Update card to show accepted state
                taskCard.style.opacity = '0.6';
                taskCard.innerHTML = `
                    <div style="padding: 20px; text-align: center;">
                        <div style="font-size: 24px; margin-bottom: 8px;">✅</div>
                        <div style="font-weight: 600; color: #16a34a;">Task Accepted</div>
                        <div style="font-size: 12px; color: #6b7280; margin-top: 4px;">
                            ${data.automation_triggered ? 'Automation queued' : 'In Progress'}
                        </div>
                    </div>
                `;
            } else if (action === 'deny') {
                showNotification('Task Rejected', 'Task has been rejected');
                taskCard.remove();
            } else if (action === 'later') {
                showNotification('Task Snoozed', 'Reminder set for 30 minutes');
                taskCard.remove();
            } else if (action === 'myself') {
                showNotification('Self Assigned', 'You will handle this task manually');
                taskCard.style.opacity = '0.6';
            }

            // Refresh task list after 2 seconds
            setTimeout(() => loadTasks(), 2000);
        } else {
            alert(data.detail || data.message || 'Action failed');
            allBtns.forEach(b => b.disabled = false);
        }
    } catch (error) {
        console.error('Action error:', error);
        alert('Failed to perform action');
        allBtns.forEach(b => b.disabled = false);
    }
}

// Show browser notification
function showNotification(title, message) {
    chrome.notifications.create({
        type: 'basic',
        iconUrl: 'icons/icon48.png',
        title: title,
        message: message
    });
}

// Refresh button
refreshBtn.addEventListener('click', () => {
    loadTasks();
    updateConnectionStatus();
});

// Utilities
function showError(message) {
    loginError.textContent = message;
    loginError.classList.remove('hidden');
}

function hideError() {
    loginError.classList.add('hidden');
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
