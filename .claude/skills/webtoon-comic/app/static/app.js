// Comic editor front end. Talks to server.py; every lettering change is rendered by letter.py.
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const h = (tag, attrs = {}, ...kids) => {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'class') el.className = v;
    else if (v === true) el.setAttribute(k, '');
    else if (v !== false && v != null) el.setAttribute(k, v);
  }
  for (const kid of kids.flat()) if (kid != null && kid !== false) el.append(kid.nodeType ? kid : String(kid));
  return el;
};
const api = async (path, body, opts = {}) => {
  const r = await fetch(path, body === undefined ? opts : {
    ...opts, method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  const j = await r.json().catch(() => ({ error: `HTTP ${r.status}` }));
  if (!r.ok || j.error) throw new Error(j.error || `HTTP ${r.status}`);
  return j;
};
const clone = o => JSON.parse(JSON.stringify(o));
const round = x => Math.round(x * 1000) / 1000;

const TYPES = ['speech', 'thought', 'narration', 'shout', 'whisper', 'song', 'sfx'];
// special-voice balloons from letter.py BALLOON_STYLES; a character's default is `balloon:` in bible.yaml
// SFX looks from letter.py SFX_STYLES; 'automatic' picks one from the word
const SFX_STYLES = ['impact', 'roar', 'metal', 'fire', 'pulse', 'soft', 'crowd', 'breath', 'laugh', 'wood', 'whoosh', 'classic'];
const BALLOON_STYLES = ['ember', 'dragon', 'storm', 'grove', 'tide', 'rot', 'shade', 'dawn'];
const POSITIONS = [['auto', 'auto: avoid faces'], 'top-left', 'top', 'top-right', 'mid-left', 'mid', 'mid-right', 'bottom-left', 'bottom',
  'bottom-right', 'above-left', 'above', 'above-right', 'below-left', 'below', 'below-right'];
const STORY_KEYS = ['shot', 'action', 'lighting', 'blocking', 'extras'];

const S = {
  part: 1, data: null, cur: null, edit: null, saved: null, sel: null, multi: new Set(), render: null,
  renderSeq: 0, renderTimer: null, jobsSeen: new Map(),
  queue: new Map(), inflight: null, pumping: null, written: new Map(), saveSeq: 0, loadSeq: 0, failed: false, toCheck: new Map(),
};

// ── boot ──────────────────────────────────────────────────────────────────
async function boot() {
  const { parts, comic } = await api('/api/parts');
  $('#comic-name').textContent = comic.replace(/-/g, ' ');
  $('#part').replaceChildren(...parts.map(n => h('option', { value: n }, `Part ${n}`)));
  try { const p = +localStorage.getItem('part'); if (parts.includes(p)) S.part = p; } catch {}
  $('#part').value = S.part;
  $('#part').onchange = async e => {
    commit();
    S.part = +e.target.value; try { localStorage.setItem('part', S.part); } catch {}
    S.cur = null; await load(); };
  $$('nav button').forEach(b => b.onclick = () => showTab(b.dataset.tab));
  $('#pull').onclick = async () => { try { await flushSave(); trackJob(await api('/api/pull', { part: S.part })); } catch (e) { toast(e.message, 5000); } };
  $('#publish').onclick = async () => { try { await flushSave(); trackJob(await api('/api/publish', {})); } catch (e) { toast(e.message, 5000); } };
  $('#save').onclick = commit;
  $('#auto-place').onclick = () => {
    for (const t of items()) if (['speech', 'shout', 'whisper', 'song', 'thought', 'narration'].includes(t.type)
        && !String(t.pos || '').match(/^(above|below)/)) { delete t.at; t.pos = 'auto'; }
    afterEdit();
  };
  $('#clear-view').onclick = () => { S.clearView = !S.clearView; $('#clear-view').classList.toggle('primary', S.clearView); $('#stage').classList.toggle('clearing', S.clearView); scheduleRender(0); };
  $('#clear-reset').onclick = () => { delete S.edit.clear; afterEdit(); };
  stageBoxDraw();
  $('#revert').onclick = () => { if (S.opened) { S.edit = clone(S.opened); selectOnly(null); afterEdit(); } };
  $('#prev-panel').onclick = () => step(-1);
  $('#approve-btn').onclick = () => { const e = S.cur && panelEntry(S.cur); if (e && e.status.state === 'approved' && !e.review) setStatus(null); else setStatus('approved'); };
  $('#next-panel').onclick = () => step(1);
  $('#panel-up').onclick = () => movePanel(-1);
  $('#panel-down').onclick = () => movePanel(1);
  $('#panel-delete').onclick = deletePanel;
  $('#show-deleted').onclick = showDeleted;
  $('#copy-msg').onclick = () => { navigator.clipboard.writeText($('#msg').value); toast('Copied'); };
  $('#pv-render').onclick = renderPart;
  $('#lightbox').onclick = () => $('#lightbox').hidden = true;
  $('#modal').onclick = e => { if (e.target.id === 'modal') closeModal(); };
  // leaving the browser tab counts as leaving the panel; closing it sends whatever is still queued
  document.addEventListener('visibilitychange', () => { if (document.hidden) commit(); });
  window.addEventListener('beforeunload', e => {
    document.activeElement?.blur(); commit();
    if (S.failed || (S.inflight && S.queue.has(S.inflight))) e.preventDefault();
  });
  window.addEventListener('pagehide', sendQueueNow);
  setInterval(() => { if (S.failed) pump(); }, 10000);      // a save that failed is tried again
  document.addEventListener('keydown', onKey);
  document.addEventListener('paste', onPaste);
  await load();
  setInterval(pollJobs, 2500);
}

function showTab(t) {
  if (t !== 'panels') commit();
  $$('nav button').forEach(b => b.classList.toggle('on', b.dataset.tab === t));
  $$('.tab').forEach(s => s.classList.toggle('on', s.id === `tab-${t}`));
}

async function drawPartCounts() {
  try {
    const ov = await api('/api/overview');
    for (const o of $('#part').options) {
      const c = ov[o.value] || {};
      const bits = [c.new ? `${c.new} new` : '', c.waiting ? `${c.waiting} waiting` : '', c.failed ? `${c.failed} failed` : '', c.rejected ? `${c.rejected} rejected` : ''].filter(Boolean);
      o.textContent = `Part ${o.value}${bits.length ? ' · ' + bits.join(', ') : ''}`;
    }
  } catch {}
}

async function load() {
  const seq = ++S.loadSeq, part = S.part;
  if (S.pumping) await S.pumping;
  const mark = S.saveSeq;
  const data = await api(`/api/state/${part}`);
  if (seq !== S.loadSeq) return;      // a newer load (or another part) has taken over
  S.data = data; data.part = part;
  // panels saved since the server read the file, or still waiting to be saved, are newer than its answer
  for (const e of data.panels) {
    const key = `${part}/${e.panel.id}`, w = S.written.get(key);
    if (w && (w.seq > mark || S.queue.has(key))) e.panel = clone(w.panel);
  }
  drawPartCounts();
  for (const j of S.data.jobs) S.jobsSeen.set(j.id, j.state);
  drawPanelList(); drawSheets(); drawRequests();
  const pid = S.cur || S.data.panels[0]?.panel.id;
  if (pid) openPanel(pid, true);
}

function onKey(e) {
  const typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName);
  if ((e.ctrlKey || e.metaKey) && e.key === 's') { e.preventDefault(); commit(); }
  else if (e.altKey && e.key === 'ArrowDown') { e.preventDefault(); step(1); }
  else if (e.altKey && e.key === 'ArrowUp') { e.preventDefault(); step(-1); }
  else if (e.key === 'Escape') { $('#lightbox').hidden = true; closeModal(); if (S.multi.size > 1 && !typing) { selectOnly(S.sel); drawInspector(); drawHandles(); } }
  else if (!typing && !e.ctrlKey && !e.metaKey && !e.altKey && (e.key === 'a' || e.key === 'A') && $('#tab-panels').classList.contains('on')) { e.preventDefault(); approveAndNext(); }
  else if (!typing && !e.ctrlKey && !e.metaKey && !e.altKey && (e.key === 'r' || e.key === 'R') && $('#tab-panels').classList.contains('on') && S.cur && panelEntry(S.cur)?.image) { e.preventDefault(); askReject(); }
  else if (!typing && (e.key === 'Delete' || e.key === 'Backspace') && S.sel != null) { e.preventDefault(); removeItem(S.sel); }
}

// ── panel list ────────────────────────────────────────────────────────────
function panelEntry(pid) { return S.data.panels.find(p => p.panel.id === pid); }

function stateDot(e) {
  if (e.request && e.request.state === 'requested') return h('span', { class: 'dot wait', title: 'waiting for Instinct' });
  if (e.request && e.request.state === 'failed' && !e.review) return h('span', { class: 'dot failed', title: `request failed: ${e.request.reason || ''}` });
  if (e.review) return h('span', { class: 'dot review', title: 'new art: needs review' });
  if (e.status.state) return h('span', { class: `dot ${e.status.state}`, title: e.status.state });
  return null;
}

function drawPanelList() {
  const list = $('#panel-list');
  list.replaceChildren();
  const filt = $('#panel-filter');
  if (!filt.dataset.wired) {
    filt.dataset.wired = 1;
    try { filt.value = localStorage.getItem('panelFilter') || 'all'; } catch {}
    filt.onchange = () => { try { localStorage.setItem('panelFilter', filt.value); } catch {} drawPanelList(); };
  }
  const waiting = S.data.panels.filter(e => e.review).length;
  const FILTERS = {
    all: () => true,
    review: e => e.review,
    new: e => e.new_alt,
    waiting: e => e.request?.state === 'requested',
    failed: e => e.request?.state === 'failed' && !e.review,
    rejected: e => isRejected(e),
  };
  const counts = Object.fromEntries(Object.entries(FILTERS).map(([k, f]) => [k, S.data.panels.filter(f).length]));
  for (const o of filt.options) o.textContent = o.textContent.replace(/ \(\d+\)$/, '') + (o.value === 'all' ? '' : ` (${counts[o.value]})`);
  $('#review-count').textContent = [waiting ? `${waiting} to review` : 'all reviewed',
    counts.new ? `${counts.new} new` : '', counts.waiting ? `${counts.waiting} waiting` : '',
    counts.failed ? `${counts.failed} failed` : '', counts.rejected ? `${counts.rejected} rejected` : ''].filter(Boolean).join(' · ');
  const all = $('#approve-all');
  all.hidden = !waiting;
  all.onclick = async () => {
    const ids = S.data.panels.filter(e => e.review).map(e => e.panel.id);
    if (!ids.length || !confirm(`Approve all ${ids.length} panels in part ${S.part} that need review?`)) return;
    try {
      await api(`/api/status-bulk/${S.part}`, { ids, state: 'approved' });
      for (const e of S.data.panels) if (ids.includes(e.panel.id)) { e.status = { state: 'approved', note: '' }; e.review = false; e.new_alt = false; }
      toast(`Approved ${ids.length} panels`, 2500);
      drawPanelList(); drawInspector();
    } catch (err) { toast(`Approve all failed: ${err.message}`, 5000); }
  };
  const del = $('#show-deleted'), nd = (S.data.deleted || []).length;
  del.hidden = !nd;
  del.textContent = `Deleted (${nd})`;
  const f = FILTERS[filt.value] || FILTERS.all;
  const shown = S.data.panels.filter(f);
  if (filt.value !== 'all' && !counts[filt.value]) list.append(h('p', { class: 'hint' }, 'Nothing here.'));
  for (const e of shown) {
    const p = e.panel;
    if (p.scene_break) list.append(h('div', { class: 'scene-sep' }));
    list.append(h('div', { class: `p-item${p.id === S.cur ? ' on' : ''}`, 'data-id': p.id, onclick: () => openPanel(p.id) },
      e.image ? h('img', { src: e.image, loading: 'lazy', alt: '', style: e.panel.mirror ? 'transform:scaleX(-1)' : '' }) : h('div', { class: 'noimg' }),
      h('div', { class: 'meta' },
        h('div', { class: 'id' }, p.id, stateDot(e),
          e.new_alt ? h('span', { class: 'tag newalt', style: 'margin-left:6px', title: 'a redraw arrived; the old version is kept to compare' }, 'NEW') : null,
          e.request?.state === 'requested' ? h('span', { class: 'tag wait', style: 'margin-left:6px' }, e.request.id) : null,
          e.instinct && !e.new_alt && e.request?.state !== 'requested' ? h('span', { class: 'tag inst', style: 'margin-left:6px' }, 'Instinct') : null),
        h('div', { class: 'sub' }, rowFraming(p)),
        h('div', { class: 'sub' }, rowText(p)))));
  }
}

// Refresh one row's words after an edit, without rebuilding the list (and reloading every thumbnail).
const rowFraming = p => `${p.frame || 'full'} · ${p.shot || ''}`;
const rowText = p => (p.text || []).map(t => t.text).join(' / ') || '(silent)';
function updateRow(e) {
  const row = $(`.p-item[data-id="${e.panel.id}"]`);
  if (!row) return;
  const [framing, text] = $$('.sub', row);
  framing.textContent = rowFraming(e.panel); text.textContent = rowText(e.panel);
  const img = $('img', row);
  if (img) img.style.transform = e.panel.mirror ? 'scaleX(-1)' : '';
}

function step(d) {
  const ids = S.data.panels.map(e => e.panel.id);
  const i = ids.indexOf(S.cur) + d;
  if (i >= 0 && i < ids.length) openPanel(ids[i]);
}

// ── whole panels: reorder, delete, restore (ids never change, so art and status stay with the panel) ──
async function movePanel(d) {
  if (!S.cur) return;
  try {
    await flushSave();
    await api(`/api/panel-move/${S.part}/${S.cur}`, { dir: d });
    await load();
  } catch (e) { toast(e.message, 4000); }
}

async function deletePanel() {
  if (!S.cur) return;
  const pid = S.cur;
  if (!confirm(`Delete panel ${pid} from part ${S.part}? Its art moves to panels/deleted/, and you can restore it from "Deleted" in the panel list.`)) return;
  const ids = S.data.panels.map(e => e.panel.id), i = ids.indexOf(pid);
  try {
    await flushSave();
    await api(`/api/panel-delete/${S.part}/${pid}`, {});
    S.cur = ids[i + 1] || ids[i - 1] || null; S.edit = null; S.saved = null;
    await load();
    toast(`Deleted ${pid}`, 2500);
  } catch (e) { toast(e.message, 5000); }
}

function showDeleted() {
  const rows = (S.data.deleted || []).map(d => h('div', { class: 'del-row' },
    d.image ? h('img', { src: d.image, alt: '', onclick: () => lightbox(d.image) }) : h('div', { class: 'noimg' }),
    h('div', { class: 'meta' },
      h('div', { class: 'id' }, d.id),
      h('div', { class: 'sub' }, `was after ${d.after || '(the start)'} · deleted ${d.at || ''}`),
      h('div', { class: 'sub', title: d.summary }, d.summary)),
    h('button', { onclick: async () => {
      try {
        await flushSave();
        await api(`/api/panel-restore/${S.part}/${d.id}`, {});
        closeModal(); S.cur = d.id; S.edit = null; S.saved = null;
        await load();
        toast(`Restored ${d.id}`, 2500);
      } catch (e) { toast(e.message, 5000); }
    } }, 'Restore')));
  openModal(h('h2', {}, `Deleted panels · part ${S.part}`),
    h('p', { class: 'muted' }, 'Restoring puts a panel back where it was, with its art.'),
    h('div', { class: 'del-list' }, rows.length ? rows : h('div', { class: 'muted' }, 'Nothing deleted.')),
    h('div', { class: 'btns' }, h('button', { onclick: closeModal }, 'Close')));
}

// Move the selected balloon(s) to the panel before or after this one.
async function moveItemsToPanel(d) {
  const ids = S.data.panels.map(e => e.panel.id), to = ids[ids.indexOf(S.cur) + d];
  if (!to) return;
  const idx = S.multi.size > 1 ? group() : [S.sel];
  try {
    await flushSave();
    await api(`/api/text-move/${S.part}`, { from: S.cur, to, indexes: idx });
    selectOnly(null);
    await load();
    toast(`Moved ${idx.length > 1 ? `${idx.length} balloons` : 'the balloon'} to ${to}`, 2500);
  } catch (e) { toast(e.message, 5000); }
}

function isDirty() { return S.edit && JSON.stringify(S.edit) !== JSON.stringify(S.saved); }

async function openPanel(pid, keepEdits = false) {
  if (pid !== S.cur) { if ($('#inspector')?.contains(document.activeElement)) document.activeElement.blur(); commit(); }
  const e = panelEntry(pid);
  if (!e) return;
  const same = pid === S.cur && keepEdits && isDirty();
  S.cur = pid;
  S.saved = clone(e.panel);
  if (!same) { S.edit = clone(e.panel); selectOnly(null); }
  if (`${S.part}/${pid}` !== S.opened_id) { S.opened = clone(e.panel); S.opened_id = `${S.part}/${pid}`; }
  $$('.p-item').forEach(el => el.classList.toggle('on', el.dataset.id === pid));
  $(`.p-item[data-id="${pid}"]`)?.scrollIntoView({ block: 'nearest' });
  afterEdit(false);
}

// ── editing ───────────────────────────────────────────────────────────────
function afterEdit(rerender = true) {
  $('#stage-title').textContent = `${S.cur} · ${S.edit.frame || 'full'}`;
  const ids = S.data.panels.map(e => e.panel.id), at = ids.indexOf(S.cur);
  $('#panel-up').disabled = at <= 0;
  $('#panel-down').disabled = at < 0 || at >= ids.length - 1;
  showSaveState();
  const nb = (S.edit.clear || []).length;
  $('#clear-reset').hidden = !nb;
  $('#clear-reset').textContent = `× ${nb} box${nb === 1 ? '' : 'es'}`;
  drawInspector();
  scheduleRender(rerender ? 30 : 0);
}

function setPanel(key, value) {
  if (value === '' || value == null || value === false) delete S.edit[key]; else S.edit[key] = value;
  afterEdit();
}

// What is going on at panel id: its own scene, or the one carried from an earlier panel at the same place
// (the same rule as scenes_in_force in check_script.py).
function sceneAt(id) {
  const now = {};
  for (const e of S.data.panels) {
    const p = e.panel.id === S.cur ? S.edit : e.panel;
    if (p.scene_break) for (const k in now) delete now[k];
    if ('scene' in p) now[p.location] = { text: /^\s*none\s*$/i.test(p.scene || '') ? '' : p.scene, from: p.id };
    if (p.id === id) return now[p.location];
  }
}

function items() { return S.edit.text || (S.edit.text = []); }

// How wide balloon i's lines are as drawn now, in wrap: units (short balloons are broken up to come out round).
function drawnWrap(i) {
  const it = S.render?.items.find(o => o.i === i);
  return it?.base ? it.tw / it.base : items()[i].type === 'narration' ? 0.62 : 0.4;
}

function setItem(i, key, value) {
  const t = items()[i];
  if (value === '' || value == null || value === false) delete t[key]; else t[key] = value;
  if (key === 'pos') delete t.at;          // picking a named position un-pins it
  afterEdit();
}

function addItem(type) {
  const t = { type };
  if (['speech', 'thought', 'shout', 'whisper', 'song'].includes(type)) t.speaker = (S.edit.characters || [])[0] || 'offpanel';
  t.text = type === 'sfx' ? 'BAM' : '…';
  items().push(t);
  selectOnly(items().length - 1);
  afterEdit();
  setTimeout(() => $('#it-text')?.select(), 0);
}

function removeItem(i) {
  // with several balloons selected, Delete removes them all
  const gone = S.multi.size > 1 && S.multi.has(i) ? [...S.multi].sort((a, b) => b - a) : [i];
  for (const j of gone) items().splice(j, 1);
  if (!items().length) delete S.edit.text;
  selectOnly(null);
  afterEdit();
}

function moveItem(i, d) {
  const a = items(), j = i + d;
  if (j < 0 || j >= a.length) return;
  [a[i], a[j]] = [a[j], a[i]];
  selectOnly(j);
  afterEdit();
}

// ── selection: click picks one balloon, Shift/Ctrl-click adds or removes one ──
function selectOnly(i) { S.sel = i; S.multi = new Set(i == null ? [] : [i]); }
function pick(i, ev) {
  if (ev && (ev.shiftKey || ev.ctrlKey || ev.metaKey)) {
    if (S.sel != null) S.multi.add(S.sel);
    if (S.multi.has(i) && S.multi.size > 1) { S.multi.delete(i); if (S.sel === i) S.sel = [...S.multi].pop(); }
    else { S.multi.add(i); S.sel = i; }
  } else selectOnly(i);
  drawInspector(); drawHandles();
}
function group() { return [...S.multi].filter(i => items()[i]); }

// Pin balloon i (a rendered item) with its centre at strip pixel (cx, cy), keeping its tail aimed at
// the speaker that automatic placement found.
function pinAt(it, cx, cy) {
  const [x0, y0, x1, y1] = S.render.rect, pw = x1 - x0, ph = y1 - y0;
  const t = items()[it.i];
  t.at = [round((cx - x0) / pw), round((cy - y0) / ph)];
  if (!t.to && it.target && it.kind !== 'narration' && t.speaker !== 'offpanel') {
    const clamp = v => Math.max(-0.3, Math.min(1.3, v));
    t.to = [round(clamp((it.target[0] - x0) / pw)), round(clamp((it.target[1] - y0) / ph))];
  }
  delete t.pos;
}

// Align or space out the selected balloons, using their rendered boxes.
function arrange(how) {
  const its = S.render.items.filter(it => S.multi.has(it.i));
  if (its.length < 2) return;
  const cx = r => (r[0] + r[2]) / 2, cy = r => (r[1] + r[3]) / 2, wd = r => r[2] - r[0];
  const L = Math.min(...its.map(it => it.rect[0])), R = Math.max(...its.map(it => it.rect[2]));
  const [x0, , x1] = S.render.rect;
  for (const it of its) {
    const r = it.rect;
    const x = { left: L + wd(r) / 2, right: R - wd(r) / 2, centre: (L + R) / 2, panel: (x0 + x1) / 2 }[how];
    if (x != null) pinAt(it, x, cy(r));
  }
  if (how === 'spread') {      // equal gaps between them; the top and bottom ones stay put
    const byTop = [...its].sort((a, b) => a.rect[1] - b.rect[1]);
    const top = byTop[0].rect[1], bottom = Math.max(...its.map(it => it.rect[3]));
    const gap = (bottom - top - byTop.reduce((s, it) => s + it.rect[3] - it.rect[1], 0)) / (byTop.length - 1);
    let y = top;
    for (const it of byTop) { const hh = it.rect[3] - it.rect[1]; pinAt(it, cx(it.rect), y + hh / 2); y += hh + gap; }
  }
  afterEdit();
}

// Saving: edits stay in the browser until you leave the panel (another panel, part or tab, or Ctrl+S).
// commit() queues the panel and returns at once; pump() writes the queue in the background, one at a
// time. Anything that needs the file up to date (move, delete, redo, publish, preview) awaits flushSave().
function showSaveState() {
  const el = $('#dirty'), busy = S.queue.size || S.inflight;
  el.hidden = !(isDirty() || busy);
  el.textContent = S.failed ? 'not saved, retrying' : isDirty() ? 'unsaved' : 'saving…';
}

function commit() {
  if (S.cur && S.data && isDirty()) {
    const part = S.data.part, pid = S.cur, key = `${part}/${pid}`, panel = clone(S.edit);
    S.queue.set(key, { part, pid, panel });
    S.written.set(key, { panel, seq: ++S.saveSeq });
    S.saved = panel;
    const e = panelEntry(pid);
    if (e) { e.panel = clone(panel); updateRow(e); }
    pump();
  }
  showSaveState();
}

const sendPanel = j => api(`/api/panel/${j.part}/${j.pid}`, j.panel, { keepalive: true });

// Resolves to null when everything was written, else to the first error. Never rejects.
function pump() {
  return S.pumping ||= (async () => {
    const failed = new Map();
    let error = null;
    while (S.queue.size) {
      const [key, job] = S.queue.entries().next().value;
      S.queue.delete(key); S.inflight = key;
      try {
        await sendPanel(job);
        failed.delete(key);
        if (!S.toCheck.has(job.part)) S.toCheck.set(job.part, new Set());
        S.toCheck.get(job.part).add(job.pid);
      } catch (e) {
        failed.set(key, job);
        error ||= `Part ${job.part} ${job.pid} not saved: ${e.message}`;
      }
      S.inflight = null;
    }
    for (const [key, job] of failed) S.queue.set(key, job);
    if (error && !S.failed) toast(error, 6000);
    S.failed = !!error; S.pumping = null;
    showSaveState();
    checkSaved();
    return error;
  })();
}

async function flushSave() {
  commit();
  while (S.pumping || S.queue.size) {
    const error = await pump();
    if (error) throw new Error(error);
  }
}

function sendQueueNow() {
  commit();
  for (const j of S.queue.values()) sendPanel(j).catch(() => {});
}

// The script check reads the whole part, so it runs after the saves, in its own process on the server.
async function checkSaved() {
  if (S.checking) return;
  S.checking = true;
  try {
    while (S.toCheck.size) {
      const [part, ids] = S.toCheck.entries().next().value;
      S.toCheck.delete(part);
      const r = await api(`/api/check/${part}?ids=${[...ids].join(',')}`);
      const probs = [...r.errors.map(x => `⛔ ${x}`), ...r.warnings.map(x => `⚠ ${x}`)];
      if (probs.length && JSON.stringify(probs) !== S.lastProbs) toast(probs.join(' · '), 7000);
      S.lastProbs = JSON.stringify(probs);
    }
  } catch (e) { console.warn('script check:', e.message); } finally { S.checking = false; }
}

// ── stage: real render + drag handles ────────────────────────────────────
function scheduleRender(delay) {
  clearTimeout(S.renderTimer);
  S.renderTimer = setTimeout(doRender, delay);
}

async function doRender() {
  const seq = ++S.renderSeq, pid = S.cur;
  $('#stage').classList.add('busy');
  try {
    if (S.pumping) await S.pumping;      // the neighbours are drawn from the file
    if (seq !== S.renderSeq) return;
    const r = await api(`/api/render/${S.part}/${pid}${S.clearView ? '?clear=1' : ''}`, S.edit);
    if (seq !== S.renderSeq) return;
    S.render = r;
    $('#stage-img').src = r.image;
    $('#stage-notes').replaceChildren(...r.notes.filter(n => !n.includes('no image found')).map(n => h('div', {}, n)),
      ...(panelEntry(pid).image ? [] : [h('div', {}, 'No art yet: the grey box stands in for it.')]));
    drawHandles();
  } catch (e) {
    if (seq === S.renderSeq) $('#stage-notes').replaceChildren(h('div', { class: 'err' }, e.message));
  } finally { if (seq === S.renderSeq) $('#stage').classList.remove('busy'); }
}

function drawHandles() {
  const r = S.render, box = $('#handles');
  if (!r) return;
  const k = $('#stage').clientWidth / r.w;
  $('#stage').style.aspectRatio = `${r.w} / ${r.h}`;
  const [x0, y0, x1, y1] = r.rect, pw = x1 - x0, ph = y1 - y0;
  const m = r.margin ?? 18;
  box.replaceChildren(h('div', { class: 'h-rect', style: `left:${x0 * k}px;top:${y0 * k}px;width:${pw * k}px;height:${ph * k}px` }),
    h('div', { class: 'h-edge', style: `left:${m * k}px` }), h('div', { class: 'h-edge', style: `left:${(r.w - m) * k}px` }));
  // neighbours' balloons (and the other balloons of this panel) are obstacles to check against
  const ghostEls = (r.ghosts || []).map(g => {
    const [a, b, c, d] = g.rect;
    const el = h('div', { class: 'h-ghost', title: `balloon of ${g.owner || 'a neighbouring panel'}`,
      style: `left:${a * k}px;top:${b * k}px;width:${(c - a) * k}px;height:${(d - b) * k}px` });
    box.append(el);
    return [g.rect, el];
  });
  const hit = (p, q) => !(p[2] <= q[0] || q[2] <= p[0] || p[3] <= q[1] || q[3] <= p[1]);
  // why a balloon at rect q is a problem: [level, reason] or null
  const verdict = (q, self) => {
    if (q[0] < m - 1 || q[2] > r.w - m + 1) return ['bad', 'cut off at the strip edge'];
    const mine = r.items.filter(o => o !== self && o.kind !== 'sfx').map(o => o.rect);
    if (mine.some(o => hit(q, o))) return ['bad', 'overlaps a balloon'];
    if (ghostEls.some(([g]) => hit(q, g))) return ['bad', "overlaps the next panel's balloon"];
    if (!self.outside && (q[0] < x0 - 8 || q[2] > x1 + 8 || q[1] < y0 - 8 || q[3] > y1 + 8)) return ['meh', 'outside its panel'];
    return null;
  };
  const mark = (el, v) => {
    el.classList.toggle('bad', v?.[0] === 'bad'); el.classList.toggle('meh', v?.[0] === 'meh');
    el.querySelector('.h-why')?.remove();
    if (v) el.append(h('div', { class: 'h-why' }, v[1]));
  };
  const els = {};
  for (const it of r.items) {
    const [a, b, c, d] = it.rect;
    // the first balloon in the list is drawn on top, so its handle sits on top too
    const el = h('div', { class: `h-item${it.i === S.sel ? ' on' : S.multi.has(it.i) ? ' multi' : ''}`, title: 'drag to move · click to edit · Shift-click to select several',
      style: `left:${a * k}px;top:${b * k}px;width:${(c - a) * k}px;height:${(d - b) * k}px;z-index:${1000 - it.i}` });
    if (it.kind !== 'sfx') mark(el, verdict(it.rect, it));
    els[it.i] = el;
    // dragging one of several selected balloons moves them all
    const movers = () => S.multi.size > 1 && S.multi.has(it.i) ? r.items.filter(o => S.multi.has(o.i)) : [it];
    drag(el, (dx, dy) => {
        for (const o of movers()) {
          els[o.i].style.transform = `translate(${dx}px,${dy}px)`;
          const q = o.rect;
          if (o.kind !== 'sfx') mark(els[o.i], verdict([q[0] + dx / k, q[1] + dy / k, q[2] + dx / k, q[3] + dy / k], o));
        }
      },
      (dx, dy, moved, ev) => {
        if (!moved) return pick(it.i, ev);
        for (const o of movers()) pinAt(o, (o.rect[0] + o.rect[2]) / 2 + dx / k, (o.rect[1] + o.rect[3]) / 2 + dy / k);
        if (!S.multi.has(it.i)) selectOnly(it.i); else S.sel = it.i;
        afterEdit();
      });
    box.append(el);
    if (it.i === S.sel) {        // corner grip: drag sideways to make the balloon wider or narrower
      const grip = h('div', { class: 'h-grip', title: 'drag to make the balloon wider or narrower',
        style: `left:${c * k}px;top:${d * k}px;z-index:2000` });
      const w0 = (c - a) * k;
      drag(grip, dx => { el.style.width = `${Math.max(20, w0 + dx)}px`; grip.style.transform = `translate(${dx}px,0)`; },
        (dx, dy, moved) => {
          if (!moved) return;
          const ratio = Math.max(20, w0 + dx) / w0;
          items()[it.i].wrap = round(Math.max(0.1, Math.min(0.95, it.tw * ratio / it.base)));
          afterEdit();
        });
      box.append(grip);
    }
    const kind = items()[it.i]?.type || 'speech';
    if (['speech', 'shout', 'whisper', 'song', 'thought'].includes(kind) && items()[it.i]?.speaker !== 'offpanel') {
      const tgt = it.target || [(a + c) / 2, d + 30];
      const dot = h('div', { class: 'h-tail', title: 'drag to aim the tail', style: `left:${tgt[0] * k}px;top:${tgt[1] * k}px;z-index:2000` });
      drag(dot, (dx, dy) => { dot.style.transform = `translate(${dx}px,${dy}px)`; },
        (dx, dy, moved) => {
          if (!moved) return;
          const tx = tgt[0] + dx / k, ty = tgt[1] + dy / k;
          const clamp = v => Math.max(-0.3, Math.min(1.3, v));
          const t = items()[it.i];
          // automatic placement would move the balloon to suit its new tail: pin it where it is
          if (!t.at && (!t.pos || t.pos === 'auto')) pinAt(it, (a + c) / 2, (b + d) / 2);
          t.to = [round(clamp((tx - x0) / pw)), round(clamp((ty - y0) / ph))];
          if (!S.multi.has(it.i)) selectOnly(it.i); else S.sel = it.i;
          afterEdit();
        });
      box.append(dot);
    }
  }
}

// Keep clear view: drag on the art (not on a balloon) to add a keep-clear box; Shift-drag marks it free.
function stageBoxDraw() {
  const box = $('#handles');
  box.addEventListener('pointerdown', e => {
    if (!S.clearView || e.target !== box || !S.render) return;
    e.preventDefault();
    const st = $('#stage').getBoundingClientRect(), k = st.width / S.render.w;
    const sx = (e.clientX - st.left) / k, sy = (e.clientY - st.top) / k;
    const free = e.shiftKey;
    const ghost = h('div', { class: `h-clear ${free ? 'free' : ''}` });
    box.append(ghost);
    box.setPointerCapture(e.pointerId);
    let ex = sx, ey = sy;
    const move = ev => {
      ex = (ev.clientX - st.left) / k; ey = (ev.clientY - st.top) / k;
      Object.assign(ghost.style, { left: `${Math.min(sx, ex) * k}px`, top: `${Math.min(sy, ey) * k}px`,
        width: `${Math.abs(ex - sx) * k}px`, height: `${Math.abs(ey - sy) * k}px` });
    };
    const up = () => {
      box.removeEventListener('pointermove', move); box.removeEventListener('pointerup', up);
      ghost.remove();
      const [x0, y0, x1, y1] = S.render.rect, w = x1 - x0, hh = y1 - y0;
      const f = (v, a, d) => round(Math.min(1, Math.max(0, (v - a) / d)));
      const b = [f(Math.min(sx, ex), x0, w), f(Math.min(sy, ey), y0, hh), f(Math.max(sx, ex), x0, w), f(Math.max(sy, ey), y0, hh)];
      if (b[2] - b[0] > 0.02 && b[3] - b[1] > 0.02) {
        (S.edit.clear || (S.edit.clear = [])).push(free ? { box: b, weight: 'free' } : { box: b });
        afterEdit();
      }
    };
    box.addEventListener('pointermove', move);
    box.addEventListener('pointerup', up);
  });
}

function drag(el, onMove, onUp) {
  el.addEventListener('pointerdown', e => {
    e.preventDefault(); e.stopPropagation();
    el.setPointerCapture(e.pointerId);
    const sx = e.clientX, sy = e.clientY;
    let moved = false;
    el.classList.add('dragging');
    const move = ev => { const dx = ev.clientX - sx, dy = ev.clientY - sy;
      if (Math.abs(dx) + Math.abs(dy) > 3) moved = true; if (moved) onMove(dx, dy); };
    const up = ev => { el.removeEventListener('pointermove', move); el.removeEventListener('pointerup', up);
      el.classList.remove('dragging'); onUp(ev.clientX - sx, ev.clientY - sy, moved, ev); };
    el.addEventListener('pointermove', move);
    el.addEventListener('pointerup', up);
  });
}
new ResizeObserver(() => drawHandles()).observe(document.getElementById('stage'));

// ── inspector ─────────────────────────────────────────────────────────────
function field(label, input) { return h('div', {}, h('label', {}, label), input); }
function sel(options, value, onchange, blank) {
  const s = h('select', { onchange: e => onchange(e.target.value) },
    blank != null ? h('option', { value: '' }, blank) : null,
    ...options.map(o => Array.isArray(o) ? h('option', { value: o[0] }, o[1]) : h('option', { value: o }, o)));
  s.value = value ?? '';
  return s;
}
function num(value, onchange, attrs = {}) {
  return h('input', { type: 'number', value: value ?? '', ...attrs,
    onchange: e => onchange(e.target.value === '' ? null : +e.target.value) });
}
function txt(value, onchange, rows = 0, attrs = {}) {
  return rows ? h('textarea', { rows, ...attrs, oninput: e => onchange(e.target.value, false), onchange: e => onchange(e.target.value, true) }, value ?? '')
    : h('input', { value: value ?? '', ...attrs, onchange: e => onchange(e.target.value) });
}

// buttons that send the selected balloon(s) to the neighbouring panel
function toPanelBtns() {
  const ids = S.data.panels.map(e => e.panel.id), at = ids.indexOf(S.cur);
  const prev = ids[at - 1], next = ids[at + 1];
  return h('div', { class: 'btns' },
    h('button', { onclick: () => moveItemsToPanel(-1), disabled: !prev, title: 'move to the end of the previous panel; a dragged position and tail aim are dropped' }, `← to ${prev || 'previous panel'}`),
    h('button', { onclick: () => moveItemsToPanel(1), disabled: !next, title: 'move to the start of the next panel; a dragged position and tail aim are dropped' }, `to ${next || 'next panel'} →`));
}

function drawInspector() {
  drawApprove();
  const ins = $('#inspector'), p = S.edit, e = panelEntry(S.cur);
  if (!p) return ins.replaceChildren();
  const focusEl = document.activeElement?.id;
  const its = p.text || [];

  // lettering list
  const list = h('div', { class: 'items' }, its.length ? its.map((t, i) =>
    h('div', { class: `it-row${i === S.sel ? ' on' : S.multi.has(i) ? ' multi' : ''}`, title: 'Shift-click to select several', onclick: ev => pick(i, ev) },
      h('span', { class: 'k' }, t.type + (t.at ? ' 📌' : '')), h('span', { class: 't' }, t.text))) : h('div', { class: 'muted' }, 'Silent panel'));
  const add = h('div', { class: 'add-row' }, TYPES.map(t => h('button', { onclick: () => addItem(t) }, `+ ${t}`)));

  // several selected: align and space them out
  const n = group().length;
  const arrangeBox = n > 1 ? h('div', { class: 'box' },
    h('div', { class: 'hint' }, `${n} balloons selected. Drag one to move them all; Delete removes them all.`),
    h('div', { class: 'btns' },
      h('button', { onclick: () => arrange('left'), title: 'line up their left edges' }, '⇤ Left'),
      h('button', { onclick: () => arrange('centre'), title: 'line up their centres' }, '↔ Centre'),
      h('button', { onclick: () => arrange('right'), title: 'line up their right edges' }, 'Right ⇥'),
      h('button', { onclick: () => arrange('panel'), title: 'centre each one in the panel' }, 'Centre in panel')),
    h('div', { class: 'btns' },
      h('button', { onclick: () => arrange('spread'), disabled: n < 3, title: 'equal space between them; the top and bottom ones stay put' }, '↕ Distribute vertically'),
      h('span', { class: 'spacer' }),
      h('button', { onclick: () => { selectOnly(S.sel); drawInspector(); drawHandles(); } }, 'Select one')),
    toPanelBtns()) : null;

  // selected item
  let itemBox = null;
  const t = its[S.sel];
  if (t) {
    const i = S.sel;
    const speakers = ['offpanel', ...new Set([...(p.characters || []), ...S.data.characters])];
    itemBox = h('div', { class: 'box' },
      h('div', { class: 'row' },
        field('Type', sel(TYPES, t.type, v => setItem(i, 'type', v))),
        t.type !== 'narration' && t.type !== 'sfx' ? field('Speaker', sel(speakers, t.speaker, v => setItem(i, 'speaker', v), '—')) : null,
        ['speech', 'shout', 'whisper'].includes(t.type) ? field('Style', sel(BALLOON_STYLES, t.style || '', v => { if (v) setItem(i, 'style', v); else { delete t.style; afterEdit(); } }, "speaker's default")) : null,
        ['speech', 'whisper'].includes(t.type) ? field('Impact', h('label', { title: "the style's ornament border (lightning, flowers...) without making it a shout" },
          h('input', { type: 'checkbox', checked: !!t.ornate, onchange: e => { if (e.target.checked) setItem(i, 'ornate', true); else { delete t.ornate; afterEdit(); } } }), ' Ornate border')) : null),
      field('Text', txt(t.text, (v, done) => { t.text = v; if (done) afterEdit(); else { showSaveState(); scheduleRender(500); } }, 3, { id: 'it-text' })),
      h('div', { class: 'row' },
        field('Text size', h('div', { class: 'btns', style: 'margin:0' },
          h('button', { onclick: () => setItem(i, 'size', round(Math.max(0.5, (t.size || 1) / 1.15))) }, 'A−'),
          h('span', { style: 'align-self:center;min-width:44px;text-align:center' }, `${Math.round((t.size || 1) * 100)}%`),
          h('button', { onclick: () => setItem(i, 'size', round(Math.min(3, (t.size || 1) * 1.15))) }, 'A+'))),
        field('Width', h('div', { class: 'btns', style: 'margin:0' },
          h('button', { onclick: () => setItem(i, 'wrap', round(Math.max(0.1, Math.min(t.wrap || 1, drawnWrap(i)) / 1.2))) }, 'Narrower'),
          h('button', { onclick: () => setItem(i, 'wrap', round(Math.min(0.95, Math.max(t.wrap || 0, drawnWrap(i)) * 1.2))) }, 'Wider')))),
      t.size || t.wrap ? h('button', { onclick: () => { delete t.size; delete t.wrap; afterEdit(); } }, 'Reset size') : null,
      field('Position', sel(POSITIONS, t.at ? '' : t.pos, v => setItem(i, 'pos', v), t.at ? `pinned at ${t.at.join(', ')} (dragged)`
        : S.data.auto_place && ['speech', 'shout', 'whisper', 'song', 'thought', 'narration'].includes(t.type) ? 'auto: avoid faces (part default)' : 'default spot')),
      t.type === 'sfx' ? h('div', { class: 'row' },
        field('Look', sel(SFX_STYLES, t.sfx || '', v => { if (v) setItem(i, 'sfx', v); else { delete t.sfx; afterEdit(); } }, 'automatic')),
        field('Angle°', num(t.angle, v => setItem(i, 'angle', v), { step: 1 })),
        field('Colour', txt(t.color, v => setItem(i, 'color', v), 0, { placeholder: 'style colour' }))) : null,
      h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: !!t.break, onchange: ev => setItem(i, 'break', ev.target.checked) }),
        'Straddle the panel border (top/bottom)'),
      h('div', { class: 'btns' },
        h('button', { onclick: () => moveItem(i, -1), title: 'earlier in reading order' }, '↑'),
        h('button', { onclick: () => moveItem(i, 1), title: 'later in reading order' }, '↓'),
        t.to ? h('button', { onclick: () => setItem(i, 'to', null) }, 'Default tail') : null,
        t.at ? h('button', { onclick: () => setItem(i, 'at', null) }, 'Unpin') : null,
        h('span', { class: 'spacer' }),
        h('button', { class: 'danger', onclick: () => removeItem(i) }, 'Delete')),
      toPanelBtns());
  }

  // framing
  const framing = h('div', {},
    h('div', { class: 'row' },
      field('Frame', sel(S.data.frames, p.frame || 'full', v => setPanel('frame', v === 'full' ? null : v))),
      field('Gap before', sel(S.data.gaps, p.gap, v => setPanel('gap', v), 'auto'))),
    h('div', { class: 'row' },
      field('Crop focus X', num(p.focus?.[0], v => setPanel('focus', v == null ? null : [v, p.focus?.[1] ?? 0.5]), { step: 0.05, min: 0, max: 1, placeholder: '0.5' })),
      field('Crop focus Y', num(p.focus?.[1], v => setPanel('focus', v == null ? null : [p.focus?.[0] ?? 0.5, v]), { step: 0.05, min: 0, max: 1, placeholder: '0.5' }))),
    h('div', { class: 'row' },
      field('Tilt°', num(p.tilt, v => setPanel('tilt', v), { step: 1 })),
      field('Height ÷ width', num(p.ratio, v => setPanel('ratio', v), { step: 0.05, placeholder: 'auto' }))),
    h('div', { class: 'row' },
      field('Zoom', num(p.zoom, v => setPanel('zoom', v == null || v <= 1 ? null : v), { step: 0.05, min: 1, max: 3, placeholder: '1' }))),
    h('p', { class: 'hint' }, 'At zoom 1 the art just fills the frame, so only one focus axis can move (a wide frame pans up and down, a tall one left and right). Zoom in to pan both ways.'),
    p.frame === 'inset' ? h('div', { class: 'row' },
      field('Inset side', sel(['left', 'right'], p.align, v => setPanel('align', v), 'alternate')),
      field('Overlap', num(p.overlap, v => setPanel('overlap', v), { step: 0.05, min: 0, max: 0.5 }))) : null,
    h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: !!p.scene_break, onchange: ev => setPanel('scene_break', ev.target.checked) }), 'Scene break before this panel'),
    h('label', { class: 'check', title: 'Flip the picture left-right. Watch for details that must stay on one side (a missing finger, a sling, a scar).' },
      h('input', { type: 'checkbox', checked: !!p.mirror, onchange: ev => {
        // keep the same part of the picture in frame: the crop focus flips with it
        const fx = x => Math.round((1 - x) * 1000) / 1000;
        if (p.focus) S.edit.focus = [fx(p.focus[0]), p.focus[1]];
        // pinned balloons and tails follow the faces they pointed at
        for (const t of p.text || []) for (const k of ['at', 'to']) if (Array.isArray(t[k])) t[k] = [fx(t[k][0]), t[k][1]];
        setPanel('mirror', ev.target.checked);
      } }), 'Mirror (flip left-right)'));

  // story (changes the prompt)
  const sc = sceneAt(p.id), carried = sc?.text && sc.from !== p.id;
  const story = h('div', {},
    h('p', { class: 'hint' }, 'These words go into the drawing prompt. Change them before asking Instinct to redraw.'),
    field(carried ? `What is going on (carried from ${sc.from})` : 'What is going on',
      txt(p.scene, (v, done) => { if (done) setPanel('scene', v); }, 4,
        { placeholder: carried ? sc.text : 'Nothing set. Say who is doing what to whom, and where the light comes from.' })),
    h('p', { class: 'hint' }, 'Holds for the panels after this one in the same place, until another panel changes it. Write none to end it.'),
    ...STORY_KEYS.filter(k => k in p || ['shot', 'action', 'lighting'].includes(k)).map(k =>
      field(k[0].toUpperCase() + k.slice(1), txt(p[k], (v, done) => { if (done) setPanel(k, v); }, k === 'shot' ? 1 : 3))),
    h('div', { class: 'hint' }, `Characters: ${(p.characters || []).join(', ') || 'none'} · location: ${p.location}`));

  // review + instinct
  const req = e.request;
  const reviewBox = h('div', {},
    h('div', {},
      e.instinct ? h('span', { class: 'tag inst' }, 'drawn by Instinct') : h('span', { class: 'tag' }, e.image ? 'local draft art' : 'no art yet'),
      req ? h('span', { class: `tag ${req.state === 'requested' ? 'wait' : req.state === 'failed' ? 'bad' : ''}` },
        `${req.id}: ${req.state === 'requested' ? 'waiting for Instinct' : req.state}`) : null,
      e.status.state ? h('span', { class: `tag ${e.status.state === 'approved' ? 'ok' : 'bad'}` }, e.status.state) : null),
    req?.reason ? h('div', { class: 'notes' }, h('div', { class: 'err' }, req.reason)) : null,
    e.status.note ? h('div', { class: e.status.state === 'rejected' ? 'notes' : 'hint' }, e.status.state === 'rejected' ? h('div', { class: 'err' }, `Rejected: ${e.status.note}`) : `Note: ${e.status.note}`) : null,
    h('div', { class: 'btns' },
      h('button', { onclick: () => setStatus('approved'), disabled: e.status.state === 'approved' && !e.review }, e.status.state === 'approved' && !e.review ? '✓ Approved' : '✓ Approve art'),
      e.image ? h('button', { class: 'reject', onclick: () => askReject(), title: 'Say what is wrong. Claude turns it into a script fix and a new request (R)' },
        e.status.state === 'rejected' && !e.review ? '✗ Rejected: edit reason…' : '✗ Reject…')
        : h('button', { onclick: () => askRedo('panel', S.cur, e), disabled: req?.state === 'requested' }, req?.state === 'requested' ? 'Requested' : 'Request from Instinct…'),
      e.status.state ? h('button', { onclick: () => setStatus(null) }, 'Clear') : null));

  const versions = e.versions.length ? h('div', { class: 'versions' }, e.versions.map(v =>
    h('div', { class: 'ver' }, h('img', { src: v.url, onclick: () => lightbox(v.url), loading: 'lazy', alt: '' }),
      h('div', { title: v.name }, v.label), h('button', { onclick: () => restore(e.file, v.file) }, 'Use this')))) : h('div', { class: 'muted' }, 'No other versions');

  // a redraw just arrived: show it next to the version it replaced
  const prev = e.new_alt ? e.versions.filter(v => v.label === 'replaced').slice(-1)[0] : null;
  const altBanner = prev ? h('div', { class: 'alt-banner' },
    h('div', {}, h('span', { class: 'tag newalt' }, 'NEW'), ` Redraw arrived${req?.id ? ` (${req.id})` : ''}. Compare with the version it replaced:`),
    h('div', { class: 'pair' },
      h('div', {}, h('img', { src: e.image, onclick: () => lightbox(e.image), alt: '' }), h('div', { class: 'cap' }, 'new')),
      h('div', {}, h('img', { src: prev.url, onclick: () => lightbox(prev.url), alt: '' }), h('div', { class: 'cap' }, 'previous'))),
    h('div', { class: 'btns' },
      h('button', { class: 'approve', onclick: () => setStatus('approved') }, '✓ Keep the new one'),
      h('button', { onclick: () => restore(e.file, prev.file) }, 'Use the previous one'))) : null;

  ins.replaceChildren(
    altBanner,
    h('h3', {}, 'Lettering'), list, add, arrangeBox, itemBox,
    h('h3', {}, 'Art'),
    h('div', { class: 'art-drop', title: 'Drop a fixed panel here, or press Ctrl+V with one copied',
      ondragover: ev => { ev.preventDefault(); ev.currentTarget.classList.add('over'); },
      ondragleave: ev => ev.currentTarget.classList.remove('over'),
      ondrop: ev => { ev.preventDefault(); ev.currentTarget.classList.remove('over');
        const f = [...ev.dataTransfer.files].find(f => f.type.startsWith('image/')); if (f) pasteArt(f); } },
      e.image ? h('img', { src: e.image, style: 'width:100%;border-radius:6px;cursor:zoom-in' + (p.mirror ? ';transform:scaleX(-1)' : ''), onclick: () => lightbox(e.image), alt: '' })
        : h('div', { class: 'muted' }, 'No art yet. Drop or paste an image here.')),
    h('div', { class: 'btns' }, h('button', { onclick: pasteFromClipboard, title: 'Or press Ctrl+V on the Panels tab, or drop a file on the art' }, 'Paste fixed art')),
    reviewBox,
    h('h3', {}, 'Framing'), framing,
    h('h3', {}, 'Story'), story,
    h('h3', {}, 'Other versions'), versions);
  if (focusEl) document.getElementById(focusEl)?.focus();
}

