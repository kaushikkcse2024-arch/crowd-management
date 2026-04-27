/**
 * ws.js — WebSocket / Socket.IO client
 * Handles connection, reconnection, and event dispatch.
 */

const API_BASE = window.location.hostname === '127.0.0.1' || window.location.hostname === 'localhost'
  ? 'http://localhost:5000'
  : `http://${window.location.hostname}:5000`;

let socket = null;
let connected = false;

const WS_EVENTS = {
  crowdUpdate:   'crowd_update',
  alert:         'alert',
  alertResolved: 'alert_resolved',
};

/** Initialise Socket.IO connection */
function initSocket() {
  if (typeof io === 'undefined') {
    console.warn('[ws] Socket.IO not loaded — running in polling fallback mode.');
    startPolling();
    return;
  }

  socket = io(API_BASE, {
    transports: ['websocket', 'polling'],
    reconnectionDelay: 2000,
    reconnectionAttempts: Infinity,
  });

  socket.on('connect', () => {
    connected = true;
    console.log('[ws] Connected:', socket.id);
    hideBanner();
    showToast('System Online', 'Real-time connection established.', 'success');
  });

  socket.on('disconnect', () => {
    connected = false;
    console.warn('[ws] Disconnected.');
    showBanner();
  });

  socket.on('connect_error', (err) => {
    console.error('[ws] Connection error:', err.message);
    showBanner();
  });

  socket.on(WS_EVENTS.crowdUpdate, (data) => {
    window.dispatchEvent(new CustomEvent('crowd_update', { detail: data }));
  });

  socket.on(WS_EVENTS.alert, (data) => {
    window.dispatchEvent(new CustomEvent('ws_alert', { detail: data }));
  });

  socket.on(WS_EVENTS.alertResolved, (data) => {
    window.dispatchEvent(new CustomEvent('ws_alert_resolved', { detail: data }));
  });
}

/** Fallback: poll /api/crowd/live every 3 s if WS unavailable */
function startPolling() {
  setInterval(async () => {
    try {
      const r = await fetch(`${API_BASE}/api/crowd/live`);
      if (!r.ok) return;
      const data = await r.json();
      window.dispatchEvent(new CustomEvent('crowd_update', {
        detail: { all: Object.fromEntries(data.zones.map(z => [z.zone, z.count])), zones: data.zones }
      }));
    } catch(e) { showBanner(); }
  }, 3000);
}

function showBanner() {
  document.getElementById('conn-banner')?.classList.add('show');
}
function hideBanner() {
  document.getElementById('conn-banner')?.classList.remove('show');
}

window.WS = { init: initSocket, API_BASE };
