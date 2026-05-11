import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
    Shield, Building2, Users, Mail, Lock, Plus, Trash2,
    Eye, LogOut, AlertCircle, CheckCircle, RefreshCw,
    ChevronRight, Settings, ClipboardList, Edit2, Key,
    UserPlus, X, Power, Briefcase, Bot
} from 'lucide-react'

function AdminManage() {
    const navigate = useNavigate()
    const [isLoggedIn, setIsLoggedIn] = useState(false)
    const [email, setEmail] = useState('')
    const [password, setPassword] = useState('')
    const [error, setError] = useState('')
    const [success, setSuccess] = useState('')
    const [loading, setLoading] = useState(false)
    const [companies, setCompanies] = useState([])
    const [showCreateModal, setShowCreateModal] = useState(false)
    const [selectedCompany, setSelectedCompany] = useState(null)
    const [adminInfo, setAdminInfo] = useState(null)
    const [activeTab, setActiveTab] = useState('users')

    // Modals
    const [showEditCompany, setShowEditCompany] = useState(false)
    const [showAddUser, setShowAddUser] = useState(false)
    const [showEditUser, setShowEditUser] = useState(null)
    const [showResetPassword, setShowResetPassword] = useState(null)
    const [showAddDept, setShowAddDept] = useState(false)

    // New company form
    const [newCompany, setNewCompany] = useState({
        company_name: '',
        company_code: '',
        company_email: '',
        admin_name: '',
        admin_email: '',
        admin_password: ''
    })

    // Edit company form
    const [editCompanyData, setEditCompanyData] = useState({
        company_name: '',
        company_code: '',
        company_email: ''
    })

    // New user form
    const [newUser, setNewUser] = useState({
        user_name: '',
        email: '',
        password: '',
        role: 'user',
        dept_id: null
    })

    // Edit user form
    const [editUserData, setEditUserData] = useState({
        user_name: '',
        email: '',
        role: '',
        dept_id: null,
        is_active: true
    })

    // Reset password
    const [newPassword, setNewPassword] = useState('')

    // New department
    const [newDeptName, setNewDeptName] = useState('')

    useEffect(() => {
        const token = localStorage.getItem('admin_token')
        const admin = localStorage.getItem('admin_user')
        if (token && admin) {
            setIsLoggedIn(true)
            setAdminInfo(JSON.parse(admin))
            loadCompanies(token)
        }
    }, [])

    const getToken = () => localStorage.getItem('admin_token')

    const handleLogin = async (e) => {
        e.preventDefault()
        setError('')
        setLoading(true)

        try {
            const res = await fetch('/admin/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email, password })
            })

            const data = await res.json()

            if (!res.ok) {
                throw new Error(data.detail || 'Login failed')
            }

            localStorage.setItem('admin_token', data.access_token)
            localStorage.setItem('admin_user', JSON.stringify({
                admin_id: data.admin_id,
                username: data.username,
                email: data.email
            }))

            setIsLoggedIn(true)
            setAdminInfo({ username: data.username, email: data.email })
            loadCompanies(data.access_token)
        } catch (err) {
            setError(err.message)
        } finally {
            setLoading(false)
        }
    }

    const loadCompanies = async (token) => {
        try {
            const res = await fetch('/admin/companies', {
                headers: { 'Authorization': `Bearer ${token || getToken()}` }
            })
            const data = await res.json()
            setCompanies(data.companies || [])
        } catch (err) {
            console.error('Error loading companies:', err)
        }
    }

    const handleCreateCompany = async (e) => {
        e.preventDefault()
        setLoading(true)
        setError('')

        try {
            const res = await fetch('/admin/companies', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${getToken()}`
                },
                body: JSON.stringify(newCompany)
            })

            const data = await res.json()

            if (!res.ok) {
                throw new Error(data.detail || 'Failed to create company')
            }

            setShowCreateModal(false)
            setNewCompany({
                company_name: '',
                company_code: '',
                company_email: '',
                admin_name: '',
                admin_email: '',
                admin_password: ''
            })
            loadCompanies()
            setSuccess('Company created successfully!')
            setTimeout(() => setSuccess(''), 3000)
        } catch (err) {
            setError(err.message)
        } finally {
            setLoading(false)
        }
    }

    const handleDeleteCompany = async (companyId) => {
        if (!confirm('Are you sure you want to delete this company? All data will be lost.')) return

        try {
            const res = await fetch(`/admin/companies/${companyId}`, {
                method: 'DELETE',
                headers: { 'Authorization': `Bearer ${getToken()}` }
            })

            if (!res.ok) {
                const data = await res.json()
                throw new Error(data.detail || 'Failed to delete company')
            }

            loadCompanies()
            setSuccess('Company deleted!')
            setTimeout(() => setSuccess(''), 3000)
        } catch (err) {
            alert(err.message)
        }
    }

    const viewCompanyDetails = async (companyId) => {
        try {
            const res = await fetch(`/admin/companies/${companyId}`, {
                headers: { 'Authorization': `Bearer ${getToken()}` }
            })
            const data = await res.json()
            setSelectedCompany(data)
            setActiveTab('users')
        } catch (err) {
            console.error('Error loading company details:', err)
        }
    }

    const handleToggleCompany = async (companyId) => {
        try {
            const res = await fetch(`/admin/companies/${companyId}/toggle`, {
                method: 'PATCH',
                headers: { 'Authorization': `Bearer ${getToken()}` }
            })
            const data = await res.json()
            loadCompanies()
            if (selectedCompany) viewCompanyDetails(companyId)
            setSuccess(data.is_active ? 'Company activated!' : 'Company deactivated!')
            setTimeout(() => setSuccess(''), 3000)
        } catch (err) {
            alert(err.message)
        }
    }

    const handleEditCompany = async (e) => {
        e.preventDefault()
        setLoading(true)
        try {
            const res = await fetch(`/admin/companies/${selectedCompany.company.company_id}`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${getToken()}`
                },
                body: JSON.stringify(editCompanyData)
            })
            if (!res.ok) throw new Error('Failed to update company')

            setShowEditCompany(false)
            viewCompanyDetails(selectedCompany.company.company_id)
            loadCompanies()
            setSuccess('Company updated!')
            setTimeout(() => setSuccess(''), 3000)
        } catch (err) {
            setError(err.message)
        } finally {
            setLoading(false)
        }
    }

    const handleAddUser = async (e) => {
        e.preventDefault()
        setLoading(true)
        try {
            const res = await fetch(`/admin/companies/${selectedCompany.company.company_id}/users`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${getToken()}`
                },
                body: JSON.stringify(newUser)
            })
            if (!res.ok) throw new Error('Failed to add user')

            setShowAddUser(false)
            setNewUser({ user_name: '', email: '', password: '', role: 'user', dept_id: null })
            viewCompanyDetails(selectedCompany.company.company_id)
            loadCompanies()
            setSuccess('User added!')
            setTimeout(() => setSuccess(''), 3000)
        } catch (err) {
            setError(err.message)
        } finally {
            setLoading(false)
        }
    }

    const handleUpdateUser = async (e) => {
        e.preventDefault()
        setLoading(true)
        try {
            const res = await fetch(`/admin/companies/${selectedCompany.company.company_id}/users/${showEditUser.user_id}`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${getToken()}`
                },
                body: JSON.stringify(editUserData)
            })
            if (!res.ok) throw new Error('Failed to update user')

            setShowEditUser(null)
            viewCompanyDetails(selectedCompany.company.company_id)
            setSuccess('User updated!')
            setTimeout(() => setSuccess(''), 3000)
        } catch (err) {
            setError(err.message)
        } finally {
            setLoading(false)
        }
    }

    const handleDeleteUser = async (userId) => {
        if (!confirm('Delete this user?')) return
        try {
            await fetch(`/admin/companies/${selectedCompany.company.company_id}/users/${userId}`, {
                method: 'DELETE',
                headers: { 'Authorization': `Bearer ${getToken()}` }
            })
            viewCompanyDetails(selectedCompany.company.company_id)
            loadCompanies()
            setSuccess('User deleted!')
            setTimeout(() => setSuccess(''), 3000)
        } catch (err) {
            alert(err.message)
        }
    }

    const handleResetPassword = async (e) => {
        e.preventDefault()
        setLoading(true)
        try {
            const res = await fetch(`/admin/companies/${selectedCompany.company.company_id}/users/${showResetPassword.user_id}/reset-password`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${getToken()}`
                },
                body: JSON.stringify({ new_password: newPassword })
            })
            if (!res.ok) throw new Error('Failed to reset password')

            setShowResetPassword(null)
            setNewPassword('')
            setSuccess('Password reset!')
            setTimeout(() => setSuccess(''), 3000)
        } catch (err) {
            setError(err.message)
        } finally {
            setLoading(false)
        }
    }

    const handleAddDepartment = async (e) => {
        e.preventDefault()
        setLoading(true)
        try {
            const res = await fetch(`/admin/companies/${selectedCompany.company.company_id}/departments`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${getToken()}`
                },
                body: JSON.stringify({ dept_name: newDeptName })
            })
            if (!res.ok) throw new Error('Failed to add department')

            setShowAddDept(false)
            setNewDeptName('')
            viewCompanyDetails(selectedCompany.company.company_id)
            setSuccess('Department added!')
            setTimeout(() => setSuccess(''), 3000)
        } catch (err) {
            setError(err.message)
        } finally {
            setLoading(false)
        }
    }

    const handleDeleteDepartment = async (deptId) => {
        if (!confirm('Delete this department? Users will be unassigned.')) return
        try {
            await fetch(`/admin/companies/${selectedCompany.company.company_id}/departments/${deptId}`, {
                method: 'DELETE',
                headers: { 'Authorization': `Bearer ${getToken()}` }
            })
            viewCompanyDetails(selectedCompany.company.company_id)
            setSuccess('Department deleted!')
            setTimeout(() => setSuccess(''), 3000)
        } catch (err) {
            alert(err.message)
        }
    }

    const handleLogout = () => {
        localStorage.removeItem('admin_token')
        localStorage.removeItem('admin_user')
        setIsLoggedIn(false)
        setAdminInfo(null)
        setCompanies([])
    }

    const openEditCompany = () => {
        setEditCompanyData({
            company_name: selectedCompany.company.company_name,
            company_code: selectedCompany.company.company_code,
            company_email: selectedCompany.company.company_email
        })
        setShowEditCompany(true)
    }

    const openEditUser = (user) => {
        setEditUserData({
            user_name: user.user_name,
            email: user.email,
            role: user.role || 'user',
            dept_id: user.dept_id,
            is_active: user.is_active !== false
        })
        setShowEditUser(user)
    }

    if (!isLoggedIn) {
        return (
            <div className="admin-login-page">
                <div className="admin-login-container">
                    <div className="admin-login-header">
                        <div className="admin-login-logo">
                            <Shield size={56} />
                        </div>
                        <h1>Admin Panel</h1>
                        <p>Super Admin Access Only</p>
                    </div>

                    <form onSubmit={handleLogin} className="admin-login-form">
                        {error && (
                            <div className="login-error">
                                <AlertCircle size={18} />
                                <span>{error}</span>
                            </div>
                        )}

                        <div className="login-field">
                            <label><Mail size={16} /> Email</label>
                            <input
                                type="email"
                                value={email}
                                onChange={(e) => setEmail(e.target.value)}
                                placeholder="Admin email"
                                required
                            />
                        </div>

                        <div className="login-field">
                            <label><Lock size={16} /> Password</label>
                            <input
                                type="password"
                                value={password}
                                onChange={(e) => setPassword(e.target.value)}
                                placeholder="Admin password"
                                required
                            />
                        </div>

                        <button type="submit" className="admin-login-btn" disabled={loading}>
                            {loading ? 'Signing in...' : 'Sign In as Admin'}
                        </button>
                    </form>
                </div>
            </div>
        )
    }

    return (
        <div className="admin-panel">
            {/* Success Toast */}
            {success && (
                <div className="success-toast">
                    <CheckCircle size={18} />
                    <span>{success}</span>
                </div>
            )}

            {/* Header */}
            <header className="admin-header">
                <div className="admin-header-left">
                    <Shield size={28} />
                    <h1>Admin Panel</h1>
                </div>
                <div className="admin-header-right">
                    <span className="admin-user">
                        <Settings size={16} />
                        {adminInfo?.username || 'Admin'}
                    </span>
                    <button className="admin-btn-secondary" onClick={() => navigate('/automations')} style={{ marginRight: '0.5rem' }}>
                        <Bot size={16} />
                        Automations
                    </button>
                    <button className="admin-logout-btn" onClick={handleLogout}>
                        <LogOut size={16} />
                        Logout
                    </button>
                </div>
            </header>

            {/* Main Content */}
            <main className="admin-main">
                {/* Stats */}
                <div className="admin-stats">
                    <div className="admin-stat-card">
                        <Building2 size={32} />
                        <div>
                            <h3>{companies.length}</h3>
                            <p>Companies</p>
                        </div>
                    </div>
                    <div className="admin-stat-card">
                        <Users size={32} />
                        <div>
                            <h3>{companies.reduce((sum, c) => sum + (c.user_count || 0), 0)}</h3>
                            <p>Total Users</p>
                        </div>
                    </div>
                    <div className="admin-stat-card">
                        <ClipboardList size={32} />
                        <div>
                            <h3>{companies.reduce((sum, c) => sum + (c.task_count || 0), 0)}</h3>
                            <p>Total Tasks</p>
                        </div>
                    </div>
                    <div className="admin-stat-card" onClick={() => navigate('/automations')} style={{ cursor: 'pointer' }}>
                        <Bot size={32} />
                        <div>
                            <h3>Manage</h3>
                            <p>Automations</p>
                        </div>
                    </div>
                </div>

                {/* Company List */}
                <div className="admin-section">
                    <div className="admin-section-header">
                        <h2><Building2 size={20} /> Companies</h2>
                        <div className="admin-section-actions">
                            <button className="admin-btn-secondary" onClick={() => loadCompanies()}>
                                <RefreshCw size={16} /> Refresh
                            </button>
                            <button className="admin-btn-primary" onClick={() => setShowCreateModal(true)}>
                                <Plus size={16} /> Add Company
                            </button>
                        </div>
                    </div>

                    <div className="admin-company-list">
                        {companies.length === 0 ? (
                            <div className="admin-empty">
                                <Building2 size={48} strokeWidth={1} />
                                <p>No companies yet. Create your first company!</p>
                            </div>
                        ) : (
                            companies.map(company => (
                                <div key={company.company_id} className={`admin-company-card ${!company.is_active ? 'inactive' : ''}`}>
                                    <div className="company-card-main">
                                        <div className="company-info">
                                            <h3>
                                                {company.company_name}
                                                {!company.is_active && <span className="status-badge inactive">Inactive</span>}
                                            </h3>
                                            <span className="company-code">{company.company_code}</span>
                                        </div>
                                        <div className="company-stats">
                                            <span><Users size={14} /> {company.user_count} users</span>
                                            <span><ClipboardList size={14} /> {company.task_count} tasks</span>
                                        </div>
                                    </div>
                                    <div className="company-card-actions">
                                        <button
                                            className={`icon-btn ${company.is_active ? 'active' : 'inactive'}`}
                                            onClick={() => handleToggleCompany(company.company_id)}
                                            title={company.is_active ? 'Disable' : 'Enable'}
                                        >
                                            <Power size={16} />
                                        </button>
                                        <button className="icon-btn view" onClick={() => viewCompanyDetails(company.company_id)}>
                                            <Eye size={16} />
                                        </button>
                                        <button className="icon-btn delete" onClick={() => handleDeleteCompany(company.company_id)}>
                                            <Trash2 size={16} />
                                        </button>
                                    </div>
                                </div>
                            ))
                        )}
                    </div>
                </div>

                {/* Company Details Modal */}
                {selectedCompany && (
                    <div className="modal-overlay" onClick={() => setSelectedCompany(null)}>
                        <div className="admin-modal large-modal" onClick={e => e.stopPropagation()}>
                            <div className="admin-modal-header">
                                <div className="modal-title-row">
                                    <h2>{selectedCompany.company?.company_name}</h2>
                                    <span className={`status-badge ${selectedCompany.company?.is_active ? 'active' : 'inactive'}`}>
                                        {selectedCompany.company?.is_active ? 'Active' : 'Inactive'}
                                    </span>
                                </div>
                                <div className="modal-header-actions">
                                    <button className="icon-btn edit" onClick={openEditCompany} title="Edit Company">
                                        <Edit2 size={16} />
                                    </button>
                                    <button onClick={() => setSelectedCompany(null)}>&times;</button>
                                </div>
                            </div>

                            {/* Tabs */}
                            <div className="modal-tabs">
                                <button
                                    className={activeTab === 'users' ? 'active' : ''}
                                    onClick={() => setActiveTab('users')}
                                >
                                    <Users size={16} /> Users ({selectedCompany.users?.length || 0})
                                </button>
                                <button
                                    className={activeTab === 'departments' ? 'active' : ''}
                                    onClick={() => setActiveTab('departments')}
                                >
                                    <Briefcase size={16} /> Departments ({selectedCompany.departments?.length || 0})
                                </button>
                            </div>

                            <div className="admin-modal-body">
                                {activeTab === 'users' && (
                                    <div className="company-detail-section">
                                        <div className="section-header">
                                            <h3>Users</h3>
                                            <button className="admin-btn-sm" onClick={() => setShowAddUser(true)}>
                                                <UserPlus size={14} /> Add User
                                            </button>
                                        </div>
                                        <div className="user-list">
                                            {selectedCompany.users?.length === 0 ? (
                                                <p className="empty-text">No users in this company</p>
                                            ) : (
                                                selectedCompany.users?.map(user => (
                                                    <div key={user.user_id} className="user-item">
                                                        <div className="user-info">
                                                            <span className="user-name">{user.user_name}</span>
                                                            <span className="user-email">{user.email}</span>
                                                        </div>
                                                        <span className={`user-role ${user.role}`}>{user.role || 'user'}</span>
                                                        <div className="user-actions">
                                                            <button className="icon-btn-sm" onClick={() => setShowResetPassword(user)} title="Reset Password">
                                                                <Key size={14} />
                                                            </button>
                                                            <button className="icon-btn-sm" onClick={() => openEditUser(user)} title="Edit">
                                                                <Edit2 size={14} />
                                                            </button>
                                                            <button className="icon-btn-sm delete" onClick={() => handleDeleteUser(user.user_id)} title="Delete">
                                                                <Trash2 size={14} />
                                                            </button>
                                                        </div>
                                                    </div>
                                                ))
                                            )}
                                        </div>
                                    </div>
                                )}

                                {activeTab === 'departments' && (
                                    <div className="company-detail-section">
                                        <div className="section-header">
                                            <h3>Departments</h3>
                                            <button className="admin-btn-sm" onClick={() => setShowAddDept(true)}>
                                                <Plus size={14} /> Add Department
                                            </button>
                                        </div>
                                        <div className="dept-list">
                                            {selectedCompany.departments?.length === 0 ? (
                                                <p className="empty-text">No departments in this company</p>
                                            ) : (
                                                selectedCompany.departments?.map(dept => (
                                                    <div key={dept.dept_id} className="dept-item">
                                                        <span className="dept-badge">{dept.dept_name}</span>
                                                        <button className="icon-btn-sm delete" onClick={() => handleDeleteDepartment(dept.dept_id)}>
                                                            <X size={14} />
                                                        </button>
                                                    </div>
                                                ))
                                            )}
                                        </div>
                                    </div>
                                )}
                            </div>
                        </div>
                    </div>
                )}

                {/* Edit Company Modal */}
                {showEditCompany && (
                    <div className="modal-overlay" onClick={() => setShowEditCompany(false)}>
                        <div className="admin-modal small-modal" onClick={e => e.stopPropagation()}>
                            <div className="admin-modal-header">
                                <h2><Edit2 size={18} /> Edit Company</h2>
                                <button onClick={() => setShowEditCompany(false)}>&times;</button>
                            </div>
                            <form onSubmit={handleEditCompany} className="admin-modal-body">
                                <div className="form-field">
                                    <label>Company Name</label>
                                    <input
                                        type="text"
                                        value={editCompanyData.company_name}
                                        onChange={e => setEditCompanyData({ ...editCompanyData, company_name: e.target.value })}
                                        required
                                    />
                                </div>
                                <div className="form-field">
                                    <label>Company Code</label>
                                    <input
                                        type="text"
                                        value={editCompanyData.company_code}
                                        onChange={e => setEditCompanyData({ ...editCompanyData, company_code: e.target.value.toUpperCase() })}
                                    />
                                </div>
                                <div className="form-field">
                                    <label>Company Email</label>
                                    <input
                                        type="email"
                                        value={editCompanyData.company_email}
                                        onChange={e => setEditCompanyData({ ...editCompanyData, company_email: e.target.value })}
                                    />
                                </div>
                                <div className="form-actions">
                                    <button type="button" className="btn-cancel" onClick={() => setShowEditCompany(false)}>Cancel</button>
                                    <button type="submit" className="btn-create" disabled={loading}>
                                        {loading ? 'Saving...' : 'Save Changes'}
                                    </button>
                                </div>
                            </form>
                        </div>
                    </div>
                )}

                {/* Add User Modal */}
                {showAddUser && (
                    <div className="modal-overlay" onClick={() => setShowAddUser(false)}>
                        <div className="admin-modal small-modal" onClick={e => e.stopPropagation()}>
                            <div className="admin-modal-header">
                                <h2><UserPlus size={18} /> Add User</h2>
                                <button onClick={() => setShowAddUser(false)}>&times;</button>
                            </div>
                            <form onSubmit={handleAddUser} className="admin-modal-body">
                                <div className="form-field">
                                    <label>Name</label>
                                    <input
                                        type="text"
                                        value={newUser.user_name}
                                        onChange={e => setNewUser({ ...newUser, user_name: e.target.value })}
                                        placeholder="User name"
                                        required
                                    />
                                </div>
                                <div className="form-field">
                                    <label>Email (Login ID)</label>
                                    <input
                                        type="email"
                                        value={newUser.email}
                                        onChange={e => setNewUser({ ...newUser, email: e.target.value })}
                                        placeholder="user@company.com"
                                        required
                                    />
                                </div>
                                <div className="form-field">
                                    <label>Password</label>
                                    <input
                                        type="password"
                                        value={newUser.password}
                                        onChange={e => setNewUser({ ...newUser, password: e.target.value })}
                                        placeholder="Password"
                                        required
                                    />
                                </div>
                                <div className="form-row">
                                    <div className="form-field">
                                        <label>Role</label>
                                        <select
                                            value={newUser.role}
                                            onChange={e => setNewUser({ ...newUser, role: e.target.value })}
                                        >
                                            <option value="user">User</option>
                                            <option value="admin">Admin</option>
                                        </select>
                                    </div>
                                    <div className="form-field">
                                        <label>Department</label>
                                        <select
                                            value={newUser.dept_id || ''}
                                            onChange={e => setNewUser({ ...newUser, dept_id: e.target.value ? parseInt(e.target.value) : null })}
                                        >
                                            <option value="">No Department</option>
                                            {selectedCompany?.departments?.map(d => (
                                                <option key={d.dept_id} value={d.dept_id}>{d.dept_name}</option>
                                            ))}
                                        </select>
                                    </div>
                                </div>
                                <div className="form-actions">
                                    <button type="button" className="btn-cancel" onClick={() => setShowAddUser(false)}>Cancel</button>
                                    <button type="submit" className="btn-create" disabled={loading}>
                                        {loading ? 'Adding...' : 'Add User'}
                                    </button>
                                </div>
                            </form>
                        </div>
                    </div>
                )}

                {/* Edit User Modal */}
                {showEditUser && (
                    <div className="modal-overlay" onClick={() => setShowEditUser(null)}>
                        <div className="admin-modal small-modal" onClick={e => e.stopPropagation()}>
                            <div className="admin-modal-header">
                                <h2><Edit2 size={18} /> Edit User</h2>
                                <button onClick={() => setShowEditUser(null)}>&times;</button>
                            </div>
                            <form onSubmit={handleUpdateUser} className="admin-modal-body">
                                <div className="form-field">
                                    <label>Name</label>
                                    <input
                                        type="text"
                                        value={editUserData.user_name}
                                        onChange={e => setEditUserData({ ...editUserData, user_name: e.target.value })}
                                        required
                                    />
                                </div>
                                <div className="form-field">
                                    <label>Email</label>
                                    <input
                                        type="email"
                                        value={editUserData.email}
                                        onChange={e => setEditUserData({ ...editUserData, email: e.target.value })}
                                        required
                                    />
                                </div>
                                <div className="form-row">
                                    <div className="form-field">
                                        <label>Role</label>
                                        <select
                                            value={editUserData.role}
                                            onChange={e => setEditUserData({ ...editUserData, role: e.target.value })}
                                        >
                                            <option value="user">User</option>
                                            <option value="admin">Admin</option>
                                        </select>
                                    </div>
                                    <div className="form-field">
                                        <label>Department</label>
                                        <select
                                            value={editUserData.dept_id || ''}
                                            onChange={e => setEditUserData({ ...editUserData, dept_id: e.target.value ? parseInt(e.target.value) : null })}
                                        >
                                            <option value="">No Department</option>
                                            {selectedCompany?.departments?.map(d => (
                                                <option key={d.dept_id} value={d.dept_id}>{d.dept_name}</option>
                                            ))}
                                        </select>
                                    </div>
                                </div>
                                <div className="form-field">
                                    <label className="checkbox-label">
                                        <input
                                            type="checkbox"
                                            checked={editUserData.is_active}
                                            onChange={e => setEditUserData({ ...editUserData, is_active: e.target.checked })}
                                        />
                                        Active User
                                    </label>
                                </div>
                                <div className="form-actions">
                                    <button type="button" className="btn-cancel" onClick={() => setShowEditUser(null)}>Cancel</button>
                                    <button type="submit" className="btn-create" disabled={loading}>
                                        {loading ? 'Saving...' : 'Save Changes'}
                                    </button>
                                </div>
                            </form>
                        </div>
                    </div>
                )}

                {/* Reset Password Modal */}
                {showResetPassword && (
                    <div className="modal-overlay" onClick={() => setShowResetPassword(null)}>
                        <div className="admin-modal small-modal" onClick={e => e.stopPropagation()}>
                            <div className="admin-modal-header">
                                <h2><Key size={18} /> Reset Password</h2>
                                <button onClick={() => setShowResetPassword(null)}>&times;</button>
                            </div>
                            <form onSubmit={handleResetPassword} className="admin-modal-body">
                                <p className="modal-info">Reset password for: <strong>{showResetPassword.user_name}</strong></p>
                                <div className="form-field">
                                    <label>New Password</label>
                                    <input
                                        type="password"
                                        value={newPassword}
                                        onChange={e => setNewPassword(e.target.value)}
                                        placeholder="Enter new password"
                                        required
                                    />
                                </div>
                                <div className="form-actions">
                                    <button type="button" className="btn-cancel" onClick={() => setShowResetPassword(null)}>Cancel</button>
                                    <button type="submit" className="btn-create" disabled={loading}>
                                        {loading ? 'Resetting...' : 'Reset Password'}
                                    </button>
                                </div>
                            </form>
                        </div>
                    </div>
                )}

                {/* Add Department Modal */}
                {showAddDept && (
                    <div className="modal-overlay" onClick={() => setShowAddDept(false)}>
                        <div className="admin-modal small-modal" onClick={e => e.stopPropagation()}>
                            <div className="admin-modal-header">
                                <h2><Briefcase size={18} /> Add Department</h2>
                                <button onClick={() => setShowAddDept(false)}>&times;</button>
                            </div>
                            <form onSubmit={handleAddDepartment} className="admin-modal-body">
                                <div className="form-field">
                                    <label>Department Name</label>
                                    <input
                                        type="text"
                                        value={newDeptName}
                                        onChange={e => setNewDeptName(e.target.value)}
                                        placeholder="e.g., Sales, Marketing"
                                        required
                                    />
                                </div>
                                <div className="form-actions">
                                    <button type="button" className="btn-cancel" onClick={() => setShowAddDept(false)}>Cancel</button>
                                    <button type="submit" className="btn-create" disabled={loading}>
                                        {loading ? 'Adding...' : 'Add Department'}
                                    </button>
                                </div>
                            </form>
                        </div>
                    </div>
                )}

                {/* Create Company Modal */}
                {showCreateModal && (
                    <div className="modal-overlay" onClick={() => setShowCreateModal(false)}>
                        <div className="admin-modal create-modal" onClick={e => e.stopPropagation()}>
                            <div className="admin-modal-header">
                                <h2><Plus size={20} /> Create New Company</h2>
                                <button onClick={() => setShowCreateModal(false)}>&times;</button>
                            </div>
                            <form onSubmit={handleCreateCompany} className="admin-modal-body">
                                {error && (
                                    <div className="login-error">
                                        <AlertCircle size={18} />
                                        <span>{error}</span>
                                    </div>
                                )}

                                <div className="form-section">
                                    <h3>Company Details</h3>
                                    <div className="form-row">
                                        <div className="form-field">
                                            <label>Company Name</label>
                                            <input
                                                type="text"
                                                value={newCompany.company_name}
                                                onChange={e => setNewCompany({ ...newCompany, company_name: e.target.value })}
                                                placeholder="e.g., ABC Transport"
                                                required
                                            />
                                        </div>
                                        <div className="form-field">
                                            <label>Company Code (Optional)</label>
                                            <input
                                                type="text"
                                                value={newCompany.company_code}
                                                onChange={e => setNewCompany({ ...newCompany, company_code: e.target.value.toUpperCase() })}
                                                placeholder="e.g., ABC"
                                                maxLength={10}
                                            />
                                        </div>
                                    </div>
                                    <div className="form-field">
                                        <label>Company Email</label>
                                        <input
                                            type="email"
                                            value={newCompany.company_email}
                                            onChange={e => setNewCompany({ ...newCompany, company_email: e.target.value })}
                                            placeholder="company@example.com"
                                            required
                                        />
                                    </div>
                                </div>

                                <div className="form-section">
                                    <h3>Admin User (First Login)</h3>
                                    <div className="form-field">
                                        <label>Admin Name</label>
                                        <input
                                            type="text"
                                            value={newCompany.admin_name}
                                            onChange={e => setNewCompany({ ...newCompany, admin_name: e.target.value })}
                                            placeholder="Admin name"
                                            required
                                        />
                                    </div>
                                    <div className="form-field">
                                        <label>Admin Email (Login ID)</label>
                                        <input
                                            type="email"
                                            value={newCompany.admin_email}
                                            onChange={e => setNewCompany({ ...newCompany, admin_email: e.target.value })}
                                            placeholder="admin@company.com"
                                            required
                                        />
                                    </div>
                                    <div className="form-field">
                                        <label>Admin Password</label>
                                        <input
                                            type="password"
                                            value={newCompany.admin_password}
                                            onChange={e => setNewCompany({ ...newCompany, admin_password: e.target.value })}
                                            placeholder="Password"
                                            required
                                        />
                                    </div>
                                </div>

                                <div className="form-actions">
                                    <button type="button" className="btn-cancel" onClick={() => setShowCreateModal(false)}>
                                        Cancel
                                    </button>
                                    <button type="submit" className="btn-create" disabled={loading}>
                                        {loading ? 'Creating...' : 'Create Company'}
                                    </button>
                                </div>
                            </form>
                        </div>
                    </div>
                )}
            </main>
        </div>
    )
}

export default AdminManage
