// VeriDocs AI — Verification Dashboard

const AGENTS = [
  { key: 'IngestAgent', name: 'Ingest & Parse', icon: '📥', desc: 'Ingesting uploaded documents' },
  { key: 'DocumentQualityAgent', name: 'Quality Check', icon: '🔬', desc: 'Validating document quality' },
  { key: 'ValidatorAgent', name: 'Identity Validation', icon: '🪪', desc: 'Validating identity fields' },
  { key: 'CrossDocumentAgent', name: 'Cross-Doc Matching', icon: '🔗', desc: 'Comparing fields across documents' },
  { key: 'DiscrepancyAgent', name: 'Discrepancy Detection', icon: '⚠️', desc: 'Analyzing inconsistencies' },
  { key: 'SelfHealingAgent', name: 'Self-Healing', icon: '🔧', desc: 'Generating correction requests' },
  { key: 'AutofillAgent', name: 'Form Autofill', icon: '✍️', desc: 'Populating application form' },
  { key: 'GatewayAgent', name: 'Gateway Submission', icon: '🚀', desc: 'Preparing for submission' },
  { key: 'ReceiptAgent', name: 'Receipt Generation', icon: '🧾', desc: 'Generating PDF receipt' },
];

const STAGE_AGENTS = {
  PARSING: ['IngestAgent'],
  DOCUMENT_QUALITY_CHECK: ['DocumentQualityAgent'],
  VERIFICATION: ['ValidatorAgent', 'CrossDocumentAgent'],
  DISCREPANCY_DETECTION: ['DiscrepancyAgent'],
  SELF_HEALING: ['SelfHealingAgent'],
  FORM_AUTOFILL: ['AutofillAgent'],
  SUBMISSION: ['GatewayAgent'],
  RECEIPT: ['ReceiptAgent'],
};

let appId = null;
let pollInterval = null;
let lastLogCount = 0;

function initVerification(aid) {
  appId = aid;
  renderAgentCards();
  renderPipelineStages();
  loadStatus();
}

function renderAgentCards() {
  const grid = document.getElementById('agents-grid');
  if (!grid) return;
  grid.innerHTML = AGENTS.map(a => `
    <div class="agent-card" id="agent-${a.key}">
      <div class="agent-header">
        <span class="agent-icon">${a.icon}</span>
        <div>
          <div class="agent-name">${a.name}</div>
          <span class="agent-status pending" id="status-${a.key}">PENDING</span>
        </div>
      </div>
      <div class="agent-result" id="result-${a.key}">${a.desc}</div>
    </div>
  `).join('');
}

function renderPipelineStages() {
  const container = document.getElementById('pipeline-stages');
  if (!container) return;
  const STAGES = ['INTAKE', 'PARSING', 'DOC CHECK', 'VERIFY', 'DISCREPANCY', 'HEALING', 'AUTOFILL', 'SUBMIT', 'DONE'];
  container.innerHTML = STAGES.map((s, i) => `
    ${i > 0 ? `<div class="stage-connector" id="conn-${i}"></div>` : ''}
    <div class="pipeline-stage">
      <div class="stage-dot" id="stage-dot-${i}">${i + 1}</div>
      <div class="stage-label">${s}</div>
    </div>
  `).join('');
}

async function loadStatus() {
  if (!appId) return;
  try {
    const res = await fetch((window.APP_BASE||'')+`/api/applications/${appId}/verification`);
    if (!res || !res.ok) return;
    const data = await res.json();
    updateUI(data);
  } catch (e) { /* ignore fetch errors during polling */ }
}

function updateUI(data) {
  const stage = data.pipeline_stage || 'INTAKE';
  const status = data.status || 'draft';
  const stageEl = document.getElementById('current-stage');
  if (stageEl) stageEl.textContent = `Stage: ${stage} (${status})`;

  const logs = data.logs || [];
  const completedAgents = new Set(logs.filter(l => l.status === 'completed').map(l => l.agent_name));
  const activeAgents = new Set(STAGE_AGENTS[stage] || []);

  AGENTS.forEach(agent => {
    const card = document.getElementById('agent-' + agent.key);
    const statusEl = document.getElementById('status-' + agent.key);
    const resultEl = document.getElementById('result-' + agent.key);
    if (!card || !statusEl) return;

    let agentStatus = 'pending';
    if (completedAgents.has(agent.key)) agentStatus = 'completed';
    else if (activeAgents.has(agent.key)) agentStatus = 'running';

    card.className = 'agent-card ' + agentStatus;
    statusEl.className = 'agent-status ' + agentStatus;
    statusEl.textContent = agentStatus.toUpperCase();

    if (resultEl && agentStatus === 'completed') {
      const result = (data.results || []).find(r => r.agent_name === agent.key);
      if (result) {
        try {
          const rd = JSON.parse(result.result_data || '{}');
          resultEl.textContent =
            rd.comparisons !== undefined ? `${rd.comparisons} comparisons, ${rd.mismatches || 0} mismatches` :
            rd.discrepancies_found !== undefined ? `${rd.discrepancies_found} discrepancy(ies) found` :
            rd.fields_populated !== undefined ? `${rd.fields_populated} fields populated` :
            rd.quality_score !== undefined ? `Quality: ${rd.quality_score}%` : 'Completed';
        } catch (e) { resultEl.textContent = 'Completed'; }
      }
    }
  });

  // Pipeline stage dots
  const stageOrder = ['INTAKE','PARSING','DOCUMENT_QUALITY_CHECK','VERIFICATION','DISCREPANCY_DETECTION','SELF_HEALING','FORM_AUTOFILL','SUBMISSION','COMPLETED'];
  const stageIdx = stageOrder.indexOf(stage);
  document.querySelectorAll('.stage-dot').forEach((dot, i) => {
    dot.className = 'stage-dot' + (i < stageIdx ? ' done' : i === stageIdx ? ' active' : '');
  });
  document.querySelectorAll('.stage-connector').forEach((conn, i) => {
    conn.className = 'stage-connector' + (i < stageIdx ? ' done' : '');
  });

  addToLog(logs);

  if (status === 'awaiting_corrections') {
    loadAndShowDiscrepancies();
    stopPolling();
  } else if (['ready_for_review', 'ready_for_submission', 'completed'].includes(status)) {
    const panel = document.getElementById('success-panel');
    if (panel) panel.style.display = 'block';
    stopPolling();
  }
}

