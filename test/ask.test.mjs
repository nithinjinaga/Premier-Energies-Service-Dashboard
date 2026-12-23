import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync, mkdtempSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import api, { buildMessages } from '../api/chat.mjs';
import ask from '../frontend/ask.js';

const { checkSql, askCaption, renderRows, createAsker } = ask;

const root = join(import.meta.dirname, '..');
let full;
function openFull() {
  if (!full) {
    const f = join(mkdtempSync(join(tmpdir(), 'ask-')), 'full.db');
    writeFileSync(f, gunzipSync(readFileSync(join(root, 'frontend/full.db.gz'))));
    full = new DatabaseSync(f, { readOnly: true });
  }
  return full;
}
const openData = () => new DatabaseSync(join(root, 'frontend/data.db'), { readOnly: true });

test('GET is refused', async () => {
  const r = await api.fetch(new Request('https://x.test/api/chat'));
  assert.equal(r.status, 405);
  assert.deepEqual(await r.json(), { error: 'method' });
});

test('full.db matches data.db', () => {
  const q = 'SELECT month, COUNT(*) n, SUM(weight) w FROM complaints GROUP BY month ORDER BY month';
  assert.deepEqual(openFull().prepare(q).all(), openData().prepare(q).all());
});
test('full.db has the extra columns', () => {
  const cols = openFull().prepare('PRAGMA table_info(complaints)').all().map(c => c.name);
  assert.deepEqual(cols.slice(15), ['module_type', 'evaluation_raw', 'reported_problem', 'action', 'wp',
    'make_year', 'make_month', 'location', 'received_date', 'settle_date']);
});
test('duplicate customers are merged', () => {
  const names = openData().prepare('SELECT DISTINCT complaint_by c FROM complaints').all().map(r => r.c);
  for (const gone of ['Ntpc', 'SEMBCORP', 'TRUE SUN TRADING COMPANY', 'Madhav Infra Projects Ltd.'])
    assert.ok(!names.includes(gone), gone);
  for (const kept of ['NTPC', 'Sembcorp', 'True Sun Trading Company', 'Madhav Infra Projects Ltd', 'NTPC Limited'])
    assert.ok(names.includes(kept), kept);
});
test('dates are ISO or blank', () => {
  const bad = openFull().prepare(`SELECT COUNT(*) n FROM complaints WHERE
    (received_date != '' AND received_date NOT GLOB '[12][0-9][0-9][0-9]-[01][0-9]-[0-3][0-9]') OR
    (settle_date != '' AND settle_date NOT GLOB '[12][0-9][0-9][0-9]-[01][0-9]-[0-3][0-9]')`).get();
  assert.equal(bad.n, 0);
  assert.ok(openFull().prepare("SELECT COUNT(*) n FROM complaints WHERE received_date != ''").get().n > 50000);
});
test('values file has no customers', () => {
  const v = JSON.parse(readFileSync(join(root, 'api/_values.json'), 'utf8'));
  assert.equal(v.months.at(-1), openData().prepare('SELECT MAX(month) m FROM complaints').get().m);
  assert.ok(v.subcategory.includes('Degradation'));
  assert.ok(!('complaint_by' in v) && !('project' in v));
});

