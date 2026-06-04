// ── State ──────────────────────────────────────────────────────────────────
const API = window.location.origin;
let DATA = null;
let filteredCampaigns = [];
let sortCol = null, sortDir = 'desc';
let charts = {};

// ── Upload ─────────────────────────────────────────────────────────────────
const heroInput = document.getElementById('heroFileInput');
const uploadZone = document.getElementById('uploadZone');

heroInput.addEventListener('change', e => {
  if (e.target.files.length) {
    handleFiles(e.target.files);
    e.target.value = ''; // Reset so the same file can be re-uploaded
  }
});

// Header "Upload File" button — works from both hero and dashboard
const headerInput = document.getElementById('headerFileInput');
headerInput.addEventListener('change', e => {
  if (e.target.files.length) {
    handleFiles(e.target.files);
    e.target.value = '';
  }
});

uploadZone.addEventListener('dragover', e => {
  e.preventDefault(); uploadZone.classList.add('drag-over');
});
uploadZone.addEventListener('dragleave', () => uploadZone.classList.remove('drag-over'));
uploadZone.addEventListener('drop', e => {
  e.preventDefault(); uploadZone.classList.remove('drag-over');
  if (e.dataTransfer.files.length) handleFiles(e.dataTransfer.files);
});
uploadZone.addEventListener('keydown', e => {
  if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); heroInput.click(); }
});

async function handleFiles(files) {
  showLoading('Parsing your campaigns…');
  try {
    let result;
    if (files.length === 1) {
      const fd = new FormData();
      fd.append('file', files[0]);
      const r = await fetch(`${API}/upload`, { method: 'POST', body: fd });
      if (!r.ok) {
        let detail = 'Upload failed';
        try { const e = await r.json(); detail = e.detail || detail; } catch {}
        throw new Error(detail);
      }
      result = await r.json();
    } else {
      const fd = new FormData();
      Array.from(files).forEach(f => fd.append('files', f));
      const r = await fetch(`${API}/upload/multi`, { method: 'POST', body: fd });
      if (!r.ok) {
        let detail = 'Upload failed';
        try { const e = await r.json(); detail = e.detail || detail; } catch {}
        throw new Error(detail);
      }
      result = await r.json();
      result.filename = `${files.length} files`;
      result.platform = 'multi';
    }
    DATA = result;
    renderDashboard();
  } catch (err) {
    hideLoading();
    console.error('Upload error:', err.message);
    if (err.message === 'Failed to fetch' || err.name === 'TypeError') {
      showToast('⚠️ API unreachable — showing demo data');
      DATA = getDemoData();
      renderDashboard();
    } else {
      showToast('❌ ' + err.message);
    }
  }
}

