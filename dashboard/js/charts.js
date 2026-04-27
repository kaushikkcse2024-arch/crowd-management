/**
 * charts.js — Chart.js chart instances and heatmap renderer.
 */

let crowdLineChart = null;
let zoneBarChart   = null;

const ZONE_COLORS = {
  'ZONE-A': '#63b3ed',
  'ZONE-B': '#76e4f7',
  'ZONE-C': '#68d391',
  'ZONE-D': '#b794f4',
};

const CHART_DEFAULTS = {
  plugins: { legend: { labels: { color: '#a0aec0', font: { family: 'Inter' } } } },
  scales: {
    x: { ticks: { color: '#4a5568' }, grid: { color: 'rgba(255,255,255,0.04)' } },
    y: { ticks: { color: '#4a5568' }, grid: { color: 'rgba(255,255,255,0.04)' } },
  },
};

/** Initialize the crowd-over-time line chart */
function initLineChart(canvasId) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;

  crowdLineChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels: [],
      datasets: Object.entries(ZONE_COLORS).map(([zone, color]) => ({
        label: zone,
        data: [],
        borderColor: color,
        backgroundColor: color + '22',
        tension: 0.4,
        fill: true,
        pointRadius: 3,
        pointHoverRadius: 6,
        borderWidth: 2,
      }))
    },
    options: {
      ...CHART_DEFAULTS,
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 300 },
      plugins: {
        ...CHART_DEFAULTS.plugins,
        tooltip: {
          mode: 'index',
          intersect: false,
          backgroundColor: 'rgba(17,24,39,0.9)',
          borderColor: 'rgba(255,255,255,0.1)',
          borderWidth: 1,
        },
      },
      scales: {
        x: {
          ...CHART_DEFAULTS.scales.x,
          ticks: { color: '#4a5568', maxTicksLimit: 10 },
        },
        y: {
          ...CHART_DEFAULTS.scales.y,
          beginAtZero: true,
          title: { display: true, text: 'People', color: '#4a5568' },
        },
      },
    }
  });
}

/** Append a new data point to the line chart */
function pushLinePoint(timestamp, zoneCounts) {
  if (!crowdLineChart) return;
  const label = new Date(timestamp).toLocaleTimeString();

  crowdLineChart.data.labels.push(label);
  if (crowdLineChart.data.labels.length > 60) {
    crowdLineChart.data.labels.shift();
    crowdLineChart.data.datasets.forEach(ds => ds.data.shift());
  }

  crowdLineChart.data.datasets.forEach(ds => {
    const zone = ds.label;
    ds.data.push(zoneCounts[zone] ?? 0);
  });

  crowdLineChart.update('none'); // no animation for speed
}

/** Load historical data and populate line chart */
async function loadHistory(hours = 1) {
  if (!crowdLineChart) return;
  try {
    const r = await fetch(`${WS.API_BASE}/api/crowd/history?hours=${hours}`);
    if (!r.ok) return;
    const { history } = await r.json();

    // Clear
    crowdLineChart.data.labels = [];
    crowdLineChart.data.datasets.forEach(ds => ds.data = []);

    // Group by timestamp label (minute resolution)
    const byMin = {};
    history.forEach(row => {
      const key = row.timestamp.slice(0, 16).replace('T', ' ');
      if (!byMin[key]) byMin[key] = {};
      byMin[key][row.zone] = row.count;
    });

    Object.entries(byMin).slice(-60).forEach(([ts, counts]) => {
      crowdLineChart.data.labels.push(ts.slice(11)); // HH:MM
      crowdLineChart.data.datasets.forEach(ds => {
        ds.data.push(counts[ds.label] ?? 0);
      });
    });
    crowdLineChart.update();
  } catch(e) { console.warn('[charts] history load failed:', e); }
}

/* ── Zone Bar Chart ─────────────────────────────────────────── */

function initBarChart(canvasId) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;

  zoneBarChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: ['ZONE-A', 'ZONE-B', 'ZONE-C', 'ZONE-D'],
      datasets: [{
        label: 'Current Count',
        data: [0, 0, 0, 0],
        backgroundColor: Object.values(ZONE_COLORS).map(c => c + 'bb'),
        borderColor: Object.values(ZONE_COLORS),
        borderWidth: 2,
        borderRadius: 6,
      }]
    },
    options: {
      ...CHART_DEFAULTS,
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        ...CHART_DEFAULTS.plugins,
        legend: { display: false },
      },
      scales: {
        x: { ...CHART_DEFAULTS.scales.x },
        y: { ...CHART_DEFAULTS.scales.y, beginAtZero: true },
      },
    }
  });
}

function updateBarChart(zoneCounts) {
  if (!zoneBarChart) return;
  zoneBarChart.data.labels.forEach((zone, i) => {
    zoneBarChart.data.datasets[0].data[i] = zoneCounts[zone] ?? 0;
  });
  zoneBarChart.update('none');
}

/* ── Canvas Heatmap ──────────────────────────────────────────── */

function drawHeatmap(canvasId, zoneCounts, thresholds) {
  const canvas = document.getElementById(canvasId);
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const W = canvas.width  = canvas.offsetWidth  || 400;
  const H = canvas.height = 160;

  const zones = ['ZONE-A', 'ZONE-B', 'ZONE-C', 'ZONE-D'];
  const cellW = W / zones.length;

  zones.forEach((zone, i) => {
    const count     = zoneCounts[zone] ?? 0;
    const limit     = thresholds?.[zone] ?? 50;
    const pct       = Math.min(count / limit, 1);

    // Colour: green → orange → red
    const h = Math.round((1 - pct) * 120);  // 120=green, 0=red
    const s = 70, l = pct > 0.7 ? 50 : 40;

    ctx.fillStyle = `hsla(${h},${s}%,${l}%, 0.85)`;
    ctx.fillRect(i * cellW, 0, cellW - 4, H);

    // Zone label
    ctx.fillStyle = '#fff';
    ctx.font = 'bold 14px Inter, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(zone, i * cellW + cellW / 2 - 2, 28);

    // Count
    ctx.font = 'bold 36px Inter, sans-serif';
    ctx.fillText(count, i * cellW + cellW / 2 - 2, 80);

    // Percentage
    ctx.font = '12px Inter, sans-serif';
    ctx.fillStyle = 'rgba(255,255,255,0.7)';
    ctx.fillText(`${Math.round(pct * 100)}% capacity`, i * cellW + cellW / 2 - 2, 108);

    // Border
    ctx.strokeStyle = 'rgba(0,0,0,0.2)';
    ctx.strokeRect(i * cellW, 0, cellW - 4, H);
  });
}

window.Charts = { initLineChart, pushLinePoint, loadHistory, initBarChart, updateBarChart, drawHeatmap };
