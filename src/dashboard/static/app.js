/**
 * MatchSMB Dashboard — Frontend Application
 * SPA that communicates with the FastAPI backend.
 */

const API_BASE = '';
let token = localStorage.getItem('token');
let refreshInterval = null;
let currentPage = 'overview';

// ─── Auth ────────────────────────────────────────────────────────────────

async function login() {
    const apiKey = document.getElementById('api-key-input').value;
    const errorEl = document.getElementById('login-error');
    
    if (!apiKey) {
        errorEl.textContent = 'Please enter an API key';
        errorEl.classList.remove('hidden');
        return;
    }
    
    try {
        const res = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ api_key: apiKey }),
        });
        
        if (!res.ok) {
            const data = await res.json().catch(() => ({}));
            errorEl.textContent = data.detail || 'Invalid API key';
            errorEl.classList.remove('hidden');
            return;
        }
        
        const data = await res.json();
        token = data.token;
        localStorage.setItem('token', token);
        showDashboard();
        loadPage('overview');
        startAutoRefresh();
    } catch (err) {
        errorEl.textContent = 'Connection error. Is the server running?';
        errorEl.classList.remove('hidden');
    }
}

function logout() {
    localStorage.removeItem('token');
    token = null;
    stopAutoRefresh();
    document.getElementById('dashboard-screen').classList.add('hidden');
    document.getElementById('login-screen').classList.remove('hidden');
    document.getElementById('api-key-input').value = '';
    document.getElementById('login-error').classList.add('hidden');
}

function showDashboard() {
    document.getElementById('login-screen').classList.add('hidden');
    document.getElementById('dashboard-screen').classList.remove('hidden');
}

// ─── Navigation ─────────────────────────────────────────────────────────

function navigate(page) {
    currentPage = page;
    document.querySelectorAll('.nav-item').forEach(el => {
        el.classList.toggle('active', el.dataset.page === page);
    });
    loadPage(page);
}

async function loadPage(page) {
    const content = document.getElementById('page-content');
    const title = document.getElementById('page-title');
    
    const pageNames = {
        overview: 'Overview',
        leads: 'Leads',
        clients: 'Clients',
        transactions: 'Transactions',
        settings: 'Settings',
    };
    title.textContent = pageNames[page] || 'Overview';
    
    content.innerHTML = '<div class="loading">Loading</div>';
    
    try {
        switch (page) {
            case 'overview':
                await renderOverview(content);
                break;
            case 'leads':
                await renderLeads(content);
                break;
            case 'clients':
                await renderClients(content);
                break;
            case 'transactions':
                await renderTransactions(content);
                break;
            case 'settings':
                await renderSettings(content);
                break;
        }
    } catch (err) {
        if (err.message?.includes('401') || err.status === 401) {
            logout();
            return;
        }
        content.innerHTML = `<div class="error-text">Error loading page: ${err.message}</div>`;
    }
}

// ─── API Helper ─────────────────────────────────────────────────────────

async function apiGet(path) {
    const res = await fetch(`${API_BASE}${path}`, {
        headers: {
            'Authorization': `Bearer ${token}`,
            'Accept': 'application/json',
        },
    });
    if (!res.ok) {
        const err = new Error(`API error: ${res.status}`);
        err.status = res.status;
        throw err;
    }
    return res.json();
}

async function apiPost(path, body) {
    const res = await fetch(`${API_BASE}${path}`, {
        method: 'POST',
        headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        },
        body: JSON.stringify(body),
    });
    if (!res.ok) {
        const err = new Error(`API error: ${res.status}`);
        err.status = res.status;
        throw err;
    }
    return res.json();
}

// ─── Overview Page ──────────────────────────────────────────────────────

