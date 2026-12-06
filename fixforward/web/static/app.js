const $ = (s) => document.querySelector(s);
const tickets = new Map();   // id -> {events: [], result}
let selected = null;
let follow = true;

document.querySelectorAll('.tabs button').forEach((b) => b.addEventListener('click', () => {
  document.querySelectorAll('.tabs button').forEach((x) => x.setAttribute('aria-selected', x === b));
  document.querySelectorAll('.tab').forEach((t) => t.classList.toggle('active', t.id === `tab-${b.dataset.tab}`));
  if (b.dataset.tab === 'metrics') loadMetrics();
  if (b.dataset.tab === 'review') loadReview();
}));

async function post(url, body) {
  const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

function startRun(mode) {
  tickets.clear(); selected = null; follow = true;
  $('#tickets').innerHTML = ''; $('#timeline').innerHTML = ''; $('#reuse').classList.add('hidden');
  post('/api/run', { mode, limit: +$('#limit').value, start_at: +$('#start').value, human: $('#human').checked })
    .then(() => { $('#status').textContent = `${mode} run started`; })
    .catch((e) => { $('#status').textContent = e.message; });
}
$('#run-meko').onclick = () => startRun('meko');
$('#run-base').onclick = () => startRun('baseline');
$('#run-gaps').onclick = () => {
  $('#status').textContent = 'reading Meko self-learning shortfalls…';
  post('/api/gaps').then((r) => { $('#status').textContent = `knowledge gaps: ${JSON.stringify(r.gaps.map((g) => g.verify || g.decision))}`; })
    .catch((e) => { $('#status').textContent = e.message; });
};

function esc(s) { return String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])); }

function describe(e) {
  const d = e.detail || {};
  switch (e.kind) {
    case 'meko': {
      const r = d.result || {};
      const q = r.match_quality ? ` → match <b>${esc(r.match_quality)}</b>` : '';
      return `<span class="tool">${esc(d.tool)}</span>${q}${d.error ? ` <span class="badge b-bad">${esc(d.error)}</span>` : ''}`;
    }
    case 'decision': return `routed to <b>${esc(d.team)}</b>: ${esc(d.summary)}<br><span class="muted">${esc(d.reasoning)}</span>`;
    case 'tool': return `<span class="tool">${esc(d.tool)}</span> ${esc(d.thought)}<br><span class="muted">${esc(d.observation)}</span>`;
    case 'conclusion': return `root cause <b>${esc(d.root_cause)}</b>${d.reused_fix_id ? ` · reused <b>${esc(d.reused_fix_id)}</b>` : ''}<br><span class="muted">${esc(d.thought)}</span>`;
    case 'staged': return `candidate <b>${esc(d.candidate)}</b> staged for review (${esc(d.root_cause)})`;
    case 'review': return `review: <b>${esc(d.decision)}</b> · ${esc(d.note)}`;
    case 'stored': return `stored <b>${esc(d.fix)}</b> as shared memory <span class="muted">${esc(d.memory_id)}</span>`;
    case 'graduated': return `<b>${esc(d.fix)}</b> graduated to Collective Memory (memory_promote)`;
    case 'demoted': return `<b>${esc(d.fix)}</b> demoted · ${esc(d.path)}`;
    case 'outcome': return `<b>${esc(d.status)}</b> · predicted ${esc(d.predicted)} · tokens in ${d.tokens_in}`;
    case 'injected_error': return `<span class="badge b-bad">injected error</span> proposes ${esc(d.root_cause)}`;
    default: return esc(JSON.stringify(d).slice(0, 300));
  }
}

function renderTicketList() {
  const ol = $('#tickets'); ol.innerHTML = '';
  for (const [id, t] of tickets) {
    const r = t.result; let badge = '<span class="badge b-new">running</span>';
    if (r) {
      if (!r.correct) badge = '<span class="badge b-bad">reopened</span>';
      else if (r.reused_fix) badge = `<span class="badge b-reuse">reused ${esc(r.reused_fix)}</span>`;
      else if (r.predicted === 'unknown') badge = '<span class="badge b-esc">escalated</span>';
      else badge = `<span class="badge b-new">${r.tool_calls} steps</span>`;
    }
    const li = document.createElement('li');
    li.className = id === selected ? 'sel' : '';
    li.innerHTML = `<span>${esc(id)}</span>${badge}`;
    li.onclick = () => { selected = id; follow = false; renderTicketList(); renderTimeline(); };
    ol.appendChild(li);
  }
}

