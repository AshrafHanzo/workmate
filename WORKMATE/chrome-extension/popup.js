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
const emailInput = document.getElementById('email');
const passwordInput = document.getElementById('password');
const loginBtn = document.getElementById('loginBtn');
const logoutBtn = document.getElementById('logoutBtn');
const refreshBtn = document.getElementById('refreshBtn');
const loginError = document.getElementById('loginError');
const tasksList = document.getElementById('tasksList');
const emptyState = document.getElementById('emptyState');
const usernameDisplay = document.getElementById('usernameDisplay');

// Toggle elements
const eventToggle = document.getElementById('eventToggle');
const scheduleToggle = document.getElementById('scheduleToggle');
const eventTasksContainer = document.getElementById('eventTasksContainer');
const scheduledTasksContainer = document.getElementById('scheduledTasksContainer');
const scheduledTasksList = document.getElementById('scheduledTasksList');
const scheduledEmptyState = document.getElementById('scheduledEmptyState');
const refreshScheduledBtn = document.getElementById('refreshScheduledBtn');

// Auto-refresh interval (10 seconds)
let autoRefreshInterval = null;

// Initialize
document.addEventListener('DOMContentLoaded', async () => {
    await checkLoginStatus();
    updateConnectionStatus();

    // Start auto-refresh when popup opens
    startAutoRefresh();
});

// Auto-refresh tasks every 5 seconds
function startAutoRefresh() {
    if (autoRefreshInterval) clearInterval(autoRefreshInterval);
    autoRefreshInterval = setInterval(() => {
        loadTasks(true); // silent refresh
    }, 5000); // 5 seconds for faster updates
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
    const email = emailInput.value.trim();
    const password = passwordInput.value;

    if (!email || !password) {
        showError('Please enter both Email and Password');
        return;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email: email, password: password })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Login failed');
        }

        const data = await response.json();

        await chrome.storage.local.set({
            jwt_token: data.access_token,
            user_id: data.user_id,
            username: data.username,
            company_id: data.company_id
        });

        hideError();
        usernameDisplay.textContent = data.username || email;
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

// Display tasks - smart update to avoid flickering
function displayTasks(tasks, forceRebuild = false) {
    // Get current task IDs in the DOM
    const currentTaskCards = tasksList.querySelectorAll('.task-card');
    const currentTaskIds = new Set();
    currentTaskCards.forEach(card => currentTaskIds.add(parseInt(card.dataset.taskId)));

    // Get new task IDs
    const newTaskIds = new Set(tasks.map(t => t.task_id));

    // If this is the first load or forced, rebuild everything
    if (currentTaskCards.length === 0 || forceRebuild) {
        tasksList.innerHTML = tasks.map(task => createTaskCardHtml(task)).join('');
        addTaskActionHandlers();
        return;
    }

    // Remove tasks that are no longer in the list (smoothly)
    currentTaskCards.forEach(card => {
        const taskId = parseInt(card.dataset.taskId);
        if (!newTaskIds.has(taskId)) {
            // Add fade-out animation
            card.style.transition = 'opacity 0.3s, transform 0.3s, max-height 0.3s';
            card.style.opacity = '0';
            card.style.transform = 'translateX(-20px)';
            card.style.maxHeight = '0';
            card.style.overflow = 'hidden';
            card.style.marginBottom = '0';
            card.style.padding = '0';
            // Remove after animation
            setTimeout(() => card.remove(), 300);
        }
    });

    // Update status of existing tasks (in case status changed)
    tasks.forEach(task => {
        const existingCard = tasksList.querySelector(`.task-card[data-task-id="${task.task_id}"]`);
        if (existingCard) {
            // Update the status text
            const statusEl = existingCard.querySelector('.task-status strong');
            if (statusEl && statusEl.textContent !== task.status) {
                statusEl.textContent = task.status || 'Pending';
            }
        } else if (!currentTaskIds.has(task.task_id)) {
            // Add new task that wasn't there before
            const tempDiv = document.createElement('div');
            tempDiv.innerHTML = createTaskCardHtml(task);
            const newCard = tempDiv.firstElementChild;
            // Add with animation
            newCard.style.opacity = '0';
            newCard.style.transform = 'translateX(20px)';
            tasksList.appendChild(newCard);
            // Trigger reflow and animate in
            setTimeout(() => {
                newCard.style.transition = 'opacity 0.3s, transform 0.3s';
                newCard.style.opacity = '1';
                newCard.style.transform = 'translateX(0)';
            }, 10);
        }
    });

    // Re-add event handlers for any new cards
    addTaskActionHandlers();

    // Check for empty state
    setTimeout(() => {
        if (tasksList.querySelectorAll('.task-card').length === 0) {
            emptyState.classList.remove('hidden');
        } else {
            emptyState.classList.add('hidden');
        }
    }, 350);
}