const OK = [
  "SELECT SUM(weight) AS modules FROM complaints WHERE month='2026-05' AND status='Closed'",
  "WITH t AS (SELECT plant, SUM(weight) w FROM defects GROUP BY plant) SELECT * FROM t;",
  "SELECT COUNT(DISTINCT complaint_no) AS complaints FROM complaints",
  "SELECT COUNT(*) AS n FROM (SELECT serial FROM complaints WHERE serial!='' GROUP BY serial HAVING COUNT(*)>1)",
  "SELECT SUM(weight) FROM complaints WHERE action LIKE '%drop%'",
];
const BAD = [
  '', 'DROP TABLE complaints', 'SELECT 1; DELETE FROM complaints', 'SELECT 1 -- x', 'SELECT /* x */ 1',
  'PRAGMA query_only=OFF', "ATTACH 'x' AS y",
  'WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM r) SELECT * FROM r',
  'SELECT * FROM complaints a JOIN complaints b', 'SELECT COUNT(*) FROM complaints',
  'SELECT COUNT(serial) FROM defects', "SELECT SUM(weight) FROM complaints WHERE month LIKE '2026%'",
  'SELECT SUM(weight) FROM complaints WHERE month=(SELECT MAX(month) FROM complaints)',
];
test('checkSql', () => {
  for (const s of OK) assert.equal(checkSql(s), null, s);
  for (const s of BAD) assert.equal(typeof checkSql(s), 'string', s);
});
test('caption', () => {
  const L = { '2026-01': 'Jan-26', '2026-03': 'Mar-26', '2026-05': 'May-26' };
  const c = (from, where) => askCaption(`SELECT SUM(weight) FROM ${from} ${where}`, L);
  assert.equal(c('complaints', "WHERE month='2026-05'"), 'Counts modules · May-26');
  assert.equal(c('defects', ''), 'Counts defects · All months');
  assert.equal(c('complaints', "WHERE month BETWEEN '2026-01' AND '2026-03'"), 'Counts modules · Jan-26 to Mar-26');
  assert.equal(c('complaints', "WHERE month IN ('2026-01','2026-05')"), 'Counts modules · Jan-26, May-26');
  assert.equal(c('complaints', "WHERE month>='2026-03'"), 'Counts modules · From Mar-26');
  assert.equal(c('complaints', "WHERE month<='2026-03'"), 'Counts modules · Up to Mar-26');
  assert.equal(c('complaints', "WHERE received_date LIKE '2025%'"), 'Counts modules · Filtered by received date');
  assert.equal(c('complaints', "WHERE make_year='24'"), 'Counts modules · Filtered by manufacturing date');
  assert.equal(c('complaints', "WHERE action LIKE '%defects%'"), 'Counts modules · All months');
});
test('renderRows', () => {
  const h = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
  assert.ok(renderRows([{ modules: 181279 }], h).includes((181279).toLocaleString()));
  for (const none of [[], [{ modules: null }]]) assert.match(renderRows(none, h), /No matching records\./);
  const x = renderRows([{ n: '<b>A&B' }, { n: 'c' }], h);
  assert.ok(x.includes('&lt;b>A&amp;B') && !x.includes('<b>A'));
  assert.match(renderRows(Array.from({ length: 51 }, (_, i) => ({ n: i })), h), /Showing the first 50/);
});
test('caption for settlement time and quoted months', () => {
  const L = { '2026-08': 'Aug-26' };
  assert.equal(askCaption("SELECT SUM(settle_days*weight)/SUM(weight) FROM complaints WHERE settle_days>=0 AND month='2026-08'", L),
    'Settlement time in days · Aug-26');
  assert.equal(askCaption("SELECT COUNT(DISTINCT complaint_no) FROM complaints WHERE complaint_no!=''", L),
    'Counts complaint numbers · All months');
  assert.equal(askCaption("SELECT SUM(weight) FROM complaints WHERE month='2026-12'", L), 'Counts modules · 2026-12');
});
test('every reference query in the answer key passes the check', () => {
  for (const c of JSON.parse(readFileSync(join(root, 'test/questions.json'), 'utf8')))
    if (c.ref) assert.equal(checkSql(c.ref), null, c.q);
});
test('checkSql blocks filters the caption could not report', () => {
  for (const q of [
    "SELECT SUM(weight) FROM complaints WHERE month>='2026'",
    "SELECT SUM(weight) FROM complaints WHERE month IN ('2026')",
    "SELECT SUM(weight) FROM complaints WHERE substr(month,1,4)='2026'",
    'SELECT * FROM complaints a, complaints b',
    'SELECT SUM(weight) FROM `defects`',
  ]) assert.equal(typeof checkSql(q), 'string', q);
  assert.equal(checkSql('SELECT substr(month,1,4) AS year, SUM(weight) FROM defects GROUP BY year'), null);
});
test('caption never claims more or less than the query', () => {
  const L = { '2026-03': 'Mar-26' };
  assert.equal(askCaption("SELECT SUM(weight) FROM complaints WHERE month!='2026-03'", L), 'Counts modules · Excluding Mar-26');
  assert.equal(askCaption('SELECT SUM(weight) FROM "defects"', L), 'Counts defects · All months');
  assert.equal(askCaption('SELECT SUM(weight) FROM complaints WHERE settle_days>30', L), 'Counts modules · All months');
  assert.equal(askCaption("SELECT make_year, SUM(weight) FROM defects WHERE month='2026-03' GROUP BY make_year", L), 'Counts defects · Mar-26');
});
test('renderRows shows percent signs and month names', () => {
  const h = String;
  assert.match(renderRows([{ closure_rate: 62.1 }], h), /62\.1%/);
  assert.match(renderRows([{ month: '2026-10', modules: 5 }, { month: '2026-11', modules: 6 }], h, { '2026-10': 'Oct-26' }), /Oct-26/);
});

