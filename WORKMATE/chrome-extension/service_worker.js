/**
 * Chrome Extension Service Worker (Background Script)
 * 
 * Responsibilities:
 * - Maintain WebSocket connection to backend
 * - Show native Chrome notifications
 * - Update badge count
 * - Auto-reconnect on disconnect
 * - Fallback polling when WebSocket fails
 */

// =============================================================================
// CONFIGURATION - Production Server
// =============================================================================
const API_BASE_URL = 'https://workmate.ai.workboosterai.com';
const WS_BASE_URL = 'wss://workmate.ai.workboosterai.com';

// Reconnection settings
const RECONNECT_INTERVAL = 5000; // 5 seconds
const MAX_RECONNECT_ATTEMPTS = 10;
const POLL_INTERVAL_MINUTES = 1;

// =============================================================================
// STATE
// =============================================================================
let websocket = null;
let reconnectAttempts = 0;
let isConnecting = false;
let pollAlarmActive = false;

// =============================================================================
// KEEP-ALIVE MECHANISM (Manifest V3 Service Worker Fix)
// =============================================================================
// Service workers in Manifest V3 can terminate after 30s of inactivity
// Use chrome.alarms to keep the service worker alive
function setupKeepAlive() {
    // Create a periodic alarm every 25 seconds to keep service worker alive
    chrome.alarms.create('keepAlive', { periodInMinutes: 0.4 }); // ~24 seconds
    console.log('⏰ Keep-alive alarm created');
}

chrome.alarms.onAlarm.addListener((alarm) => {
    if (alarm.name === 'keepAlive') {
        // Just check WebSocket state - this keeps the service worker alive
        console.log('💓 Keep-alive ping, WebSocket state:', websocket ? websocket.readyState : 'null');

        // Reconnect if WebSocket is closed
        if (!websocket || websocket.readyState === WebSocket.CLOSED) {
            console.log('🔄 Reconnecting WebSocket...');
            connectWebSocket();
        }
    }
    if (alarm.name === 'pollNotifications') {
        pollNotifications();
    }
});

// =============================================================================
// STORAGE UTILITIES
// =============================================================================
async function getToken() {
    const result = await chrome.storage.local.get(['jwt_token']);
    return result.jwt_token;
}

async function setToken(token) {
    await chrome.storage.local.set({ jwt_token: token });
}

async function getUnreadCount() {
    const result = await chrome.storage.local.get(['unread_count']);
    return result.unread_count || 0;
}

async function setUnreadCount(count) {
    await chrome.storage.local.set({ unread_count: count });
    updateBadge(count);
}

// =============================================================================
// BADGE MANAGEMENT
// =============================================================================
function updateBadge(count) {
    if (count > 0) {
        chrome.action.setBadgeText({ text: count.toString() });
        chrome.action.setBadgeBackgroundColor({ color: '#FF4444' });
    } else {
        chrome.action.setBadgeText({ text: '' });
    }
}

// =============================================================================
// CHROME NOTIFICATIONS
// =============================================================================
function showNotification(data) {
    const notificationId = `task_${data.task_id}_${Date.now()}`;

    console.log('🔔 Creating Chrome notification:', notificationId, data);

    // Use proper PNG icon file
    const iconUrl = chrome.runtime.getURL('icons/icon128.png');
    console.log('📎 Icon URL:', iconUrl);

    chrome.notifications.create(notificationId, {
        type: 'basic',
        iconUrl: iconUrl,
        title: data.title || 'New Task Assigned',
        message: data.message || 'You have a new task assigned',
        priority: 2
    }, (createdId) => {
        if (chrome.runtime.lastError) {
            console.error('❌ Notification error:', chrome.runtime.lastError.message);
        } else {
            console.log('✅ Notification created successfully:', createdId);
        }
    });

    // Store notification data for click handling
    chrome.storage.local.get(['notification_data'], (result) => {
        const notificationData = result.notification_data || {};
        notificationData[notificationId] = {
            task_id: data.task_id,
            notification_id: data.notification_id
        };
        chrome.storage.local.set({ notification_data: notificationData });
    });
}

// Handle notification click
chrome.notifications.onClicked.addListener((notificationId) => {
    chrome.storage.local.get(['notification_data'], (result) => {
        const notificationData = result.notification_data || {};
        const data = notificationData[notificationId];

        if (data && data.task_id) {
            // Open task URL in web app
            // Update this URL to your task management app
            const taskUrl = `${API_BASE_URL}/tasks/${data.task_id}`;
            chrome.tabs.create({ url: taskUrl });
        }

        // Clear the notification
        chrome.notifications.clear(notificationId);
    });
});