function getDemoData() {
  return {
    filename: 'demo_campaigns.csv', platform: 'meta', rows: 5,
    summary: {
      total_spend: 2506.34, total_impressions: 149217, total_reach: 113887,
      total_clicks: 3120, total_results: 11, avg_cpa: 169, avg_cpp: 169,
      avg_ctr: 2.09, avg_cpc: 0.8, avg_frequency: 1.31, avg_cpm: 16.8, total_campaigns: 5,
    },
    insights: [
      { type: 'success', icon: '🏆', title: 'Best Performer', body: 'Sales_7may: 9 purchases at 119 SAR each — most efficient campaign' },
      { type: 'danger', icon: '⚠️', title: 'Budget with Zero Results', body: '1 campaign spent 799 SAR with no conversions — check pixel setup' },
      { type: 'warning', icon: '💸', title: 'Expensive Conversion', body: 'Sales_20may: 495 SAR for 1 purchase — 4× worse than best campaign' },
      { type: 'success', icon: '📺', title: 'Excellent Awareness Value', body: 'Video views: 61,700 reach for only 80 SAR — CPM of 1.3 SAR' },
    ],
    campaigns: [
      { campaign_name: 'Sales_30april_600sar', status: 'completed', platform: 'Meta', spend: 56.92, impressions: 2331, reach: 2095, clicks: 70, ctr: 3.0, cpc: 0.81, results: 1, cpp: 56.92, cpm: 24.4, frequency: 1.11 },
      { campaign_name: 'Sales_7may_875sar', status: 'completed', platform: 'Meta', spend: 1074.39, impressions: 46549, reach: 26768, clicks: 1320, ctr: 2.84, cpc: 0.81, results: 9, cpp: 119.38, cpm: 23.1, frequency: 1.74 },
      { campaign_name: 'video views_7may_400sar', status: 'inactive', platform: 'Meta', spend: 80.48, impressions: 62673, reach: 61700, clicks: 980, ctr: 1.56, cpc: 0.08, results: null, cpp: null, cpm: 1.3, frequency: 1.02 },
      { campaign_name: 'sales_1140sar_lookalike', status: 'inactive', platform: 'Meta', spend: 799.13, impressions: 22463, reach: 15009, clicks: 600, ctr: 2.67, cpc: 1.33, results: 0, cpp: null, cpm: 35.6, frequency: 1.5 },
      { campaign_name: 'Sales_20may_850sar', status: 'inactive', platform: 'Meta', spend: 495.42, impressions: 15201, reach: 8315, clicks: 150, ctr: 0.99, cpc: 3.3, results: 1, cpp: 495.42, cpm: 32.6, frequency: 1.83 },
    ],
    chart_data: {
      spend_by_campaign: [
        { name: 'Sales_30april', value: 56.92 }, { name: 'Sales_7may', value: 1074.39 },
        { name: 'Video views', value: 80.48 }, { name: 'Lookalike', value: 799.13 },
        { name: 'Sales_20may', value: 495.42 },
      ],
      results_by_campaign: [
        { name: 'Sales_30april', value: 1 }, { name: 'Sales_7may', value: 9 },
        { name: 'Lookalike', value: 0 }, { name: 'Sales_20may', value: 1 },
      ],
      impressions_by_campaign: [
        { name: 'Sales_30april', impressions: 2331, reach: 2095 }, { name: 'Sales_7may', impressions: 46549, reach: 26768 },
        { name: 'Video views', impressions: 62673, reach: 61700 }, { name: 'Lookalike', impressions: 22463, reach: 15009 },
        { name: 'Sales_20may', impressions: 15201, reach: 8315 },
      ],
      cpa_comparison: [
        { name: 'Sales_30april', value: 56.92 }, { name: 'Sales_7may', value: 119.38 }, { name: 'Sales_20may', value: 495.42 },
      ],
      cpm_comparison: [
        { name: 'Sales_30april', value: 24.4 }, { name: 'Sales_7may', value: 23.1 },
        { name: 'Video views', value: 1.3 }, { name: 'Lookalike', value: 35.6 }, { name: 'Sales_20may', value: 32.6 },
      ],
      platform_breakdown: [
        { name: 'Meta', value: 2506.34 },
      ],
      spend_distribution: [
        { name: 'Sales_30april', value: 56.92 }, { name: 'Sales_7may', value: 1074.39 },
        { name: 'Video views', value: 80.48 }, { name: 'Lookalike', value: 799.13 },
        { name: 'Sales_20may', value: 495.42 },
      ],
    }
  };
}