// ---------- /api/chat ----------
const MODEL = 'nvidia/nemotron-3.5-super-vl:free';
async function call(body, { upstream, headers = { 'sec-fetch-site': 'same-origin' }, model = MODEL } = {}) {
  const calls = [], realFetch = globalThis.fetch, realEnv = { ...process.env };
  process.env.OPENROUTER_API_KEY = 'test-key';
  if (model === null) delete process.env.OPENROUTER_MODEL; else process.env.OPENROUTER_MODEL = model;
  globalThis.fetch = async (url, init) => { calls.push({ url, body: JSON.parse(init.body), headers: init.headers }); return upstream(); };
  try {
    const r = await api.fetch(new Request('https://x.test/api/chat', {
      method: 'POST', headers, body: typeof body === 'string' ? body : JSON.stringify(body) }));
    const text = await r.text();
    return { status: r.status, text, json: JSON.parse(text), calls };
  } finally { globalThis.fetch = realFetch; process.env = realEnv; }
}
const reply = content => () => Response.json({ choices: [{ message: { content } }] });
const good = reply('{"sql":"SELECT 1","error":null}');

test('chat rejects other sites and bad questions without calling the model', async () => {
  const cases = [
    [{ question: 'hi' }, { headers: {} }, 403, 'forbidden'],
    [{ question: 'hi' }, { headers: { 'sec-fetch-site': 'cross-site' } }, 403, 'forbidden'],
    ...['', '   ', 'x'.repeat(301), 42, null].map(question => [{ question }, {}, 400, 'bad_question']),
    ['not json', {}, 400, 'bad_question'], ['null', {}, 400, 'bad_question'],
  ];
  for (const [body, opt, status, error] of cases) {
    const r = await call(body, { upstream: good, ...opt });
    assert.deepEqual([r.status, r.json, r.calls.length], [status, { error }, 0], JSON.stringify(body));
  }
});
test('chat never calls a model that is not free', async () => {
  for (const model of [null, '', 'nvidia/nemotron-3.5-super-vl', 'openrouter/auto']) {
    const r = await call({ question: 'hi' }, { upstream: good, model });
    assert.deepEqual([r.status, r.json, r.calls.length], [502, { error: 'upstream' }, 0]);
  }
});
test('chat returns the SQL and sends the right request', async () => {
  const r = await call({ question: '  How many closed? ' }, { upstream: good });
  assert.deepEqual([r.status, r.json], [200, { sql: 'SELECT 1' }]);
  const { url, body } = r.calls[0];
  assert.equal(url, 'https://openrouter.ai/api/v1/chat/completions');
  assert.equal(body.model, MODEL);
  assert.equal(body.models, undefined);
  assert.equal(body.temperature, 0);
  assert.equal(body.max_tokens, 4000);
  assert.deepEqual(body.reasoning, { effort: 'low', exclude: true });
  assert.deepEqual(body.response_format, { type: 'json_object' });
  assert.deepEqual(body.provider, { data_collection: 'allow' });
  assert.equal(body.messages.at(-1).content, 'How many closed?');
});
test('chat accepts fenced JSON and refuses anything that is not SQL', async () => {
  assert.deepEqual((await call({ question: 'q' }, { upstream: reply('```json\n{"sql":"SELECT 2"}\n```') })).json, { sql: 'SELECT 2' });
  for (const c of ['Sure! Here is a poem.', '{"sql":null,"error":"cannot_answer"}', '{"sql":""}', '{"sql":5}', '', null]) {
    const r = await call({ question: 'q' }, { upstream: reply(c) });
    assert.deepEqual([r.status, r.json], [200, { error: 'cannot_answer' }], String(c));
  }
});
test('chat maps upstream failures without leaking them', async () => {
  const res = (status, text) => () => new Response(text, { status });
  const cases = [
    [res(429, 'slow down'), 429, 'busy'],
    [res(429, 'Rate limit exceeded: free-models-per-day'), 429, 'daily_limit'],
    [res(402, 'no credit'), 429, 'daily_limit'],
    [res(500, 'sk-or-secret'), 502, 'upstream'],
    [res(200, '<html>'), 502, 'upstream'],
    [() => Response.json({ error: { code: 429, message: 'busy' } }), 429, 'busy'],
    [() => { throw new DOMException('t', 'TimeoutError'); }, 504, 'timeout'],
    [() => { throw new TypeError('fetch failed'); }, 502, 'upstream'],
  ];
  for (const [upstream, status, error] of cases) {
    const r = await call({ question: 'q' }, { upstream });
    assert.deepEqual([r.status, r.json], [status, { error }]);
    assert.ok(!r.text.includes('secret'));
  }
});
test('chat trims an oversized retry', async () => {
  const r = await call({ question: 'q', retry: { sql: 'S'.repeat(5000), error: 'E'.repeat(5000) } }, { upstream: good });
  const sent = JSON.stringify(r.calls[0].body.messages.slice(1));
  assert.equal(sent.match(/S{10,}/)[0].length, 2000);
  assert.equal(sent.match(/E{10,}/)[0].length, 300);
});
test('prompt carries the rules and no customer names', () => {
  const p = buildMessages('q')[0].content;
  for (const must of ['SUM(weight)', 'Latest month: 2026-11', 'JB Cold Soldering', 'P2 - PEPPL', 'cannot_answer']) assert.ok(p.includes(must), must);
  for (const { c } of openData().prepare('SELECT DISTINCT complaint_by c FROM complaints').all())
    assert.ok(!p.includes(c), c);
});

