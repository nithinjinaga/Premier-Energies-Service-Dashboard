// "Ask the data" panel: checks the returned SQL, runs it on a private copy of the data, shows text answers.

// Blank out quoted text so words inside values never look like SQL.
function askBare(sql) {
  return sql.replace(/'(?:[^']|'')*'/g, "''").replace(/"([^"]*)"/g, (_, n) => (/^\w+$/.test(n) ? n : 'x'));
}

// Returns null when the SQL is fine, or a short instruction that is sent back on the retry.
function checkSql(sql) {
  const raw = String(sql || '').trim().replace(/;\s*$/, '');
  const s = askBare(raw);
  if (!/^(select|with)\b/i.test(s)) return 'Write one SELECT statement';
  if (/;|--|\/\*|`|\[/.test(s)) return 'One statement only, no comments, backticks or brackets';
  if (/\b(recursive|join|pragma|attach)\b/i.test(s) || /\bfrom\s+\w+(\s+(as\s+)?\w+)?\s*,/i.test(s))
    return 'Use one table or view, no joins';
  if (/\bcount\s*\((?!\s*distinct\b)/i.test(s) && !/\bgroup\s+by\s+serial\b/i.test(s))
    return 'Use SUM(weight) to count modules, not COUNT';
  if (/\bmonth\s+(not\s+)?like\b/i.test(s) || /\bmonth\s*(=|!=|<>|[<>]=?|(not\s+)?in)\s*\(\s*select\b/i.test(s) ||
      /\bsubstr\w*\s*\(\s*month[^)]*\)\s*(=|!=|<|>|in\b|like\b|between\b)/i.test(s) ||
      /\bmonth\s*(=|!=|<>|[<>]=?|(not\s+)?between|(not\s+)?in\s*\()\s*'(?!\d{4}-\d{2}')/i.test(raw))
    return "Filter month with full 'YYYY-MM' codes only";
  return null;
}

// Describes what was counted. Read from the SQL that ran, so it cannot disagree with the number.
function askCaption(sql, mlabel) {
  const s = askBare(sql);
  const defects = /\bfrom\s+defects\b/i.test(s), modules = /\bfrom\s+complaints\b/i.test(s);
  let what = 'Counts ' + (defects && modules ? 'defects and modules' : defects ? 'defects' : 'modules');
  if (/\bcount\s*\(\s*distinct\s+complaint_no\b/i.test(s)) what = 'Counts complaint numbers';
  if (/\bsettle_days\s*\*|\bavg\s*\(\s*settle_days\b/i.test(s)) what = 'Settlement time in days';

  const months = [...new Set(sql.match(/'\d{4}-\d{2}'/g) || [])].map(m => m.slice(1, -1)).sort().map(m => mlabel[m] || m);
  const op = re => new RegExp('\\bmonth\\s*' + re, 'i').test(s);
  let period = '';
  if (months.length) {
    const lo = op('>'), hi = op('<(?!>)');
    if (op('(!=|<>|not\\b)')) period = 'Excluding ' + months.join(', ');
    else if (op('between\\b') || (lo && hi)) period = months[0] + ' to ' + months.at(-1);
    else if (lo) period = (op('>=') ? 'From ' : 'After ') + months[0];
    else if (hi) period = (op('<=') ? 'Up to ' : 'Before ') + months[0];
    else period = months.join(', ');
  }
  const where = (s.match(/\bwhere\b[\s\S]*?(?=\bgroup\s+by\b|\border\s+by\b|\blimit\b|$)/gi) || []).join(' ')
    .replace(/\b\w+\s*(!=|<>)\s*''/g, '');
  const dates = [['received_date', 'received date'], ['settle_date', 'settlement date'], ['make_(year|month)', 'manufacturing date']]
    .filter(([c]) => new RegExp('\\b' + c + '\\b', 'i').test(where)).map(d => d[1]);
  const filter = dates.length ? 'Filtered by ' + dates.join(' and ') : '';
  return [what, period || (filter ? '' : 'All months'), filter].filter(Boolean).join(' · ');
}

const ASK_MAX = 50;
function renderRows(rows, h, mlabel = {}) {
  rows = rows.filter(r => Object.values(r).some(v => v !== null && v !== ''));
  if (!rows.length) return '<p class="ask-msg">No matching records.</p>';
  const cols = Object.keys(rows[0]);
  const label = c => h(c.replace(/_/g, ' '));
  const val = (c, v) => {
    if (v === null || v === '') return '–';
    if (typeof v !== 'number') return h(mlabel[v] || v);
    return (/year/i.test(c) ? String(v) : v.toLocaleString()) + (/percent|pct|rate|share/i.test(c) ? '%' : '');
  };
  if (rows.length === 1 && cols.length === 1)
    return `<p class="ask-big">${val(cols[0], rows[0][cols[0]])}</p><p class="ask-lbl">${label(cols[0])}</p>`;
  if (rows.length === 1)
    return '<dl class="ask-pairs">' + cols.map(c => `<div><dt>${label(c)}</dt><dd>${val(c, rows[0][c])}</dd></div>`).join('') + '</dl>';
  const items = rows.slice(0, ASK_MAX).map(r => '<li><span>' + val(cols[0], r[cols[0]]) + '</span>' +
    cols.slice(1).map(c => `<b>${cols.length > 2 ? `<small>${label(c)}</small> ` : ''}${val(c, r[c])}</b>`).join('') + '</li>').join('');
  return `<ol class="ask-list">${items}</ol>` + (rows.length > ASK_MAX ? `<p class="ask-lbl">Showing the first ${ASK_MAX}.</p>` : '');
}

// One question at a time. Loads the data first, so a bad connection never uses up a request.
function createAsker({ post, loadDb, runSql }) {
  let db = null, running = false;
  const load = () => (db = db || Promise.resolve().then(loadDb).catch(e => { db = null; throw e; }));
  async function answer(question) {
    let data;
    try { data = await load(); } catch (e) { return { error: 'load_failed' }; }
    let retry;
    for (let i = 0; i < 2; i++) {
      const r = await post(retry ? { question, retry } : { question });
      if (r.error || !r.sql) return { error: r.error || 'cannot_answer' };
      let problem = checkSql(r.sql);
      if (!problem) {
        try { return { rows: runSql(data, r.sql), sql: r.sql }; } catch (e) { problem = e.message; }
      }
      retry = { sql: r.sql, error: problem };
    }
    return { error: 'cannot_answer' };
  }
  const ask = async question => {
    if (running) return null;
    running = true;
    try { return await answer(question); } finally { running = false; }
  };
  ask.preload = () => load().catch(() => {}); // a failure is reported when a question is asked
  return ask;
}

const ASK_MSG = {
  cannot_answer: "I can't answer that reliably. Try rewording it.",
  busy: 'Busy right now. Try again in a minute.',
  daily_limit: "Today's question limit is reached. Try again tomorrow.",
  timeout: 'That took too long. Please try again.',
  load_failed: "Couldn't load the data. Check your connection and ask again.",
};

function initAsk({ SQL, defectCond, mlabel, h }) {
  const panel = document.getElementById('ask-panel'), out = document.getElementById('ask-out');
  const form = document.getElementById('ask-form'), input = document.getElementById('ask-in'), send = document.getElementById('ask-send');
  const orbs = [...document.querySelectorAll('.ask-orb')];
  let opener = orbs[0];

  const ask = createAsker({
    async loadDb() {
      const r = await fetch('full.db.gz');
      if (!r.ok) throw new Error('HTTP ' + r.status);
      let buf = new Uint8Array(await r.arrayBuffer());
      if (buf[0] === 0x1f && buf[1] === 0x8b) // still gzipped (some hosts unpack it for us)
        buf = new Uint8Array(await new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
      const db = new SQL.Database(buf);
      db.run('CREATE VIEW defects AS SELECT * FROM complaints WHERE ' + defectCond);
      db.run('PRAGMA query_only=ON');
      if (db.exec('PRAGMA query_only')[0].values[0][0] !== 1) throw new Error('read-only mode unavailable');
      return db;
    },
    async post(body) {
      try {
        const r = await fetch('/api/chat', { method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body), signal: AbortSignal.timeout(55000) });
        return await r.json();
      } catch (e) { return { error: e.name === 'TimeoutError' ? 'timeout' : 'network' }; }
    },
    // ponytail: runs on the page's own thread; move to a web worker with a timeout if a slow query ever freezes the tab
    runSql(db, sql) {
      const stmt = db.prepare(sql), rows = [];
      try { while (rows.length <= ASK_MAX && stmt.step()) rows.push(stmt.getAsObject()); } finally { stmt.free(); }
      return rows;
    },
  });

  let waiting = false;
  const syncSend = () => { send.disabled = waiting || !input.value.trim(); };
  input.oninput = syncSend;

  // Newest question at the top of the view, so a long answer is read from its start.
  function showLatest() {
    const turn = out.querySelector('.ask-turn:last-child');
    if (turn) out.scrollTop = turn.offsetTop - 12;
  }
  function toggle(open) {
    panel.hidden = !open;
    orbs.forEach(o => o.setAttribute('aria-expanded', open));
    if (open) { ask.preload(); showLatest(); input.focus(); } else opener.focus();
  }
  orbs.forEach(o => { o.onclick = () => { opener = o; toggle(panel.hidden); }; });
  document.getElementById('ask-close').onclick = () => toggle(false);
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && !panel.hidden) toggle(false); });

  function setWaiting(on) {
    waiting = on;
    syncSend();
    orbs.forEach(o => {
      o.classList.toggle('busy', on);
      // changes speed without the jump a new animation-duration would cause
      o.getAnimations({ subtree: true }).forEach(a => { if (/^ask-flow/.test(a.animationName)) a.updatePlaybackRate(on ? 4 : 1); });
    });
  }

  async function submit(question) {
    question = question.trim();
    if (!question || waiting) return;
    document.getElementById('ask-empty')?.remove();
    const turn = document.createElement('div');
    turn.className = 'ask-turn';
    turn.innerHTML = `<p class="ask-q">${h(question)}</p><div class="ask-a"><div class="ask-dots"><span class="ask-sr">Checking the data…</span><i></i><i></i><i></i></div></div>`;
    out.append(turn);
    if (out.children.length > 20) out.firstElementChild.remove();
    setWaiting(true);
    showLatest();
    let r;
    try { r = await ask(question); } catch (e) { r = { error: 'unknown' }; }
    const answer = turn.querySelector('.ask-a');
    if (r && r.sql) {
      console.debug('ask:', r.sql);
      answer.innerHTML = renderRows(r.rows, h, mlabel) + `<p class="ask-cap">${h(askCaption(r.sql, mlabel))}</p>`;
    } else {
      answer.innerHTML = `<p class="ask-msg">${h(ASK_MSG[r && r.error] || 'Something went wrong. Please try again.')}</p>`;
    }
    showLatest();
    setWaiting(false);
  }
  form.onsubmit = e => { e.preventDefault(); if (waiting) return; const q = input.value; input.value = ''; submit(q); syncSend(); input.focus(); };
  out.onclick = e => { const b = e.target.closest('.ask-ex'); if (b) { submit(b.textContent); input.focus(); } };
}

if (typeof module !== 'undefined') module.exports = { checkSql, askCaption, renderRows, createAsker };
