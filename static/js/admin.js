// Enhanced Admin Panel JavaScript with Session Hijacking Support
document.addEventListener('DOMContentLoaded', function() {
    // Check which admin page we're on and load appropriate data
    const path = window.location.pathname;
    
    if (path.includes('/admin/credentials')) {
        loadCredentials();
        setupCredentialFilters();
    } else if (path.includes('/admin/campaigns')) {
        loadAdminCampaigns();
    } else if (path.includes('/admin/settings')) {
        loadAdminSettings();
    } else if (path.includes('/admin/session-hijacking')) {
        loadHijackedSessions();
        setupSessionFilters();
    } else {
        loadAdminStats();
    }
    
    setupAdminEventListeners();
    setupRealTimeUpdates();
});

function setupAdminEventListeners() {
    // Password change form
    const passwordForm = document.getElementById('passwordForm');
    if (passwordForm) {
        passwordForm.addEventListener('submit', function(e) {
            e.preventDefault();
            changeAdminPassword();
        });
    }

    // Export buttons
    document.querySelectorAll('.export-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const format = this.dataset.format;
            exportAdminData(format);
        });
    });

    // Search functionality
    const searchInput = document.getElementById('searchCredentials');
    if (searchInput) {
        searchInput.addEventListener('input', debounce(filterCredentials, 300));
    }

    // Bulk actions
    const bulkAction = document.getElementById('bulkAction');
    if (bulkAction) {
        bulkAction.addEventListener('change', function() {
            if (this.value) {
                executeBulkAction(this.value);
                this.value = '';
            }
        });
    }
}

function setupRealTimeUpdates() {
    const socket = io();
    
    socket.on('new_capture', function(data) {
        if (window.location.pathname.includes('/admin/credentials') || 
            window.location.pathname.includes('/admin')) {
            showToast(`New capture from ${data.ip_address}`, 'success');
            if (window.location.pathname.includes('/admin/credentials')) {
                loadCredentials();
            }
        }
    });

    socket.on('session_hijacked', function(data) {
        if (window.location.pathname.includes('/admin/session-hijacking') || 
            window.location.pathname.includes('/admin')) {
            showToast(`Session hijacked from ${data.ip_address}`, 'warning');
            if (window.location.pathname.includes('/admin/session-hijacking')) {
                loadHijackedSessions();
            }
        }
    });
}

function loadAdminStats() {
    fetch('/api/admin/stats')
        .then(response => response.json())
        .then(data => {
            displayAdminStats(data);
        })
        .catch(error => console.error('Error loading admin stats:', error));
}

function displayAdminStats(stats) {
    // Update main stats cards
    document.getElementById('totalCredentials').textContent = stats.total_credentials.toLocaleString();
    document.getElementById('uniqueIPs').textContent = stats.unique_ips.toLocaleString();
    document.getElementById('totalCampaigns').textContent = stats.total_campaigns;
    document.getElementById('totalDomains').textContent = stats.total_domains;
    document.getElementById('serverUptime').textContent = stats.server_uptime;
    document.getElementById('cookieCaptureRate').textContent = stats.cookie_capture_rate + '%';
    document.getElementById('hijackedSessions').textContent = stats.credentials_with_cookies || 0;

    // Display daily activity chart
    displayDailyActivityChart(stats.daily_activity);

    // Display top campaigns
    const campaignsContainer = document.getElementById('topCampaigns');
    if (campaignsContainer) {
        campaignsContainer.innerHTML = stats.top_campaigns
            .map(campaign => `
                <div class="campaign-item">
                    <span class="campaign-name">${campaign.name}</span>
                    <span class="campaign-captures">${campaign.captures} captures</span>
                </div>
            `).join('');
    }

    // Update mini stats in header
    updateMiniStats(stats);
}

function displayDailyActivityChart(activity) {
    const container = document.getElementById('dailyActivityChart');
    if (!container) return;

    const ctx = container.getContext('2d');
    const labels = Object.keys(activity);
    const data = Object.values(activity);

    // Simple bar chart implementation
    const maxValue = Math.max(...data);
    const barWidth = (container.width - 40) / labels.length;

    ctx.clearRect(0, 0, container.width, container.height);
    
    // Draw bars
    labels.forEach((label, index) => {
        const barHeight = (data[index] / maxValue) * (container.height - 40);
        const x = 20 + index * barWidth;
        const y = container.height - barHeight - 20;

        ctx.fillStyle = '#3498db';
        ctx.fillRect(x, y, barWidth - 5, barHeight);

        // Label
        ctx.fillStyle = '#2c3e50';
        ctx.font = '10px Arial';
        ctx.fillText(label.substring(0, 3), x, container.height - 5);
        ctx.fillText(data[index], x, y - 5);
    });
}