async function setStatus(state, note = '') {
  await api(`/api/status/${S.part}/${S.cur}`, { state, note });
  const e = panelEntry(S.cur);
  e.status = state ? { state, note } : {};
  e.review = false; e.new_alt = false;
  drawPanelList(); drawInspector(); drawApprove();
}

// the Approve button in the stage bar: approve, or take an approval back
function drawApprove() {
  const b = $('#approve-btn'), e = S.cur && panelEntry(S.cur);
  if (!b) return;
  b.disabled = !e || !e.image;
  const ok = e && e.status.state === 'approved' && !e.review;
  b.classList.toggle('done', !!ok);
  b.textContent = ok ? '✓ Approved' : '✓ Approve';
  b.title = ok ? 'Approved. Click to take the approval back' : "Approve this panel's art (A approves and jumps to the next panel that needs review)";
}

async function approveAndNext() {
  const e = S.cur && panelEntry(S.cur);
  if (!e || !e.image) return;
  await setStatus('approved');
  toast(`${S.cur} approved`, 1500);
  const ids = S.data.panels.map(x => x.panel.id), i = ids.indexOf(S.cur);
  const next = S.data.panels.slice(i + 1).find(x => x.review) || S.data.panels.find(x => x.review);
  if (next) openPanel(next.panel.id);
}