function addToLog(logs) {
  const logEl = document.getElementById('activity-log');
  if (!logEl || logs.length <= lastLogCount) return;
  logs.slice(lastLogCount).forEach(log => {
    const time = (log.started_at || '').substring(11, 19) || new Date().toTimeString().substring(0, 8);
    const type = log.status === 'completed' ? 'ok' : log.status === 'error' ? 'error' : 'info';
    const div = document.createElement('div');
    div.className = `log-entry ${type}`;
    div.innerHTML = `<span class="log-time">[${time}]</span><span class="log-msg"> [${log.agent_name}] ${log.status.toUpperCase()} — ${log.stage}</span>`;
    logEl.appendChild(div);
    logEl.scrollTop = logEl.scrollHeight;
  });
  lastLogCount = logs.length;
}

async function loadAndShowDiscrepancies() {
  if (!appId) return;
  const res = await fetch((window.APP_BASE||'')+`/api/applications/${appId}/discrepancies`);
  if (!res || !res.ok) return;
  const data = await res.json();
  const discs = data.discrepancies || [];
  if (!discs.length) return;
  const panel = document.getElementById('discrepancy-panel');
  const list = document.getElementById('discrepancy-list');
  if (!panel || !list) return;
  panel.style.display = 'block';
  list.innerHTML = discs.map(d => `
    <div class="disc-item ${d.severity === 'high' ? 'high' : ''}">
      <strong>⚠️ ${d.field_name.replace(/_/g,' ').replace(/\b\w/g, c => c.toUpperCase())}</strong>
      <div class="disc-compare" style="margin-top:0.5rem;">
        <div class="disc-val">${d.doc1_value || '—'}</div>
        <div class="disc-vs">≠</div>
        <div class="disc-val">${d.doc2_value || '—'}</div>
      </div>
    </div>
  `).join('');
}

async function startVerification() {
  const btn = document.getElementById('btn-start');
  if (btn) { btn.disabled = true; btn.textContent = '⏳ Running…'; }
  addLogEntry('info', 'Starting AI verification pipeline…');
  try {
    const res = await fetch((window.APP_BASE||'')+`/api/applications/${appId}/verify`, { method: 'POST' });
    if (!res || !res.ok) {
      addLogEntry('error', 'Failed to start verification');
      if (btn) { btn.disabled = false; btn.textContent = '▶ Run Verification'; }
      return;
    }
    const data = await res.json();
    addLogEntry('ok', `Pipeline result: ${data.status}`);
    await loadStatus();
    startPolling();
  } catch (e) {
    addLogEntry('error', 'Error: ' + e.message);
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = '▶ Run Verification'; }
  }
}

function addLogEntry(type, msg) {
  const logEl = document.getElementById('activity-log');
  if (!logEl) return;
  const time = new Date().toTimeString().substring(0, 8);
  const div = document.createElement('div');
  div.className = `log-entry ${type}`;
  div.innerHTML = `<span class="log-time">[${time}]</span><span class="log-msg"> ${msg}</span>`;
  logEl.appendChild(div);
  logEl.scrollTop = logEl.scrollHeight;
}

function startPolling() {
  if (pollInterval) return;
  pollInterval = setInterval(loadStatus, 2000);
}

function stopPolling() {
  if (pollInterval) { clearInterval(pollInterval); pollInterval = null; }
}

async function uploadSample(docType) {
  if (!appId) { addLogEntry('error', 'No application ID. Please set up the demo first.'); return; }
  addLogEntry('info', `Uploading sample: ${docType}…`);
  const res = await fetch((window.APP_BASE||'')+`/api/demo/upload-sample/${docType}?app_id=${appId}`, { method: 'POST' });
  const data = res ? await res.json() : {};
  if (data.document_id) {
    addLogEntry('ok', `${docType} uploaded (doc #${data.document_id})`);
  } else {
    addLogEntry('error', `Failed to upload ${docType}: ${data.error || 'unknown error'}`);
  }
}

async function resetDemo() {
  await fetch((window.APP_BASE||'')+'/api/demo/reset', { method: 'POST' });
  window.location.href = '/demo';
}