// ── One-time event listeners (attached after DOM ready) ────────────────────
document.addEventListener('DOMContentLoaded', () => {
  // Search
  document.getElementById('tableSearch').addEventListener('input', e => {
    const q = e.target.value.toLowerCase();
    filteredCampaigns = (DATA?.campaigns || []).filter(c =>
      (c.campaign_name || '').toLowerCase().includes(q) ||
      (c.platform || '').toLowerCase().includes(q)
    );
    renderTable();
  });

  // Filters
  document.querySelectorAll('[data-filter]').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('[data-filter]').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const f = btn.dataset.filter;
      filteredCampaigns = f === 'all' ? [...(DATA?.campaigns || [])]
        : (DATA?.campaigns || []).filter(c => (c.status || '').toLowerCase() === f);
      renderTable();
    });
  });

  // Table sort
  document.querySelectorAll('thead th[data-col]').forEach(th => {
    th.addEventListener('click', () => {
      const col = th.dataset.col;
      sortDir = sortCol === col && sortDir === 'asc' ? 'desc' : 'asc';
      sortCol = col;
      filteredCampaigns.sort((a, b) => {
        let av = a[col] ?? (sortDir === 'asc' ? Infinity : -Infinity);
        let bv = b[col] ?? (sortDir === 'asc' ? Infinity : -Infinity);
        if (typeof av === 'string') av = av.toLowerCase();
        if (typeof bv === 'string') bv = bv.toLowerCase();
        return sortDir === 'asc' ? (av > bv ? 1 : -1) : (av < bv ? 1 : -1);
      });
      renderTable();
    });
  });
});

// ── Render Dashboard ───────────────────────────────────────────────────────
function renderDashboard() {
  hideLoading();
  document.getElementById('heroSection').style.display = 'none';
  document.getElementById('dashboard').style.display = 'block';
  document.getElementById('newUploadBtn').style.display = 'flex';

  // Reset search input and filters on each new upload
  document.getElementById('tableSearch').value = '';
  document.querySelectorAll('[data-filter]').forEach(b => b.classList.remove('active'));
  const allFilter = document.querySelector('[data-filter="all"]');
  if (allFilter) allFilter.classList.add('active');

  // File bar
  document.getElementById('fileName').textContent = DATA.filename || 'Report';
  document.getElementById('platformBadge').textContent = (DATA.platform || 'Multi').toUpperCase();
  document.getElementById('fileDetail').textContent = `${DATA.rows || DATA.campaigns?.length || 0} campaigns`;

  renderKPIs();
  renderInsights();
  renderCharts();
  filteredCampaigns = [...(DATA.campaigns || [])];
  renderTable();
}

function renderKPIs() {
  const s = DATA.summary || {};
  const cpa = s.avg_cpa != null ? s.avg_cpa : s.avg_cpp;
  const kpis = [
    { label: 'Total Spend', value: fmt(s.total_spend), unit: 'SAR', flag: null },
    { label: 'Impressions', value: fmtK(s.total_impressions), unit: 'total views', flag: null },
    { label: 'Results', value: fmt(s.total_results, 0), unit: 'conversions', flag: null },
    { label: 'Avg CPA', value: fmt(cpa), unit: 'SAR / result', flag: cpa == null ? null : cpa < 150 ? 'good' : cpa < 300 ? 'warn' : 'bad' },
    { label: 'Avg CTR', value: s.avg_ctr != null ? fmt(s.avg_ctr, 2) + '%' : '—', unit: 'click-through', flag: s.avg_ctr == null ? null : s.avg_ctr >= 1 ? 'good' : 'warn' },
    { label: 'Reach', value: fmtK(s.total_reach), unit: 'unique people', flag: null },
    { label: 'Frequency', value: fmt(s.avg_frequency, 2), unit: 'impressions/person', flag: s.avg_frequency == null ? null : s.avg_frequency < 3 ? 'good' : 'warn' },
    { label: 'Avg CPM', value: fmt(s.avg_cpm, 1), unit: 'SAR per 1K', flag: s.avg_cpm == null ? null : s.avg_cpm < 25 ? 'good' : s.avg_cpm < 40 ? 'warn' : 'bad' },
    { label: 'Campaigns', value: s.total_campaigns || 0, unit: 'total', flag: null },
  ];
  const grid = document.getElementById('kpiGrid');
  grid.innerHTML = kpis.map((k, i) => `
    <div class="kpi animate delay-${i}" tabindex="0" aria-label="${k.label}: ${k.value} ${k.unit}">
      <div class="kpi-label">${k.label}</div>
      <div class="kpi-value">${k.value}</div>
      <div class="kpi-unit">${k.unit}</div>
      ${k.flag ? `<div class="kpi-flag flag-${k.flag}">${k.flag === 'good' ? '✓ Good' : k.flag === 'warn' ? '⚠ Watch' : '✗ High'}</div>` : ''}
    </div>
  `).join('');
}

