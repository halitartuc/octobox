/* ═══════════════════════════════════════════
   PyOctobox Pro v2.0 - Frontend App
   ═══════════════════════════════════════════ */

const API = '';
let currentLogName = null;
let refreshTimer = null;
let cpuHistory = [];
let currentPage = 'dashboard';

const SVC_META = {
    apache:    { icon: '<i class="fa-solid fa-globe"></i>',      label: 'Apache',   color: '#e74c3c' },
    mysql:     { icon: '<i class="fa-solid fa-database"></i>',   label: 'MySQL',    color: '#3b82f6' },
    nginx:     { icon: '<i class="fa-solid fa-bolt"></i>',        label: 'Nginx',    color: '#10b981' },
    php:       { icon: '<i class="fa-solid fa-code"></i>',       label: 'PHP-CGI',  color: '#8b5cf6' },
    redis:     { icon: '<i class="fa-solid fa-layer-group"></i>',     label: 'Redis',    color: '#ef4444' },
    memcached: { icon: '<i class="fa-solid fa-hard-drive"></i>', label: 'Memcached',color: '#06b6d4' },
    cronical:  { icon: '<i class="fa-solid fa-clock"></i>',      label: 'Cron',     color: '#4ade80' },
    tor:       { icon: '<i class="fa-solid fa-mask"></i>',       label: 'Tor',      color: '#a78bfa' },
};

const SYSTEM_DBS = ['information_schema', 'mysql', 'performance_schema', 'sys'];

// ─── Init ────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    initTheme();
    refreshAll();
    refreshTimer = setInterval(() => {
        refreshServices();
        loadSystemStats();
    }, 5000);
});

function refreshAll() {
    refreshServices();
    loadSystemStats();
    loadQuickLinks();
    loadProjects();
    loadLogs();
    loadSettings();
    loadPorts();
    loadHostsFile();
    loadTools();
    loadDatabases();
}

// ─── Page Switching ──────────────────────
function switchPage(pageName) {
    currentPage = pageName;
    document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    const navItem = document.querySelector(`[data-page="${pageName}"]`);
    if (navItem) navItem.classList.add('active');
    const page = document.getElementById(`page-${pageName}`);
    if (page) page.classList.add('active');

    const titles = {
        dashboard: LANG.PAGE_DASHBOARD, services: LANG.PAGE_SERVICES, projects: LANG.PAGE_PROJECTS,
        databases: LANG.PAGE_DATABASES, terminal: LANG.PAGE_TERMINAL, logs: LANG.PAGE_LOGS,
        ports: LANG.PAGE_PORTS, hosts: LANG.PAGE_HOSTS, settings: LANG.PAGE_CONFIG, tools: LANG.PAGE_TOOLKIT,
        tor: LANG.PAGE_TOR, pubdomain: LANG.PAGE_PUBDOMAIN || 'Public Domain', 
        ddns: LANG.PAGE_DDNS || 'Dynamic DNS', nodejs: LANG.PAGE_NODEJS,
    };
    document.getElementById('page-title').textContent = titles[pageName] || pageName;

    // Lazy load data on page switch
    if (pageName === 'databases') loadDatabases();
    if (pageName === 'ports') loadPorts();
    if (pageName === 'hosts') loadHostsFile();
    if (pageName === 'tools') loadTools();
    if (pageName === 'settings') loadSettings();
    if (pageName === 'logs') loadLogs();
    if (pageName === 'projects') loadProjects();
    if (pageName === 'tor') loadTorStatus();
    if (pageName === 'pubdomain') loadPubDomainStatus();
    if (pageName === 'ddns') loadDDNSStatus();
    if (pageName === 'nodejs') loadNodeInfo();
}

function toggleSidebar() {
    document.getElementById('sidebar').classList.toggle('open');
}

function toggleTheme() {
    const isLight = document.body.classList.toggle('light-theme');
    localStorage.setItem('octobox-theme', isLight ? 'light' : 'dark');
}

function initTheme() {
    const saved = localStorage.getItem('octobox-theme');
    if (saved === 'light') {
        document.body.classList.add('light-theme');
    }
}

// ─── Services ────────────────────────────
async function refreshServices() {
    try {
        const res = await fetch(`${API}/api/services`);
        const data = await res.json();
        renderDashboardServices(data);
        renderServicesPage(data);
        updateGlobalStatus(data);
    } catch (err) { console.error('Service fetch failed:', err); }
}

function renderDashboardServices(services) {
    const el = document.getElementById('dashboard-services');
    if (!el) return;
    el.innerHTML = '';
    for (const [name, svc] of Object.entries(services)) {
        const meta = SVC_META[name] || { icon: '<i class="fa-solid fa-box"></i>', label: name };
        const running = svc.running;
        const enabled = svc.enabled;
        const item = document.createElement('div');
        item.className = `svc-compact-item ${!enabled ? 'disabled' : ''}`;
        item.innerHTML = `
            <span class="svc-compact-dot ${!enabled ? 'disabled' : (running ? 'running' : 'stopped')}"></span>
            <span class="svc-compact-name">${meta.label}</span>
            <span class="svc-compact-version">${svc.version || '-'}</span>
            <div class="svc-compact-actions">
                ${svc.installed ? (enabled ? (running
                    ? `<button class="btn-sm btn-danger" onclick="stopService('${name}')"><i class="fa-solid fa-stop"></i></button>
                       <button class="btn-sm btn-ghost" onclick="restartService('${name}')"><i class="fa-solid fa-arrows-rotate"></i></button>`
                    : `<button class="btn-sm btn-success" onclick="startService('${name}')"><i class="fa-solid fa-play"></i></button>`
                ) : `<button class="btn-sm btn-ghost" onclick="switchPage('settings')"><i class="fa-solid fa-gear"></i></button>`) : '<span style="font-size:0.72rem;color:var(--text-dim)">N/A</span>'}
            </div>`;
        el.appendChild(item);
    }
}