// Create HTML for a single task card
function createTaskCardHtml(task) {
    return `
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
    `;
}

// Add click handlers to action buttons
function addTaskActionHandlers() {
    tasksList.querySelectorAll('.action-btn').forEach(btn => {
        // Remove existing listeners by cloning
        btn.replaceWith(btn.cloneNode(true));
    });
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

// Toggle event handlers
eventToggle?.addEventListener('click', () => {
    eventToggle.classList.add('active');
    scheduleToggle.classList.remove('active');
    eventTasksContainer.classList.remove('hidden');
    scheduledTasksContainer.classList.add('hidden');
    // Stop schedule timers when leaving scheduled tab
    if (scheduleTimerInterval) clearInterval(scheduleTimerInterval);
    if (scheduleDataRefreshInterval) clearInterval(scheduleDataRefreshInterval);
});

scheduleToggle?.addEventListener('click', () => {
    scheduleToggle.classList.add('active');
    eventToggle.classList.remove('active');
    scheduledTasksContainer.classList.remove('hidden');
    eventTasksContainer.classList.add('hidden');
    loadScheduledTasks();
    // Start both timers when entering scheduled tab
    startScheduleTimer(); // Update countdown every second
    startScheduleDataRefresh(); // Fetch from server every 5 seconds
});

refreshScheduledBtn?.addEventListener('click', () => {
    loadScheduledTasks();
});

// Load scheduled automations for company
async function loadScheduledTasks(silent = false) {
    const result = await chrome.storage.local.get(['jwt_token', 'company_id']);

    if (!result.jwt_token) return;

    // Only show loading on first load, not on silent refresh
    if (!silent) {
        scheduledTasksList.innerHTML = '<div class="loading">Loading scheduled automations...</div>';
        scheduledEmptyState.classList.add('hidden');
    }

    try {
        const response = await fetch(`${API_BASE_URL}/api/scheduled-automations`, {
            headers: { 'Authorization': `Bearer ${result.jwt_token}` }
        });

        if (!response.ok) {
            throw new Error('Failed to fetch scheduled automations');
        }

        const data = await response.json();
        const automations = data.automations || [];

        if (automations.length === 0) {
            scheduledTasksList.innerHTML = '';
            scheduledEmptyState.classList.remove('hidden');
        } else {
            displayScheduledTasks(automations);
        }
    } catch (error) {
        console.error('Error loading scheduled tasks:', error);
        if (!silent) {
            scheduledTasksList.innerHTML = '<div class="error-message">Failed to load scheduled automations</div>';
        }
    }
}

// Display scheduled tasks
function displayScheduledTasks(automations) {
    scheduledTasksList.innerHTML = automations.map(auto => `
        <div class="scheduled-task-card" data-automation-id="${auto.id}">
            <div class="task-header">
                <span class="task-type">${escapeHtml(auto.name)}</span>
                <span class="schedule-status ${auto.is_running ? 'running' : 'stopped'}">
                    ${auto.is_running ? '▶ Running' : '⏹ Stopped'}
                </span>
            </div>
            <div class="task-meta">
                <span>📄 ${escapeHtml(auto.task_type || auto.id)}</span>
            </div>
            <div class="schedule-config">
                <span>Every</span>
                <input type="number" class="schedule-hours" value="${Math.floor((auto.interval_minutes || 60) / 60)}" min="0" max="24" ${auto.is_running ? 'disabled' : ''} />
                <span>hrs</span>
                <input type="number" class="schedule-minutes" value="${(auto.interval_minutes || 60) % 60}" min="0" max="59" ${auto.is_running ? 'disabled' : ''} />
                <span>min</span>
            </div>
            ${auto.is_running && auto.next_run_at ? `
                <div class="schedule-info">
                    <span class="schedule-interval">⏱ Every ${formatInterval(auto.interval_minutes)}</span>
                    <span class="next-run" data-next-run="${auto.next_run_at}">Next: ${formatTimeRemaining(auto.next_run_at)}</span>
                </div>
            ` : ''}
            <div class="schedule-actions">
                ${auto.is_running ? `
                    <button class="action-btn stop schedule-stop-btn" data-id="${auto.id}">⏹ Stop</button>
                ` : `
                    <button class="action-btn start schedule-start-btn" data-id="${auto.id}">▶ Start Schedule</button>
                `}
            </div>
        </div>
    `).join('');

    // Attach event listeners for start buttons
    document.querySelectorAll('.schedule-start-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const automationId = btn.getAttribute('data-id');
            startSchedule(automationId);
        });
    });

    // Attach event listeners for stop buttons
    document.querySelectorAll('.schedule-stop-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const automationId = btn.getAttribute('data-id');
            stopSchedule(automationId);
        });
    });

    // Start live countdown timer
    startScheduleTimer();
}

