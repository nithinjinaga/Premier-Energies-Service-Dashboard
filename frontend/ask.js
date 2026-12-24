// "Ask the data" panel: checks the returned SQL, runs it on a private copy of the data, shows text answers.

// Blank out quoted text so words inside values never look like SQL.
function askBare(sql) {
  return sql.replace(/'(?:[^']|'')*'/g, "''").replace(/"([^"]*)"/g, (_, n) => (/^\w+$/.test(n) ? n : 'x'));
}

// The only words a query may use for its own names and labels: anything else could be text smuggled onto the page.
// Includes every word in api/_values.json; add new ones here when a test says so.
const ASK_WORDS = new Set(`any completed financial a abhishek above action aesthetic affected after age air all and andhra apr april at aug august average avg backsheet before below bengal between
  bihar blank both box breakage bucket burn busbar by c case cases categories category cell change channel chhattisgarh chip claim claims client closed
  closing closure cold collection complaint complaints connection connectors contamination count counts crack credit current customer customers cutting
  damage damaged date dates day days dec december decrease defect defective defects degradation delhi diff difference disaster discoloration distinct
  down during each earliest el entrapment evaluation evidence external failure feb february first foreign found frame from fy g2b g2g g2t g2tb gap glass
  goa group gujarat handled haryana healthy highest hotspot i improper in increase inspection installation investigation ipp issue item items jammu jan
  january jb jul july jun junction june karnataka kashmir kerala lamination last latest lead least less lightning location locations longest lowest made
  madhya maharashtra maintenance make manufactured manufacturer manufacturing mar march max maximum may mc4 mean median melt min minimum module modules
  month monthly months more most n na nadu name natural new no non none not note nov november now number numbers oct october oem of ok old only open
  opened or other others out over overall oxidation pack panel panels particle pct pegpl peipl pel pending peppl per percent percentage physical piece
  pixon place places plant plants pradesh prev previous prime problem problems project projects pump punjab qty quantity quarter quarters rajasthan
  range rank rate ratio raw reason received records refund refunded rejected repair repaired repeat repeated repeats replaced replacement replacements
  reported resolution resolutions resolved rest ribbon rma sales scratches sep sept september serial serials serviced settle settled settlement share
  shortest since site sites snail solar soldering solex spot start state states status string subcategories subcategory sum tab tamil tat telangana than
  time times to top total totals town trail transit transparent trend turnaround type types under unique units unknown up upto utility uttar uttarakhand
  value vs warranty watt wattage watts week weeks weight west wip wire with within without wp wrong year yearly years`.split(/\s+/));
const ASK_COLS = new Set(`month serial complaint_by customer_type project state status plant category subcategory settle_days weight is_aggregate
  complaint_no resolution module_type evaluation_raw reported_problem action wp make_year make_month location received_date settle_date`.split(/\s+/));
const ASK_SQL = new Set(`select with as from where group by having order asc desc limit offset and or not in is null like glob between case when then else
  end distinct union all except intersect exists collate nocase escape cast integer int real float text over partition nulls first last filter true false`.split(/\s+/));
const ASK_FN = new Set(`sum total avg min max count group_concat round abs cast coalesce ifnull nullif iif length instr lower upper trim substr substring
  strftime date julianday rank dense_rank row_number lag lead`.split(/\s+/));

const askWords = t => t.toLowerCase().match(/[a-z0-9]+/g) || [];
const askKnown = w => ASK_WORDS.has(w) || /^(p|q|h|fy)?\d{1,4}(w|wp)?$/.test(w);
const askPlain = t => t.length <= 40 && /^[\w &/.,+%<>=():-]*$/.test(t) && askWords(t).length <= 6 && askWords(t).every(askKnown);

// Splits SQL into { op } for bare words and symbols, { str }, { name } for "quoted" names, { num }. Null if anything else is in it.
function askTokens(sql) {
  const re = /\s*(?:'((?:[^']|'')*)'|"([^"]*)"|([a-z_]\w*|\|\||[<>!=]=|<>|[-(),.*/+%<>=])|(\d{1,6}(?:\.\d{0,4})?)(?![\w.]))/iy, out = [];
  while (re.lastIndex < sql.length) {
    const m = re.exec(sql);
    if (!m) return null;
    out.push({ str: m[1], name: m[2], op: m[3] && m[3].toLowerCase(), num: m[4] });
  }
  return out;
}