function renderServicesPage(services) {
    const isDashboard = currentPage === 'dashboard';
    const containerId = isDashboard ? 'dashboard-services' : 'services-grid';
    const grid = document.getElementById(containerId);
    if (!grid) return;
    grid.innerHTML = '';

    for (const [name, svc] of Object.entries(services)) {
        // Skip hidden services on dashboard
        if (isDashboard && svc.hidden) continue;

        const meta = SVC_META[name] || { icon: '<i class="fa-solid fa-box"></i>', label: name };
        const running = svc.running;
        
        let cls = !svc.installed ? 'not-installed' : (running ? 'running' : 'stopped');
        if (svc.installed && !svc.enabled) cls = 'disabled';
        
        const item = document.createElement('div');
        
        if (isDashboard) {
            // Minimalist Dashboard View
            item.className = `svc-compact-item ${cls}`;
            item.innerHTML = `
                <span class="svc-compact-dot ${cls}"></span>
                <span class="svc-compact-name">${meta.label}</span>
                <span class="svc-compact-version">${svc.port ? ':' + svc.port : ''}</span>
                <div class="svc-compact-actions">
                    ${svc.installed ? (running 
                        ? `<button class="btn-sm btn-danger" onclick="stopService('${name}')"><i class="fa-solid fa-stop"></i></button>`
                        : `<button class="btn-sm btn-success" onclick="startService('${name}')"><i class="fa-solid fa-play"></i></button>`
                    ) : ''}
                    <button class="btn-sm" onclick="switchPage('settings')"><i class="fa-solid fa-gear"></i></button>
                </div>`;
        } else {
            // Detailed Services Page View
            item.className = `service-card glass-card ${cls}`;
            item.innerHTML = `
                <div class="service-card-header">
                    <div class="service-info">
                        <div class="service-icon">${meta.icon}</div>
                        <div>
                            <div class="service-name">${meta.label}</div>
                            <div class="service-version">${svc.version || 'N/A'}</div>
                        </div>
                    </div>
                    <div class="service-status-badge ${cls}">
                        <span class="status-dot ${cls}"></span>
                        ${!svc.installed ? LANG.NOT_INSTALLED : (!svc.enabled ? (LANG.MSG_SVC_DISABLED || 'Disabled') : (running ? LANG.RUNNING : LANG.STOPPED))}
                    </div>
                </div>
                <div class="service-details">
                    ${running ? `
                        <span class="service-detail-item"><i class="fa-solid fa-hashtag"></i> PID: ${svc.pid || '-'}</span>
                        <span class="service-detail-item"><i class="fa-solid fa-clock"></i> ${svc.uptime || '-'}</span>
                    ` : `<span class="service-detail-item">${!svc.enabled ? (LANG.MSG_SVC_DISABLED || 'Disabled') : LANG.SERVICE_STOPPED}</span>`}
                </div>
                <div class="service-actions">
                    ${svc.installed ? (svc.enabled ? (!running
                        ? `<button class="btn-sm btn-success" onclick="startService('${name}')"><i class="fa-solid fa-play"></i> ${LANG.BTN_START}</button>
                           <button class="btn-sm" onclick="switchPage('settings')"><i class="fa-solid fa-gear"></i></button>`
                        : `<button class="btn-sm btn-danger" onclick="stopService('${name}')"><i class="fa-solid fa-stop"></i> ${LANG.BTN_STOP}</button>
                           <button class="btn-sm" onclick="restartService('${name}')"><i class="fa-solid fa-arrows-rotate"></i> ${LANG.BTN_RESTART}</button>
                           <button class="btn-sm" onclick="switchPage('settings')"><i class="fa-solid fa-gear"></i></button>`
                    ) : `<button class="btn-sm" onclick="switchPage('settings')"><i class="fa-solid fa-gear"></i> ${LANG.PAGE_CONFIG}</button>`) : `<button class="btn-sm" disabled>${LANG.NOT_INSTALLED}</button>`}
                </div>`;
        }
        grid.appendChild(item);
    }
}

function updateGlobalStatus(services) {
    const count = Object.values(services).filter(s => s.running).length;
    document.getElementById('running-count').textContent = count;
    document.getElementById('nav-badge-services').textContent = count;
    const dot = document.querySelector('.pulse-dot');
    if (dot) dot.style.background = count > 0 ? 'var(--success)' : 'var(--text-dim)';
}

async function startService(name) {
    toast('info', `${name} ${LANG.MSG_STARTING}`);
    try {
        const r = await fetch(`${API}/api/services/${name}/start`, {method:'POST'});
        const d = await r.json();
        toast(d.status === 'started' ? 'success' : 'error', d.message);
        setTimeout(refreshServices, 500);
    } catch(e) { toast('error', e.message); }
}

async function stopService(name) {
    toast('info', `${name} ${LANG.MSG_STOPPING}`);
    try {
        const r = await fetch(`${API}/api/services/${name}/stop`, {method:'POST'});
        const d = await r.json();
        toast(d.status === 'stopped' ? 'success' : 'error', d.message);
        setTimeout(refreshServices, 500);
    } catch(e) { toast('error', e.message); }
}

async function restartService(name) {
    toast('info', `${name} ${LANG.MSG_RESTARTING}`);
    try {
        const r = await fetch(`${API}/api/services/${name}/restart`, {method:'POST'});
        const d = await r.json();
        toast(d.status === 'started' ? 'success' : 'error', d.message);
        setTimeout(refreshServices, 500);
    } catch(e) { toast('error', e.message); }
}

async function startAll() {
    toast('info', LANG.MSG_ALL_STARTING);
    try {
        const r = await fetch(`${API}/api/services/start-all`, {method:'POST'});
        const d = await r.json();
        const started = Object.values(d).filter(x => x.status === 'started').length;
        toast('success', `${started} servis ${LANG.MSG_STARTED}`);
        setTimeout(refreshServices, 1000);
    } catch(e) { toast('error', e.message); }
}

async function stopAll() {
    toast('info', LANG.MSG_ALL_STOPPING);
    try {
        await fetch(`${API}/api/services/stop-all`, {method:'POST'});
        toast('success', `Tüm servisler ${LANG.MSG_STOPPED}`);
        setTimeout(refreshServices, 1000);
    } catch(e) { toast('error', e.message); }
}

// ─── System Stats ────────────────────────
async function loadSystemStats() {
    try {
        const res = await fetch(`${API}/api/system/stats`);
        const d = await res.json();

        document.getElementById('stat-cpu').textContent = d.cpu_percent + '%';
        document.getElementById('stat-ram').textContent = d.memory.percent + '%';
        document.getElementById('stat-ram-detail').textContent = `${d.memory.used_gb} / ${d.memory.total_gb} GB`;
        document.getElementById('ram-progress').style.width = d.memory.percent + '%';
        document.getElementById('stat-disk').textContent = d.disk.percent + '%';
        document.getElementById('stat-disk-detail').textContent = `${d.disk.used_gb} / ${d.disk.total_gb} GB`;
        document.getElementById('disk-progress').style.width = d.disk.percent + '%';
        document.getElementById('stat-uptime').textContent = d.uptime;

        // Sidebar
        document.getElementById('sidebar-cpu').textContent = d.cpu_percent + '%';
        document.getElementById('sidebar-ram').textContent = d.memory.percent + '%';

        // CPU sparkline
        cpuHistory.push(d.cpu_percent);
        if (cpuHistory.length > 20) cpuHistory.shift();
        drawSparkline('cpu-sparkline', cpuHistory, '#a78bfa');

        // Service resource bars
        renderResourceBars(d.service_resources);
    } catch(e) { console.error('Stats error:', e); }
}

function drawSparkline(canvasId, data, color) {
    const canvas = document.getElementById(canvasId);
    if (!canvas || data.length < 2) return;
    const ctx = canvas.getContext('2d');
    const w = canvas.width, h = canvas.height;
    ctx.clearRect(0, 0, w, h);

    const max = Math.max(...data, 100);
    const step = w / (data.length - 1);

    ctx.beginPath();
    ctx.moveTo(0, h - (data[0] / max) * h);
    for (let i = 1; i < data.length; i++) {
        ctx.lineTo(i * step, h - (data[i] / max) * h);
    }
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.5;
    ctx.stroke();

    // Fill gradient
    ctx.lineTo((data.length - 1) * step, h);
    ctx.lineTo(0, h);
    ctx.closePath();
    const grad = ctx.createLinearGradient(0, 0, 0, h);
    grad.addColorStop(0, color + '30');
    grad.addColorStop(1, color + '05');
    ctx.fillStyle = grad;
    ctx.fill();
}

function renderResourceBars(resources) {
    const el = document.getElementById('resource-bars');
    if (!el) return;
    el.innerHTML = '';
    if (Object.keys(resources).length === 0) {
        el.innerHTML = `<div style="padding:16px;color:var(--text-dim);font-size:0.85rem">${LANG.NO_SERVICES_RUNNING}</div>`;
        return;
    }
    for (const [name, res] of Object.entries(resources)) {
        const meta = SVC_META[name] || { label: name };
        const item = document.createElement('div');
        item.className = 'resource-bar-item';
        item.innerHTML = `
            <div class="resource-bar-header">
                <span class="resource-bar-name">${meta.label}</span>
                <div class="resource-bar-values">
                    <span><i class="fa-solid fa-microchip" style="font-size:0.7rem"></i> ${res.cpu}%</span>
                    <span><i class="fa-solid fa-memory" style="font-size:0.7rem"></i> ${res.memory_mb} MB</span>
                </div>
            </div>
            <div class="progress-bar">
                <div class="progress-fill" style="width:${Math.min(res.cpu, 100)}%;background:${meta.color || 'var(--accent)'}"></div>
            </div>`;
        el.appendChild(item);
    }
}