function renderInsights() {
  const grid = document.getElementById('insightsGrid');
  const ins = DATA.insights || [];
  if (!ins.length) { grid.style.display = 'none'; return; }
  grid.style.display = '';
  grid.innerHTML = ins.map(i => `
    <div class="insight insight-${i.type === 'success' ? 'success' : i.type === 'danger' ? 'danger' : 'warning'}" tabindex="0">
      <div class="insight-icon" aria-hidden="true">${i.icon}</div>
      <div>
        <div class="insight-title">${i.title}</div>
        <div class="insight-body">${i.body}</div>
      </div>
    </div>
  `).join('');
}

function renderCharts() {
  Object.values(charts).forEach(c => c.destroy());
  charts = {};
  const cd = DATA.chart_data || {};
  const PALETTE = ['#ED1F4A','#ff3b5c','#5b9bd5','#52c48a','#e05252','#9b8fd1','#52c4b8','#d4a847'];

  // Spend by Campaign
  if (cd.spend_by_campaign?.length) {
    charts.spend = new Chart(document.getElementById('spendChart'), {
      type: 'bar',
      data: {
        labels: cd.spend_by_campaign.map(d => d.name),
        datasets: [{ label: 'Spend (SAR)', data: cd.spend_by_campaign.map(d => d.value), backgroundColor: PALETTE[0], borderRadius: 4 }]
      },
      options: chartOpts({ legend: false })
    });
  }

  // Results by Campaign
  if (cd.results_by_campaign?.length) {
    charts.results = new Chart(document.getElementById('resultsChart'), {
      type: 'bar',
      data: {
        labels: cd.results_by_campaign.map(d => d.name),
        datasets: [{ label: 'Results', data: cd.results_by_campaign.map(d => d.value), backgroundColor: PALETTE[3], borderRadius: 4 }]
      },
      options: chartOpts({ legend: false })
    });
  }

  // CPA comparison (lower is better)
  const cpa = cd.cpa_comparison?.length ? cd.cpa_comparison : cd.cpp_comparison;
  if (cpa?.length) {
    charts.cpa = new Chart(document.getElementById('cpaChart'), {
      type: 'bar',
      data: {
        labels: cpa.map(d => d.name),
        datasets: [{ label: 'CPA (SAR)', data: cpa.map(d => d.value),
          backgroundColor: cpa.map(d => d.value < 150 ? '#52c48a' : d.value < 300 ? '#e05252' : '#e05252'),
          borderRadius: 4 }]
      },
      options: chartOpts({ indexAxis: 'y', legend: false })
    });
  }

  // CPM by Campaign
  if (cd.cpm_comparison?.length) {
    charts.cpm = new Chart(document.getElementById('cpmChart'), {
      type: 'bar',
      data: {
        labels: cd.cpm_comparison.map(d => d.name),
        datasets: [{ label: 'CPM (SAR)', data: cd.cpm_comparison.map(d => d.value),
          backgroundColor: cd.cpm_comparison.map(d => d.value < 20 ? '#52c48a' : d.value < 35 ? '#e05252' : '#e05252'),
          borderRadius: 4 }]
      },
      options: chartOpts({ legend: false })
    });
  }

  // Reach vs Impressions
  if (cd.impressions_by_campaign?.length) {
    charts.reach = new Chart(document.getElementById('reachChart'), {
      type: 'bar',
      data: {
        labels: cd.impressions_by_campaign.map(d => d.name),
        datasets: [
          { label: 'Impressions', data: cd.impressions_by_campaign.map(d => d.impressions), backgroundColor: PALETTE[0], borderRadius: 3 },
          { label: 'Reach', data: cd.impressions_by_campaign.map(d => d.reach), backgroundColor: PALETTE[2], borderRadius: 3 }
        ]
      },
      options: chartOpts({ ticks_callback: v => fmtK(v) })
    });
  }

  // Platform Breakdown (pie) — falls back to spend distribution if single platform
  const pie = (cd.platform_breakdown?.length > 1) ? cd.platform_breakdown
    : (cd.platform_breakdown?.length ? cd.platform_breakdown : cd.spend_distribution);
  if (pie?.length) {
    charts.platform = new Chart(document.getElementById('platformChart'), {
      type: 'doughnut',
      data: {
        labels: pie.map(d => d.name),
        datasets: [{ data: pie.map(d => d.value), backgroundColor: PALETTE, borderWidth: 0, hoverOffset: 10 }]
      },
      options: {
        responsive: true, maintainAspectRatio: false, cutout: '62%',
        plugins: { legend: { display: true, position: 'right', labels: { color: '#7a7870', font: { size: 11, family: "'Familjen Grotesk'" }, padding: 12, boxWidth: 12, boxHeight: 12 } }, tooltip: tooltipConfig() }
      }
    });
  }
}