async function restore(target, file) {
  if (!confirm(`Make ${file.split('/').pop()} the current image? The current one is kept in replaced/.`)) return;
  try { await api('/api/restore', { target, file }); await load(); toast('Restored'); } catch (e) { toast(e.message, 5000); }
}

// ── fixed art drawn elsewhere (Gemini, ChatGPT): paste or drop it in as the panel ──
function onPaste(ev) {
  const f = [...(ev.clipboardData?.items || [])].find(i => i.type.startsWith('image/'))?.getAsFile();
  if (!f) return;            // plain text pastes into fields as usual
  if ($('#tab-sheets').classList.contains('on')) {
    const s = S.data.sheets.find(x => x.image === S.sheetCur);
    if (!s) { toast('Click the sheet card to replace first, then paste', 3500); return; }
    ev.preventDefault();
    return pasteSheet(s, f);
  }
  if (!$('#tab-panels').classList.contains('on') || !S.cur) return;
  ev.preventDefault();
  pasteArt(f);
}

async function pasteFromClipboard() {
  try {
    for (const item of await navigator.clipboard.read()) {
      const type = item.types.find(t => t.startsWith('image/'));
      if (type) {
        const blob = await item.getType(type);
        if ($('#tab-sheets').classList.contains('on')) {
          const sh = S.data.sheets.find(x => x.image === S.sheetCur);
          return sh ? pasteSheet(sh, blob) : toast('Click the sheet card to replace first', 3500);
        }
        return pasteArt(blob);
      }
    }
    toast('No image on the clipboard. Copy the picture itself, not its file.', 4000);
  } catch (e) { toast(`Can't read the clipboard here: press Ctrl+V instead (${e.message})`, 5000); }
}