async function renderOverview(container) {
    const data = await apiGet('/api/dashboard/summary');
    
    container.innerHTML = `
        <div class="cards-grid">
            <div class="card">
                <div class="card-header">
                    <span class="card-icon">💰</span>
                    <span class="card-title">Revenue</span>
                </div>
                <div class="card-value">$${data.revenue.total_revenue.toFixed(2)}</div>
                <div class="card-subtitle">Total earned</div>
                <div class="card-metrics">
                    <div class="metric">
                        <div class="metric-label">Lead Price</div>
                        <div class="metric-value">$${data.revenue.lead_price.toFixed(2)}</div>
                    </div>
                    <div class="metric">
                        <div class="metric-label">Client Balances</div>
                        <div class="metric-value info">$${data.revenue.client_balances.toFixed(2)}</div>
                    </div>
                    <div class="metric">
                        <div class="metric-label">Stripe</div>
                        <div class="metric-value ${data.revenue.stripe.connected ? 'success' : 'warning'}">
                            ${data.revenue.stripe.connected ? 'Connected' : 'Not configured'}
                        </div>
                    </div>
                </div>
            </div>
            
            <div class="card">
                <div class="card-header">
                    <span class="card-icon">👥</span>
                    <span class="card-title">Leads</span>
                </div>
                <div class="card-value">${data.leads.total}</div>
                <div class="card-subtitle">Total leads discovered</div>
                <div class="card-metrics">
                    <div class="metric">
                        <div class="metric-label">Qualified</div>
                        <div class="metric-value success">${data.leads.qualified}</div>
                    </div>
                    <div class="metric">
                        <div class="metric-label">Contacted</div>
                        <div class="metric-value info">${data.leads.contacted}</div>
                    </div>
                    <div class="metric">
                        <div class="metric-label">Conversion</div>
                        <div class="metric-value">${data.leads.conversion_rate}%</div>
                    </div>
                </div>
            </div>
            
            <div class="card">
                <div class="card-header">
                    <span class="card-icon">📧</span>
                    <span class="card-title">Outreach</span>
                </div>
                <div class="card-value">${data.outreach.total}</div>
                <div class="card-subtitle">Total outreach messages</div>
                <div class="card-metrics">
                    <div class="metric">
                        <div class="metric-label">Sent</div>
                        <div class="metric-value success">${data.outreach.sent}</div>
                    </div>
                    <div class="metric">
                        <div class="metric-label">Failed</div>
                        <div class="metric-value ${data.outreach.failed > 0 ? 'danger' : ''}">${data.outreach.failed}</div>
                    </div>
                    <div class="metric">
                        <div class="metric-label">Reply Rate</div>
                        <div class="metric-value">${data.outreach.reply_rate}%</div>
                    </div>
                </div>
            </div>
            
            <div class="card">
                <div class="card-header">
                    <span class="card-icon">⏱️</span>
                    <span class="card-title">System</span>
                </div>
                <div class="card-value" style="font-size:20px">${data.system.uptime}</div>
                <div class="card-subtitle">Uptime</div>
                <div class="card-metrics">
                    <div class="metric">
                        <div class="metric-label">Clients</div>
                        <div class="metric-value">${data.clients.total}</div>
                    </div>
                    <div class="metric">
                        <div class="metric-label">Total Balance</div>
                        <div class="metric-value info">$${(data.clients.total_balance_cents / 100).toFixed(2)}</div>
                    </div>
                </div>
            </div>
        </div>
        
        <h2 class="section-title">Recent Activity</h2>
        <div class="table-container">
            <table>
                <thead>
                    <tr>
                        <th>Metric</th>
                        <th>Value</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>Total Leads</td>
                        <td>${data.leads.total}</td>
                        <td><span class="badge ${data.leads.total > 0 ? 'badge-success' : 'badge-muted'}">${data.leads.total > 0 ? 'Active' : 'No data'}</span></td>
                    </tr>
                    <tr>
                        <td>Qualified Leads</td>
                        <td>${data.leads.qualified}</td>
                        <td><span class="badge ${data.leads.qualified > 0 ? 'badge-success' : 'badge-muted'}">${data.leads.qualified > 0 ? 'Delivering' : 'Waiting'}</span></td>
                    </tr>
                    <tr>
                        <td>Disqualified</td>
                        <td>${data.leads.disqualified}</td>
                        <td><span class="badge badge-muted">Filtered</span></td>
                    </tr>
                    <tr>
                        <td>Outreach Failed</td>
                        <td>${data.outreach.failed}</td>
                        <td><span class="badge ${data.outreach.failed > 0 ? 'badge-danger' : 'badge-success'}">${data.outreach.failed > 0 ? 'Errors' : 'OK'}</span></td>
                    </tr>
                </tbody>
            </table>
        </div>
    `;
}

// ─── Leads Page ─────────────────────────────────────────────────────────

