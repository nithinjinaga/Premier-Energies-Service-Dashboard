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

if (typeof module !== 'undefined') module.exports = { checkSql, askCaption, renderRows };