async function pasteArt(blob) {
  const pid = S.cur, e = panelEntry(pid);
  if (!pid) return;
  const url = URL.createObjectURL(blob);
  const ok = h('button', { class: 'approve' }, `✓ Use as ${pid}`);
  openModal(h('h3', {}, `Replace the art for part ${S.part} ${pid}?`),
    h('div', { class: 'pair' },
      h('div', {}, h('img', { src: url, alt: '' }), h('div', { class: 'cap' }, 'pasted')),
      e?.image ? h('div', {}, h('img', { src: e.image, alt: '' }), h('div', { class: 'cap' }, 'current')) : null),
    h('div', { class: 'hint' }, "It's scaled and centre-cropped to the current panel's size. The current art is kept in replaced/, any request still waiting for this panel is cancelled, and the panel is marked approved."),
    h('div', { class: 'btns' }, ok, h('button', { onclick: () => { closeModal(); URL.revokeObjectURL(url); } }, 'Cancel')));
  ok.onclick = async () => {
    ok.disabled = true;
    try {
      const data = await new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(r.result); r.onerror = rej; r.readAsDataURL(blob); });
      const j = await api(`/api/panel-image/${S.part}/${pid}`, { data });
      closeModal(); URL.revokeObjectURL(url);
      if (j.job) trackJob(j.job);
      await load();
      toast(`${pid}: fixed art in (${j.size.join('×')})${j.cancelled ? `, ${j.cancelled} cancelled` : ''}`, 3500);
    } catch (err) { ok.disabled = false; toast(err.message, 5000); }
  };
}