// ─── Quick Links ─────────────────────────
async function loadQuickLinks() {
    try {
        const res = await fetch(`${API}/api/quicklinks`);
        const links = await res.json();
        const el = document.getElementById('quick-links');
        if (!el) return;
        el.innerHTML = '';
        const iconMap = {
            globe: 'fa-solid fa-globe', database: 'fa-solid fa-database', mail: 'fa-solid fa-envelope', folder: 'fa-solid fa-folder-open',
        };
        for (const link of links) {
            const a = document.createElement('a');
            a.className = 'quick-link-item';
            a.href = link.url;
            a.target = '_blank';
            a.innerHTML = `<i class="${iconMap[link.icon] || 'fa-solid fa-link'}"></i> <span>${link.name}</span>`;
            el.appendChild(a);
        }
    } catch(e) { console.error('QuickLinks error:', e); }
}

// ─── Projects ────────────────────────────
async function loadProjects() {
    try {
        const res = await fetch(`${API}/api/projects`);
        const projects = await res.json();
        const grid = document.getElementById('projects-grid');
        if (!grid) return;
        if (projects.length === 0) {
            grid.innerHTML = `<div class="empty-state"><i class="fa-solid fa-folder-open"></i><div class="empty-state-text">${LANG.NO_PROJECTS}</div></div>`;
            return;
        }
        grid.innerHTML = '';
        for (const p of projects) {
            const card = document.createElement('div');
            card.className = 'project-card glass-card';
            card.innerHTML = `
                <div class="project-card-header">
                    <div class="project-name"><i class="fa-solid fa-folder-open"></i> ${p.name}</div>
                    <span class="vhost-badge ${p.has_vhost ? 'active' : 'inactive'}">${p.has_vhost ? '✓ VHost' : '✗ VHost'}</span>
                </div>
                <a class="project-url" href="${p.url}" target="_blank">${p.url}</a>
                <div class="project-path">${p.path}</div>
                <div class="project-actions">
                    ${!p.has_vhost
                        ? `<button class="btn-sm btn-success" onclick="createVhost('${p.name}')"><i class="fa-solid fa-link"></i> VHost</button>`
                        : `<button class="btn-sm btn-danger" onclick="deleteVhost('${p.name}')"><i class="fa-solid fa-trash-can"></i> ${LANG.PROJECT_DELETE_VHOST}</button>`}
                    <a class="btn-sm" href="${p.url}" target="_blank"><i class="fa-solid fa-arrow-up-right-from-square"></i> ${LANG.PROJECT_OPEN}</a>
                </div>`;
            grid.appendChild(card);
        }
    } catch(e) { console.error('Projects error:', e); }
}

async function createVhost(name) {
    try { await fetch(`${API}/api/projects/${name}/vhost`, {method:'POST'}); toast('success', `${name} ${LANG.MSG_VHOST_CREATED}`); loadProjects(); }
    catch(e) { toast('error', e.message); }
}

async function deleteVhost(name) {
    try { await fetch(`${API}/api/projects/${name}/vhost`, {method:'DELETE'}); toast('success', `${name} ${LANG.MSG_VHOST_DELETED}`); loadProjects(); }
    catch(e) { toast('error', e.message); }
}

async function autoCreateVhosts() {
    try {
        const r = await fetch(`${API}/api/projects/auto-vhosts`, {method:'POST'});
        const d = await r.json();
        toast('success', `${d.length} ${LANG.MSG_VHOST_CREATED}`);
        loadProjects();
    } catch(e) { toast('error', e.message); }
}

// ─── Databases ───────────────────────────
async function loadDatabases() {
    try {
        const res = await fetch(`${API}/api/databases`);
        const data = await res.json();
        const el = document.getElementById('databases-list');
        if (!el) return;
        if (data.error) {
            el.innerHTML = `<div class="empty-state"><i class="fa-solid fa-database"></i><div class="empty-state-text">${data.error}</div></div>`;
            return;
        }
        el.innerHTML = '';
        for (const db of data.databases) {
            const isSystem = SYSTEM_DBS.includes(db.name);
            const card = document.createElement('div');
            card.className = `db-card glass-card ${isSystem ? 'db-system' : ''}`;
            card.innerHTML = `
                <div class="db-card-name"><i class="fa-solid fa-database"></i> ${db.name}</div>
                ${!isSystem ? `<button class="btn-sm btn-danger" onclick="dropDatabase('${db.name}')"><i class="fa-solid fa-trash-can"></i></button>` : ''}`;
            el.appendChild(card);
        }
    } catch(e) {
        const el = document.getElementById('databases-list');
        if (el) el.innerHTML = `<div class="empty-state"><i class="fa-solid fa-database"></i><div class="empty-state-text">${LANG.DB_CONNECTION_FAIL}</div></div>`;
    }
}

async function createDatabase() {
    const input = document.getElementById('new-db-name');
    const name = input.value.trim();
    if (!name) { toast('error', LANG.MSG_DB_ENTER_NAME); return; }
    try {
        const r = await fetch(`${API}/api/databases`, {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({name})});
        const d = await r.json();
        if (d.error) { toast('error', d.error); return; }
        toast('success', `${name} ${LANG.MSG_DB_CREATED}`);
        input.value = '';
        loadDatabases();
    } catch(e) { toast('error', e.message); }
}

async function dropDatabase(name) {
    showModal(LANG.MSG_DB_CONFIRM_TITLE, LANG.MSG_DB_CONFIRM_BODY.replace('{name}', name), [
        { label: LANG.BTN_CANCEL, class: 'action-btn action-btn-ghost', action: 'closeModal()' },
        { label: LANG.BTN_DELETE, class: 'action-btn action-btn-danger', action: `confirmDropDatabase('${name}')` },
    ]);
}

async function confirmDropDatabase(name) {
    closeModal();
    try {
        const r = await fetch(`${API}/api/databases/${name}`, {method:'DELETE'});
        const d = await r.json();
        if (d.error) { toast('error', d.error); return; }
        toast('success', `${name} ${LANG.MSG_DB_DELETED}`);
        loadDatabases();
    } catch(e) { toast('error', e.message); }
}

// ─── Terminal ────────────────────────────
function handleTerminalKey(e) {
    if (e.key === 'Enter') runTerminalCommand();
}

async function runTerminalCommand() {
    const input = document.getElementById('terminal-input');
    const cmd = input.value.trim();
    if (!cmd) return;
    input.value = '';

    const output = document.getElementById('terminal-output');
    output.innerHTML += `<div class="terminal-cmd">${escapeHtml(cmd)}</div>`;

    try {
        const r = await fetch(`${API}/api/run`, {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({command: cmd})});
        const d = await r.json();
        if (d.error) {
            output.innerHTML += `<div class="terminal-stderr">${escapeHtml(d.error)}</div>`;
        } else {
            if (d.stdout) output.innerHTML += `<div class="terminal-stdout">${escapeHtml(d.stdout)}</div>`;
            if (d.stderr) output.innerHTML += `<div class="terminal-stderr">${escapeHtml(d.stderr)}</div>`;
        }
    } catch(e) {
        output.innerHTML += `<div class="terminal-stderr">Error: ${escapeHtml(e.message)}</div>`;
    }
    output.scrollTop = output.scrollHeight;
}

function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

