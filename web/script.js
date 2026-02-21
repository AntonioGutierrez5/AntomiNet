const API_URL = '/api/containers';

// DOM
const containerList = document.getElementById('container-list');
const loadingEl = document.getElementById('loading');
const errorEl = document.getElementById('error');
const refreshBtn = document.getElementById('refresh-btn');

let currentFilter = 'all';

// ==========================
// UTILIDADES
// ==========================
function formatUptime(seconds) {
  if (!seconds || seconds === 'N/A') return '–';

  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = seconds % 60;

  return `${String(h).padStart(2, '0')}h ${String(m).padStart(2, '0')}m ${String(s).padStart(2, '0')}s`;
}

function clamp(value, max = 100) {
  return Math.min(Math.max(value, 0), max);
}

// ==========================
// FETCH
// ==========================
async function fetchContainers() {
  try {
    loadingEl.classList.remove('hidden');
    containerList.classList.add('hidden');
    errorEl.classList.add('hidden');

    const response = await fetch(API_URL);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);

    const containers = await response.json();
    renderSummary(containers);
    renderContainers(containers);
  } catch (err) {
    console.error(err);
    loadingEl.classList.add('hidden');
    errorEl.classList.remove('hidden');
  }
}

// ==========================
// RESUMEN GLOBAL
// ==========================
function renderSummary(containers) {
  let summary = document.getElementById('summary');
  if (!summary) {
    summary = document.createElement('section');
    summary.id = 'summary';
    summary.className = 'summary-grid';
    containerList.before(summary);
  }

  const running = containers.filter(c => c.status === 'running').length;
  const totalCpu = containers.reduce((s, c) => s + (c.cpu || 0), 0);
  const totalRam = containers.reduce((s, c) => s + (c.ram || 0), 0);

  summary.innerHTML = `
    <div class="summary-card"><span>Total</span><strong>${containers.length}</strong></div>
    <div class="summary-card"><span>Running</span><strong>${running}</strong></div>
    <div class="summary-card"><span>CPU total</span><strong>${totalCpu.toFixed(1)} %</strong></div>
    <div class="summary-card"><span>RAM total</span><strong>${totalRam.toFixed(1)} MB</strong></div>
  `;
}

// ==========================
// CONTENEDORES
// ==========================
function renderContainers(containers) {
  loadingEl.classList.add('hidden');
  containerList.innerHTML = '';

  const filtered = containers.filter(c =>
    currentFilter === 'all' ? true : c.status === currentFilter
  );

  filtered.forEach(c => {
    const statusClass = c.status?.toLowerCase() || 'unknown';
    const cpu = clamp(c.cpu || 0);
    const ram = c.ram || 0;

    const card = document.createElement('div');
    card.className = `container-card ${statusClass}`;

    card.innerHTML = `
      <div class="card-header">
        <div>
          <h3>${c.name}</h3>
          <div class="container-meta">${c.image} · ID ${c.id}</div>
        </div>
        <span class="status ${statusClass}">${c.status}</span>
      </div>

      <div class="metric"><strong>Uptime:</strong> ${formatUptime(c.uptime)}</div>

      <div class="metric">
        <strong>CPU:</strong> ${cpu.toFixed(2)} %
        <div class="bar"><div class="bar-fill cpu" style="width:${cpu}%"></div></div>
      </div>

      <div class="metric">
        <strong>RAM:</strong> ${ram.toFixed(2)} MB
        <div class="bar"><div class="bar-fill ram" style="width:${clamp(ram,512)/512*100}%"></div></div>
      </div>
    `;

    containerList.appendChild(card);
  });

  containerList.classList.remove('hidden');
}

// ==========================
// FILTROS
// ==========================
function createFilters() {
  const filterBar = document.createElement('div');
  filterBar.className = 'filter-bar';

  filterBar.innerHTML = `
    <button data-filter="all" class="active">Todos</button>
    <button data-filter="running">Running</button>
    <button data-filter="exited">Exited</button>
  `;

  filterBar.addEventListener('click', e => {
    if (e.target.tagName !== 'BUTTON') return;

    currentFilter = e.target.dataset.filter;
    filterBar.querySelectorAll('button').forEach(b => b.classList.remove('active'));
    e.target.classList.add('active');
    fetchContainers();
  });

  containerList.before(filterBar);
}

// ==========================
// INIT
// ==========================
refreshBtn.addEventListener('click', fetchContainers);
createFilters();
fetchContainers();
setInterval(fetchContainers, 10000);