// Assumes the writer of the SQL is hostile: every word, label and output column must be recognisably about this data.
function askGuard(sql) {
  const LABELS = "Use only plain words such as modules, closed or percent for names and labels. Label a customer or place with CASE WHEN complaint_by LIKE '%X%' THEN 'X' END";
  const t = askTokens(sql);
  if (!t) return 'Use plain SQLite only';
  if (t.filter(x => x.num).length > 25) return 'Use fewer numbers';
  const op = i => t[i] && t[i].op;
  const word = x => x.name !== undefined || (/^\w/.test(x.op || '') && !ASK_SQL.has(x.op)); // a column, alias or function
  const unknown = new Set(), stack = [{}]; // one entry per open bracket: the SELECT it belongs to, and whether it is an IN (...) list

  for (let i = 0; i < t.length; i++) {
    const { op: o, str, name } = t[i], top = stack.at(-1);
    if (o === '(') stack.push({ sel: top.sel, list: op(i - 1) === 'in' });
    else if (o === ')') { if (stack.length > 1) stack.pop(); }
    else if (o === 'select') {
      top.list = false;
      const problem = askSelect(i, top);
      if (problem) return problem;
    } else if (str !== undefined) {
      let p = i - 1;
      while (op(p) === '(' && /^(lower|upper)$/.test(op(p - 1))) p -= 2;
      if (/^([<>=]=?|!=|<>|like|glob|between|and)$/.test(op(p)) || top.list) { // compared with, so never shown
        const words = askWords(str);
        if (str.length > 60 || !/^[\w %&.,/()+:'-]*$/.test(str) || words.some(w => w.length > 20)) return 'Filter with short plain values only';
        words.filter(w => !askKnown(w)).forEach(w => unknown.add(w));
        if (unknown.size > 10) return 'Filter on fewer values';
      } else if (!askPlain(str) && !/^(%[YmdjW][-/ ]?)+$/.test(str) && !isMatchedText(i)) return LABELS;
    } else if (name !== undefined) { if (!askPlain(name)) return LABELS; }
    else if (word(t[i])) {
      if (op(i + 1) === '(' && !ASK_FN.has(o)) return 'Use only basic SQLite functions';
      if (/^(substr|substring|trim)$/.test(o) && op(i + 1) === '(') { // cutting up other text could spell anything
        const owner = op(i + 3) === '.' && op(i + 2), a = owner ? i + 4 : i + 2, from = top.sel + 1;
        if (o === 'trim' ? op(a + 1) !== ')' : op(a + 1) !== ',' || !/^(month|received_date|settle_date|make_year|make_month)$/.test(op(a)) ||
            !/^(complaints|defects)$/.test(op(from)) || (owner && ![op(from), op(from + 1) === 'as' ? op(from + 2) : op(from + 1)].includes(owner)))
          return 'Use trim on one column, and substr only on a date column directly from complaints or defects';
      }
      if (!ASK_COLS.has(o) && !(ASK_FN.has(o) && op(i + 1) === '(') && !/^[abcdmnpqrstwx]\d?$/.test(o) && !askPlain(o)) return LABELS;
    }
  }
  return null;

  // WHEN col LIKE '%X%' THEN 'X' only ever shows an X that is really in the data.
  function isMatchedText(i) {
    const before = t.slice(Math.max(0, i - 10), i).map(x => x.op || '~').join(' ');
    const m = before.match(/\bwhen (?:(?:lower|upper) \( )?(?:\w+ \. )?(\w+)(?: \))? (?:like|==?) ~ then$/);
    return m && ASK_COLS.has(m[1]) && /^[^%_]{3,}$/.test(t[i].str) && t[i - 2].str.replace(/^%|%$/g, '').toLowerCase() === t[i].str.toLowerCase();
  }

  // Every output column must use the data (or be a plain label next to one that does). Records where FROM is in entry.sel.
  function askSelect(start, entry) {
    const items = [[]];
    let d = 0, i = start + 1;
    entry.sel = NaN;
    for (; i < t.length; i++) {
      const o = op(i);
      if (o === '(') d++; else if (o === ')' && --d < 0) break;
      if (!d && /^(from|where|group|order|limit|union|except|intersect)$/.test(o)) break;
      if (!d && o === ',') items.push([]); else if (d || !/^(distinct|all)$/.test(o)) items.at(-1).push(t[i]);
    }
    if (op(i) === 'from') {
      entry.sel = i;
      for (d = 0; ++i < t.length;) {
        const o = op(i);
        if (o === '(') d++; else if (o === ')' && --d < 0) break;
        if (!d && /^(where|group|having|order|limit|union|except|intersect)$/.test(o)) break;
        if (!d && o === ',') return 'Use one table or view, no joins';
      }
    }
    const kinds = items.map(item => {
      const size = item.length, last = item.at(-1), prev = item.at(-2);
      if (prev && (last.str !== undefined || word(last)) && (!prev.op || /^(as|\)|end)$/.test(prev.op) || word(prev))) // drop the alias
        item = item.slice(0, prev.op === 'as' ? -2 : -1);
      if (item.length === 1 && item[0].str !== undefined) return 'label';
      if (item.length === size && item.some(x => x.str !== undefined && !askPlain(x.str))) return 'unnamed'; // its text would be the heading
      if (item.length === 1 && item[0].num === '1' && op(start - 2) === 'exists') return 'data';
      return item.some((x, n) => (word(x) && !(item[n + 1] && item[n + 1].op === '(')) ||
        (x.op === '*' && (!n || /^[.(]$/.test(item[n - 1].op)))) ? 'data' : '';
    });
    if (kinds.includes('unnamed')) return 'Name every result column with AS';
    return kinds.includes('') || !kinds.includes('data') ? 'Every result column must come from the complaints data' : null;
  }
}

// Returns null when the SQL is fine, or a short instruction that is sent back on the retry.
function checkSql(sql) {
  const raw = String(sql || '').trim().replace(/;\s*$/, '');
  if (raw.length > 1200 || /[^\x20-\x7e\t\r\n]/.test(raw)) return 'Write a shorter query in plain characters';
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
  if (/->|\bx''|(\b(complaints|defects)|'')\s+as\s*\(|\)\s*as\s*\(/i.test(s)) return 'Use plain SQLite only';
  if (!/\bfrom\s+(complaints|defects)\b/i.test(s)) return 'Read from complaints or defects';
  return askGuard(raw);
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

// Letters to change to turn a into b.
function askGap(a, b) {
  let row = [...Array(b.length + 1).keys()];
  for (let i = 1; i <= a.length; i++) {
    const next = [i];
    for (let j = 1; j <= b.length; j++) next[j] = Math.min(row[j] + 1, next[j - 1] + 1, row[j - 1] + (a[i - 1] !== b[j - 1]));
    row = next;
  }
  return row[b.length];
}
// A customer name that matches nobody is swapped for the closest real one: one letter wrong in every four at most.
function fixNames(sql, names = []) {
  const readAs = [], real = names.map(n => String(n || '').toLowerCase());
  const fixed = sql.replace(/(\bcomplaint_by\s+like\s+'%)([^'%_]{4,60})(%')/gi, (all, a, term, z) => {
    const t = term.toLowerCase().trim(), size = t.split(/\s+/).length;
    if (real.some(n => n.includes(t))) return all;
    let best = null, gap = Math.floor(t.length / 4) + 1;
    for (const words of real.map(n => n.split(/\s+/)))
      for (let i = 0; i + size <= words.length; i++) {
        const w = words.slice(i, i + size).join(' '), g = askGap(t, w);
        if (g < gap) { gap = g; best = w; }
      }
    if (!best) return all;
    readAs.push(best);
    return a + best.replace(/'/g, "''") + z;
  });
  return readAs.length && !checkSql(fixed) ? { sql: fixed, readAs: [...new Set(readAs)] } : { sql };
}

// One question at a time. Loads the data first, so a bad connection never uses up a request.
// quick answers common questions on the page; saved remembers the SQL of questions the AI has answered.
function createAsker({ post, loadDb, runSql, names, quick, saved }) {
  let db = null, running = false;
  const load = () => (db = db || Promise.resolve().then(loadDb).catch(e => { db = null; throw e; }));
  const some = rows => rows.some(r => Object.values(r).some(v => v !== null && v !== ''));
  function instant(data, question) {
    const old = saved?.get(question);
    for (const hit of [quick?.(question), old && { sql: old }]) {
      if (!hit || checkSql(hit.sql)) continue;
      try { return { rows: runSql(data, hit.sql), ...hit, instant: true }; } catch (e) { /* ask the AI */ }
    }
    if (old) saved.drop(question);
    return null;
  }
  async function answer(question, useAi) {
    let data;
    try { data = await load(); } catch (e) { return { error: 'load_failed' }; }
    const now = useAi ? null : instant(data, question);
    if (now) return now;
    let retry;
    for (let i = 0; i < 2; i++) {
      const r = await post(retry ? { question, retry } : { question });
      if (r.error || !r.sql) return { error: r.error || 'cannot_answer' };
      let problem = checkSql(r.sql);
      if (!problem) {
        try {
          const f = fixNames(r.sql, names), rows = runSql(data, f.sql);
          if (some(rows)) saved?.set(question, f.sql);
          return { rows, ...f };
        } catch (e) { problem = e.message; }
      }
      if (r.retried) break; // the server already used the second request
      retry = { sql: r.sql, error: problem };
    }
    return { error: 'cannot_answer' };
  }
  const ask = async (question, useAi) => {
    if (running) return null;
    running = true;
    try { return await answer(question, useAi); } finally { running = false; }
  };
  ask.preload = () => load().catch(() => {}); // a failure is reported when a question is asked
  return ask;
}

// Ready-made questions, grouped by topic. Each one must be answered by quick.js, so they never use up the AI (see quick.test.mjs).
const ASK_MORE = [
  'How many modules closed in May?', 'How many modules closed this month?', 'Overall closure rate?', 'Closure rate by plant', 'Closed modules by customer type', 'Closed modules in the last 6 months',
  'How many modules are still open?', 'Open modules by plant', 'Top 5 customers by open modules', 'Top 5 states with open modules', 'Open modules by month',
  'What is the average TAT?', 'Average TAT by plant', 'Average TAT by customer type', 'Average TAT this month',
  'Which plant has the most cold soldering?', 'Top 5 defects', 'Defects by plant', 'Top 5 states with defects', 'Top 5 customers by defects', 'Monthly defects trend', 'Defects by category', 'Which plant has the most glass breakage?', 'Which state has the most hotspots?',
  'How many modules were replaced?', 'Replaced modules by plant', 'How many modules were rejected?', 'Rejected modules by plant', 'How many complaint numbers this month?',
];
// The next few not asked yet, starting after the question just asked.
function askMore(question, asked, n = 4) {
  const at = ASK_MORE.indexOf(question) + 1;
  return [...ASK_MORE.slice(at), ...ASK_MORE.slice(0, at)].filter(q => !asked.has(q)).slice(0, n);
}

const ASK_MSG = {
  cannot_answer: "I can't answer that reliably. Try rewording it.",
  busy: 'Busy right now. Try again in a minute.',
  daily_limit: "Today's question limit is reached. Try again tomorrow.",
  timeout: 'That took too long. Please try again.',
  load_failed: "Couldn't load the data. Check your connection and ask again.",
};

// Saved in this browser only. New data starts a fresh list, because "this month" then means another month.
function askSaved(stamp) {
  const KEY = 'ask-saved', tidy = q => q.toLowerCase().replace(/[?!.\s]+/g, ' ').trim();
  const read = () => { try { const s = JSON.parse(localStorage.getItem(KEY)); return s.stamp === stamp && Array.isArray(s.list) ? s.list : []; } catch (e) { return []; } };
  const write = list => { try { localStorage.setItem(KEY, JSON.stringify({ stamp, list: list.slice(-100) })); } catch (e) { /* storage full or blocked */ } };
  const others = q => read().filter(x => x[0] !== tidy(q));
  return { get: q => read().find(x => x[0] === tidy(q))?.[1], set: (q, sql) => write([...others(q), [tidy(q), sql]]), drop: q => write(others(q)) };
}

function initAsk({ db, defectCond, mlabel, h, names, quick, stamp }) {
  const panel = document.getElementById('ask-panel'), out = document.getElementById('ask-out');
  const form = document.getElementById('ask-form'), input = document.getElementById('ask-in'), send = document.getElementById('ask-send');
  const orbs = [...document.querySelectorAll('.ask-orb')];
  let opener = orbs[0];

  const ask = createAsker({
    names, quick, saved: askSaved(stamp),
    async loadDb() { // the page's own copy of the data, locked to reading
      db.run('CREATE TEMP VIEW IF NOT EXISTS defects AS SELECT * FROM complaints WHERE ' + defectCond);
      db.run('PRAGMA query_only=ON');
      if (db.exec('PRAGMA query_only')[0].values[0][0] !== 1) throw new Error('read-only mode unavailable');
      return db;
    },
    async post(body) {
      try {
        const r = await fetch('/api/chat', { method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body), signal: AbortSignal.timeout(58000) });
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
  const asked = new Set();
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
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && !panel.hidden && !document.querySelector('dialog[open]')) toggle(false); });

  function setWaiting(on) {
    waiting = on;
    syncSend();
    orbs.forEach(o => o.classList.toggle('busy', on)); // orb.js speeds up on this
  }

  async function submit(question, useAi) {
    question = question.trim();
    if (!question || waiting) return;
    document.getElementById('ask-empty')?.remove();
    out.querySelector('.ask-more')?.remove();
    asked.add(question);
    const turn = document.createElement('div');
    turn.className = 'ask-turn';
    turn.innerHTML = `<p class="ask-q">${h(question)}</p><div class="ask-a"><div class="ask-dots"><span class="ask-sr">Checking the data…</span><i></i><i></i><i></i></div></div>`;
    out.append(turn);
    if (out.children.length > 20) out.firstElementChild.remove();
    setWaiting(true);
    showLatest();
    const slow = setTimeout(() => turn.querySelector('.ask-dots')?.insertAdjacentHTML('afterend', '<p class="ask-cap">Still working. This can take up to a minute.</p>'), 6000);
    let r;
    try { r = await ask(question, useAi); } catch (e) { r = { error: 'unknown' }; }
    clearTimeout(slow);
    const answer = turn.querySelector('.ask-a');
    if (r && r.sql) {
      console.debug('ask:', r.sql);
      answer.innerHTML = renderRows(r.rows, h, mlabel) + `<p class="ask-cap">${h((r.readAs ? `Read as “${r.readAs.join('”, “')}” · ` : '') + [askCaption(r.sql, mlabel), ...(r.said || [])].join(' · '))}</p>` + (r.instant ? `<button type="button" class="ask-redo" data-q="${h(question)}">Ask the AI instead</button>` : '');
    } else {
      answer.innerHTML = `<p class="ask-msg">${h(ASK_MSG[r && r.error] || 'Something went wrong. Please try again.')}</p>`;
    }
    const more = askMore(question, asked);
    if (more.length) turn.insertAdjacentHTML('beforeend', `<div class="ask-more"><p>More questions</p>${more.map(q => `<button type="button" class="ask-ex">${h(q)}</button>`).join('')}</div>`);
    showLatest();
    setWaiting(false);
  }
  form.onsubmit = e => { e.preventDefault(); if (waiting) return; const q = input.value; input.value = ''; submit(q); syncSend(); input.focus(); };
  out.onclick = e => { const again = e.target.closest('.ask-redo'); if (again) { submit(again.dataset.q, true); input.focus(); return; } const b = e.target.closest('.ask-ex'); if (b) { submit(b.textContent); if (matchMedia('(hover:hover)').matches) input.focus(); } };
}

if (typeof module !== 'undefined') module.exports = { checkSql, askCaption, renderRows, createAsker, ASK_MORE, askMore };