// Start scheduled automation
async function startSchedule(automationId) {
    const card = document.querySelector(`[data-automation-id="${automationId}"]`);
    const hours = parseInt(card.querySelector('.schedule-hours').value) || 0;
    const minutes = parseInt(card.querySelector('.schedule-minutes').value) || 0;
    const intervalMinutes = (hours * 60) + minutes;

    if (intervalMinutes < 1) {
        alert('Please set at least 1 minute interval');
        return;
    }

    const result = await chrome.storage.local.get(['jwt_token']);

    try {
        const response = await fetch(`${API_BASE_URL}/api/scheduled-automations/${automationId}/start`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${result.jwt_token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ interval_minutes: intervalMinutes })
        });

        if (response.ok) {
            showNotification('Schedule Started', `Automation will run every ${formatInterval(intervalMinutes)}`);
            loadScheduledTasks();
        } else {
            const errorData = await response.text();
            console.error('Start schedule failed:', response.status, errorData);
            alert(`Failed to start schedule: ${response.status} - ${errorData}`);
        }
    } catch (error) {
        console.error('Start schedule error:', error);
        alert('Failed to start schedule: ' + error.message);
    }
}

// Stop scheduled automation
async function stopSchedule(automationId) {
    const result = await chrome.storage.local.get(['jwt_token']);

    try {
        const response = await fetch(`${API_BASE_URL}/api/scheduled-automations/${automationId}/stop`, {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${result.jwt_token}` }
        });

        if (response.ok) {
            showNotification('Schedule Stopped', 'Automation schedule has been stopped');
            loadScheduledTasks();
        } else {
            alert('Failed to stop schedule');
        }
    } catch (error) {
        console.error('Stop schedule error:', error);
        alert('Failed to stop schedule');
    }
}

// Live timer interval
let scheduleTimerInterval = null;
let showCountdown = true; // Toggle between countdown and trigger time
let toggleCounter = 0; // Count seconds for toggle

// Start live timer for countdown updates
function startScheduleTimer() {
    if (scheduleTimerInterval) clearInterval(scheduleTimerInterval);
    toggleCounter = 0;
    scheduleTimerInterval = setInterval(() => {
        toggleCounter++;
        // Switch display mode every 5 seconds
        if (toggleCounter >= 5) {
            showCountdown = !showCountdown;
            toggleCounter = 0;
        }
        updateScheduleCountdowns();
    }, 1000);
}

// Update countdowns without full reload
function updateScheduleCountdowns() {
    document.querySelectorAll('.next-run').forEach(el => {
        const nextRunStr = el.getAttribute('data-next-run');
        if (nextRunStr) {
            if (showCountdown) {
                // Show countdown (9m 40s)
                el.textContent = 'In: ' + formatTimeRemaining(nextRunStr);
            } else {
                // Show trigger time (5:30 PM)
                el.textContent = 'At: ' + formatTriggerTime(nextRunStr);
            }
        }
    });
}

// Auto-refresh scheduled data from server every 5 seconds
let scheduleDataRefreshInterval = null;

function startScheduleDataRefresh() {
    if (scheduleDataRefreshInterval) clearInterval(scheduleDataRefreshInterval);
    scheduleDataRefreshInterval = setInterval(() => {
        updateScheduledTimesFromServer(); // Just update times, not full reload
    }, 5000); // every 5 seconds
}

// Fetch latest times from server and update just the time elements
async function updateScheduledTimesFromServer() {
    const result = await chrome.storage.local.get(['jwt_token']);
    if (!result.jwt_token) return;

    try {
        const response = await fetch(`${API_BASE_URL}/api/scheduled-automations`, {
            headers: { 'Authorization': `Bearer ${result.jwt_token}` }
        });

        if (!response.ok) return;

        const data = await response.json();
        const automations = data.automations || [];

        // Update each card's time element without rebuilding
        automations.forEach(auto => {
            const card = document.querySelector(`[data-automation-id="${auto.id}"]`);
            if (card) {
                const nextRunEl = card.querySelector('.next-run');
                if (nextRunEl && auto.next_run_at) {
                    nextRunEl.setAttribute('data-next-run', auto.next_run_at);
                    nextRunEl.textContent = 'Next: ' + formatTimeRemaining(auto.next_run_at);
                } else if (auto.is_running && auto.next_run_at && !nextRunEl) {
                    // If schedule info didn't exist before but now has next_run, need to refresh
                    loadScheduledTasks(true);
                }
            }
        });
    } catch (error) {
        console.error('Error updating scheduled times:', error);
    }
}

// Format time remaining as countdown
function formatTimeRemaining(isoString) {
    if (!isoString) return '';

    // Parse the timestamp - add Z if no timezone to treat as UTC
    let nextRun;
    if (isoString.includes('Z') || isoString.includes('+') || isoString.includes('-', 10)) {
        nextRun = new Date(isoString);
    } else {
        // Server sends local time without timezone, parse as-is
        nextRun = new Date(isoString);
    }

    const now = new Date();
    const diffMs = nextRun - now;

    // Debug log
    console.log('Next run:', nextRun.toISOString(), 'Now:', now.toISOString(), 'Diff ms:', diffMs);

    // If past due or invalid, show "calculating..."
    if (diffMs <= 0 || isNaN(diffMs)) {
        return 'calculating...';
    }

    const diffMins = Math.floor(diffMs / 60000);
    const diffSecs = Math.floor((diffMs % 60000) / 1000);

    if (diffMins >= 60) {
        const hrs = Math.floor(diffMins / 60);
        const mins = diffMins % 60;
        return `${hrs}h ${mins}m`;
    }

    return `${diffMins}m ${diffSecs}s`;
}

// Format trigger time for display 
function formatTriggerTime(isoString) {
    if (!isoString) return '';
    const nextRun = new Date(isoString);
    return nextRun.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

// Format interval for display
function formatInterval(minutes) {
    if (!minutes) return '0min';
    const hrs = Math.floor(minutes / 60);
    const mins = minutes % 60;
    if (hrs === 0) return `${mins}min`;
    if (mins === 0) return `${hrs}hr`;
    return `${hrs}hr ${mins}min`;
}

// Format time for display
function formatTime(isoString) {
    if (!isoString) return '';
    const date = new Date(isoString);
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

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