// ── requests to Instinct ──────────────────────────────────────────────────
// ── reject: a reason for Claude to turn into a script fix and a new request ──
function isRejected(e) { return e.status.state === 'rejected' && !e.review && e.request?.state !== 'requested'; }

function askReject() {
  const pid = S.cur, e = panelEntry(pid);
  if (!e) return;
  const ta = h('textarea', { rows: 4, placeholder: 'What is wrong? e.g. the knight is too big, it should fit in her palm; Gage should be on her right; too dark' });
  if (e.status.state === 'rejected') ta.value = e.status.note || '';
  const go = async next => {
    const note = ta.value.trim();
    if (!note) { toast('Say what is wrong, so it can be fixed', 3000); ta.focus(); return; }
    closeModal();
    await setStatus('rejected', note);
    toast(`${pid} rejected`, 1500);
    if (next) { const ids = S.data.panels.map(x => x.panel.id), i = ids.indexOf(pid);
      const n = S.data.panels.slice(i + 1).find(x => x.review) || S.data.panels.find(x => x.review);
      if (n) openPanel(n.panel.id); }
  };
  ta.onkeydown = ev => { if (ev.key === 'Enter' && (ev.ctrlKey || ev.metaKey)) { ev.preventDefault(); go(true); } };
  openModal(h('h2', {}, `Reject panel ${pid}`),
    h('p', { class: 'muted' }, 'Nothing is sent yet. Claude reads the rejections, fixes the script or the sheets, and sends a new request.'),
    ta,
    h('div', { class: 'btns' }, h('button', { onclick: closeModal }, 'Cancel'),
      h('button', { onclick: () => go(false) }, 'Reject'),
      h('button', { class: 'primary', onclick: () => go(true), title: 'Ctrl+Enter' }, 'Reject and next')));
  setTimeout(() => ta.focus(), 0);
}