// ─── Logs ────────────────────────────────
async function loadLogs() {
    try {
        const res = await fetch(`${API}/api/logs`);
        const data = await res.json();
        const sidebar = document.getElementById('logs-sidebar');
        if (!sidebar) return;
        sidebar.innerHTML = '';
        const labels = {
            apache_error:'Apache Error', apache_access:'Apache Access',
            mysql_error:'MySQL Error', nginx_error:'Nginx Error',
            nginx_access:'Nginx Access', php_error:'PHP Error',
        };
        for (const name of data.available) {
            const item = document.createElement('div');
            item.className = `log-item ${currentLogName === name ? 'active' : ''}`;
            item.onclick = () => selectLog(name, item);
            item.innerHTML = `<div>${labels[name] || name}</div><span class="log-item-size">${data.sizes[name] || '0 B'}</span>`;
            sidebar.appendChild(item);
        }
    } catch(e) { console.error('Logs error:', e); }
}

async function selectLog(name, el) {
    currentLogName = name;
    document.querySelectorAll('.log-item').forEach(i => i.classList.remove('active'));
    if (el) el.classList.add('active');
    document.getElementById('log-title').textContent = name.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
    await refreshCurrentLog();
}

async function refreshCurrentLog() {
    if (!currentLogName) return;
    try {
        const r = await fetch(`${API}/api/logs/${currentLogName}?lines=200`);
        const d = await r.json();
        const el = document.getElementById('log-output');
        el.textContent = d.error ? `${LANG.LOG_ERROR} ${d.error}` : (d.lines.length === 0 ? LANG.LOG_FILE_EMPTY : d.lines.join('\n'));
        el.scrollTop = el.scrollHeight;
    } catch(e) { document.getElementById('log-output').textContent = `${LANG.LOG_ERROR} ${e.message}`; }
}

async function clearCurrentLog() {
    if (!currentLogName) return;
    try { await fetch(`${API}/api/logs/${currentLogName}/clear`, {method:'POST'}); toast('success', LANG.MSG_LOG_CLEARED); refreshCurrentLog(); loadLogs(); }
    catch(e) { toast('error', e.message); }
}

// ─── Ports ───────────────────────────────
async function loadPorts() {
    try {
        const res = await fetch(`${API}/api/ports`);
        const data = await res.json();
        const grid = document.getElementById('ports-grid');
        if (!grid) return;
        grid.innerHTML = '';
        for (const [name, info] of Object.entries(data)) {
            const card = document.createElement('div');
            card.className = 'port-card glass-card';
            card.innerHTML = `
                <div class="port-card-name">${name}</div>
                <div class="port-card-number ${info.open ? 'open' : 'closed'}">${info.port}</div>
                <span class="port-card-status ${info.open ? 'open' : 'closed'}">${info.open ? (LANG.OPEN || 'Open') : (LANG.CLOSED || 'Closed')}</span>`;
            grid.appendChild(card);
        }
    } catch(e) { console.error('Ports error:', e); }
}

// ─── Hosts File ──────────────────────────
async function loadHostsFile() {
    try {
        const r = await fetch(`${API}/api/hosts`);
        const d = await r.json();
        const el = document.getElementById('hosts-editor');
        if (el) el.value = d.content || d.error || '';
    } catch(e) { console.error('Hosts error:', e); }
}

async function saveHostsFile() {
    const content = document.getElementById('hosts-editor').value;
    try {
        const r = await fetch(`${API}/api/hosts`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({content})});
        const d = await r.json();
        toast(d.error ? 'error' : 'success', d.error || LANG.MSG_HOSTS_SAVED);
    } catch(e) { toast('error', e.message); }
}

// ─── Settings ────────────────────────────
async function loadSettings() {
    try {
        const [infoR, configR, servicesR] = await Promise.all([
            fetch(`${API}/api/info`), 
            fetch(`${API}/api/config`),
            fetch(`${API}/api/config/services`)
        ]);
        const info = await infoR.json();
        const config = await configR.json();
        const services = await servicesR.json();

        const pathsEl = document.getElementById('settings-paths');
        if (pathsEl) pathsEl.innerHTML = `
            <div class="setting-row"><span class="setting-label">Octobox Root</span><span class="setting-value">${info.octobox_root}</span></div>
            <div class="setting-row"><span class="setting-label">WWW</span><span class="setting-value">${info.www_dir}</span></div>
            <div class="setting-row"><span class="setting-label">Document Root</span><span class="setting-value">${info.document_root}</span></div>
            <div class="setting-row"><span class="setting-label">Auto VHost</span><span class="setting-value">${info.auto_vhosts ? (LANG.OPEN || 'On') : (LANG.CLOSED || 'Off')}</span></div>
            <div class="setting-row"><span class="setting-label">${LANG.SETTINGS_LANGUAGE || 'Language'}</span><span class="setting-value">${info.language}</span></div>
            <div class="setting-row"><span class="setting-label">Python</span><span class="setting-value">${info.python_version}</span></div>
            <div class="setting-row"><span class="setting-label">OS</span><span class="setting-value">${info.os_info}</span></div>
            <div class="setting-row"><span class="setting-label">Hostname</span><span class="setting-value">${info.hostname}</span></div>
            <div class="setting-row"><span class="setting-label">PyOctobox Port</span><span class="setting-value">${info.pyoctobox_port}</span></div>`;

        const svcEl = document.getElementById('settings-services');
        if (svcEl) {
            svcEl.innerHTML = '';
            const svcs = ['apache','mysql','nginx','php','mongodb','postgresql','memcached','redis','mailpit','cronical','tor'];
            for (const name of svcs) {
                const svcConf = config[name] || {};
                // Check both cases to be safe, default to '0' if missing
                const val = svcConf.Use || svcConf.use || '0';
                const on = val === '-1' || val === '1';
                
                const row = document.createElement('div');
                row.className = 'setting-row';
                row.innerHTML = `<span class="setting-label">${name.charAt(0).toUpperCase()+name.slice(1)}</span>
                    <label class="toggle"><input type="checkbox" ${on?'checked':''} onchange="toggleSvcConfig('${name}',this.checked)"><span class="toggle-slider"></span></label>`;
                svcEl.appendChild(row);
            }
        }

        const startupEl = document.getElementById('settings-startup');
        if (startupEl) {
            startupEl.innerHTML = `
                <div class="setting-row">
                    <span class="setting-label">${LANG.SETTING_RUN_STARTUP || 'Run at Startup'}</span>
                    <label class="toggle"><input type="checkbox" ${info.run_at_startup?'checked':''} onchange="updatePreference('RunAtStartup',this.checked)"><span class="toggle-slider"></span></label>
                </div>
                <div class="setting-row">
                    <span class="setting-label">${LANG.SETTING_MINIMIZED || 'Start Minimized'}</span>
                    <label class="toggle"><input type="checkbox" ${info.start_minimized?'checked':''} onchange="updatePreference('MinimizeWhenRun',this.checked)"><span class="toggle-slider"></span></label>
                </div>
                <div class="setting-row">
                    <span class="setting-label">${LANG.SETTING_AUTO_START || 'Auto Start Services'}</span>
                    <label class="toggle"><input type="checkbox" ${info.auto_start_services?'checked':''} onchange="updatePreference('AutoStart',this.checked)"><span class="toggle-slider"></span></label>
                </div>
                <div class="setting-row">
                    <span class="setting-label">VHost TLD (örn: .test)</span>
                    <div class="port-input-group">
                        <input type="text" class="input-field tld-input" value="${info.vhost_tld || '.test'}" onchange="updatePreference('HostnameFormat', '{name}'+this.value)">
                    </div>
                </div>
            `;
        }

        const portEl = document.getElementById('settings-ports');
        if (portEl) {
            portEl.innerHTML = '';
            for (const [name, cfg] of Object.entries(services)) {
                if (cfg.port !== undefined) {
                    const isRunning = cfg.running;
                    const row = document.createElement('div');
                    row.className = 'setting-row' + (isRunning ? ' disabled' : '');
                    row.innerHTML = `
                        <div class="setting-label-wrap">
                            <span class="setting-label">${name.charAt(0).toUpperCase()+name.slice(1)} Port</span>
                            ${isRunning ? `<span class="setting-hint">(${LANG.MSG_STOP_TO_CHANGE || 'Önce servisi durdurun'})</span>` : ''}
                        </div>
                        <div class="port-input-group">
                            <input type="number" class="input-field port-input" 
                                value="${cfg.port}" 
                                ${isRunning ? 'disabled' : ''} 
                                onchange="updateServicePort('${name}',this.value)">
                        </div>`;
                    portEl.appendChild(row);
                }
            }
        }

        // Dashboard visibility toggles
        const visEl = document.getElementById('settings-visibility');
        if (visEl) {
            visEl.innerHTML = '';
            for (const [name, cfg] of Object.entries(services)) {
                const row = document.createElement('div');
                row.className = 'setting-row';
                row.innerHTML = `<span class="setting-label">${name.charAt(0).toUpperCase()+name.slice(1)} Dashboard'da Göster</span>
                    <label class="toggle">
                        <input type="checkbox" ${!cfg.hidden ? 'checked' : ''} onchange="toggleServiceVisibility('${name}', this.checked)">
                        <span class="toggle-slider"></span>
                    </label>`;
                visEl.appendChild(row);
            }
        }

        // Quick links editor
        renderQuickLinksEditor();

        const preEl = document.getElementById('config-preview');
        if (preEl) {
            let txt = '';
            for (const [sec, vals] of Object.entries(config)) {
                txt += `[${sec}]\n`;
                for (const [k,v] of Object.entries(vals)) txt += `${k}=${v}\n`;
                txt += '\n';
            }
            preEl.textContent = txt || 'Yüklenemedi';
        }
    } catch(e) { console.error('Settings error:', e); }
}