// ---------- ask flow ----------
const GOOD_SQL = 'SELECT SUM(weight) AS modules FROM complaints';
function asker(over = {}) {
  const log = { posts: [], loads: 0 };
  const replies = over.replies || [{ sql: GOOD_SQL }];
  const ask = createAsker({
    loadDb: async () => { log.loads++; return over.loadDb ? over.loadDb(log.loads) : 'db'; },
    post: async body => { log.posts.push(body); return replies[Math.min(log.posts.length, replies.length) - 1]; },
    runSql: over.runSql || (() => [{ modules: 5 }]),
  });
  return { ask, log };
}
test('asker returns rows after one request', async () => {
  const { ask, log } = asker();
  assert.deepEqual(await ask('q'), { rows: [{ modules: 5 }], sql: GOOD_SQL });
  assert.deepEqual(log.posts, [{ question: 'q' }]);
});
test('asker retries once when the check rejects the SQL', async () => {
  const bad = 'SELECT COUNT(*) FROM complaints';
  const { ask, log } = asker({ replies: [{ sql: bad }, { sql: GOOD_SQL }] });
  assert.equal((await ask('q')).sql, GOOD_SQL);
  assert.deepEqual(log.posts[1], { question: 'q', retry: { sql: bad, error: checkSql(bad) } });
});
test('asker retries once when the query fails to run', async () => {
  let n = 0;
  const { ask, log } = asker({ runSql: () => { if (!n++) throw new Error('no such column: x'); return []; } });
  assert.deepEqual((await ask('q')).rows, []);
  assert.equal(log.posts[1].retry.error, 'no such column: x');
});
test('asker gives up after two bad queries', async () => {
  const { ask, log } = asker({ replies: [{ sql: 'DROP TABLE x' }] });
  assert.deepEqual(await ask('q'), { error: 'cannot_answer' });
  assert.equal(log.posts.length, 2);
});
test('asker does not retry a refusal or a limit', async () => {
  for (const error of ['cannot_answer', 'busy', 'daily_limit']) {
    const { ask, log } = asker({ replies: [{ error }] });
    assert.deepEqual(await ask('q'), { error });
    assert.equal(log.posts.length, 1);
  }
});
test('asker ignores a second question while one is running', async () => {
  const { ask, log } = asker();
  const [a, b] = await Promise.all([ask('one'), ask('two')]);
  assert.ok(a.rows); assert.equal(b, null);
  assert.equal(log.posts.length, 1);
  assert.ok((await ask('three')).rows);
});
test('asker recovers from a failed download without using a request', async () => {
  const { ask, log } = asker({ loadDb: n => { if (n === 1) throw new Error('offline'); return 'db'; } });
  assert.deepEqual(await ask('q'), { error: 'load_failed' });
  assert.equal(log.posts.length, 0);
  assert.ok((await ask('q')).rows);
  assert.ok((await ask('q')).rows);
  assert.equal(log.loads, 2);
});