function askRedo(kind, target, entry) {
  const made = entry.instinct;
  const ta = h('textarea', { rows: 4, placeholder: made ? 'e.g. her dress needs short puffed sleeves; the platform must be above head height' : 'optional: anything to be sure of' });
  const unsaved = kind === 'panel' && isDirty();
  const keep = h('input', { type: 'checkbox' });
  const keepRow = made && kind === 'panel' ? h('label', { class: 'check', style: 'display:block;margin:6px 0' }, keep,
    ' Start from the previous attempt',
    h('div', { class: 'muted', style: 'font-size:12px;margin-left:22px' },
      'Only for a small fix (a colour, a missing prop). Instinct copies the old picture closely, mistakes included. Leave it off to redraw from scratch with your note.')) : null;
  openModal(
    h('h2', {}, `${made ? 'Redraw' : 'Request'} ${kind === 'panel' ? `panel ${target}` : target.split('/').pop()}`),
    h('p', { class: 'muted' }, made && kind === 'panel'
      ? 'Instinct redraws from the prompt and reference sheets, with your note as an instruction.'
      : made ? 'Instinct gets its previous attempt attached, plus what to change.'
      : kind === 'panel' ? 'Instinct gets the prompt and the reference sheets it drew.' : 'Instinct draws this sheet from its own original chapter art.'),
    unsaved ? h('p', { class: 'notes' }, 'This panel has unsaved changes: they will be saved first so the prompt includes them.') : null,
    ta, keepRow,
    h('div', { class: 'btns' }, h('button', { onclick: closeModal }, 'Cancel'),
      h('button', { class: 'primary', onclick: async () => {
        closeModal();
        try {
          await flushSave();
          const job = await api('/api/request', { part: S.part, kind, target, change: ta.value, keep_prev: keep.checked });
          if (kind === 'panel') await api(`/api/status/${S.part}/${S.cur}`, { state: 'redo', note: ta.value });
          trackJob(job);
        } catch (e) { toast(e.message, 5000); }
      } }, 'Send to Drive')));
  setTimeout(() => ta.focus(), 0);
}