async function toggleSvcConfig(name, enabled) {
    try {
        await fetch(`${API}/api/config/service/${name}`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({enabled})});
        toast('success', `${name} ${enabled ? LANG.MSG_SVC_ENABLED : LANG.MSG_SVC_DISABLED}`);
        // Small delay then reload settings to sync UI and preview
        setTimeout(loadSettings, 500);
    } catch(e) { toast('error', e.message); }
}

async function updatePreference(key, value) {
    try {
        const valStr = (typeof value === 'boolean') ? (value ? '-1' : '0') : value;
        await fetch(`${API}/api/config/preference`, {
            method:'POST', 
            headers:{'Content-Type':'application/json'}, 
            body:JSON.stringify({key, value: valStr})
        });
        toast('success', `${LANG.MSG_CONFIRM || 'Saved'}`);
        setTimeout(loadSettings, 500);
    } catch(e) { toast('error', e.message); }
}

async function toggleServiceVisibility(name, show) {
    try {
        await fetch(`${API}/api/config/service/${name}/hide`, {
            method:'POST',
            headers:{'Content-Type':'application/json'},
            body:JSON.stringify({hidden: !show})
        });
        toast('success', `${name} görünürlüğü güncellendi.`);
        // Note: we don't reload services immediately to avoid jumping, 
        // but dashboard will be updated on next view
    } catch(e) { toast('error', e.message); }
}

// ─── Node.js Management ──────────────────
async function loadNodeInfo() {
    try {
        const res = await fetch(`${API}/api/nodejs/info`);
        const data = await res.json();
        renderNodeVersions(data);
        loadNodePackages(); // Load packages for current version
    } catch (err) { console.error('NodeJS info error:', err); }
}

function renderNodeVersions(data) {
    const list = document.getElementById('node-versions-list');
    if (!list) return;
    list.innerHTML = '';

    if (data.versions.length === 0) {
        list.innerHTML = `<div class="empty-state"><i class="fa-brands fa-node-js"></i><div class="empty-state-text">Hiç Node.js sürümü bulunamadı.</div></div>`;
        return;
    }

    data.versions.forEach(v => {
        const isActive = v.id === data.current;
        const item = document.createElement('div');
        item.className = `node-version-item ${isActive ? 'active' : ''}`;
        item.innerHTML = `
            <div class="node-version-info">
                <div class="node-version-id"><i class="fa-brands fa-node-js" style="color:#68a063"></i> ${v.id}</div>
                <div class="node-version-path">${v.path}</div>
            </div>
            <div class="node-version-actions">
                ${isActive 
                    ? `<span class="node-version-badge">${LANG.NODE_CURRENT_ACTIVE || 'Active'}</span>`
                    : `<button class="btn-sm btn-primary" onclick="switchNodeVersion('${v.id}')"><i class="fa-solid fa-check"></i> ${LANG.NODE_SELECT_VERSION || 'Select'}</button>`
                }
            </div>
        `;
        list.appendChild(item);
    });
}

async function switchNodeVersion(versionId) {
    toast('info', `${versionId} ...`);
    try {
        const res = await fetch(`${API}/api/nodejs/select`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ version: versionId })
        });
        const data = await res.json();
        if (data.status === 'success') {
            toast('success', LANG.NODE_SWITCH_SUCCESS || 'Node.js switched');
            loadNodeInfo();
        } else {
            toast('error', data.error);
        }
    } catch (err) { toast('error', err.message); }
}

async function loadNodePackages() {
    const list = document.getElementById('node-packages-list');
    if (!list) return;
    list.innerHTML = `<div class="loading-spinner" style="padding:20px;text-align:center"><i class="fa-solid fa-circle-notch fa-spin"></i></div>`;

    try {
        const res = await fetch(`${API}/api/nodejs/packages`);
        const data = await res.json();
        list.innerHTML = '';

        if (!data.packages || data.packages.length === 0) {
            list.innerHTML = `<div style="padding:20px;color:var(--text-dim);font-size:0.85rem">${LANG.NODE_NO_PACKAGES || 'No packages found.'}</div>`;
            return;
        }

        data.packages.forEach(pkg => {
            const item = document.createElement('div');
            item.className = 'node-package-item';
            item.innerHTML = `
                <div class="node-package-info">
                    <div class="node-package-name">${pkg.name}</div>
                    <div class="node-package-ver">v${pkg.version}</div>
                </div>
                <div class="node-package-icon">
                    <i class="fa-solid fa-box-archive" style="color:var(--text-dim)"></i>
                </div>
            `;
            list.appendChild(item);
        });
    } catch (err) { 
        list.innerHTML = `<div style="padding:20px;color:var(--danger)">Hata: ${err.message}</div>`;
    }
}

async function renderQuickLinksEditor() {
    const el = document.getElementById('settings-quicklinks');
    if (!el) return;
    
    const r = await fetch(`${API}/api/quicklinks`);
    const allLinks = await r.json();
    // System links are the first 3 usually, but let's just allow editing EVERYTHING that's not a project
    const customLinks = allLinks.filter(l => l.icon !== 'folder' && !['localhost', 'phpMyAdmin', 'Mailpit'].includes(l.name));

    el.innerHTML = `
        <div id="quicklinks-list">
            ${customLinks.map((l, i) => `
                <div class="quicklink-edit-row">
                    <input type="text" value="${l.name}" placeholder="Ad" class="input-field-sm ql-name">
                    <input type="text" value="${l.url}" placeholder="URL" class="input-field-sm ql-url">
                    <input type="text" value="${l.icon}" placeholder="Icon (fa name)" class="input-field-sm ql-icon">
                    <button class="btn-sm btn-danger" onclick="removeQuickLink(${i})"><i class="fa-solid fa-trash"></i></button>
                </div>
            `).join('')}
        </div>
        <button class="btn-sm btn-success" style="margin-top:10px" onclick="addQuickLinkRow()"><i class="fa-solid fa-plus"></i> Yeni Link Ekle</button>
        <button class="btn-sm" style="margin-top:10px" onclick="saveQuickLinks()"><i class="fa-solid fa-save"></i> Kaydet</button>
    `;
}

