/**
 * main.js — Dashboard controller
 * Wires nav, pages, live data, alerts, QR scanner, entry log.
 */

/* ── State ─────────────────────────────────────────────────── */
const state = {
  zoneCounts:  { 'ZONE-A': 0, 'ZONE-B': 0, 'ZONE-C': 0, 'ZONE-D': 0 },
  thresholds:  { 'ZONE-A': 50, 'ZONE-B': 40, 'ZONE-C': 60, 'ZONE-D': 30 },
  alerts:      [],
  entries:     [],
  totalLive:   0,
  totalEntries: 0,
  alertCount:  0,
};

/* ── Navigation ─────────────────────────────────────────────── */
function navigate(pageId) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
  const page = document.getElementById('page-' + pageId);
  const nav  = document.querySelector(`.nav-item[data-page="${pageId}"]`);
  if (page) page.classList.add('active');
  if (nav)  nav.classList.add('active');

  document.getElementById('topbar-title').textContent = {
    dashboard: '🖥️  Command Centre',
    qr:        '🎟️  QR Entry Scanner',
    alerts:    '🚨  Alert Centre',
    entries:   '📋  Entry Log',
    crowd:     '📊  Crowd Analytics',
  }[pageId] || 'Dashboard';

  if (pageId === 'entries') loadEntries();
  if (pageId === 'alerts')  loadAlerts();
  if (pageId === 'crowd')   Charts.loadHistory(1);
}

/* ── Clock ──────────────────────────────────────────────────── */
function startClock() {
  const el = document.getElementById('topbar-time');
  function tick() {
    el.textContent = new Date().toLocaleString('en-IN', {
      weekday: 'short', hour: '2-digit', minute: '2-digit', second: '2-digit',
    });
  }
  tick();
  setInterval(tick, 1000);
}

/* ── Stat Card update ───────────────────────────────────────── */
function animateNumber(el, newVal) {
  const start = parseInt(el.textContent) || 0;
  const diff  = newVal - start;
  if (diff === 0) return;
  const steps = 20;
  let i = 0;
  const timer = setInterval(() => {
    i++;
    el.textContent = Math.round(start + diff * (i / steps));
    if (i >= steps) { clearInterval(timer); el.textContent = newVal; }
  }, 16);
}

function updateStatCards() {
  const total = Object.values(state.zoneCounts).reduce((a, b) => a + b, 0);
  state.totalLive = total;
  animateNumber(document.getElementById('stat-total-live'), total);
  animateNumber(document.getElementById('stat-entries'), state.totalEntries);
  animateNumber(document.getElementById('stat-alerts'),  state.alertCount);
}

/* ── Zone Cards ─────────────────────────────────────────────── */
function updateZoneCards() {
  ['ZONE-A', 'ZONE-B', 'ZONE-C', 'ZONE-D'].forEach(zone => {
    const count     = state.zoneCounts[zone] ?? 0;
    const limit     = state.thresholds[zone] ?? 50;
    const pct       = Math.min(Math.round(count / limit * 100), 100);
    const status    = count > limit * 0.9 ? 'danger' : count > limit * 0.7 ? 'warning' : 'ok';
    const key       = zone.replace('-', '').toLowerCase(); // zonea, zoneb...

    const countEl   = document.getElementById(`zone-count-${key}`);
    const barEl     = document.getElementById(`zone-bar-${key}`);
    const badgeEl   = document.getElementById(`zone-badge-${key}`);

    if (countEl)  animateNumber(countEl, count);
    if (barEl)  {
      barEl.style.width = pct + '%';
      barEl.className   = `zone-bar-fill ${status}`;
    }
    if (badgeEl) {
      badgeEl.textContent = status === 'danger' ? '🔴 CRITICAL' : status === 'warning' ? '🟡 WARNING' : '🟢 OK';
      badgeEl.className   = `zone-badge ${status}`;
    }
  });
}

/* ── Live crowd update (from WS) ────────────────────────────── */
window.addEventListener('crowd_update', (e) => {
  const { all, zone, count } = e.detail;
  if (all) Object.assign(state.zoneCounts, all);
  else if (zone) state.zoneCounts[zone] = count;

  updateZoneCards();
  updateStatCards();

  const ts = new Date().toISOString();
  Charts.pushLinePoint(ts, state.zoneCounts);
  Charts.updateBarChart(state.zoneCounts);
  Charts.drawHeatmap('heatmap-canvas', state.zoneCounts, state.thresholds);
});

/* ── Alert handling ─────────────────────────────────────────── */
window.addEventListener('ws_alert', (e) => {
  const alert = e.detail;
  state.alerts.unshift(alert);
  state.alertCount++;
  updateStatCards();
  updateAlertBadge();
  renderAlertItem(alert);
  showAlertToast(alert);
});