function trackJob(job) {
  S.jobsSeen.set(job.id, job.state);
  toast(`${job.title}: queued`);
  pollJobs();
}

async function pollJobs() {
  const jobs = await api('/api/jobs').catch(() => null);
  if (!jobs) return;
  const active = jobs.filter(j => j.state === 'queued' || j.state === 'running');
  $('#jobs-badge').textContent = active.length ? `⟳ ${active[0].title}${active.length > 1 ? ` (+${active.length - 1})` : ''}` : '';
  let changed = false;
  for (const j of jobs) {
    const was = S.jobsSeen.get(j.id);
    if (was !== j.state && (j.state === 'done' || j.state === 'failed')) {
      changed = true;
      if (j.state === 'failed') toast(`${j.title} failed. See the Instinct tab.`, 6000);
      else if (j.message) { $('#msg').value = j.message; showMessage(j); }
      else toast(`${j.title}: done`, 3000);
    }
    S.jobsSeen.set(j.id, j.state);
  }
  drawJobs(jobs);
  if (changed) await load();
}

function showMessage(job) {
  const ta = h('textarea', { rows: 5, readonly: true }, job.message);
  openModal(h('h2', {}, 'Sent to Drive'), h('p', { class: 'muted' }, 'Paste this to Instinct on WhatsApp:'), ta,
    h('div', { class: 'btns' }, h('button', { class: 'primary', onclick: () => { navigator.clipboard.writeText(job.message); toast('Copied'); closeModal(); } }, 'Copy & close'),
      h('button', { onclick: closeModal }, 'Close')));
}

function drawJobs(jobs) {
  $('#job-list').replaceChildren(...(jobs.length ? [...jobs].reverse().map(j => h('details', { class: 'job' },
    h('summary', {}, `${j.title} `, h('span', { class: `tag ${j.state === 'done' ? 'ok' : j.state === 'failed' ? 'bad' : 'wait'}` }, j.state)),
    h('pre', {}, j.log || '…'))) : [h('div', { class: 'muted' }, 'Nothing run yet this session.')]));
}

function drawRequests() {
  $('#msg').value = S.data.message || 'Nothing waiting for Instinct.';
  $('#req-table tbody').replaceChildren(...[...S.data.requests].reverse().map(q => h('tr', {},
    h('td', {}, q.id), h('td', {}, q.kind), h('td', {}, q.key),
    h('td', {}, h('span', { class: `tag ${q.state === 'received' ? 'ok' : q.state === 'failed' ? 'bad' : 'wait'}` }, q.state),
      q.reason ? h('div', { class: 'hint' }, q.reason) : null))));
  drawJobs(S.data.jobs);
}

// ── sheets ────────────────────────────────────────────────────────────────
function drawSheets() {
  const groups = { Characters: [], Places: [], Objects: [] };
  const box = $('#sheet-unapproved');
  if (!box.dataset.wired) {
    box.dataset.wired = 1;
    try { box.checked = localStorage.getItem('sheetsUnapproved') === '1'; } catch {}
    box.onchange = () => { try { localStorage.setItem('sheetsUnapproved', box.checked ? '1' : '0'); } catch {} drawSheets(); };
  }
  const search = $('#sheet-search');
  if (!search.dataset.wired) {
    search.dataset.wired = 1;
    search.oninput = () => drawSheets();
    search.onkeydown = e => { if (e.key === 'Escape') { search.value = ''; drawSheets(); search.blur(); } };
    // '/' jumps to the filter while the Sheets tab is open (not while typing in another field)
    document.addEventListener('keydown', e => {
      if (e.key !== '/' || e.ctrlKey || e.metaKey || e.altKey) return;
      if ($('#tab-sheets').offsetParent === null) return;   // Sheets tab hidden
      if (/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName) || document.activeElement?.isContentEditable) return;
      e.preventDefault(); search.focus(); search.select();
    });
  }
  // every word must match somewhere: key, "v3", request id/state, first panel, or the look description
  const words = search.value.toLowerCase().split(/\s+/).filter(Boolean);
  const hay = s => [s.key, s.key.replace(/^(loc|prop):/, ''), `v${s.version}`, s.request?.id, s.request?.state,
    s.first_needed, s.approved && s.instinct ? 'approved' : 'unapproved', lookText(s.look)].join(' ').toLowerCase().replace(/_/g, ' ') + ' ' + s.key.toLowerCase();
  const match = s => words.every(w => hay(s).includes(w.replace(/_/g, ' ')) || hay(s).includes(w));
  const open = S.data.sheets.filter(s => !(s.approved && s.instinct));
  const shown = (box.checked ? open : S.data.sheets).filter(match);
  $('#sheet-count').textContent = words.length
    ? `(${shown.length} match${shown.length === 1 ? '' : 'es'}; ${open.length} of ${S.data.sheets.length} not approved)`
    : `(${open.length} of ${S.data.sheets.length})`;
  if (box.checked && !open.length) { $('#sheet-grid').replaceChildren(h('p', { class: 'hint' }, 'Every sheet is approved.')); return; }
  if (!shown.length) { $('#sheet-grid').replaceChildren(h('p', { class: 'hint' }, `No sheet matches "${search.value}".`)); return; }
  for (const s of shown) groups[s.key.startsWith('loc:') ? 'Places' : s.key.startsWith('prop:') ? 'Objects' : 'Characters'].push(s);
  $('#sheet-grid').replaceChildren(...Object.entries(groups).filter(([, v]) => v.length).map(([name, list]) =>
    h('div', { class: 'sheet-group' }, h('h2', {}, name), h('div', { class: 'sheet-row' }, list.map(sheetCard)))));
}