let qlTemp = null;

async function addQuickLinkRow() {
    const list = document.getElementById('quicklinks-list');
    const div = document.createElement('div');
    div.className = 'quicklink-edit-row';
    div.innerHTML = `
        <input type="text" placeholder="Ad" class="input-field-sm ql-name">
        <input type="text" placeholder="URL" class="input-field-sm ql-url">
        <input type="text" placeholder="Icon (globe, link...)" class="input-field-sm ql-icon">
        <button class="btn-sm btn-danger" onclick="this.parentElement.remove()"><i class="fa-solid fa-trash"></i></button>
    `;
    list.appendChild(div);
}

function removeQuickLink(index) {
    const rows = document.querySelectorAll('.quicklink-edit-row');
    if (rows[index]) rows[index].remove();
}

async function saveQuickLinks() {
    const rows = document.querySelectorAll('.quicklink-edit-row');
    const links = [];
    rows.forEach(row => {
        const name = row.querySelector('.ql-name').value;
        const url = row.querySelector('.ql-url').value;
        const icon = row.querySelector('.ql-icon').value;
        if (name && url) {
            links.push({name, url, icon: icon || 'link'});
        }
    });
    
    try {
        await fetch(`${API}/api/config/quicklinks`, {
            method:'POST',
            headers:{'Content-Type':'application/json'},
            body:JSON.stringify({links})
        });
        toast('success', 'Hızlı erişim linkleri kaydedildi.');
        loadQuickLinks();
    } catch(e) { toast('error', e.message); }
}
async function updateServicePort(name, port) {
    if (!port || isNaN(port) || port <= 0) {
        toast('error', 'Geçerli bir port numarası giriniz.');
        loadSettings();
        return;
    }
    try {
        await fetch(`${API}/api/config/service/${name}/port`, {
            method:'POST', 
            headers:{'Content-Type':'application/json'}, 
            body:JSON.stringify({port})
        });
        toast('success', `${name} port güncellendi: ${port}`);
        setTimeout(loadSettings, 500);
    } catch(e) { toast('error', e.message); }
}

async function changeLanguage(val) {
    try {
        const r = await fetch(`${API}/api/config/preference`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ key: 'Lang', value: val })
        });
        const d = await r.json();
        if (d.status === 'ok') {
            toast('success', LANG.MSG_LANG_CHANGED || 'Language changed. Reloading...');
            setTimeout(() => location.reload(), 1000);
        } else {
            toast('error', d.message || 'Error');
        }
    } catch (e) { toast('error', e.message); }
}

function toggleLangMenu() {
    const dropdown = document.getElementById('lang-dropdown');
    dropdown.classList.toggle('active');
}

// Close dropdown when clicking outside
window.addEventListener('click', (e) => {
    const dropdown = document.getElementById('lang-dropdown');
    if (dropdown && !dropdown.contains(e.target)) {
        dropdown.classList.remove('active');
    }
});

// ─── Tools ───────────────────────────────
async function loadTools() {
    try {
        const r = await fetch(`${API}/api/tools`);
        const tools = await r.json();
        const grid = document.getElementById('tools-grid');
        if (!grid) return;
        grid.innerHTML = '';
        const iconMap = {
            'git-branch':'fa-solid fa-code-branch', hexagon:'fa-brands fa-node-js', package:'fa-solid fa-box-open',
            code:'fa-solid fa-code', globe:'fa-solid fa-globe', database:'fa-solid fa-database',
            edit:'fa-solid fa-pen-to-square', terminal:'fa-solid fa-terminal',
        };
        for (const t of tools) {
            const card = document.createElement('div');
            card.className = 'tool-card glass-card';
            card.innerHTML = `
                <div class="tool-card-icon"><i class="${iconMap[t.icon] || 'fa-solid fa-toolbox'}"></i></div>
                <div class="tool-card-name">${t.label}</div>
                <div class="tool-card-version">${t.version || '-'}</div>`;
            grid.appendChild(card);
        }
    } catch(e) { console.error('Tools error:', e); }
}

// ─── Modal ───────────────────────────────
function showModal(title, body, buttons) {
    document.getElementById('modal-title').textContent = title;
    document.getElementById('modal-body').innerHTML = body;
    const footer = document.getElementById('modal-footer');
    footer.innerHTML = '';
    for (const btn of buttons) {
        footer.innerHTML += `<button class="${btn.class}" onclick="${btn.action}">${btn.label}</button>`;
    }
    document.getElementById('modal-overlay').classList.add('active');
}

function closeModal() {
    document.getElementById('modal-overlay').classList.remove('active');
}

// ─── Toast ───────────────────────────────
function toast(type, message) {
    const container = document.getElementById('toast-container');
    const icons = { success: '✅', error: '❌', info: 'ℹ️', warning: '⚠️' };
    const t = document.createElement('div');
    t.className = `toast ${type}`;
    t.innerHTML = `<span class="toast-icon">${icons[type]||'ℹ️'}</span><span class="toast-message">${message}</span>`;
    container.appendChild(t);
    setTimeout(() => { t.style.animation = 'slideOut 0.3s ease forwards'; setTimeout(() => t.remove(), 300); }, 4000);
}

// ─── Tor Service ─────────────────────────
async function loadTorStatus() {
    if (currentPage !== 'tor') return;
    try {
        const r = await fetch(`${API}/api/tor/status`);
        const d = await r.json();
        
        const rSvc = await fetch(`${API}/api/services`);
        const svcs = await rSvc.json();
        const torSvc = svcs.tor || { running: false };

        // Also fetch projects for selection
        const rProj = await fetch(`${API}/api/projects`);
        const projects = await rProj.json();

        renderTorUI(torSvc, d, projects);
    } catch(e) { console.error('Tor status error:', e); }
}

