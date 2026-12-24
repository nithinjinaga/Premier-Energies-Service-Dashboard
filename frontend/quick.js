// Answers common questions without the AI. It must recognise every word of the question;
// if anything is left over it returns null and the AI is asked instead.
const QUICK_MON = 'jan feb mar apr may jun jul aug sep oct nov dec'.split(' ');
const QUICK_FILL = new Set(('a an the is are was were be been do does did we have has had our us me i you can could would please tell give show see know want what whats how ' +
  'many much number count total overall sum in of for from on to by with at per so far now currently right still ever all time there any get got raised raise ' +
  'modules module panels panel cases case complaints complaint claims records').split(' '));
// Words in many customer names; on their own they do not name a customer.
const QUICK_COMMON = new Set(('solar energy power india indian limited ltd pvt private llp projects project infra infrastructure green renewable renewables systems system electrical electricals engineering engineers ' +
  'enterprises enterprise industries industry company corporation group services service solutions solution technologies technology international national global new first one best sun electric division div sub circle').split(' '));
const QUICK_DIM = [
  ['customer_type', 'customer types?|segments?'], ['subcategory', 'sub ?categor(?:y|ies)|(?:defect|problem|issue) types?|types? of (?:defects?|problems?|issues?)'], ['category', '(?:defect )?categor(?:y|ies)'],
  ['resolution', 'resolutions?(?: types?)?'], ['plant', '(?:manufacturing )?plants?'], ['state', 'states?'], ['complaint_by', 'customers?|clients?'], ['month', 'months?'],
];
const QUICK_ALIAS = {
  subcategory: { 'cold soldering': 'JB Cold Soldering', 'cold solder': 'JB Cold Soldering', 'hot spot': 'Hotspot', 'hot spots': 'Hotspot', hotspots: 'Hotspot', 'snail trails': 'Snail Trail', 'cell cracks': 'Cell Crack', 'broken glass': 'Glass Breakage' },
  category: { 'junction box': 'Junction Box Defects', 'ribbon soldering': 'Ribbon Soldering Issue', 'transit damages': 'Transit Damage' },
  resolution: { replaced: 'Replacement', replacements: 'Replacement', repaired: 'Repair', repairs: 'Repair', refunded: 'Refund', refunds: 'Refund', 'credit notes': 'Credit Note' },
  state: { tn: 'Tamil Nadu', mp: 'Madhya Pradesh', ap: 'Andhra Pradesh' },
};

