import { useState, useEffect } from 'react'
import {
    ClipboardList, Plus, RefreshCw, Clock, Loader, CheckCircle,
    Layers, Eye, Pencil, Trash2, X, Calendar, User, Building2,
    Flag, FileText, CloudUpload, Save, Inbox, AlertCircle, Timer, Zap, TrendingUp, LogOut
} from 'lucide-react'

const API_BASE = '/api'

function Dashboard({ user, onLogout }) {
    const [tasks, setTasks] = useState([])
    const [departments, setDepartments] = useState([])
    const [taskTypes, setTaskTypes] = useState([])
    const [loading, setLoading] = useState(true)
    const [modalOpen, setModalOpen] = useState(false)
    const [viewModalOpen, setViewModalOpen] = useState(false)
    const [viewTask, setViewTask] = useState(null)
    const [currentTask, setCurrentTask] = useState(null)
    const [formData, setFormData] = useState({
        task_name: '',
        assigned_from_dept: '',
        assigned_from_user: '',
        allocated_to_dept: '',
        allocated_to_user: '',
        assigned_date: new Date().toISOString().split('T')[0],
        completion_date: '',
        priority: 'Medium',
        status: 'Pending',
        task_data: ''
    })
    const [assignedFromUsers, setAssignedFromUsers] = useState([])
    const [allocatedToUsers, setAllocatedToUsers] = useState([])
    const [selectedFiles, setSelectedFiles] = useState([])
    const [automationStats, setAutomationStats] = useState(null)
    const [automationLogs, setAutomationLogs] = useState([])
    const [showAutomationPanel, setShowAutomationPanel] = useState(false)
    const [selectedDate, setSelectedDate] = useState(new Date().toISOString().split('T')[0])
    const [taskDateFilter, setTaskDateFilter] = useState('')

    const getAuthHeaders = () => ({
        'Authorization': `Bearer ${localStorage.getItem('token')}`,
        'Content-Type': 'application/json'
    })

    useEffect(() => {
        loadDepartments()
        loadTaskTypes()
        loadTasks()
        loadAutomationStats()
    }, [])

    const loadDepartments = async () => {
        try {
            const res = await fetch(`${API_BASE}/departments`, { headers: getAuthHeaders() })
            if (res.status === 401) { onLogout(); return; }
            const data = await res.json()
            setDepartments(data.departments || [])
        } catch (error) {
            console.error('Error loading departments:', error)
        }
    }

    const loadTaskTypes = async () => {
        try {
            // Load task types based on automations available for this company
            const res = await fetch(`${API_BASE}/task-types-for-company`, { headers: getAuthHeaders() })
            const data = await res.json()
            setTaskTypes(data.task_types || [])
        } catch (error) {
            console.error('Error loading task types:', error)
        }
    }

    const loadTasks = async (filterDate = null) => {
        setLoading(true)
        try {
            const dateParam = filterDate || taskDateFilter
            const url = dateParam ? `${API_BASE}/tasks?date=${dateParam}` : `${API_BASE}/tasks`
            const res = await fetch(url, { headers: getAuthHeaders() })
            if (res.status === 401) { onLogout(); return; }
            const data = await res.json()
            setTasks(data.tasks || [])
        } catch (error) {
            console.error('Error loading tasks:', error)
        } finally {
            setLoading(false)
        }
    }

    const handleTaskDateFilterChange = (e) => {
        const newDate = e.target.value
        setTaskDateFilter(newDate)
        loadTasks(newDate)
    }

    const clearTaskDateFilter = () => {
        setTaskDateFilter('')
        loadTasks('')
    }

    const loadAutomationStats = async (date = null) => {
        const filterDate = date || selectedDate
        try {
            const statsRes = await fetch(`${API_BASE}/automation-logs/summary?date=${filterDate}`, { headers: getAuthHeaders() })
            if (statsRes.status === 401) { onLogout(); return; }
            if (statsRes.ok) {
                const statsData = await statsRes.json()
                setAutomationStats(statsData)
            }

            const logsRes = await fetch(`${API_BASE}/automation-logs?limit=20&date=${filterDate}`, { headers: getAuthHeaders() })
            if (logsRes.ok) {
                const logsData = await logsRes.json()
                setAutomationLogs(logsData.logs || [])
            }
        } catch (error) {
            console.error('Error loading automation stats:', error)
        }
    }

    const handleDateChange = (e) => {
        const newDate = e.target.value
        setSelectedDate(newDate)
        loadAutomationStats(newDate)
    }

    const loadUsers = async (deptId, setUsers) => {
        if (!deptId) {
            setUsers([])
            return
        }
        try {
            const res = await fetch(`${API_BASE}/users?dept_id=${deptId}`, { headers: getAuthHeaders() })
            const data = await res.json()
            setUsers(data.users)
        } catch (error) {
            console.error('Error loading users:', error)
        }
    }

    const handleAssignedDeptChange = (deptId) => {
        setFormData({ ...formData, assigned_from_dept: deptId, assigned_from_user: '' })
        loadUsers(deptId, setAssignedFromUsers)
    }

    const handleAllocatedDeptChange = (deptId) => {
        setFormData({ ...formData, allocated_to_dept: deptId, allocated_to_user: '' })
        loadUsers(deptId, setAllocatedToUsers)
    }

    const openModal = (task = null) => {
        if (task) {
            setCurrentTask(task)
            setFormData({
                task_name: task.task_name || '',
                assigned_from_dept: task.assigned_from_dept || '',
                assigned_from_user: task.assigned_from_user || '',
                allocated_to_dept: task.allocated_to_dept || '',
                allocated_to_user: task.allocated_to_user || '',
                assigned_date: task.assigned_date || '',
                completion_date: task.completion_date || '',
                priority: task.priority || 'Medium',
                status: task.status || 'Pending',
                task_data: task.task_data ? JSON.stringify(task.task_data, null, 2) : ''
            })
            if (task.assigned_from_dept) loadUsers(task.assigned_from_dept, setAssignedFromUsers)
            if (task.allocated_to_dept) loadUsers(task.allocated_to_dept, setAllocatedToUsers)
        } else {
            setCurrentTask(null)
            setFormData({
                task_name: '',
                assigned_from_dept: '',
                assigned_from_user: '',
                allocated_to_dept: '',
                allocated_to_user: '',
                assigned_date: new Date().toISOString().split('T')[0],
                completion_date: '',
                priority: 'Medium',
                status: 'Pending',
                task_data: ''
            })
            setAssignedFromUsers([])
            setAllocatedToUsers([])
        }
        setSelectedFiles([])
        setModalOpen(true)
    }

    const closeModal = () => {
        setModalOpen(false)
        setCurrentTask(null)
        setSelectedFiles([])
    }

    const openViewModal = (task) => {
        setViewTask(task)
        setViewModalOpen(true)
    }

    const closeViewModal = () => {
        setViewModalOpen(false)
        setViewTask(null)
    }

    const handleSubmit = async (e) => {
        e.preventDefault()

        let taskData = null
        if (formData.task_data) {
            try {
                taskData = JSON.parse(formData.task_data)
            } catch {
                alert('Invalid JSON in Task Data field')
                return
            }
        }

        const payload = {
            ...formData,
            assigned_from_dept: parseInt(formData.assigned_from_dept) || null,
            assigned_from_user: parseInt(formData.assigned_from_user) || null,
            allocated_to_dept: parseInt(formData.allocated_to_dept) || null,
            allocated_to_user: parseInt(formData.allocated_to_user) || null,
            task_data: taskData
        }

        try {
            const url = currentTask
                ? `${API_BASE}/tasks/${currentTask.task_id}`
                : `${API_BASE}/tasks`
            const method = currentTask ? 'PUT' : 'POST'

            const res = await fetch(url, {
                method,
                headers: getAuthHeaders(),
                body: JSON.stringify(payload)
            })

            const result = await res.json()

            if (selectedFiles.length > 0) {
                const taskId = currentTask?.task_id || result.task_id
                await uploadFiles(taskId)
            }

            closeModal()
            loadTasks()
        } catch (error) {
            console.error('Error saving task:', error)
            alert('Error saving task')
        }
    }

    const uploadFiles = async (taskId) => {
        const formDataObj = new FormData()
        selectedFiles.forEach(file => formDataObj.append('files', file))

        try {
            await fetch(`${API_BASE}/upload/${taskId}`, {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${localStorage.getItem('token')}` },
                body: formDataObj
            })
        } catch (error) {
            console.error('Error uploading files:', error)
        }
    }

    const deleteTask = async (taskId) => {
        if (!confirm('Are you sure you want to delete this task?')) return

        try {
            await fetch(`${API_BASE}/tasks/${taskId}`, {
                method: 'DELETE',
                headers: getAuthHeaders()
            })
            loadTasks()
        } catch (error) {
            console.error('Error deleting task:', error)
        }
    }

    const handleFileDrop = (e) => {
        e.preventDefault()
        const files = Array.from(e.dataTransfer.files)
        setSelectedFiles([...selectedFiles, ...files])
    }

    const handleFileSelect = (e) => {
        const files = Array.from(e.target.files)
        setSelectedFiles([...selectedFiles, ...files])
    }

    const removeFile = (index) => {
        setSelectedFiles(selectedFiles.filter((_, i) => i !== index))
    }

    const stats = {
        pending: tasks.filter(t => t.status === 'Pending').length,
        progress: tasks.filter(t => t.status === 'In Progress').length,
        completed: tasks.filter(t => t.status === 'Completed').length,
        total: tasks.length
    }

    const getStatusBadge = (status) => {
        switch (status) {
            case 'Pending': return 'badge-pending'
            case 'In Progress': return 'badge-progress'
            case 'Completed': return 'badge-completed'
            case 'On Hold': return 'badge-hold'
            default: return 'badge-pending'
        }
    }

    const getPriorityColor = (priority) => {
        switch (priority) {
            case 'Critical': return '#ef4444'
            case 'High': return '#f59e0b'
            case 'Medium': return '#3b82f6'
            case 'Low': return '#10b981'
            default: return '#6b7280'
        }
    }

    return (
        <div className="app">
            {/* Header */}
            <header className="header">
                <div className="header-content">
                    <div className="logo">
                        <div className="logo-icon"><ClipboardList size={22} /></div>
                        <h1>Task<span>Flow</span></h1>
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                        {/* Company Badge */}
                        <div className="company-badge">
                            <Building2 size={16} />
                            <span>{user?.company_name || 'Company'}</span>
                        </div>
                        {/* User Info */}
                        <div className="user-badge">
                            <User size={16} />
                            <span>{user?.username}</span>
                        </div>
                        {/* Date Filter */}
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#374151', fontSize: '0.875rem' }}>
                            <Calendar size={16} />
                            <span style={{ fontWeight: '500' }}>Filter by Date:</span>
                            <input
                                type="date"
                                value={selectedDate}
                                onChange={handleDateChange}
                                style={{
                                    padding: '6px 12px',
                                    borderRadius: '8px',
                                    border: '1px solid #d1d5db',
                                    fontSize: '0.875rem',
                                    cursor: 'pointer',
                                    background: 'white'
                                }}
                            />
                        </div>
                        {/* Logout Button */}
                        <button className="logout-btn" onClick={onLogout}>
                            <LogOut size={16} />
                            Logout
                        </button>
                    </div>
                </div>
            </header>

            {/* Main Content */}
            <main className="main">
                {/* Stats Grid */}
                <div className="stats-grid">
                    <div className="stat-card pending">
                        <div className="stat-header">
                            <div className="stat-icon pending"><Clock size={24} /></div>
                        </div>
                        <div className="stat-value">{stats.pending}</div>
                        <div className="stat-label">Pending Tasks</div>
                    </div>
                    <div className="stat-card progress">
                        <div className="stat-header">
                            <div className="stat-icon progress"><Loader size={24} /></div>
                        </div>
                        <div className="stat-value">{stats.progress}</div>
                        <div className="stat-label">In Progress</div>
                    </div>
                    <div className="stat-card completed">
                        <div className="stat-header">
                            <div className="stat-icon completed"><CheckCircle size={24} /></div>
                        </div>
                        <div className="stat-value">{stats.completed}</div>
                        <div className="stat-label">Completed</div>
                    </div>
                    <div className="stat-card total">
                        <div className="stat-header">
                            <div className="stat-icon total"><Layers size={24} /></div>
                        </div>
                        <div className="stat-value">{stats.total}</div>
                        <div className="stat-label">Total Tasks</div>
                    </div>
                </div>

                {/* Automation Stats Toggle Button */}
                {automationStats && (
                    <div style={{ marginBottom: '16px' }}>
                        <button
                            onClick={() => setShowAutomationPanel(!showAutomationPanel)}
                            style={{
                                display: 'flex',
                                alignItems: 'center',
                                gap: '8px',
                                padding: '10px 16px',
                                background: showAutomationPanel ? 'linear-gradient(135deg, #f59e0b 0%, #d97706 100%)' : '#f3f4f6',
                                color: showAutomationPanel ? 'white' : '#374151',
                                border: 'none',
                                borderRadius: '8px',
                                fontWeight: '600',
                                cursor: 'pointer',
                                fontSize: '0.9rem'
                            }}
                        >
                            <Zap size={18} />
                            {showAutomationPanel ? 'Hide' : 'Show'} Automation Performance
                            <span style={{
                                background: showAutomationPanel ? 'rgba(255,255,255,0.3)' : '#10b981',
                                color: 'white',
                                padding: '2px 8px',
                                borderRadius: '12px',
                                fontSize: '0.75rem'
                            }}>
                                {automationStats.total_hours_saved}h saved
                            </span>
                        </button>
                    </div>
                )}

                {/* Automation Stats Section - Collapsible */}
                {automationStats && showAutomationPanel && (
                    <div className="automation-section" style={{ marginBottom: '24px', animation: 'fadeIn 0.3s ease' }}>
                        <h3 style={{ fontSize: '1.1rem', fontWeight: '600', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <Zap size={20} style={{ color: '#f59e0b' }} /> Automation Performance - {new Date(selectedDate).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })}
                        </h3>
                        <div className="stats-grid">
                            <div className="stat-card" style={{ background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)' }}>
                                <div className="stat-header">
                                    <div className="stat-icon" style={{ background: 'rgba(255,255,255,0.2)' }}><Timer size={24} color="white" /></div>
                                </div>
                                <div className="stat-value" style={{ color: 'white' }}>{automationStats.total_hours_saved}</div>
                                <div className="stat-label" style={{ color: 'rgba(255,255,255,0.9)' }}>Hours Saved</div>
                            </div>
                            <div className="stat-card" style={{ background: 'linear-gradient(135deg, #3b82f6 0%, #2563eb 100%)' }}>
                                <div className="stat-header">
                                    <div className="stat-icon" style={{ background: 'rgba(255,255,255,0.2)' }}><Zap size={24} color="white" /></div>
                                </div>
                                <div className="stat-value" style={{ color: 'white' }}>{automationStats.total_runs}</div>
                                <div className="stat-label" style={{ color: 'rgba(255,255,255,0.9)' }}>Automation Runs</div>
                            </div>
                            <div className="stat-card" style={{ background: 'linear-gradient(135deg, #8b5cf6 0%, #7c3aed 100%)' }}>
                                <div className="stat-header">
                                    <div className="stat-icon" style={{ background: 'rgba(255,255,255,0.2)' }}><TrendingUp size={24} color="white" /></div>
                                </div>
                                <div className="stat-value" style={{ color: 'white' }}>{automationStats.success_rate}%</div>
                                <div className="stat-label" style={{ color: 'rgba(255,255,255,0.9)' }}>Success Rate</div>
                            </div>
                            <div className="stat-card" style={{ background: 'linear-gradient(135deg, #f59e0b 0%, #d97706 100%)' }}>
                                <div className="stat-header">
                                    <div className="stat-icon" style={{ background: 'rgba(255,255,255,0.2)' }}><CheckCircle size={24} color="white" /></div>
                                </div>
                                <div className="stat-value" style={{ color: 'white' }}>{automationStats.total_entries_processed}</div>
                                <div className="stat-label" style={{ color: 'rgba(255,255,255,0.9)' }}>Entries Created</div>
                            </div>
                        </div>
                    </div>
                )}

                {/* Action Bar */}
                <div className="action-bar">
                    <h2>All Tasks</h2>
                    <div className="action-buttons">
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginRight: '8px' }}>
                            <Calendar size={16} style={{ color: '#6b7280' }} />
                            <input
                                type="date"
                                value={taskDateFilter}
                                onChange={handleTaskDateFilterChange}
                                style={{
                                    padding: '8px 12px',
                                    borderRadius: '8px',
                                    border: '1px solid #d1d5db',
                                    fontSize: '0.875rem',
                                    cursor: 'pointer'
                                }}
                            />
                            {taskDateFilter && (
                                <button
                                    onClick={clearTaskDateFilter}
                                    style={{
                                        padding: '8px 12px',
                                        background: '#fee2e2',
                                        color: '#dc2626',
                                        border: 'none',
                                        borderRadius: '8px',
                                        cursor: 'pointer',
                                        fontSize: '0.75rem',
                                        fontWeight: '500'
                                    }}
                                >
                                    Clear
                                </button>
                            )}
                        </div>
                        <button className="btn btn-secondary" onClick={() => loadTasks()}>
                            <RefreshCw size={16} /> Refresh
                        </button>
                        <button className="btn btn-primary" onClick={() => openModal()}>
                            <Plus size={16} /> New Task
                        </button>
                    </div>
                </div>

                {/* Task Table */}
                <div className="task-table-container">
                    <table className="task-table">
                        <thead>
                            <tr>
                                <th>Task</th>
                                <th>Assigned From</th>
                                <th>Allocated To</th>
                                <th>Dates</th>
                                <th>Priority</th>
                                <th>Status</th>
                                <th>Docs</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {loading ? (
                                <tr>
                                    <td colSpan="8">
                                        <div className="loading"><div className="spinner"></div></div>
                                    </td>
                                </tr>
                            ) : tasks.length === 0 ? (
                                <tr>
                                    <td colSpan="8">
                                        <div className="empty-state">
                                            <div className="empty-state-icon"><Inbox size={64} strokeWidth={1} /></div>
                                            <h3>No Tasks Yet</h3>
                                            <p>Create your first task to get started</p>
                                            <button className="btn btn-primary" onClick={() => openModal()}>
                                                <Plus size={16} /> Create Task
                                            </button>
                                        </div>
                                    </td>
                                </tr>
                            ) : tasks.map(task => (
                                <tr key={task.task_id}>
                                    <td>
                                        <div className="task-name">{task.task_name}</div>
                                        <div className="task-id">#{task.task_id}</div>
                                    </td>
                                    <td>
                                        <span className="badge badge-dept">{task.assigned_from_dept_name || '-'}</span>
                                        <div className="user-info" style={{ marginTop: '0.5rem' }}>
                                            <div className="user-avatar">{(task.assigned_from_user_name || 'N')[0]}</div>
                                            <span className="user-name">{task.assigned_from_user_name || '-'}</span>
                                        </div>
                                    </td>
                                    <td>
                                        <span className="badge badge-dept">{task.allocated_to_dept_name || '-'}</span>
                                        <div className="user-info" style={{ marginTop: '0.5rem' }}>
                                            <div className="user-avatar">{(task.allocated_to_user_name || 'N')[0]}</div>
                                            <span className="user-name">{task.allocated_to_user_name || '-'}</span>
                                        </div>
                                    </td>
                                    <td>
                                        <div style={{ fontSize: '0.75rem', color: '#6b7280' }}>
                                            <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                                                <Calendar size={12} style={{ color: '#4f46e5' }} /> {task.assigned_date || '-'}
                                            </div>
                                            <div style={{ display: 'flex', alignItems: 'center', gap: '4px', marginTop: '4px' }}>
                                                <CheckCircle size={12} style={{ color: '#10b981' }} /> {task.completion_date || '-'}
                                            </div>
                                        </div>
                                    </td>
                                    <td>
                                        <span className="badge" style={{
                                            background: `${getPriorityColor(task.priority)}20`,
                                            color: getPriorityColor(task.priority)
                                        }}>
                                            <Flag size={10} style={{ marginRight: '4px' }} />
                                            {task.priority}
                                        </span>
                                    </td>
                                    <td>
                                        <span className={`badge ${getStatusBadge(task.status)}`}>{task.status}</span>
                                    </td>
                                    <td>
                                        <span style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '0.875rem', color: '#6b7280' }}>
                                            <FileText size={14} /> {task.documents?.length || 0}
                                        </span>
                                    </td>
                                    <td>
                                        <div className="action-btns">
                                            <button className="action-btn view" onClick={() => openViewModal(task)} title="View">
                                                <Eye size={14} />
                                            </button>
                                            <button className="action-btn edit" onClick={() => openModal(task)} title="Edit">
                                                <Pencil size={14} />
                                            </button>
                                            <button className="action-btn delete" onClick={() => deleteTask(task.task_id)} title="Delete">
                                                <Trash2 size={14} />
                                            </button>
                                        </div>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </main>

            {/* Modal for Create/Edit Task */}
            {modalOpen && (
                <div className="modal-overlay" onClick={closeModal}>
                    <div className="modal" onClick={e => e.stopPropagation()}>
                        <div className="modal-header">
                            <h2>{currentTask ? <><Pencil size={20} /> Edit Task</> : <><Plus size={20} /> New Task</>}</h2>
                            <button className="modal-close" onClick={closeModal}>
                                <X size={18} />
                            </button>
                        </div>
                        <form onSubmit={handleSubmit}>
                            <div className="modal-body">
                                <div className="form-group full-width">
                                    <label><ClipboardList size={14} /> Task Type</label>
                                    <select
                                        className="form-control"
                                        value={formData.task_name}
                                        onChange={e => setFormData({ ...formData, task_name: e.target.value })}
                                        required
                                    >
                                        <option value="">Select Task Type</option>
                                        {[...new Set(taskTypes.map(t => t.category))].map(category => (
                                            <optgroup key={category} label={category}>
                                                {taskTypes.filter(t => t.category === category).map(type => (
                                                    <option key={type.type_id} value={type.type_name}>
                                                        {type.type_name}
                                                    </option>
                                                ))}
                                            </optgroup>
                                        ))}
                                    </select>
                                </div>

                                <div className="form-grid">
                                    <div className="form-group">
                                        <label><Building2 size={14} /> Assigned From Dept</label>
                                        <select
                                            className="form-control"
                                            value={formData.assigned_from_dept}
                                            onChange={e => handleAssignedDeptChange(e.target.value)}
                                        >
                                            <option value="">Select Department</option>
                                            {departments.map(d => (
                                                <option key={d.dept_id} value={d.dept_id}>{d.dept_name}</option>
                                            ))}
                                        </select>
                                    </div>
                                    <div className="form-group">
                                        <label><User size={14} /> Assigned From User</label>
                                        <select
                                            className="form-control"
                                            value={formData.assigned_from_user}
                                            onChange={e => setFormData({ ...formData, assigned_from_user: e.target.value })}
                                        >
                                            <option value="">Select User</option>
                                            {assignedFromUsers.map(u => (
                                                <option key={u.user_id} value={u.user_id}>{u.user_name}</option>
                                            ))}
                                        </select>
                                    </div>
                                    <div className="form-group">
                                        <label><Building2 size={14} /> Allocated To Dept</label>
                                        <select
                                            className="form-control"
                                            value={formData.allocated_to_dept}
                                            onChange={e => handleAllocatedDeptChange(e.target.value)}
                                        >
                                            <option value="">Select Department</option>
                                            {departments.map(d => (
                                                <option key={d.dept_id} value={d.dept_id}>{d.dept_name}</option>
                                            ))}
                                        </select>
                                    </div>
                                    <div className="form-group">
                                        <label><User size={14} /> Allocated To User</label>
                                        <select
                                            className="form-control"
                                            value={formData.allocated_to_user}
                                            onChange={e => setFormData({ ...formData, allocated_to_user: e.target.value })}
                                        >
                                            <option value="">Select User</option>
                                            {allocatedToUsers.map(u => (
                                                <option key={u.user_id} value={u.user_id}>{u.user_name}</option>
                                            ))}
                                        </select>
                                    </div>
                                    <div className="form-group">
                                        <label><Calendar size={14} /> Assigned Date</label>
                                        <input
                                            type="date"
                                            className="form-control"
                                            value={formData.assigned_date}
                                            onChange={e => setFormData({ ...formData, assigned_date: e.target.value })}
                                        />
                                    </div>
                                    <div className="form-group">
                                        <label><Calendar size={14} /> Completion Date</label>
                                        <input
                                            type="date"
                                            className="form-control"
                                            value={formData.completion_date}
                                            onChange={e => setFormData({ ...formData, completion_date: e.target.value })}
                                        />
                                    </div>
                                    <div className="form-group">
                                        <label><Flag size={14} /> Priority</label>
                                        <select
                                            className="form-control"
                                            value={formData.priority}
                                            onChange={e => setFormData({ ...formData, priority: e.target.value })}
                                        >
                                            <option value="Low">Low</option>
                                            <option value="Medium">Medium</option>
                                            <option value="High">High</option>
                                            <option value="Critical">Critical</option>
                                        </select>
                                    </div>
                                    <div className="form-group">
                                        <label><AlertCircle size={14} /> Status</label>
                                        <select
                                            className="form-control"
                                            value={formData.status}
                                            onChange={e => setFormData({ ...formData, status: e.target.value })}
                                        >
                                            <option value="Pending">Pending</option>
                                            <option value="In Progress">In Progress</option>
                                            <option value="On Hold">On Hold</option>
                                            <option value="Completed">Completed</option>
                                        </select>
                                    </div>
                                </div>

                                <div className="form-group full-width">
                                    <label><FileText size={14} /> Task Data (JSON)</label>
                                    <textarea
                                        className="form-control"
                                        rows="4"
                                        value={formData.task_data}
                                        onChange={e => setFormData({ ...formData, task_data: e.target.value })}
                                        placeholder='{"key": "value"}'
                                    />
                                </div>

                                <div className="form-group full-width">
                                    <label><CloudUpload size={14} /> Attachments</label>
                                    <div
                                        className="file-drop-zone"
                                        onDrop={handleFileDrop}
                                        onDragOver={e => e.preventDefault()}
                                    >
                                        <CloudUpload size={32} />
                                        <p>Drag files here or click to browse</p>
                                        <input
                                            type="file"
                                            multiple
                                            onChange={handleFileSelect}
                                            style={{ display: 'none' }}
                                            id="file-input"
                                        />
                                        <label htmlFor="file-input" className="btn btn-secondary" style={{ marginTop: '8px' }}>
                                            Browse Files
                                        </label>
                                    </div>
                                    {selectedFiles.length > 0 && (
                                        <div className="selected-files">
                                            {selectedFiles.map((file, i) => (
                                                <div key={i} className="file-chip">
                                                    <FileText size={14} />
                                                    {file.name}
                                                    <button type="button" onClick={() => removeFile(i)}>
                                                        <X size={12} />
                                                    </button>
                                                </div>
                                            ))}
                                        </div>
                                    )}
                                </div>
                            </div>

                            <div className="modal-footer">
                                <button type="button" className="btn btn-secondary" onClick={closeModal}>
                                    Cancel
                                </button>
                                <button type="submit" className="btn btn-primary">
                                    <Save size={16} />
                                    {currentTask ? 'Update Task' : 'Create Task'}
                                </button>
                            </div>
                        </form>
                    </div>
                </div>
            )}

            {/* View Task Modal */}
            {viewModalOpen && viewTask && (
                <div className="modal-overlay" onClick={closeViewModal}>
                    <div className="modal" onClick={e => e.stopPropagation()}>
                        <div className="modal-header">
                            <h2><Eye size={20} /> Task Details</h2>
                            <button className="modal-close" onClick={closeViewModal}>
                                <X size={18} />
                            </button>
                        </div>
                        <div className="modal-body view-mode">
                            <div className="view-grid">
                                <div className="view-item">
                                    <label>Task Name</label>
                                    <span>{viewTask.task_name}</span>
                                </div>
                                <div className="view-item">
                                    <label>Task ID</label>
                                    <span>#{viewTask.task_id}</span>
                                </div>
                                <div className="view-item">
                                    <label>Assigned From</label>
                                    <span>{viewTask.assigned_from_dept_name} - {viewTask.assigned_from_user_name}</span>
                                </div>
                                <div className="view-item">
                                    <label>Allocated To</label>
                                    <span>{viewTask.allocated_to_dept_name} - {viewTask.allocated_to_user_name}</span>
                                </div>
                                <div className="view-item">
                                    <label>Assigned Date</label>
                                    <span>{viewTask.assigned_date || '-'}</span>
                                </div>
                                <div className="view-item">
                                    <label>Completion Date</label>
                                    <span>{viewTask.completion_date || '-'}</span>
                                </div>
                                <div className="view-item">
                                    <label>Priority</label>
                                    <span className="badge" style={{
                                        background: `${getPriorityColor(viewTask.priority)}20`,
                                        color: getPriorityColor(viewTask.priority)
                                    }}>
                                        {viewTask.priority}
                                    </span>
                                </div>
                                <div className="view-item">
                                    <label>Status</label>
                                    <span className={`badge ${getStatusBadge(viewTask.status)}`}>{viewTask.status}</span>
                                </div>
                            </div>
                            {viewTask.task_data && (
                                <div className="view-item full-width">
                                    <label>Task Data</label>
                                    <pre>{JSON.stringify(viewTask.task_data, null, 2)}</pre>
                                </div>
                            )}
                            {viewTask.documents && viewTask.documents.length > 0 && (
                                <div className="view-item full-width">
                                    <label>Documents</label>
                                    <div className="doc-list">
                                        {viewTask.documents.map(doc => (
                                            <a key={doc.doc_id} href={`/uploads/${doc.doc_path}`} target="_blank" className="doc-link">
                                                <FileText size={14} /> {doc.doc_name}
                                            </a>
                                        ))}
                                    </div>
                                </div>
                            )}
                        </div>
                    </div>
                </div>
            )}
        </div>
    )
}

export default Dashboard