function loadCredentials() {
    showLoading('credentialsContainer');
    
    fetch('/api/admin/credentials')
        .then(response => response.json())
        .then(data => {
            displayCredentials(data.credentials);
            window.currentCredentials = data.credentials; // Store for filtering
        })
        .catch(error => {
            console.error('Error loading credentials:', error);
            showError('credentialsContainer', 'Failed to load credentials');
        });
}

function displayCredentials(credentials) {
    const container = document.getElementById('credentialsContainer');
    if (!container) return;

    if (credentials.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-key fa-3x"></i>
                <h3>No Credentials Captured</h3>
                <p>Captured credentials will appear here.</p>
            </div>
        `;
        return;
    }

    container.innerHTML = `
        <div class="table-controls">
            <div class="search-box">
                <input type="text" id="searchCredentials" placeholder="Search credentials...">
                <i class="fas fa-search"></i>
            </div>
            <div class="table-actions">
                <select id="bulkAction" class="form-select">
                    <option value="">Bulk Actions</option>
                    <option value="delete">Delete Selected</option>
                    <option value="export">Export Selected</option>
                </select>
                <button class="btn btn-primary" onclick="exportCredentials('json')">
                    <i class="fas fa-download"></i> Export JSON
                </button>
                <button class="btn btn-primary" onclick="exportCredentials('csv')">
                    <i class="fas fa-file-csv"></i> Export CSV
                </button>
            </div>
        </div>
        
        <div class="table-responsive">
            <table class="table table-striped table-hover">
                <thead>
                    <tr>
                        <th><input type="checkbox" id="selectAll" onchange="toggleSelectAll(this)"></th>
                        <th>Timestamp</th>
                        <th>IP Address</th>
                        <th>Username</th>
                        <th>Password</th>
                        <th>Cookies</th>
                        <th>Session</th>
                        <th>Campaign</th>
                        <th>User Agent</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>
                    ${credentials.map(cred => `
                        <tr class="${cred.session_hijackable ? 'table-warning' : ''}">
                            <td><input type="checkbox" class="cred-checkbox" value="${cred.id}"></td>
                            <td>${formatTimestamp(cred.timestamp)}</td>
                            <td>
                                <span class="ip-address">${cred.ip_address}</span>
                                ${cred.has_cookies ? '<i class="fas fa-cookie text-success" title="Cookies Captured"></i>' : ''}
                            </td>
                            <td class="credential-field" onclick="copyToClipboard('${cred.username.replace(/'/g, "\\'")}')">
                                ${cred.username || '<em class="text-muted">No username</em>'}
                            </td>
                            <td class="credential-field" onclick="copyToClipboard('${cred.password.replace(/'/g, "\\'")}')">
                                ${cred.password ? '•'.repeat(Math.min(cred.password.length, 8)) : '<em class="text-muted">No password</em>'}
                            </td>
                            <td>
                                ${cred.has_cookies ? 
                                    `<span class="badge bg-success">${cred.server_cookies_count || 0}</span>` : 
                                    `<span class="badge bg-secondary">None</span>`}
                                ${cred.has_client_cookies ? `<span class="badge bg-info">Client</span>` : ''}
                            </td>
                            <td>
                                ${cred.session_hijackable ? 
                                    `<span class="badge bg-danger"><i class="fas fa-user-secret"></i> Hijackable</span>` : 
                                    `<span class="badge bg-secondary">Basic</span>`}
                            </td>
                            <td>${cred.campaign_name || 'Default'}</td>
                            <td title="${cred.user_agent}">
                                <small>${cred.user_agent?.substring(0, 30)}...</small>
                            </td>
                            <td>
                                <div class="btn-group">
                                    <button onclick="viewCredentialDetails(${cred.id})" class="btn btn-sm btn-outline-primary" title="View Details">
                                        <i class="fas fa-eye"></i>
                                    </button>
                                    <button onclick="copyCredential(${cred.id})" class="btn btn-sm btn-outline-secondary" title="Copy Credentials">
                                        <i class="fas fa-copy"></i>
                                    </button>
                                    <button onclick="deleteCredential(${cred.id})" class="btn btn-sm btn-outline-danger" title="Delete">
                                        <i class="fas fa-trash"></i>
                                    </button>
                                </div>
                            </td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        </div>
        
        <div class="table-footer">
            <div class="table-info">
                Showing ${credentials.length} of ${credentials.length} credentials
            </div>
            <div class="table-pagination">
                <button class="btn btn-outline-primary btn-sm" onclick="deleteAllCredentials()">
                    <i class="fas fa-trash"></i> Delete All
                </button>
            </div>
        </div>
    `;
}

function setupCredentialFilters() {
    // This will be enhanced with more filter options
    console.log('Credential filters setup');
}

function filterCredentials() {
    const searchTerm = document.getElementById('searchCredentials').value.toLowerCase();
    if (!window.currentCredentials) return;

    const filtered = window.currentCredentials.filter(cred => 
        cred.username?.toLowerCase().includes(searchTerm) ||
        cred.ip_address?.toLowerCase().includes(searchTerm) ||
        cred.campaign_name?.toLowerCase().includes(searchTerm) ||
        cred.user_agent?.toLowerCase().includes(searchTerm)
    );

    displayCredentials(filtered);
}

function toggleSelectAll(checkbox) {
    const checkboxes = document.querySelectorAll('.cred-checkbox');
    checkboxes.forEach(cb => cb.checked = checkbox.checked);
}

function executeBulkAction(action) {
    const selected = Array.from(document.querySelectorAll('.cred-checkbox:checked'))
        .map(cb => cb.value);

    if (selected.length === 0) {
        showToast('Please select credentials to perform bulk action', 'warning');
        return;
    }

    switch(action) {
        case 'delete':
            bulkDeleteCredentials(selected);
            break;
        case 'export':
            bulkExportCredentials(selected);
            break;
    }
}

function bulkDeleteCredentials(credentialIds) {
    if (!confirm(`Are you sure you want to delete ${credentialIds.length} credentials?`)) {
        return;
    }

    // Implement bulk deletion
    showToast(`Bulk deletion of ${credentialIds.length} credentials started`, 'info');
    // Add actual API call here
}

function bulkExportCredentials(credentialIds) {
    showToast(`Preparing export of ${credentialIds.length} credentials`, 'info');
    // Implement bulk export
}

// Session Hijacking Functions
function loadHijackedSessions() {
    showLoading('sessionsContainer');
    
    fetch('/api/admin/hijacked-sessions')
        .then(response => response.json())
        .then(data => {
            displayHijackedSessions(data.hijacked_sessions);
            window.currentSessions = data.hijacked_sessions;
        })
        .catch(error => {
            console.error('Error loading hijacked sessions:', error);
            showError('sessionsContainer', 'Failed to load sessions');
        });
}

function displayHijackedSessions(sessions) {
    const container = document.getElementById('sessionsContainer');
    if (!container) return;

    if (sessions.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-user-secret fa-3x"></i>
                <h3>No Hijacked Sessions</h3>
                <p>Hijacked sessions will appear here when captured.</p>
            </div>
        `;
        return;
    }

    container.innerHTML = `
        <div class="sessions-grid">
            ${sessions.map(session => `
                <div class="session-card ${session.is_active ? 'active' : 'expired'}">
                    <div class="session-header">
                        <div class="session-service">
                            <i class="fas fa-${getServiceIcon(session.service_type)}"></i>
                            ${session.service_type}
                        </div>
                        <div class="session-status ${session.is_active ? 'status-active' : 'status-expired'}">
                            ${session.is_active ? 'Active' : 'Expired'}
                        </div>
                    </div>
                    
                    <div class="session-info">
                        <div class="info-item">
                            <label>IP Address:</label>
                            <span>${session.ip_address}</span>
                        </div>
                        <div class="info-item">
                            <label>Username:</label>
                            <span>${session.username || 'N/A'}</span>
                        </div>
                        <div class="info-item">
                            <label>Method:</label>
                            <span class="method-badge ${session.hijack_method}">${session.hijack_method}</span>
                        </div>
                        <div class="info-item">
                            <label>Cookies:</label>
                            <span class="badge bg-success">${session.cookies_count}</span>
                        </div>
                        <div class="info-item">
                            <label>Tokens:</label>
                            <span>
                                ${session.has_auth_tokens ? '<i class="fas fa-check text-success"></i>' : '<i class="fas fa-times text-danger"></i>'}
                                ${session.has_session_tokens ? '<i class="fas fa-check text-success"></i>' : '<i class="fas fa-times text-danger"></i>'}
                            </span>
                        </div>
                    </div>
                    
                    <div class="session-actions">
                        <button onclick="viewSessionDetails(${session.id})" class="btn btn-primary btn-sm">
                            <i class="fas fa-eye"></i> View
                        </button>
                        <button onclick="injectSession(${session.id})" class="btn btn-warning btn-sm" ${!session.is_active ? 'disabled' : ''}>
                            <i class="fas fa-bolt"></i> Inject
                        </button>
                        <button onclick="deleteSession(${session.id})" class="btn btn-danger btn-sm">
                            <i class="fas fa-trash"></i> Delete
                        </button>
                    </div>
                </div>
            `).join('')}
        </div>
    `;
}

function viewSessionDetails(sessionId) {
    fetch('/api/admin/hijacked-sessions')
        .then(response => response.json())
        .then(data => {
            const session = data.hijacked_sessions.find(s => s.id === sessionId);
            if (session) {
                showSessionModal(session);
            }
        })
        .catch(error => {
            console.error('Error loading session details:', error);
            showToast('Error loading session details', 'error');
        });
}

function showSessionModal(session) {
    const modalContent = `
        <div class="session-modal">
            <div class="modal-section">
                <h5><i class="fas fa-info-circle"></i> Session Information</h5>
                <div class="row">
                    <div class="col-md-6">
                        <p><strong>Service:</strong> ${session.service_type}</p>
                        <p><strong>IP Address:</strong> ${session.ip_address}</p>
                        <p><strong>User Agent:</strong> ${session.user_agent}</p>
                    </div>
                    <div class="col-md-6">
                        <p><strong>Method:</strong> <span class="badge bg-primary">${session.hijack_method}</span></p>
                        <p><strong>Status:</strong> <span class="badge ${session.is_active ? 'bg-success' : 'bg-secondary'}">${session.is_active ? 'Active' : 'Expired'}</span></p>
                        <p><strong>Captured:</strong> ${formatTimestamp(session.captured_at)}</p>
                    </div>
                </div>
            </div>

            <div class="modal-section">
                <h5><i class="fas fa-cookie"></i> Cookies Data</h5>
                <div class="code-block">
                    <pre>${JSON.stringify(session.cookies_data, null, 2)}</pre>
                </div>
            </div>

            ${session.session_data ? `
            <div class="modal-section">
                <h5><i class="fas fa-database"></i> Session Data</h5>
                <div class="code-block">
                    <pre>${JSON.stringify(session.session_data, null, 2)}</pre>
                </div>
            </div>
            ` : ''}
        </div>
    `;

    // Use your modal system here
    showCustomModal('Session Details', modalContent, 'lg');
}

function injectSession(sessionId) {
    if (!confirm('This will attempt to inject this session into your browser. Continue?')) {
        return;
    }

    showToast('Session injection started...', 'info');
    // Implement session injection logic
}

function deleteSession(sessionId) {
    if (!confirm('Are you sure you want to delete this session?')) {
        return;
    }

    // Implement session deletion
    showToast('Session deletion feature to be implemented', 'warning');
}

function setupSessionFilters() {
    // Setup session filtering options
    console.log('Session filters setup');
}

// Enhanced Utility Functions
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

function showLoading(containerId) {
    const container = document.getElementById(containerId);
    if (container) {
        container.innerHTML = `
            <div class="loading-state">
                <div class="spinner"></div>
                <p>Loading...</p>
            </div>
        `;
    }
}

function showError(containerId, message) {
    const container = document.getElementById(containerId);
    if (container) {
        container.innerHTML = `
            <div class="error-state">
                <i class="fas fa-exclamation-triangle fa-2x"></i>
                <h3>Error</h3>
                <p>${message}</p>
                <button onclick="location.reload()" class="btn btn-primary">Retry</button>
            </div>
        `;
    }
}

function showToast(message, type = 'info') {
    if (window.RipsFisher && window.RipsFisher.showToast) {
        window.RipsFisher.showToast(message, type);
    } else {
        // Fallback toast
        const toast = document.createElement('div');
        toast.className = `alert alert-${type} alert-dismissible fade show`;
        toast.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        document.body.appendChild(toast);
        setTimeout(() => toast.remove(), 5000);
    }
}

function getServiceIcon(service) {
    const icons = {
        'google': 'search',
        'facebook': 'facebook',
        'instagram': 'instagram',
        'twitter': 'twitter',
        'linkedin': 'linkedin',
        'github': 'github',
        'microsoft': 'microsoft',
        'netflix': 'film',
        'paypal': 'paypal',
        'tiktok': 'music'
    };
    return icons[service] || 'globe';
}

function updateMiniStats(stats) {
    // Update mini stats in header if needed
    const miniCaptures = document.getElementById('miniCaptures');
    const miniCookies = document.getElementById('miniCookies');
    
    if (miniCaptures) miniCaptures.textContent = stats.total_credentials || 0;
    if (miniCookies) miniCookies.textContent = stats.credentials_with_cookies || 0;
}

// Keep existing functions but enhance them as needed
function deleteCredential(credentialId) {
    if (!confirm('Are you sure you want to delete this credential?')) {
        return;
    }

    fetch(`/api/admin/credentials/delete/${credentialId}`, {
        method: 'DELETE'
    })
    .then(response => response.json())
    .then(data => {
        showToast('Credential deleted successfully', 'success');
        loadCredentials();
    })
    .catch(error => {
        console.error('Error deleting credential:', error);
        showToast('Error deleting credential', 'error');
    });
}

function copyCredential(credentialId) {
    const credential = window.currentCredentials?.find(c => c.id === credentialId);
    if (credential) {
        const text = `Username: ${credential.username}\nPassword: ${credential.password}`;
        copyToClipboard(text);
        showToast('Credentials copied to clipboard', 'success');
    }
}

// Add CSS for new components
const additionalStyles = `
<style>
.session-card {
    background: white;
    border-radius: 10px;
    padding: 20px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
    border-left: 4px solid #3498db;
    margin-bottom: 20px;
}

.session-card.active {
    border-left-color: #27ae60;
}

.session-card.expired {
    border-left-color: #95a5a6;
    opacity: 0.7;
}

.session-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 15px;
}

.session-service {
    font-weight: bold;
    color: #2c3e50;
}

.session-status {
    padding: 4px 8px;
    border-radius: 12px;
    font-size: 0.8rem;
    font-weight: bold;
}

.status-active {
    background: #d5f4e6;
    color: #27ae60;
}

.status-expired {
    background: #f8f9fa;
    color: #6c757d;
}

.sessions-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
    gap: 20px;
}

.info-item {
    display: flex;
    justify-content: space-between;
    margin-bottom: 8px;
    padding-bottom: 8px;
    border-bottom: 1px solid #f8f9fa;
}

.info-item label {
    font-weight: 600;
    color: #6c757d;
}

.method-badge {
    padding: 2px 8px;
    border-radius: 8px;
    font-size: 0.8rem;
    font-weight: 600;
}

.method-badge.real_auth_cookies {
    background: #27ae60;
    color: white;
}

.method-badge.credential_based_hijacking {
    background: #f39c12;
    color: white;
}

.session-actions {
    display: flex;
    gap: 8px;
    margin-top: 15px;
}

.table-controls {
    display: flex;
    justify-content: between;
    align-items: center;
    margin-bottom: 20px;
    gap: 15px;
}

.search-box {
    position: relative;
    flex: 1;
}

.search-box input {
    padding-left: 35px;
    width: 100%;
}

.search-box i {
    position: absolute;
    left: 12px;
    top: 50%;
    transform: translateY(-50%);
    color: #6c757d;
}

.table-actions {
    display: flex;
    gap: 10px;
    align-items: center;
}

.table-footer {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-top: 20px;
    padding-top: 15px;
    border-top: 1px solid #dee2e6;
}

.loading-state, .empty-state, .error-state {
    text-align: center;
    padding: 40px 20px;
    color: #6c757d;
}

.spinner {
    border: 3px solid #f3f3f3;
    border-top: 3px solid #3498db;
    border-radius: 50%;
    width: 40px;
    height: 40px;
    animation: spin 1s linear infinite;
    margin: 0 auto 15px;
}

@keyframes spin {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
}

.code-block {
    background: #f8f9fa;
    border: 1px solid #e9ecef;
    border-radius: 5px;
    padding: 15px;
    max-height: 300px;
    overflow-y: auto;
}

.code-block pre {
    margin: 0;
    font-size: 0.85rem;
    white-space: pre-wrap;
}

.modal-section {
    margin-bottom: 25px;
}

.modal-section h5 {
    color: #2c3e50;
    margin-bottom: 15px;
    border-bottom: 2px solid #f8f9fa;
    padding-bottom: 8px;
}
</style>
`;

// Inject additional styles
document.head.insertAdjacentHTML('beforeend', additionalStyles);