// known: { months, plant, state, category, subcategory, customer_type, resolution, customers, places }
function quickSql(question, known) {
  let t = ' ' + String(question).toLowerCase().replace(/[?!.,]+(?=\s|$)/g, ' ').replace(/\bwhat's\b/g, 'what is').replace(/\bno\.? of\b/g, 'number of').replace(/\b(till|until) (now|date|today)\b/g, 'so far').replace(/[-–]/g, ' ').replace(/\bmold\b/g, 'module').replace(/\s+/g, ' ').trim() + ' ';
  if (t.length > 140 || /[^a-z0-9 &/%]/.test(t)) return null;
  const take = re => { const m = t.match(re); if (m) t = t.replace(re, ' | '); return m; }; // | keeps words from joining across a gap
  const q = v => `'${v.replace(/'/g, "''")}'`, where = [], said = [], used = new Set();

  // one module or one complaint number
  const id = take(/ ([a-z]{2,6}\d{7,}[a-z0-9]*) /);
  if (id) {
    if (t.replace(/\|/g, ' ').split(' ').some(w => w && !QUICK_FILL.has(w) && !/^(status|serial|details?|about|happened|history|find|search|it)$/.test(w))) return null;
    const v = q(id[1].toUpperCase());
    return { sql: `SELECT serial, complaint_no, complaint_by AS customer, subcategory, state, plant, status, resolution, received_date, settle_date FROM complaints WHERE serial=${v} OR complaint_no=${v} ORDER BY received_date DESC`, said: [id[1].toUpperCase()] };
  }

  // ---- period
  const M = known.months, last = M.at(-1), mon = '(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)(?:uary|ruary|ch|il|e|y|ust|t|tember|ober|ember)?';
  const code = (name, year) => {
    const mm = String(QUICK_MON.indexOf(name) + 1).padStart(2, '0');
    return year ? (year.length === 2 ? '20' + year : year) + '-' + mm : M.findLast(x => x.endsWith('-' + mm));
  };
  let a, b, m;
  if (new RegExp(` (?:from|by|till|until|to) (?:${mon}|20\\d\\d|this|last) `).test(t) && !new RegExp(` (?:from )?${mon}(?: 20\\d\\d)? (?:to|till) ${mon} `).test(t)) return null; // "from May" may mean May or since May
  if ((m = take(new RegExp(` (?:(?:from|between) )?${mon}(?: (20\\d\\d))? (?:to|till|and) ${mon} (20\\d\\d) `)))) { a = code(m[1], m[2] || m[4]); b = code(m[3], m[4]); }
  else if ((m = take(new RegExp(` ${mon} (20\\d\\d|2[4-9]) `)))) a = b = code(m[1], m[2]);
  else if ((m = take(new RegExp(` ${mon} `)))) a = b = code(m[1]);
  else if (take(/ (?:this|current|latest) month /)) a = b = last;
  else if (take(/ (?:last|previous) month /)) a = b = M.at(-2);
  else if ((m = take(/ (?:last|past) (\d\d?) months /))) { if (+m[1] < 1 || +m[1] > M.length) return null; a = M.at(-m[1]); b = last; }
  else if ((m = take(/ (this year|last year|20\d\d) /))) {
    const y = m[1] === 'this year' ? last.slice(0, 4) : m[1] === 'last year' ? String(last.slice(0, 4) - 1) : m[1];
    a = y + '-01'; b = y + '-12';
  }
  if (a === undefined && b === undefined) { /* all months */ } else if (!a || !b || a > b) return null;
  else where.push(a === b ? `month=${q(a)}` : `month BETWEEN ${q(a)} AND ${q(b)}`);

  // ---- what to group by, and how many rows
  let group = null, limit = 0, m2;
  const top = take(/ top (\d\d?)(?= )/);
  if (top) { limit = +top[1]; if (!limit || limit > 50) return null; }
  for (const [col, re] of QUICK_DIM) {
    m2 = take(new RegExp(` (?:which|what) (${re})(?= )`)) || take(new RegExp(` (?:(?:by|per|each|every|for each|for every) (?:the )?)(?:${re})(?: wise)?(?= )`)) || take(new RegExp(` (?:${re}) wise(?= )`)) ||
      (top && take(new RegExp(` (?:${re})(?= )`))) || take(new RegExp(` (${re})(?= (?:with|having) (?:the )?(?:most|highest|maximum|max) )`));
    if (m2) {
      if (group) return null;
      group = col;
      if (take(/ (?:the )?(?:most|highest|maximum|max)(?= )/)) {
        if (!limit && (/s$/.test(m2[1] || '') && m2[1] !== 'resolutions')) return null; // "which customers ... most" does not say how many
        limit = limit || 1;
        m2.most = true;
      }
      break;
    }
  }
  const best = !!(m2 && m2.most) || !!top;
  if (!group && take(/ (?:monthly|trend)(?= )/)) { group = 'month'; take(/ (?:monthly|trend)(?= )/); } else if (group === 'month') take(/ trend(?= )/);
  if (!group && (take(/ (?:main|biggest|most common|top) (?:defect|problem|issue)(?= )/))) { group = 'subcategory'; limit = 1; used.add('defect'); }
  const defect = take(/ (?:defects?|defective|problems?|issues?|faults?|faulty)(?= )/) || used.has('defect');
  if (defect) take(/ (?:defects?|defective)(?= )/);
  if (top && !group) { if (!defect) return null; group = 'subcategory'; }

  // ---- what to measure
  const tat = take(/ (?:(?:average|avg|mean) )?(?:tat|turn ?around(?: time)?)(?: (?:time|days))?(?= )/), rate = !tat && take(/ closure (?:rate|%|percent|percentage)(?= )/);
  const numbers = !tat && !rate && take(/ (?:unique |different )?complaint numbers(?= )/);
  if (tat && take(/ (?:average|avg|mean)(?= )/)) { /* "TAT average" */ }

  // ---- filters
  const add = (col, v) => { if (used.has(col) || group === col) return false; used.add(col); where.push(`${col}=${q(v)}`); said.push(v); return true; };
  for (const col of ['customer_type', 'state', 'subcategory', 'category', 'resolution', 'plant']) {
    const names = new Map(known[col].filter(v => !/^(|na|n\/a|unknown|up|wip|inspection)$/i.test(v)).map(v => [v.toLowerCase().replace(/[-–]/g, ' ').replace(/\s+/g, ' '), v]));
    if (col === 'plant') known.plant.forEach(v => /^P\d+ /.test(v) && names.set(v.split(' ')[0].toLowerCase(), v));
    for (const [k, v] of Object.entries(QUICK_ALIAS[col] || {})) if (known[col].includes(v)) names.set(k, v);
    for (const k of [...names.keys()].sort((x, y) => y.length - x.length))
      while (take(new RegExp(` ${k.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&')}(?= )`))) if (!add(col, names.get(k))) return null;
  }
  const problem = used.has('subcategory') || used.has('category');
  const closed = take(/ (?:closed|serviced|service|resolved|completed)(?= )/), open = take(/ (?:wip|open|pending|waiting|unresolved)(?= )/), every = take(/ (?:received|handled)(?= )/);
  if ((closed && open) || (every && (closed || open))) return null;
  if (closed || open) { where.push(`status=${closed ? "'Closed'" : "'WIP'"}`); said.push(closed ? 'closed' : 'open'); }

  // ---- whatever is left must be filler, or one customer's name
  const list = !group && !tat && !rate && !numbers && open && / (?:show|list|which)(?= )/.test(t) && !/ (?:how many|count|total|number)(?= )/.test(t);
  if (list) take(/ (?:list|which)(?= )/);
  const words = t.split(' ').filter(Boolean), left = words.map((w, i) => (w === '|' || QUICK_FILL.has(w) ? -1 : i)).filter(i => i >= 0);
  if (left.length) {
    const name = words.slice(left[0], left.at(-1) + 1).join(' '), before = words[left[0] - 1];
    const hit = known.customers.find(c => (' ' + String(c || '').toLowerCase().replace(/[^a-z0-9&]+/g, ' ') + ' ').includes(` ${name} `) && String(c).toLowerCase().includes(name));
    if (!hit || group === 'complaint_by' || left.at(-1) - left[0] + 1 !== left.length || name.length < 3 || /^[\d %/&]+$/.test(name) || /^(in|at)$/.test(before) ||
        name.split(' ').every(w => QUICK_COMMON.has(w)) || (known.places || []).includes(name)) return null;
    where.push(`complaint_by LIKE ${q('%' + name + '%')}`);
    said.push(hit.substr(hit.toLowerCase().indexOf(name), name.length)); // as the data spells it
  }

  // ---- put the query together
  const status = closed || open || every;
  if (defect && (status || tat || rate || numbers || used.has('resolution'))) return null; // two meanings, let the AI weigh them
  if ((tat || rate || numbers) && status) return null;
  if (!tat && !rate && !numbers && !defect && !problem && !status && !used.has('resolution')) return null; // counts of what?
  if (list) return { sql: `SELECT serial, complaint_no, subcategory, state, received_date, resolution FROM complaints WHERE ${where.join(' AND ')} ORDER BY received_date`, said };
  const from = defect || (problem && !status && !tat && !rate && !numbers && !used.has('resolution')) ? 'defects' : 'complaints';
  let value = 'SUM(weight) AS modules', col = 'modules';
  if (tat) { value = 'ROUND(SUM(settle_days*weight)/SUM(weight),1) AS avg_tat_days'; col = 'avg_tat_days'; where.push('settle_days>=0'); }
  if (rate) { value = "ROUND(SUM(CASE WHEN status='Closed' THEN weight ELSE 0 END)*100.0/SUM(weight),1) AS closure_rate"; col = 'closure_rate'; }
  if (numbers) { value = 'COUNT(DISTINCT complaint_no) AS complaint_numbers'; col = 'complaint_numbers'; where.push("complaint_no!=''"); }
  if (group && group !== 'month') where.push(`${group} NOT IN (${group === 'plant' ? "'','NA','N/A','Unknown'" : "'','NA','N/A'"})`);
  const cond = where.length ? ' WHERE ' + where.join(' AND ') : '';
  if (!group) return { sql: `SELECT ${value} FROM ${from}${cond}`, said };
  return { sql: `SELECT ${group}, ${value} FROM ${from}${cond} GROUP BY ${group} ORDER BY ${group === 'month' && !best ? 'month' : `${col} DESC, ${group}`}${limit ? ` LIMIT ${limit}` : ''}`, said };
}

if (typeof module !== 'undefined') module.exports = { quickSql };