function chartOpts(opts = {}) {
  return {
    responsive: true, maintainAspectRatio: false,
    indexAxis: opts.indexAxis || 'x',
    animation: { duration: 700 },
    plugins: {
      legend: opts.legend === false ? { display: false } : { display: true, labels: { color: '#7a7870', font: { size: 11, family: "'Familjen Grotesk'" }, boxWidth: 12, boxHeight: 12 } },
      tooltip: tooltipConfig()
    },
    scales: {
      x: { grid: { color: 'rgba(245,243,238,0.04)' }, ticks: { color: '#7a7870', font: { size: 11 }, callback: opts.ticks_callback || undefined, autoSkip: false, maxRotation: 30 } },
      y: { grid: { color: 'rgba(245,243,238,0.04)' }, ticks: { color: '#7a7870', font: { size: 11 } } }
    }
  };
}

function tooltipConfig() {
  return {
    backgroundColor: '#161616', titleColor: '#f5f3ee',
    bodyColor: '#7a7870', borderColor: 'rgba(245,243,238,0.1)',
    borderWidth: 1, padding: 10,
    titleFont: { family: "'Familjen Grotesk'", weight: '600', size: 12 },
    bodyFont: { family: "'Familjen Grotesk'", size: 12 }
  };
}

function renderTable() {
  const tbody = document.getElementById('tableBody');
  const footer = document.getElementById('tableFooter');
  tbody.innerHTML = '';
  filteredCampaigns.forEach(c => {
    const status = (c.status || 'unknown').toLowerCase();
    const badgeClass = status.includes('active') && !status.includes('in') ? 'badge-active' : status.includes('complet') ? 'badge-completed' : 'badge-inactive';
    const cppClass = c.cpp == null ? '' : c.cpp < 150 ? 'num-good' : c.cpp < 300 ? 'num-warn' : 'num-bad';
    const cpmClass = c.cpm == null ? '' : c.cpm < 20 ? 'num-good' : c.cpm < 35 ? '' : 'num-bad';
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><div class="td-name">${c.campaign_name || '—'}<small>${c.platform || ''}</small></div></td>
      <td><span class="badge" style="background:rgba(237,31,74,0.1);color:var(--accent)">${c.platform || '—'}</span></td>
      <td><span class="badge ${badgeClass}">${c.status || '—'}</span></td>
      <td><strong>${c.spend != null ? fmt(c.spend) + ' SAR' : '—'}</strong></td>
      <td>${c.impressions != null ? fmtN(c.impressions) : '—'}</td>
      <td>${c.reach != null ? fmtN(c.reach) : '—'}</td>
      <td>${c.clicks != null ? fmtN(c.clicks) : '—'}</td>
      <td>${c.ctr != null ? Number(c.ctr).toFixed(2) + '%' : '—'}</td>
      <td>${c.frequency != null ? Number(c.frequency).toFixed(2) : '—'}</td>
      <td class="${cpmClass}">${c.cpm != null ? Number(c.cpm).toFixed(1) : '—'}</td>
      <td>${c.results != null ? c.results : '—'}</td>
      <td class="${cppClass}">${c.cpp != null ? fmt(c.cpp) + ' SAR' : c.results === 0 ? '<span class="num-bad">∞</span>' : '—'}</td>
    `;
    tbody.appendChild(tr);
  });
  footer.textContent = `Showing ${filteredCampaigns.length} of ${(DATA.campaigns || []).length} campaigns`;
}

// ── Utilities ─────────────────────────────────────────────────────────────
function fmt(n, d = 2) { if (n == null || isNaN(n)) return '—'; return Number(n).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }); }
function fmtN(n) { if (n == null) return '—'; return Number(n).toLocaleString('en-US'); }
function fmtK(n) { if (n == null) return '—'; return n >= 1000000 ? (n/1000000).toFixed(1) + 'M' : n >= 1000 ? (n/1000).toFixed(0) + 'K' : n; }

function exportCSV() {
  const cols = ['campaign_name','platform','status','spend','impressions','reach','clicks','ctr','frequency','cpm','results','cpp'];
  const header = cols.join(',');
  const rows = (DATA.campaigns || []).map(c => cols.map(k => { const v = c[k]; return v == null ? '' : `"${v}"`; }).join(','));
  const blob = new Blob([header + '\n' + rows.join('\n')], { type: 'text/csv' });
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob);
  a.download = `neop_digital_report_${new Date().toISOString().slice(0,10)}.csv`; a.click();
  showToast('✅ CSV downloaded');
}

function copyJSON() {
  navigator.clipboard.writeText(JSON.stringify(DATA.campaigns, null, 2));
  const btn = document.getElementById('copyJsonBtn');
  btn.textContent = '✅ Copied!'; setTimeout(() => btn.textContent = '📋 Copy JSON', 2000);
  showToast('Copied to clipboard');
}

function copySummary() {
  const s = DATA.summary || {};
  const cpa = s.avg_cpa != null ? s.avg_cpa : s.avg_cpp;
  const text = `neop digital Report Summary\n─────────────────────\nSpend: ${fmt(s.total_spend)} SAR\nImpressions: ${fmtN(s.total_impressions)}\nReach: ${fmtN(s.total_reach)}\nResults: ${s.total_results}\nAvg CPA: ${fmt(cpa)} SAR\nAvg CTR: ${s.avg_ctr != null ? fmt(s.avg_ctr, 2) + '%' : '—'}\nFrequency: ${fmt(s.avg_frequency, 2)}\nCPM: ${fmt(s.avg_cpm, 1)} SAR`;
  navigator.clipboard.writeText(text);
  const btn = document.getElementById('copyStatsBtn');
  btn.textContent = '✅ Copied!'; setTimeout(() => btn.textContent = '📊 Summary Stats', 2000);
  showToast('Summary copied');
}

function showLoading(msg = 'Analyzing…') {
  document.getElementById('loadingText').textContent = msg;
  document.getElementById('loadingScreen').classList.add('active');
}
function hideLoading() { document.getElementById('loadingScreen').classList.remove('active'); }

function showToast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg; t.classList.add('show');
  setTimeout(() => t.classList.remove('show'), 3000);
}

function resetApp() {
  DATA = null; filteredCampaigns = [];
  Object.values(charts).forEach(c => c.destroy()); charts = {};
  document.getElementById('heroSection').style.display = '';
  document.getElementById('dashboard').style.display = 'none';
  document.getElementById('newUploadBtn').style.display = 'none';
  document.getElementById('heroFileInput').value = '';
}