window.addEventListener('ws_alert_resolved', (e) => {
  const { id } = e.detail;
  state.alerts = state.alerts.filter(a => a.id !== id);
  document.getElementById(`alert-item-${id}`)?.remove();
  state.alertCount = Math.max(0, state.alertCount - 1);
  updateStatCards();
  updateAlertBadge();
});

function renderAlertItem(alert) {
  const container = document.getElementById('alerts-list');
  if (!container) return;
  const icons = { overcrowd: '⚠️', fraud: '🕵️', emergency: '🆘', camera_fail: '📷' };
  const titles = { overcrowd: 'Overcrowding Detected', fraud: 'Fraud Detected', emergency: 'Emergency', camera_fail: 'Camera Failure' };

  const div = document.createElement('div');
  div.className = `alert-item ${alert.type}`;
  div.id = `alert-item-${alert.id}`;
  div.innerHTML = `
    <span class="alert-icon">${icons[alert.type] ?? '❗'}</span>
    <div class="alert-body">
      <div class="alert-title">${titles[alert.type] ?? alert.type.toUpperCase()}</div>
      <div class="alert-msg">${alert.message}</div>
      <div class="alert-time">${new Date(alert.timestamp).toLocaleString()}</div>
    </div>
    <button class="alert-resolve-btn" onclick="resolveAlert(${alert.id})">✓ Resolve</button>
  `;
  container.prepend(div);
}

function updateAlertBadge() {
  const badge = document.getElementById('nav-alert-badge');
  if (badge) {
    badge.textContent = state.alertCount;
    badge.style.display = state.alertCount > 0 ? '' : 'none';
  }
}

function showAlertToast(alert) {
  const icons = { overcrowd: '⚠️', fraud: '🕵️', emergency: '🆘', camera_fail: '📷' };
  const type  = alert.type === 'fraud' ? 'warning' : alert.type === 'emergency' ? 'danger' : 'warning';
  showToast(icons[alert.type] + ' ' + alert.type.toUpperCase(), alert.message, type);
}

async function resolveAlert(id) {
  try {
    const r = await fetch(`${WS.API_BASE}/api/alerts/resolve/${id}`, { method: 'POST' });
    if (r.ok) {
      document.getElementById(`alert-item-${id}`)?.remove();
      state.alertCount = Math.max(0, state.alertCount - 1);
      updateAlertBadge();
      updateStatCards();
      showToast('Alert Resolved', `Alert #${id} has been resolved.`, 'success');
    }
  } catch(e) { console.error(e); }
}

async function loadAlerts() {
  try {
    const r = await fetch(`${WS.API_BASE}/api/alerts/`);
    if (!r.ok) return;
    const { alerts } = await r.json();
    state.alerts      = alerts;
    state.alertCount  = alerts.length;
    updateStatCards();
    updateAlertBadge();
    const container = document.getElementById('alerts-list');
    if (container) {
      container.innerHTML = '';
      if (alerts.length === 0) {
        container.innerHTML = '<p style="color:var(--text-muted);text-align:center;padding:32px;">✅ No active alerts</p>';
      } else {
        alerts.forEach(renderAlertItem);
      }
    }
  } catch(e) { console.warn('[alerts] fetch failed:', e); }
}

/* ── Manual Emergency Alert ─────────────────────────────────── */
async function sendEmergencyAlert() {
  const zone = prompt('Zone (ZONE-A/B/C/D) or leave blank:') || null;
  const msg  = prompt('Emergency message:') || 'Manual emergency triggered.';
  try {
    await fetch(`${WS.API_BASE}/api/alerts/create`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ type: 'emergency', message: msg, zone }),
    });
    showToast('Emergency Alert Sent', msg, 'danger');
  } catch(e) { alert('Failed to send alert.'); }
}

/* ── QR Scanner ─────────────────────────────────────────────── */
async function scanQR() {
  const qrCode  = document.getElementById('qr-input').value.trim();
  const gateId  = document.getElementById('gate-select').value;
  const resultEl = document.getElementById('scan-result');

  if (!qrCode) {
    showToast('Input Required', 'Please enter a QR code.', 'warning');
    return;
  }

  try {
    const r = await fetch(`${WS.API_BASE}/api/qr/scan`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ qr_code: qrCode, gate_id: gateId }),
    });
    const data = await r.json();

    resultEl.className = `scan-result show ${data.status}`;
    const statusText = {
      ok:        '✅ Entry Approved',
      invalid:   '❌ Invalid QR Code',
      expired:   '🚫 QR Deactivated',
      duplicate: '⚠️ Duplicate — Possible Fraud',
    }[data.status] || data.status;

    resultEl.innerHTML = `
      <div class="sr-status">${statusText}</div>
      <div class="sr-msg">${data.message}</div>
      ${data.user ? `<div class="sr-detail">User: ${data.user.name} | Gate: ${gateId}</div>` : ''}
      ${data.entry ? `<div class="sr-detail">Entry ID: ${data.entry.id} | Time: ${new Date(data.entry.entry_time).toLocaleTimeString()}</div>` : ''}
    `;

    if (data.status === 'ok') {
      document.getElementById('qr-input').value = '';
      state.totalEntries++;
      updateStatCards();
      showToast('Entry Logged', data.message, 'success');
    } else {
      showToast('Scan Result', data.message, data.status === 'duplicate' ? 'warning' : 'danger');
    }
  } catch(e) {
    resultEl.className = 'scan-result show invalid';
    resultEl.innerHTML = '<div class="sr-status">❌ Server Error</div><div class="sr-msg">Cannot connect to backend.</div>';
  }
}