function renderTorUI(svc, data, projects) {
    const statusChip = document.getElementById('tor-status-chip');
    const actionsUi = document.getElementById('tor-actions-ui');
    const addrEl = document.getElementById('onion-address');
    const infoBox = document.getElementById('tor-info-box');
    const warnBox = document.getElementById('tor-warn-box');
    const projSelect = document.getElementById('tor-project-select');

    if (!statusChip) return;

    if (!data.has_binary) {
        statusChip.className = 'tor-status-chip inactive';
        statusChip.innerHTML = `<i class="fa-solid fa-circle"></i> <span>${LANG.NOT_INSTALLED}</span>`;
        actionsUi.innerHTML = '';
        warnBox.style.display = 'flex';
        infoBox.style.display = 'none';
        addrEl.textContent = '---';
        return;
    }

    warnBox.style.display = 'none';
    const running = svc.running;

    statusChip.className = `tor-status-chip ${running ? 'active' : 'inactive'}`;
    statusChip.innerHTML = `<i class="fa-solid fa-circle"></i> <span>${running ? LANG.RUNNING : LANG.STOPPED}</span>`;

    actionsUi.innerHTML = running 
        ? `<button class="tor-btn tor-btn-stop" onclick="stopService('tor').then(loadTorStatus)">
             <i class="fa-solid fa-stop"></i> ${LANG.BTN_STOP}
           </button>
           <button class="tor-btn tor-btn-restart" onclick="restartService('tor').then(loadTorStatus)">
             <i class="fa-solid fa-arrows-rotate"></i> ${LANG.BTN_RESTART}
           </button>`
        : `<button class="tor-btn tor-btn-start" onclick="startService('tor').then(loadTorStatus)">
             <i class="fa-solid fa-play"></i> ${LANG.BTN_START}
           </button>`;

    if (running && data.address) {
        addrEl.textContent = data.address;
        infoBox.style.display = 'flex';
    } else {
        addrEl.textContent = running ? (LANG.STARTING || 'Wait...') : '---';
        infoBox.style.display = 'none';
    }

    // Render custom dropdown options
    const optionsContainer = document.getElementById('custom-select-options');
    const labelEl = document.getElementById('selected-project-label');
    const hiddenInput = document.getElementById('tor-project-select');

    if (optionsContainer && projects) {
        const savedProj = data.project || "";
        
        // Initial render or count mismatch
        if (optionsContainer.children.length === 0 || projects.length !== optionsContainer.children.length) {
            optionsContainer.innerHTML = '';
            
            for (const p of projects) {
                const item = document.createElement('div');
                item.className = `custom-option ${p.name === savedProj ? 'selected' : ''}`;
                item.innerHTML = `<i class="fa-solid fa-folder-tree"></i> <span>${p.name}</span>`;
                item.onclick = (e) => {
                    e.stopPropagation();
                    selectCustomOption(p.name);
                };
                optionsContainer.appendChild(item);
            }
        }
        
        if (savedProj) {
            labelEl.textContent = savedProj;
            hiddenInput.value = savedProj;
        }
    }
}

function toggleCustomSelect() {
    const cont = document.getElementById('tor-project-custom-select');
    if (cont) cont.classList.toggle('open');
}

function selectCustomOption(val) {
    const labelEl = document.getElementById('selected-project-label');
    const hiddenInput = document.getElementById('tor-project-select');
    const cont = document.getElementById('tor-project-custom-select');
    const options = document.querySelectorAll('.custom-option');

    labelEl.textContent = val;
    hiddenInput.value = val;
    cont.classList.remove('open');

    options.forEach(opt => {
        if (opt.textContent.trim() === val) opt.classList.add('selected');
        else opt.classList.remove('selected');
    });
}

// Close dropdown when clicking outside
window.addEventListener('click', (e) => {
    const cont = document.getElementById('tor-project-custom-select');
    if (cont && !cont.contains(e.target)) {
        cont.classList.remove('open');
    }
});

function applyTorProject() {
    const val = document.getElementById('tor-project-select').value;
    if (!val) {
        toast('warning', 'Lütfen önce bir proje seçin.');
        return;
    }
    setTorProject(val);
}

async function setTorProject(project) {
    try {
        await fetch(`${API}/api/tor/project`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ project })
        });
        toast('success', LANG.MSG_CONFIRM || 'Saved');
        loadTorStatus();
    } catch (e) { toast('error', e.message); }
}

function confirmResetTor() {
    showModal(
        LANG.TOR_RESET,
        `<div style="text-align: center; padding: 20px;">
            <i class="fa-solid fa-triangle-exclamation" style="font-size: 3rem; color: #ef4444; margin-bottom: 20px;"></i>
            <p>${LANG.TOR_RESET_CONFIRM}</p>
         </div>`,
        [
            { label: 'İptal', class: 'btn-sm btn-ghost', action: 'closeModal()' },
            { label: LANG.TOR_RESET, class: 'btn-sm btn-danger', action: 'resetTor()' }
        ]
    );
}

async function resetTor() {
    try {
        closeModal();
        toast('info', 'Tor sıfırlanıyor, lütfen bekleyin...');
        await fetch(`${API}/api/tor/reset`, { method: 'POST' });
        toast('success', 'Tor sıfırlandı. Yeni adres oluşturuluyor.');
        startService('tor').then(loadTorStatus);
    } catch (e) { toast('error', e.message); }
}

function copyOnionAddress() {
    const addr = document.getElementById('onion-address').textContent;
    if (addr && addr !== '---' && addr !== 'Wait...') {
        navigator.clipboard.writeText(addr);
        toast('success', 'Adres kopyalandı.');
    }
}

// ─── Public Domain Service ─────────────────
async function loadPubDomainStatus() {
    if (currentPage !== 'pubdomain') return;
    try {
        const r = await fetch(`${API}/api/pubdomain/status`);
        const d = await r.json();
        
        const rSvc = await fetch(`${API}/api/services`);
        const svcs = await rSvc.json();
        const pubSvc = svcs.pubdomain || { running: false };

        const rProj = await fetch(`${API}/api/projects`);
        const projects = await rProj.json();

        renderPubDomainUI(pubSvc, d, projects);
    } catch(e) { console.error('PubDomain status error:', e); }
}

function renderPubDomainUI(svc, data, projects) {
    const statusChip = document.getElementById('pubdomain-status-chip');
    const actionsUi = document.getElementById('pubdomain-actions-ui');
    const providerSelect = document.getElementById('pubdomain-provider');
    const tokenInput = document.getElementById('pubdomain-token');

    if (!statusChip) return;

    const running = svc.running;
    statusChip.className = `tor-status-chip ${running ? 'active' : 'inactive'}`;
    statusChip.innerHTML = `<i class="fa-solid fa-circle"></i> <span>${running ? LANG.RUNNING : LANG.STOPPED}</span>`;

    actionsUi.innerHTML = running 
        ? `<button class="tor-btn tor-btn-stop" onclick="stopService('pubdomain').then(loadPubDomainStatus)">
             <i class="fa-solid fa-stop"></i> ${LANG.BTN_STOP}
           </button>`
        : `<button class="tor-btn tor-btn-start" onclick="startService('pubdomain').then(loadPubDomainStatus)">
             <i class="fa-solid fa-play"></i> ${LANG.BTN_START}
           </button>`;

    if (!running) {
        const prov = data.provider || 'cloudflare';
        document.getElementById('pubdomain-provider').value = prov;
        document.getElementById('pubdomain-selected-provider-label').textContent = prov === 'cloudflare' ? 'Cloudflare Tunnel' : 'Ngrok';
        
        const provOpts = document.querySelectorAll('#pubdomain-provider-options .custom-option');
        provOpts.forEach(opt => {
            if (opt.onclick.toString().includes(prov)) opt.classList.add('selected');
            else opt.classList.remove('selected');
        });

        tokenInput.value = data[prov].token || '';
        togglePubDomainInputs();
    }

    const optionsContainer = document.getElementById('pubdomain-custom-select-options');
    const labelEl = document.getElementById('pubdomain-selected-project-label');
    const hiddenInput = document.getElementById('pubdomain-project-select');

    if (optionsContainer && projects) {
        const savedProj = data.project || "";
        if (optionsContainer.children.length === 0 || projects.length !== optionsContainer.children.length) {
            optionsContainer.innerHTML = '';
            for (const p of projects) {
                const item = document.createElement('div');
                item.className = `custom-option ${p.name === savedProj ? 'selected' : ''}`;
                item.innerHTML = `<i class="fa-solid fa-folder-tree"></i> <span>${p.name}</span>`;
                item.onclick = (e) => {
                    e.stopPropagation();
                    selectPubDomainProject(p.name);
                };
                optionsContainer.appendChild(item);
            }
        }
        if (savedProj) {
            labelEl.textContent = savedProj;
            hiddenInput.value = savedProj;
        }
    }
}

function togglePubDomainInputs() {
    const provider = document.getElementById('pubdomain-provider').value;
    const hint = document.getElementById('pubdomain-hint');
    if (provider === 'cloudflare') {
        hint.textContent = LANG.PUBDOMAIN_CF_HINT || 'Cloudflare Tunnel token\'ınızı buraya yapıştırın.';
    } else {
        hint.textContent = LANG.PUBDOMAIN_NGROK_HINT || 'Ngrok AuthToken\'ınızı buraya yapıştırın.';
    }
}