// =============================================================================
// WEBSOCKET CONNECTION
// =============================================================================
async function connectWebSocket() {
    const token = await getToken();

    if (!token) {
        console.log('No JWT token found. Please login via popup.');
        return;
    }

    if (isConnecting) {
        console.log('Already connecting...');
        return;
    }

    if (websocket && websocket.readyState === WebSocket.OPEN) {
        console.log('WebSocket already connected');
        return;
    }

    isConnecting = true;

    try {
        const wsUrl = `${WS_BASE_URL}/ws?token=${token}`;
        console.log('Connecting to WebSocket:', wsUrl);

        websocket = new WebSocket(wsUrl);

        websocket.onopen = () => {
            console.log('✅ WebSocket connected');
            isConnecting = false;
            reconnectAttempts = 0;

            // Stop fallback polling since WebSocket is working
            stopPolling();

            // Start ping interval to keep connection alive
            startPingInterval();
        };

        websocket.onmessage = async (event) => {
            try {
                const data = JSON.parse(event.data);
                console.log('📨 Received:', data);

                if (data.type === 'TASK_ASSIGNED') {
                    // Show Chrome notification
                    showNotification(data);

                    // Update badge count
                    const currentCount = await getUnreadCount();
                    await setUnreadCount(currentCount + 1);

                    // Notify popup if open
                    chrome.runtime.sendMessage({
                        type: 'NEW_NOTIFICATION',
                        data: data
                    }).catch(() => {
                        // Popup not open, ignore
                    });
                }
            } catch (e) {
                console.error('Error parsing message:', e);
            }
        };

        websocket.onerror = (error) => {
            console.error('WebSocket error:', error);
            isConnecting = false;
        };

        websocket.onclose = (event) => {
            console.log('WebSocket closed:', event.code, event.reason);
            isConnecting = false;
            websocket = null;

            // Attempt reconnection
            if (reconnectAttempts < MAX_RECONNECT_ATTEMPTS) {
                reconnectAttempts++;
                console.log(`Reconnecting in ${RECONNECT_INTERVAL}ms (attempt ${reconnectAttempts}/${MAX_RECONNECT_ATTEMPTS})`);
                setTimeout(connectWebSocket, RECONNECT_INTERVAL);
            } else {
                console.log('Max reconnect attempts reached. Starting fallback polling.');
                startPolling();
            }
        };

    } catch (error) {
        console.error('Error creating WebSocket:', error);
        isConnecting = false;
        startPolling();
    }
}

// Ping interval to keep connection alive
let pingInterval = null;

function startPingInterval() {
    if (pingInterval) {
        clearInterval(pingInterval);
    }

    pingInterval = setInterval(() => {
        if (websocket && websocket.readyState === WebSocket.OPEN) {
            websocket.send('ping');
        }
    }, 30000); // Ping every 30 seconds
}

function stopPingInterval() {
    if (pingInterval) {
        clearInterval(pingInterval);
        pingInterval = null;
    }
}

// =============================================================================
// FALLBACK POLLING (when WebSocket fails)
// =============================================================================
async function startPolling() {
    if (pollAlarmActive) {
        return;
    }

    console.log('Starting fallback polling...');
    pollAlarmActive = true;

    // Create an alarm for polling
    chrome.alarms.create('pollNotifications', {
        periodInMinutes: POLL_INTERVAL_MINUTES
    });

    // Do an immediate poll
    await pollNotifications();
}

function stopPolling() {
    if (!pollAlarmActive) {
        return;
    }

    console.log('Stopping fallback polling');
    pollAlarmActive = false;
    chrome.alarms.clear('pollNotifications');
}

async function pollNotifications() {
    const token = await getToken();

    if (!token) {
        return;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/notifications/unread`, {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });

        if (response.ok) {
            const notifications = await response.json();
            const previousCount = await getUnreadCount();
            const newCount = notifications.length;

            // Update badge
            await setUnreadCount(newCount);

            // Show notification if count increased
            if (newCount > previousCount && notifications.length > 0) {
                const latest = notifications[0];
                showNotification({
                    task_id: latest.task_id,
                    notification_id: latest.id,
                    title: latest.title,
                    message: latest.message
                });
            }
        }
    } catch (error) {
        console.error('Polling error:', error);
    }
}

// Handle alarm
chrome.alarms.onAlarm.addListener((alarm) => {
    if (alarm.name === 'pollNotifications') {
        pollNotifications();
    }
});

// =============================================================================
// MESSAGE HANDLING (from popup)
// =============================================================================
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    if (message.type === 'LOGIN') {
        // User logged in from popup
        setToken(message.token).then(() => {
            connectWebSocket();
            sendResponse({ success: true });
        });
        return true; // Keep channel open for async response
    }

    if (message.type === 'LOGOUT') {
        // User logged out
        if (websocket) {
            websocket.close();
        }
        chrome.storage.local.clear();
        updateBadge(0);
        sendResponse({ success: true });
        return true;
    }

    if (message.type === 'REFRESH_COUNT') {
        // Refresh notification count (called after marking as read)
        pollNotifications().then(() => {
            sendResponse({ success: true });
        });
        return true;
    }

    if (message.type === 'GET_STATUS') {
        // Return connection status
        sendResponse({
            connected: websocket && websocket.readyState === WebSocket.OPEN,
            polling: pollAlarmActive
        });
        return true;
    }
});

// =============================================================================
// INITIALIZATION
// =============================================================================
// Try to connect on service worker start
chrome.runtime.onInstalled.addListener(() => {
    console.log('Extension installed');
    setupKeepAlive();
    connectWebSocket();
});

chrome.runtime.onStartup.addListener(() => {
    console.log('Browser started');
    setupKeepAlive();
    connectWebSocket();
});

// Also try to connect immediately
setupKeepAlive();
connectWebSocket();