/* ── Entry Log ──────────────────────────────────────────────── */
async function loadEntries(page = 1) {
  try {
    const r = await fetch(`${WS.API_BASE}/api/qr/entries?page=${page}&per_page=50`);
    if (!r.ok) return;
    const data = await r.json();
    state.entries     = data.entries;
    state.totalEntries = data.total;
    updateStatCards();
    renderEntryTable(data);
  } catch(e) { console.warn('[entries] fetch failed:', e); }
}

function renderEntryTable(data) {
  const tbody = document.getElementById('entries-tbody');
  const info  = document.getElementById('entries-info');
  if (!tbody) return;

  tbody.innerHTML = data.entries.map(e => `
    <tr>
      <td class="td-mono">#${e.id}</td>
      <td>${e.user_name ?? 'Unknown'}</td>
      <td class="td-mono">${e.gate_id}</td>
      <td class="td-mono">${new Date(e.entry_time).toLocaleString()}</td>
      <td>${e.exit_time ? `<span class="pill ok">Exited</span>` : `<span class="pill info">Active</span>`}</td>
    </tr>
  `).join('');

  if (info) info.textContent = `Showing ${data.entries.length} of ${data.total} entries`;
}

/* ── Initial data load ──────────────────────────────────────── */
async function loadInitialData() {
  try {
    // Live crowd counts
    const r1 = await fetch(`${WS.API_BASE}/api/crowd/live`);
    if (r1.ok) {
      const { zones } = await r1.json();
      zones.forEach(z => {
        state.zoneCounts[z.zone] = z.count;
        state.thresholds[z.zone] = z.limit;
      });
      updateZoneCards();
      Charts.drawHeatmap('heatmap-canvas', state.zoneCounts, state.thresholds);
      Charts.updateBarChart(state.zoneCounts);
    }
    // Stats
    const r2 = await fetch(`${WS.API_BASE}/api/dashboard/stats`);
    if (r2.ok) {
      const stats = await r2.json();
      state.totalEntries = stats.total_entries;
      state.alertCount   = stats.unresolved_alerts;
      updateStatCards();
      updateAlertBadge();
    }
    // History for line chart
    await Charts.loadHistory(1);
  } catch(e) { console.warn('[init] Could not load initial data — is the backend running?', e); }
}

/* ── Toast ──────────────────────────────────────────────────── */
function showToast(title, msg, type = 'info') {
  const icons = { info: 'ℹ️', success: '✅', warning: '⚠️', danger: '🔴' };
  const container = document.getElementById('toast-container');
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.innerHTML = `
    <span class="toast-icon">${icons[type] ?? 'ℹ️'}</span>
    <div class="toast-body">
      <div class="toast-title">${title}</div>
      <div class="toast-msg">${msg}</div>
    </div>
  `;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 4500);
}
window.showToast = showToast;

/* ── Simulate (demo without real camera) ────────────────────── */
function startSimulation() {
  setInterval(async () => {
    const zones = ['ZONE-A', 'ZONE-B', 'ZONE-C', 'ZONE-D'];
    const zone  = zones[Math.floor(Math.random() * zones.length)];
    const count = Math.floor(Math.random() * 60);
    try {
      await fetch(`${WS.API_BASE}/api/crowd/push`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ zone, count }),
      });
    } catch(e) {}
  }, 2000);
}

/* ── Bootstrap ──────────────────────────────────────────────── */
document.addEventListener('DOMContentLoaded', () => {
  startClock();
  Charts.initLineChart('line-chart');
  Charts.initBarChart('bar-chart');
  Charts.drawHeatmap('heatmap-canvas', state.zoneCounts, state.thresholds);

  navigate('dashboard');
  WS.init();
  loadInitialData();

  // QR input: press Enter to scan
  document.getElementById('qr-input')?.addEventListener('keydown', e => {
    if (e.key === 'Enter') scanQR();
  });

  console.log('[main] Crowd Management Dashboard initialised.');
});

window.navigate         = navigate;
window.scanQR           = scanQR;
window.resolveAlert     = resolveAlert;
window.sendEmergencyAlert = sendEmergencyAlert;
window.startSimulation  = startSimulation;
window.loadEntries      = loadEntries;
