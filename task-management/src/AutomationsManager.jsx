import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
    Bot, Upload, Trash2, Edit2, RefreshCw, Plus,
    Download, Building2, CheckCircle, AlertCircle,
    ChevronDown, X, FileCode, ArrowLeft, Shield
} from 'lucide-react'

const API_BASE = import.meta.env.VITE_API_URL || ''

function AutomationsManager() {
    const navigate = useNavigate()
    const [automations, setAutomations] = useState([])
    const [companies, setCompanies] = useState([])
    const [selectedCompany, setSelectedCompany] = useState('all')
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState('')
    const [success, setSuccess] = useState('')
    const [isLoggedIn, setIsLoggedIn] = useState(false)

    // Modal states
    const [showUploadModal, setShowUploadModal] = useState(false)
    const [showEditModal, setShowEditModal] = useState(null)
    const [showConfirmModal, setShowConfirmModal] = useState(false)

    // Companies for dropdown (all companies from admin)
    const [allCompanies, setAllCompanies] = useState([])

    // Upload form
    const [uploadData, setUploadData] = useState({
        company_id: '',
        automation_id: '',
        name: '',
        description: '',
        task_type: '',
        version: '1.0.0',
        automation_mode: 'event',  // 'event' or 'schedule'
        script_file: null
    })

    useEffect(() => {
        const token = localStorage.getItem('admin_token')
        if (token) {
            setIsLoggedIn(true)
            loadAutomations()
            loadCompanies()
        }
    }, [])

    const getToken = () => localStorage.getItem('admin_token')

    const loadAutomations = async (companyFilter = null) => {
        setLoading(true)
        try {
            let url = `${API_BASE}/api/automations/list`
            if (companyFilter && companyFilter !== 'all') {
                url += `?company_id=${companyFilter}`
            }

            const res = await fetch(url, {
                headers: { 'Authorization': `Bearer ${getToken()}` }
            })

            if (!res.ok) throw new Error('Failed to load automations')

            const data = await res.json()
            setAutomations(data.automations || [])
        } catch (err) {
            setError(err.message)
        } finally {
            setLoading(false)
        }
    }

    const loadCompanies = async () => {
        try {
            // Load companies that have automations for stats
            const res = await fetch(`${API_BASE}/api/automations/admin/companies`, {
                headers: { 'Authorization': `Bearer ${getToken()}` }
            })
            if (res.ok) {
                const data = await res.json()
                const apiCompanies = data.companies || []

                // If API returns companies, use them
                if (apiCompanies.length > 0) {
                    setCompanies(apiCompanies)
                }
            }

            // Also load all companies from admin API for dropdown
            const adminRes = await fetch(`${API_BASE}/admin/companies`, {
                headers: { 'Authorization': `Bearer ${getToken()}` }
            })
            if (adminRes.ok) {
                const adminData = await adminRes.json()
                setAllCompanies(adminData.companies || [])
            }
        } catch (err) {
            console.error('Failed to load companies:', err)
        }
    }

    // Extract companies from automations list (fallback for company filter)
    const getCompaniesFromAutomations = () => {
        const uniqueCompanies = {}
        automations.forEach(a => {
            if (a.company_id && !uniqueCompanies[a.company_id]) {
                uniqueCompanies[a.company_id] = {
                    company_id: a.company_id,
                    automation_count: 0
                }
            }
            if (a.company_id) {
                uniqueCompanies[a.company_id].automation_count++
            }
        })
        return Object.values(uniqueCompanies)
    }

    // Use API companies if available, otherwise extract from automations
    const displayCompanies = companies.length > 0 ? companies : getCompaniesFromAutomations()


    const handleCompanyFilter = (companyId) => {
        setSelectedCompany(companyId)
        loadAutomations(companyId)
    }

    const handleUpload = async (e) => {
        e.preventDefault()
        // Show confirmation dialog instead of uploading directly
        setShowConfirmModal(true)
    }

    const handleConfirmUpload = async () => {
        setShowConfirmModal(false)
        setLoading(true)
        setError('')

        try {
            const formData = new FormData()
            formData.append('company_id', uploadData.company_id)
            formData.append('automation_id', uploadData.automation_id)
            formData.append('name', uploadData.name)
            formData.append('description', uploadData.description)
            formData.append('task_type', uploadData.task_type)
            formData.append('version', uploadData.version)
            formData.append('automation_mode', uploadData.automation_mode)
            formData.append('script_file', uploadData.script_file)

            const res = await fetch(`${API_BASE}/api/automations/upload`, {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${getToken()}` },
                body: formData
            })

            if (!res.ok) {
                const data = await res.json()
                throw new Error(data.detail || 'Upload failed')
            }

            setShowUploadModal(false)
            setUploadData({
                company_id: '',
                automation_id: '',
                name: '',
                description: '',
                task_type: '',
                version: '1.0.0',
                automation_mode: 'event',
                script_file: null
            })
            loadAutomations(selectedCompany)
            loadCompanies()
            setSuccess('Automation uploaded successfully!')
            setTimeout(() => setSuccess(''), 3000)
        } catch (err) {
            setError(err.message)
        } finally {
            setLoading(false)
        }
    }

    const handleUpdate = async (e) => {
        e.preventDefault()
        setLoading(true)
        setError('')

        try {
            const params = new URLSearchParams()
            if (showEditModal.name) params.append('name', showEditModal.name)
            if (showEditModal.description) params.append('description', showEditModal.description)
            if (showEditModal.version) params.append('version', showEditModal.version)

            const res = await fetch(
                `${API_BASE}/api/automations/${showEditModal.company_id}/${showEditModal.id}?${params.toString()}`,
                {
                    method: 'PUT',
                    headers: { 'Authorization': `Bearer ${getToken()}` }
                }
            )

            if (!res.ok) throw new Error('Update failed')

            setShowEditModal(null)
            loadAutomations(selectedCompany)
            setSuccess('Automation updated!')
            setTimeout(() => setSuccess(''), 3000)
        } catch (err) {
            setError(err.message)
        } finally {
            setLoading(false)
        }
    }

    const handleDelete = async (companyId, automationId) => {
        if (!confirm(`Delete automation "${automationId}"? This cannot be undone.`)) return

        try {
            const res = await fetch(`${API_BASE}/api/automations/${companyId}/${automationId}`, {
                method: 'DELETE',
                headers: { 'Authorization': `Bearer ${getToken()}` }
            })

            if (!res.ok) throw new Error('Delete failed')

            loadAutomations(selectedCompany)
            loadCompanies()
            setSuccess('Automation deleted!')
            setTimeout(() => setSuccess(''), 3000)
        } catch (err) {
            setError(err.message)
        }
    }

    const formatBytes = (bytes) => {
        if (!bytes) return '0 B'
        if (bytes < 1024) return bytes + ' B'
        if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
        return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
    }

    const formatDate = (dateString) => {
        if (!dateString) return '-'
        return new Date(dateString).toLocaleDateString('en-US', {
            year: 'numeric',
            month: 'short',
            day: 'numeric'
        })
    }

    // Not logged in - show login prompt
    if (!isLoggedIn) {
        return (
            <div className="admin-login-page">
                <div className="admin-login-container">
                    <div className="admin-login-header">
                        <div className="admin-login-logo">
                            <Bot size={56} />
                        </div>
                        <h1>Automations Manager</h1>
                        <p>Admin access required</p>
                    </div>
                    <button
                        className="admin-login-btn"
                        onClick={() => navigate('/adminmanage')}
                        style={{ width: '100%', marginTop: '1rem' }}
                    >
                        Go to Admin Login
                    </button>
                </div>
            </div>
        )
    }

    return (
        <div className="admin-panel">
            {/* Success/Error Messages */}
            {success && (
                <div className="automation-toast success">
                    <CheckCircle size={18} />
                    <span>{success}</span>
                </div>
            )}
            {error && (
                <div className="automation-toast error">
                    <AlertCircle size={18} />
                    <span>{error}</span>
                    <button onClick={() => setError('')}><X size={14} /></button>
                </div>
            )}

            {/* Header */}
            <header className="admin-header">
                <div className="admin-header-left">
                    <button
                        onClick={() => navigate('/adminmanage')}
                        style={{ background: 'none', border: 'none', cursor: 'pointer', marginRight: '1rem' }}
                    >
                        <ArrowLeft size={24} color="#666" />
                    </button>
                    <Bot size={28} />
                    <h1>Automations Manager</h1>
                </div>
                <div className="admin-header-right">
                    <span className="admin-user">
                        <Shield size={16} />
                        Admin
                    </span>
                </div>
            </header>

            {/* Main Content */}
            <main className="admin-main">
                <div className="automations-tab">
                    {/* Header */}
                    <div className="automations-header">
                        <div className="automations-title">
                            <h2>Manage Automations</h2>
                        </div>
                        <div className="automations-actions">
                            <div className="company-filter">
                                <Building2 size={16} />
                                <select
                                    value={selectedCompany}
                                    onChange={(e) => handleCompanyFilter(e.target.value)}
                                >
                                    <option value="all">All Companies</option>
                                    {displayCompanies.map(c => (
                                        <option key={c.company_id} value={c.company_id}>
                                            {c.company_id.toUpperCase()} ({c.automation_count})
                                        </option>
                                    ))}
                                </select>
                                <ChevronDown size={14} className="select-arrow" />
                            </div>
                            <button className="btn btn-secondary" onClick={() => loadAutomations(selectedCompany)}>
                                <RefreshCw size={16} />
                                Refresh
                            </button>
                            <button className="btn btn-primary" onClick={() => setShowUploadModal(true)}>
                                <Upload size={16} />
                                Upload New
                            </button>
                        </div>
                    </div>

                    {/* Stats */}
                    <div className="automation-stats">
                        <div className="stat-item">
                            <span className="stat-value">{automations.length}</span>
                            <span className="stat-label">Automations</span>
                        </div>
                        <div className="stat-item">
                            <span className="stat-value">{displayCompanies.length}</span>
                            <span className="stat-label">Companies</span>
                        </div>
                    </div>

                    {/* Automations Grid */}
                    <div className="automations-grid">
                        {loading && automations.length === 0 ? (
                            <div className="loading-state">
                                <RefreshCw size={32} className="spinning" />
                                <p>Loading automations...</p>
                            </div>
                        ) : automations.length === 0 ? (
                            <div className="empty-state">
                                <Bot size={48} strokeWidth={1} />
                                <h3>No Automations Yet</h3>
                                <p>Upload your first automation script to get started.</p>
                                <button className="btn btn-primary" onClick={() => setShowUploadModal(true)}>
                                    <Plus size={16} />
                                    Upload Automation
                                </button>
                            </div>
                        ) : (
                            automations.map(auto => (
                                <div key={`${auto.company_id}-${auto.id}`} className="automation-card">
                                    <div className="automation-header">
                                        <div className="automation-icon">
                                            <FileCode size={24} />
                                        </div>
                                        <div className="automation-info">
                                            <h3>{auto.name}</h3>
                                            <span className="automation-id">{auto.id}</span>
                                        </div>
                                        <span className="version-badge">v{auto.version}</span>
                                    </div>

                                    <p className="automation-description">
                                        {auto.description || 'No description'}
                                    </p>

                                    <div className="automation-meta">
                                        <span className="company-badge">
                                            <Building2 size={12} />
                                            {auto.company_id}
                                        </span>
                                        <span className="task-type">{auto.task_type}</span>
                                        <span className="file-size">{formatBytes(auto.size_bytes)}</span>
                                    </div>

                                    <div className="automation-footer">
                                        <span className="updated-at">
                                            Updated: {formatDate(auto.updated_at)}
                                        </span>
                                        <div className="automation-actions">
                                            <button
                                                className="icon-btn"
                                                onClick={() => setShowEditModal(auto)}
                                                title="Edit"
                                            >
                                                <Edit2 size={14} />
                                            </button>
                                            <button
                                                className="icon-btn delete"
                                                onClick={() => handleDelete(auto.company_id, auto.id)}
                                                title="Delete"
                                            >
                                                <Trash2 size={14} />
                                            </button>
                                        </div>
                                    </div>
                                </div>
                            ))
                        )}
                    </div>
                </div>
            </main>

            {/* Upload Modal */}
            {showUploadModal && (
                <div className="modal-overlay" onClick={() => setShowUploadModal(false)}>
                    <div className="automation-modal" onClick={e => e.stopPropagation()}>
                        <div className="modal-header">
                            <h2><Upload size={20} /> Upload Automation</h2>
                            <button onClick={() => setShowUploadModal(false)}>&times;</button>
                        </div>
                        <form onSubmit={handleUpload} className="modal-body">
                            <div className="form-row">
                                <div className="form-field">
                                    <label>Company *</label>
                                    <select
                                        value={uploadData.company_id}
                                        onChange={e => setUploadData({ ...uploadData, company_id: e.target.value })}
                                        required
                                    >
                                        <option value="">Select Company</option>
                                        {allCompanies.map(c => (
                                            <option key={c.company_id} value={c.company_code.toLowerCase()}>
                                                {c.company_name} ({c.company_code})
                                            </option>
                                        ))}
                                    </select>
                                </div>
                                <div className="form-field">
                                    <label>Automation ID *</label>
                                    <input
                                        type="text"
                                        value={uploadData.automation_id}
                                        onChange={e => setUploadData({ ...uploadData, automation_id: e.target.value.toLowerCase().replace(/\s/g, '_') })}
                                        placeholder="e.g., party_transporter"
                                        required
                                    />
                                </div>
                            </div>

                            <div className="form-field">
                                <label>Display Name *</label>
                                <input
                                    type="text"
                                    value={uploadData.name}
                                    onChange={e => setUploadData({ ...uploadData, name: e.target.value })}
                                    placeholder="e.g., Party/Transporter Creation"
                                    required
                                />
                            </div>

                            <div className="form-field">
                                <label>Description</label>
                                <textarea
                                    value={uploadData.description}
                                    onChange={e => setUploadData({ ...uploadData, description: e.target.value })}
                                    placeholder="What does this automation do?"
                                    rows={2}
                                />
                            </div>

                            <div className="form-row">
                                <div className="form-field">
                                    <label>Task Type *</label>
                                    <input
                                        type="text"
                                        value={uploadData.task_type}
                                        onChange={e => setUploadData({ ...uploadData, task_type: e.target.value })}
                                        placeholder="e.g., party_transporter"
                                        required
                                    />
                                </div>
                                <div className="form-field">
                                    <label>Version *</label>
                                    <input
                                        type="text"
                                        value={uploadData.version}
                                        onChange={e => setUploadData({ ...uploadData, version: e.target.value })}
                                        placeholder="1.0.0"
                                        required
                                    />
                                </div>
                            </div>

                            <div className="form-field">
                                <label>Automation Mode *</label>
                                <div className="automation-mode-selector">
                                    <label className={`mode-option ${uploadData.automation_mode === 'event' ? 'selected' : ''}`}>
                                        <input
                                            type="radio"
                                            name="automation_mode"
                                            value="event"
                                            checked={uploadData.automation_mode === 'event'}
                                            onChange={e => setUploadData({ ...uploadData, automation_mode: e.target.value })}
                                        />
                                        <div className="mode-content">
                                            <strong>🎯 Event-Based</strong>
                                            <small>Runs once when task is assigned and accepted</small>
                                        </div>
                                    </label>
                                    <label className={`mode-option ${uploadData.automation_mode === 'schedule' ? 'selected' : ''}`}>
                                        <input
                                            type="radio"
                                            name="automation_mode"
                                            value="schedule"
                                            checked={uploadData.automation_mode === 'schedule'}
                                            onChange={e => setUploadData({ ...uploadData, automation_mode: e.target.value })}
                                        />
                                        <div className="mode-content">
                                            <strong>⏰ Schedule-Based</strong>
                                            <small>Runs repeatedly at user-defined intervals</small>
                                        </div>
                                    </label>
                                </div>
                            </div>

                            <div className="form-field">
                                <label>Python Script (.py) *</label>
                                <input
                                    type="file"
                                    accept=".py"
                                    onChange={e => setUploadData({ ...uploadData, script_file: e.target.files[0] })}
                                    required
                                />
                            </div>

                            <div className="form-actions">
                                <button type="button" className="btn-cancel" onClick={() => setShowUploadModal(false)}>
                                    Cancel
                                </button>
                                <button type="submit" className="btn-primary" disabled={loading}>
                                    {loading ? 'Uploading...' : 'Upload Automation'}
                                </button>
                            </div>
                        </form>
                    </div>
                </div>
            )}

            {/* Edit Modal */}
            {showEditModal && (
                <div className="modal-overlay" onClick={() => setShowEditModal(null)}>
                    <div className="automation-modal" onClick={e => e.stopPropagation()}>
                        <div className="modal-header">
                            <h2><Edit2 size={20} /> Edit Automation</h2>
                            <button onClick={() => setShowEditModal(null)}>&times;</button>
                        </div>
                        <form onSubmit={handleUpdate} className="modal-body">
                            <div className="form-field">
                                <label>Display Name</label>
                                <input
                                    type="text"
                                    value={showEditModal.name}
                                    onChange={e => setShowEditModal({ ...showEditModal, name: e.target.value })}
                                />
                            </div>

                            <div className="form-field">
                                <label>Description</label>
                                <textarea
                                    value={showEditModal.description || ''}
                                    onChange={e => setShowEditModal({ ...showEditModal, description: e.target.value })}
                                    rows={2}
                                />
                            </div>

                            <div className="form-field">
                                <label>Version</label>
                                <input
                                    type="text"
                                    value={showEditModal.version}
                                    onChange={e => setShowEditModal({ ...showEditModal, version: e.target.value })}
                                />
                            </div>

                            <div className="form-actions">
                                <button type="button" className="btn-cancel" onClick={() => setShowEditModal(null)}>
                                    Cancel
                                </button>
                                <button type="submit" className="btn-primary" disabled={loading}>
                                    {loading ? 'Saving...' : 'Save Changes'}
                                </button>
                            </div>
                        </form>
                    </div>
                </div>
            )}

            {/* Confirmation Modal */}
            {showConfirmModal && (
                <div className="modal-overlay" onClick={() => setShowConfirmModal(false)}>
                    <div className="automation-modal" onClick={e => e.stopPropagation()} style={{ maxWidth: '400px' }}>
                        <div className="modal-header">
                            <h2><AlertCircle size={20} /> Confirm Upload</h2>
                            <button onClick={() => setShowConfirmModal(false)}>&times;</button>
                        </div>
                        <div className="modal-body">
                            <p style={{ marginBottom: '1rem' }}>Are you sure you want to upload this automation?</p>
                            <div style={{ background: '#f5f5f5', padding: '1rem', borderRadius: '8px', marginBottom: '1rem' }}>
                                <p><strong>Company:</strong> {uploadData.company_id.toUpperCase()}</p>
                                <p><strong>Automation:</strong> {uploadData.name}</p>
                                <p><strong>Task Type:</strong> {uploadData.task_type}</p>
                                <p><strong>Version:</strong> {uploadData.version}</p>
                                {uploadData.script_file && <p><strong>File:</strong> {uploadData.script_file.name}</p>}
                            </div>
                            <div className="form-actions">
                                <button type="button" className="btn-cancel" onClick={() => setShowConfirmModal(false)}>
                                    Cancel
                                </button>
                                <button type="button" className="btn-primary" onClick={handleConfirmUpload} disabled={loading}>
                                    {loading ? 'Uploading...' : 'Confirm Upload'}
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            )}
        </div>
    )
}

export default AutomationsManager