function togglePubDomainSelect() {
    document.getElementById('pubdomain-project-custom-select').classList.toggle('open');
}

function selectPubDomainProject(val) {
    document.getElementById('pubdomain-selected-project-label').textContent = val;
    document.getElementById('pubdomain-project-select').value = val;
    document.getElementById('pubdomain-project-custom-select').classList.remove('open');
    const options = document.querySelectorAll('#pubdomain-custom-select-options .custom-option');
    options.forEach(opt => {
        if (opt.textContent.trim() === val) opt.classList.add('selected');
        else opt.classList.remove('selected');
    });
}

async function savePubDomainConfig() {
    const provider = document.getElementById('pubdomain-provider').value;
    const token = document.getElementById('pubdomain-token').value;
    const project = document.getElementById('pubdomain-project-select').value;

    if (!token || !project) {
        toast('warning', 'Lütfen tüm alanları doldurun.');
        return;
    }

    try {
        await fetch(`${API}/api/pubdomain/config`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ provider, token, project })
        });
        toast('success', LANG.MSG_CONFIRM || 'Kaydedildi');
        loadPubDomainStatus();
    } catch (e) { toast('error', e.message); }
}

function togglePubDomainProviderSelect() {
    const cont = document.getElementById('pubdomain-provider-custom-select');
    if (cont) cont.classList.toggle('open');
}

function selectPubDomainProvider(val) {
    document.getElementById('pubdomain-provider').value = val;
    document.getElementById('pubdomain-selected-provider-label').textContent = val === 'cloudflare' ? 'Cloudflare Tunnel' : 'Ngrok';
    document.getElementById('pubdomain-provider-custom-select').classList.remove('open');
    
    const options = document.querySelectorAll('#pubdomain-provider-options .custom-option');
    options.forEach(opt => {
        if (opt.onclick.toString().includes(`'${val}'`)) opt.classList.add('selected');
        else opt.classList.remove('selected');
    });

    const tokenInput = document.getElementById('pubdomain-token');
    fetch(`${API}/api/pubdomain/status`).then(r => r.json()).then(data => {
        tokenInput.value = data[val].token || '';
        togglePubDomainInputs();
    });
}

// Update refresh interval to include Tor, PubDomain and DDNS
setInterval(() => {
    if (currentPage === 'tor') loadTorStatus();
    if (currentPage === 'pubdomain') loadPubDomainStatus();
    if (currentPage === 'ddns') loadDDNSStatus();
}, 5000);

// ─── Dynamic DNS Service ─────────────────
async function loadDDNSStatus() {
    if (currentPage !== 'ddns') return;
    try {
        const r = await fetch(`${API}/api/ddns/status`);
        const d = await r.json();
        renderDDNSUI(d);
    } catch(e) { console.error('DDNS status error:', e); }
}

function renderDDNSUI(data) {
    const chip = document.getElementById('ddns-status-chip');
    const text = document.getElementById('ddns-status-text');
    const lastUpdateEl = document.getElementById('ddns-last-update');
    const logStatusEl = document.getElementById('ddns-log-status');
    const actionsUi = document.getElementById('ddns-actions-ui');

    if (!chip) return;

    const isOk = data.status.includes('OK');
    const running = data.enabled;

    chip.className = `tor-status-chip ${running ? (isOk ? 'active' : 'warn') : 'inactive'}`;
    text.textContent = running ? (isOk ? (LANG.RUNNING || 'Aktif') : 'Hata') : (LANG.STOPPED || 'Durduruldu');
    
    lastUpdateEl.textContent = `Son Güncelleme: ${data.last_update}`;
    logStatusEl.textContent = `Durum: ${data.status}`;

    if (actionsUi) {
        actionsUi.innerHTML = running 
            ? `<button class="tor-btn tor-btn-stop" onclick="stopDDNS()">
                <i class="fa-solid fa-stop"></i> ${LANG.BTN_STOP}
              </button>`
            : `<button class="tor-btn tor-btn-start" onclick="startDDNS()">
                <i class="fa-solid fa-play"></i> ${LANG.BTN_START}
              </button>`;
    }

    // Update form if not already edited
    if (!document.activeElement || !['INPUT'].includes(document.activeElement.tagName)) {
        if (data.provider) selectDDNSProvider(data.provider, false);
        if (data.provider === 'duckdns') {
            document.getElementById('ddns-duckdns-domain').value = data.domain || '';
            document.getElementById('ddns-duckdns-token').value = data.token || '';
        } else if (data.provider === 'noip') {
            document.getElementById('ddns-noip-host').value = data.host || '';
            document.getElementById('ddns-noip-user').value = data.user || '';
        } else if (data.provider === 'freedns') {
            document.getElementById('ddns-freedns-token').value = data.token || '';
        }
    }
}

function toggleDDNSProviderSelect() {
    document.getElementById('ddns-provider-custom-select').classList.toggle('open');
}

function selectDDNSProvider(val, updateUI = true) {
    document.getElementById('ddns-provider').value = val;
    const labels = { duckdns: 'DuckDNS', noip: 'No-IP', freedns: 'Afraid.org (FreeDNS)' };
    document.getElementById('ddns-selected-provider-label').textContent = labels[val] || val;
    document.getElementById('ddns-provider-custom-select').classList.remove('open');

    const options = document.querySelectorAll('#ddns-provider-options .custom-option');
    options.forEach(opt => {
        if (opt.onclick.toString().includes(`'${val}'`)) opt.classList.add('selected');
        else opt.classList.remove('selected');
    });

    if (updateUI) {
        document.querySelectorAll('.ddns-cred-group').forEach(g => g.style.display = 'none');
        const activeGroup = document.getElementById(`ddns-creds-${val}`);
        if (activeGroup) activeGroup.style.display = 'block';
    }
}

async function saveDDNSConfig() {
    const provider = document.getElementById('ddns-provider').value;
    let payload = { provider };

    if (provider === 'duckdns') {
        payload.domain = document.getElementById('ddns-duckdns-domain').value;
        payload.token = document.getElementById('ddns-duckdns-token').value;
    } else if (provider === 'noip') {
        payload.host = document.getElementById('ddns-noip-host').value;
        payload.user = document.getElementById('ddns-noip-user').value;
        payload.pass = document.getElementById('ddns-noip-pass').value;
    } else if (provider === 'freedns') {
        payload.token = document.getElementById('ddns-freedns-token').value;
    }

    try {
        await fetch(`${API}/api/ddns/config`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        toast('success', LANG.MSG_CONFIRM || 'Kaydedildi');
        loadDDNSStatus();
    } catch (e) { toast('error', e.message); }
}

async function updateDDNSNow() {
    toast('info', 'DDNS güncelleniyor...');
    try {
        const r = await fetch(`${API}/api/ddns/update-now`, { method: 'POST' });
        const d = await r.json();
        if (d.status === 'ok') toast('success', d.message);
        else toast('error', d.message);
        loadDDNSStatus();
    } catch (e) { toast('error', e.message); }
}

async function startDDNS() {
    try {
        await fetch(`${API}/api/ddns/start`, { method: 'POST' });
        toast('success', 'DDNS başlatıldı');
        loadDDNSStatus();
    } catch(e) { toast('error', e.message); }
}

async function stopDDNS() {
    try {
        await fetch(`${API}/api/ddns/stop`, { method: 'POST' });
        toast('success', 'DDNS durduruldu');
        loadDDNSStatus();
    } catch(e) { toast('error', e.message); }
}