function lookText(look) {
  if (!look) return '';
  const flat = o => typeof o === 'object' ? Object.values(o).map(flat).join('; ') : String(o);
  return flat(look);
}

function sheetCard(s) {
  const req = s.request;
  const waiting = req && req.state === 'requested';
  const done = s.approved && (s.instinct || s.pasted);
  const drop = {
    ondragover: ev => { ev.preventDefault(); ev.currentTarget.classList.add('over'); },
    ondragleave: ev => ev.currentTarget.classList.remove('over'),
    ondrop: ev => { ev.preventDefault(); ev.currentTarget.classList.remove('over');
      const f = [...ev.dataTransfer.files].find(f => f.type.startsWith('image/')); if (f) pasteSheet(s, f); } };
  return h('div', { class: `sheet${done ? ' approved' : ''}${S.sheetCur === s.image ? ' cur' : ''}`,
      'data-image': s.image, onclick: ev => { if (ev.target.tagName !== 'BUTTON') markSheetCur(s.image); } },
    h('div', { class: 'pic art-drop', title: 'Drop a fixed sheet here, or click the card and press Ctrl+V', ...drop },
      s.url ? h('img', { src: s.url, loading: 'lazy', onclick: () => lightbox(s.url), alt: '' }) : h('div', { class: 'none' }, 'not drawn yet: drop or paste one here')),
    h('div', { class: 'body' },
      h('div', { class: 'title' }, `${s.key} v${s.version}`),
      h('div', {},
        s.instinct ? h('span', { class: 'tag inst' }, 'Instinct') : s.pasted ? h('span', { class: 'tag inst' }, 'pasted') : h('span', { class: 'tag' }, s.url ? 'local draft' : 'missing'),
        done ? h('span', { class: 'tag ok' }, 'approved') : null,
        req ? h('span', { class: `tag ${waiting ? 'wait' : req.state === 'failed' ? 'bad' : ''}` }, `${req.id} ${waiting ? 'waiting' : req.state}`) : null),
      h('div', { class: 'hint' }, `first needed ${s.first_needed}`),
      h('div', { class: 'desc', title: lookText(s.look) }, lookText(s.look)),
      req?.reason ? h('div', { class: 'notes' }, h('div', { class: 'err' }, req.reason)) : null,
      s.rejected ? h('div', { class: 'notes' }, h('div', { class: 'err' }, `Rejected: ${s.rejected.note}`)) : null,
      h('div', { class: 'btns' },
        s.instinct || s.pasted ? h('button', { onclick: () => approveSheet(s, !s.approved) }, s.approved ? 'Unapprove' : '✓ Approve') : null,
        s.url && (s.instinct || s.pasted) ? h('button', { class: 'reject', onclick: () => rejectSheet(s) }, s.rejected ? '✗ Edit reason…' : '✗ Reject…')
          : h('button', { onclick: () => askRedo('sheet', s.image, s), disabled: waiting }, waiting ? 'Requested' : 'Request…'),
        h('button', { onclick: () => { markSheetCur(s.image); pasteFromClipboard(); }, title: 'Or click the card and press Ctrl+V, or drop a file on the picture' }, 'Paste fixed sheet'))));
}

function markSheetCur(image) {
  S.sheetCur = image;
  document.querySelectorAll('.sheet.cur').forEach(el => el.classList.remove('cur'));
  [...document.querySelectorAll('.sheet')].find(el => el.dataset.image === image)?.classList.add('cur');
}

async function pasteSheet(s, blob) {
  const url = URL.createObjectURL(blob);
  const ok = h('button', { class: 'approve' }, `✓ Use as ${s.key} v${s.version}`);
  openModal(h('h3', {}, `Replace the sheet ${s.key} v${s.version}?`),
    h('div', { class: 'pair' },
      h('div', {}, h('img', { src: url, alt: '' }), h('div', { class: 'cap' }, 'pasted')),
      s.url ? h('div', {}, h('img', { src: s.url, alt: '' }), h('div', { class: 'cap' }, 'current')) : null),
    h('div', { class: 'hint' }, "It's saved as drawn, with no crop. The current file is kept in replaced/, any request still waiting for this sheet is cancelled, and the sheet is marked approved."),
    h('div', { class: 'btns' }, ok, h('button', { onclick: () => { closeModal(); URL.revokeObjectURL(url); } }, 'Cancel')));
  ok.onclick = async () => {
    ok.disabled = true;
    try {
      const data = await new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(r.result); r.onerror = rej; r.readAsDataURL(blob); });
      const j = await api('/api/sheet-image', { image: s.image, data, part: S.part });
      closeModal(); URL.revokeObjectURL(url);
      if (j.job) trackJob(j.job);
      await load();
      toast(`${s.key} v${s.version}: fixed sheet in (${j.size.join('×')})${j.cancelled ? `, ${j.cancelled} cancelled` : ''}`, 3500);
    } catch (err) { ok.disabled = false; toast(err.message, 5000); }
  };
}

function rejectSheet(s) {
  const ta = h('textarea', { rows: 4, placeholder: 'What is wrong? e.g. the cup has a lid, it must be open; the tent is mirrored' });
  ta.value = s.rejected?.note || '';
  const go = async () => {
    const note = ta.value.trim();
    if (!note) { toast('Say what is wrong, so it can be fixed', 3000); return; }
    closeModal();
    try { await api('/api/sheet/reject', { image: s.image, note }); await load(); toast(`${s.key} v${s.version} rejected`, 1500); }
    catch (e) { toast(e.message, 5000); }
  };
  ta.onkeydown = ev => { if (ev.key === 'Enter' && (ev.ctrlKey || ev.metaKey)) { ev.preventDefault(); go(); } };
  openModal(h('h2', {}, `Reject sheet ${s.key} v${s.version}`),
    h('p', { class: 'muted' }, 'The sheet is unapproved, so no panel prompt uses it. Claude reads the reason, fixes the description and sends a new request.'),
    ta, h('div', { class: 'btns' }, h('button', { onclick: closeModal }, 'Cancel'), h('button', { class: 'primary', onclick: go }, 'Reject')));
  setTimeout(() => ta.focus(), 0);
}

async function approveSheet(s, approved) {
  try { await api('/api/sheet/approve', { image: s.image, approved }); s.approved = approved; drawSheets(); }
  catch (e) { toast(e.message, 5000); }
}

// ── preview ───────────────────────────────────────────────────────────────
async function renderPart() {
  const btn = $('#pv-render');
  btn.disabled = true; btn.textContent = 'Rendering…';
  try {
    await flushSave();
    const r = await api(`/api/render/${S.part}`, { pdf: $('#pv-pdf').checked, png: $('#pv-png').checked, title: $('#pv-title').value, credit: $('#pv-credit').value });
    $('#phone-scroll').replaceChildren(...r.slices.map(u => h('img', { src: u, alt: '' })));
    $('#pv-notes').replaceChildren(...r.notes.map(n => h('div', {}, n)));
    const a = $('#pv-pdf-link');
    a.hidden = !r.pdf; if (r.pdf) a.href = r.pdf;
    const p = $('#pv-png-link');
    p.hidden = !r.png; if (r.png) p.href = r.png;
    $('#pv-path').textContent = [r.pdf_path, r.png_path].filter(Boolean).join('  ·  ');
  } catch (e) { toast(e.message, 6000); }
  btn.disabled = false; btn.textContent = 'Render part';
}

// ── overlays ──────────────────────────────────────────────────────────────
function openModal(...kids) { $('#modal .modal-box').replaceChildren(...kids.filter(Boolean)); $('#modal').hidden = false; }
function closeModal() { $('#modal').hidden = true; }
function lightbox(src) { $('#lightbox img').src = src; $('#lightbox').hidden = false; }
let toastTimer;
function toast(msg, ms = 2200) {
  const t = $('#toast'); t.textContent = msg; t.hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => t.hidden = true, ms);
}

boot().catch(e => { document.body.prepend(h('div', { class: 'notes' }, h('div', { class: 'err' }, `Couldn't start: ${e.message}`))); });