function renderTimeline() {
  const t = tickets.get(selected); const ol = $('#timeline'); ol.innerHTML = '';
  $('#trace-title').textContent = selected ? `· ${selected}` : '';
  if (!t) return;
  const reuse = t.events.find((e) => e.kind === 'outcome' && e.detail.reuse_source);
  const box = $('#reuse');
  if (reuse) {
    const s = reuse.detail.reuse_source;
    box.innerHTML = `Reused <b>${esc(s.fix)}</b> — learned by <b>${esc(s.agent)}</b> on ticket <b>${esc(s.ticket)}</b>, Meko memory <code>${esc(s.memory_id)}</code>. Approved by the reviewer before it was shared.`;
    box.classList.remove('hidden');
  } else box.classList.add('hidden');
  for (const e of t.events) {
    const li = document.createElement('li');
    li.className = `a-${e.agent}`;
    const tok = e.input_tokens ? `${e.input_tokens}+${e.output_tokens} tok` : '';
    li.innerHTML = `<span class="agent">${esc(e.agent)}</span><span>${describe(e)}</span><span class="meta">${tok} ${e.latency_ms ? e.latency_ms + ' ms' : ''}</span>`;
    ol.appendChild(li);
  }
  ol.scrollTop = ol.scrollHeight;
}

const es = new EventSource('/api/events');
es.onmessage = (m) => {
  const e = JSON.parse(m.data);
  const id = e.ticket_id || '(desk)';
  if (!tickets.has(id)) tickets.set(id, { events: [], result: null });
  const t = tickets.get(id);
  if (e.kind === 'result') t.result = e.detail; else t.events.push(e);
  if (e.kind === 'staged') loadReview();
  if (follow) selected = id;
  renderTicketList();
  if (id === selected) renderTimeline();
};

async function loadReview() {
  const r = await (await fetch('/api/review')).json();
  const n = r.candidates.length + r.gap_docs.length;
  $('#review-count').textContent = n;
  const box = $('#review-list'); box.innerHTML = n ? '' : '<p class="muted">Nothing waiting for review.</p>';
  for (const c of r.candidates) {
    const div = document.createElement('div'); div.className = 'cand';
    div.innerHTML = `<b>${esc(c.id)}</b> · ticket ${esc(c.ticket_id)} · proposed by ${esc(c.proposed_by)} · root cause <b>${esc(c.root_cause)}</b>
      <textarea>${esc(c.summary)}</textarea><div class="muted">${(c.steps || []).map(esc).join(' → ')}</div>
      <div class="row"><button data-d="approved">Approve</button><button class="secondary" data-d="edited">Save edit &amp; approve</button><button class="outline" data-d="rejected">Reject</button></div>`;
    div.querySelectorAll('button').forEach((b) => b.onclick = async () => {
      await post(`/api/review/${c.id}`, { decision: b.dataset.d, summary: div.querySelector('textarea').value, note: 'Reviewed in dashboard' });
      loadReview();
    });
    box.appendChild(div);
  }
  for (const g of r.gap_docs) {
    const div = document.createElement('div'); div.className = 'cand';
    div.innerHTML = `<b>Knowledge gap</b> · weak search “${esc(g.query)}”<h6>${esc(g.title)}</h6><pre>${esc(g.body)}</pre>
      <div class="row"><button data-d="approved">Publish to knowledge base</button><button class="outline" data-d="rejected">Reject</button></div>`;
    div.querySelectorAll('button').forEach((b) => b.onclick = async () => { await post(`/api/review/${g.id}`, { decision: b.dataset.d }); loadReview(); });
    box.appendChild(div);
  }
}
setInterval(loadReview, 4000);

let charts = [];
async function loadMetrics() {
  const m = await (await fetch('/api/metrics')).json();
  const s = m.summary; const k = $('#kpis'); k.innerHTML = '';
  if (s && s.headline) {
    for (const [label, value] of Object.entries(s.headline)) {
      const worse = String(value).startsWith('+');
      k.insertAdjacentHTML('beforeend', `<div class="kpi"><b style="color:${worse ? 'var(--bad)' : 'var(--ok)'}">${esc(value)}</b><span>${esc(label)}</span></div>`);
    }
  } else k.innerHTML = '<p class="muted">Run <code>make bench</code> to fill these numbers.</p>';
  charts.forEach((c) => c.destroy()); charts = [];
  if (s && s.series) {
    const mk = (id, key) => new Chart(document.getElementById(id), { type: 'bar', data: { labels: s.series.labels, datasets: [
      { label: 'baseline', data: s.series[key].baseline, backgroundColor: '#ff6b6b' },
      { label: 'with Meko', data: s.series[key].meko, backgroundColor: '#3ccf91' }] }, options: { plugins: { legend: { labels: { color: '#ccc' } } }, scales: { x: { ticks: { color: '#aaa' } }, y: { ticks: { color: '#aaa' } } } } });
    charts.push(mk('chart-tokens', 'tokens'), mk('chart-steps', 'steps'));
  }
  const q = $('#quota'); q.innerHTML = '';
  const limits = { conversation_add_message: 1000, context_search: 1000, memory_search: 1000, knowledgebase_search: 1000, memory_add: 10000 };
  for (const [name, lim] of Object.entries(limits)) {
    const used = (m.quota || {})[name] || 0;
    q.insertAdjacentHTML('beforeend', `<div class="meter"><span>${name}</span><progress value="${used}" max="${lim}"></progress><span>${used} / ${lim}</span></div>`);
  }
}