async function renderLeads(container) {
    const data = await apiGet('/api/leads?limit=100');
    const leads = data.leads || [];
    
    const statusBadge = (status) => {
        const map = {
            'discovered': 'badge-info',
            'contacted': 'badge-warning',
            'content_generated': 'badge-accent',
            'qualified': 'badge-success',
            'disqualified': 'badge-danger',
            'delivered': 'badge-success',
        };
        return map[status] || 'badge-muted';
    };
    
    container.innerHTML = `
        <div class="section-title">All Leads (${leads.length})</div>
        <div class="table-container">
            <table>
                <thead>
                    <tr>
                        <th>Company</th>
                        <th>Decision Maker</th>
                        <th>Role</th>
                        <th>Status</th>
                        <th>Created</th>
                    </tr>
                </thead>
                <tbody>
                    ${leads.length === 0 ? '<tr><td colspan="5" style="text-align:center;color:var(--text-muted);padding:24px">No leads found yet</td></tr>' : ''}
                    ${leads.map(l => `
                        <tr>
                            <td><strong>${l.company_name || 'Unknown'}</strong></td>
                            <td>${l.dm_name || '—'}</td>
                            <td>${l.dm_role || '—'}</td>
                            <td><span class="badge ${statusBadge(l.status)}">${l.status || 'unknown'}</span></td>
                            <td>${l.created_at ? formatDate(l.created_at) : '—'}</td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        </div>
    `;
}

// ─── Clients Page ───────────────────────────────────────────────────────

async function renderClients(container) {
    const data = await apiGet('/api/clients');
    const clients = data.clients || [];
    
    container.innerHTML = `
        <div class="section-title">Clients (${clients.length})</div>
        <div class="table-container">
            <table>
                <thead>
                    <tr>
                        <th>Name</th>
                        <th>Email</th>
                        <th>Balance</th>
                        <th>Qualified Leads</th>
                        <th>Created</th>
                    </tr>
                </thead>
                <tbody>
                    ${clients.length === 0 ? '<tr><td colspan="5" style="text-align:center;color:var(--text-muted);padding:24px">No clients registered</td></tr>' : ''}
                    ${clients.map(c => {
                        const balanceDollars = (c.balance || 0) / 100;
                        return `
                            <tr>
                                <td><strong>${c.name || 'Unknown'}</strong></td>
                                <td>${c.email || '—'}</td>
                                <td><span class="badge ${balanceDollars > 0 ? 'badge-success' : 'badge-danger'}">$${balanceDollars.toFixed(2)}</span></td>
                                <td>—</td>
                                <td>${c.created_at ? formatDate(c.created_at) : '—'}</td>
                            </tr>
                        `;
                    }).join('')}
                </tbody>
            </table>
        </div>
    `;
}

// ─── Transactions Page ──────────────────────────────────────────────────

async function renderTransactions(container) {
    const data = await apiGet('/api/transactions?limit=100');
    const txns = data.transactions || [];
    
    container.innerHTML = `
        <div class="section-title">Transactions (${txns.length})</div>
        <div class="table-container">
            <table>
                <thead>
                    <tr>
                        <th>Type</th>
                        <th>Amount</th>
                        <th>Client ID</th>
                        <th>Date</th>
                    </tr>
                </thead>
                <tbody>
                    ${txns.length === 0 ? '<tr><td colspan="4" style="text-align:center;color:var(--text-muted);padding:24px">No transactions yet</td></tr>' : ''}
                    ${txns.map(t => {
                        const amount = Math.abs(t.amount || 0) / 100;
                        const isCredit = t.type === 'credit_purchase';
                        const isDebit = t.type === 'lead_debit';
                        return `
                            <tr>
                                <td><span class="badge ${isCredit ? 'badge-info' : isDebit ? 'badge-success' : 'badge-muted'}">${t.type || 'unknown'}</span></td>
                                <td class="${isCredit ? 'metric-value info' : 'metric-value success'}">${isCredit ? '+' : '-'}$${amount.toFixed(2)}</td>
                                <td style="font-family:monospace;font-size:12px">${(t.client_id || '—').substring(0, 8)}...</td>
                                <td>${t.created_at ? formatDate(t.created_at) : '—'}</td>
                            </tr>
                        `;
                    }).join('')}
                </tbody>
            </table>
        </div>
    `;
}

// ─── Settings Page ──────────────────────────────────────────────────────

async function renderSettings(container) {
    let data;
    try {
        data = await apiGet('/api/settings');
    } catch (e) {
        data = {
            pause_outreach: false,
            auto_pause_threshold: 500,
            lead_price: 50,
        };
    }
    
    container.innerHTML = `
        <div class="settings-group">
            <h3>🛑 Global Controls</h3>
            <div class="setting-row">
                <div>
                    <div class="setting-label">Pause All Outreach</div>
                    <div class="setting-desc">Immediately stops all outgoing messages</div>
                </div>
                <button class="toggle-switch ${data.pause_outreach ? 'active' : ''}" 
                        onclick="toggleSetting('pause_outreach', this)" 
                        id="toggle-pause_outreach"></button>
            </div>
            <div class="setting-row">
                <div>
                    <div class="setting-label">Auto-Pause Threshold</div>
                    <div class="setting-desc">Pause outreach if weekly revenue drops below this amount ($)</div>
                </div>
                <div style="display:flex;align-items:center;gap:8px">
                    <input type="number" class="setting-input" id="input-auto_pause_threshold" 
                           value="${data.auto_pause_threshold}" min="0" step="50">
                    <button class="save-setting-btn" onclick="saveSetting('auto_pause_threshold')">Save</button>
                </div>
            </div>
        </div>
        
        <div class="settings-group">
            <h3>💵 Pricing</h3>
            <div class="setting-row">
                <div>
                    <div class="setting-label">Lead Price</div>
                    <div class="setting-desc">Price per qualified lead ($)</div>
                </div>
                <div style="display:flex;align-items:center;gap:8px">
                    <input type="number" class="setting-input" id="input-lead_price" 
                           value="${data.lead_price}" min="5" step="5">
                    <button class="save-setting-btn" onclick="saveSetting('lead_price')">Save</button>
                </div>
            </div>
        </div>
    `;
}

// ─── Settings Actions ───────────────────────────────────────────────────

async function toggleSetting(key, element) {
    const newValue = !element.classList.contains('active');
    element.classList.toggle('active', newValue);
    
    try {
        await apiPost('/api/settings', { key, value: String(newValue) });
        showToast('Setting updated');
    } catch (e) {
        element.classList.toggle('active', !newValue);
        showToast('Failed to update setting', 'error');
    }
}

async function saveSetting(key) {
    const value = document.getElementById(`input-${key}`).value;
    try {
        await apiPost('/api/settings', { key, value: String(value) });
        showToast('Setting saved');
    } catch (e) {
        showToast('Failed to save setting', 'error');
    }
}

// ─── Helpers ────────────────────────────────────────────────────────────

function formatDate(dateStr) {
    if (!dateStr) return '—';
    const d = new Date(dateStr);
    if (isNaN(d.getTime())) return dateStr.substring(0, 10);
    return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

function showToast(msg, type = 'success') {
    const existing = document.querySelector('.toast');
    if (existing) existing.remove();
    
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.textContent = msg;
    toast.style.cssText = `
        position: fixed; bottom: 24px; right: 24px; padding: 12px 20px;
        border-radius: 8px; background: ${type === 'error' ? 'var(--danger)' : 'var(--success)'};
        color: white; font-size: 13px; font-weight: 500; z-index: 1000;
        box-shadow: 0 4px 16px rgba(0,0,0,0.3); animation: fadeIn 0.3s ease;
    `;
    document.body.appendChild(toast);
    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transition = 'opacity 0.3s';
        setTimeout(() => toast.remove(), 300);
    }, 2500);
}

// ─── Auto-refresh ───────────────────────────────────────────────────────

function startAutoRefresh() {
    stopAutoRefresh();
    refreshInterval = setInterval(() => {
        document.getElementById('last-update').textContent = 
            'Updated: ' + new Date().toLocaleTimeString();
        if (currentPage === 'overview') {
            loadPage('overview');
        }
    }, 15000);
}

function stopAutoRefresh() {
    if (refreshInterval) {
        clearInterval(refreshInterval);
        refreshInterval = null;
    }
}

async function checkHealth() {
    try {
        const res = await fetch('/api/health');
        const data = await res.json();
        const dot = document.getElementById('health-dot');
        const text = document.getElementById('health-text');
        
        if (data.status === 'healthy') {
            dot.className = 'health-dot healthy';
            text.textContent = 'All Systems OK';
        } else {
            dot.className = 'health-dot degraded';
            text.textContent = 'Degraded';
        }
    } catch (e) {
        document.getElementById('health-dot').className = 'health-dot error';
        document.getElementById('health-text').textContent = 'Offline';
    }
}

async function refreshData() {
    if (currentPage) {
        await loadPage(currentPage);
        document.getElementById('last-update').textContent = 
            'Updated: ' + new Date().toLocaleTimeString();
    }
}

// ─── Init ───────────────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', () => {
    // Check if token exists
    if (token) {
        showDashboard();
        loadPage('overview');
        startAutoRefresh();
    }
    
    // Enter key on login
    document.getElementById('api-key-input').addEventListener('keydown', (e) => {
        if (e.key === 'Enter') login();
    });
    
    // Initial health check
    checkHealth();
    setInterval(checkHealth, 30000);
});