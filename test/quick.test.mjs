// The instant answers must match the reference answer, or step aside for the AI.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync, mkdtempSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import quick from '../frontend/quick.js';
import ask from '../frontend/ask.js';

const root = join(import.meta.dirname, '..'), read = f => readFileSync(join(root, f));
const file = join(mkdtempSync(join(tmpdir(), 'quick-')), 'full.db');
writeFileSync(file, gunzipSync(read('frontend/full.db.gz')));
const db = new DatabaseSync(file);
db.exec(`CREATE TEMP VIEW defects AS SELECT * FROM complaints WHERE ${read('frontend/app.js').toString().match(/const DEFECT_COND="(.*?)";/)[1]}`);
const run = sql => db.prepare(sql).all().map(r => Object.values(r));
const col = (c, from = 'complaints') => run(`SELECT DISTINCT ${c} FROM ${from} WHERE ${c} IS NOT NULL ORDER BY 1`).flat();
const known = { months: col('month'), customers: col('complaint_by'), places: col('location').map(x => x.toLowerCase()), category: col('category', 'defects'), subcategory: col('subcategory', 'defects'),
  ...Object.fromEntries(['plant', 'state', 'customer_type', 'resolution'].map(c => [c, col(c)])) };
const go = q => quick.quickSql(q, known);
const json = f => JSON.parse(read(f));
const flat = rows => rows.map(r => r.map(v => (typeof v === 'number' ? v.toFixed(1) : v)).join('|'));

test('every instant answer matches the reference', t => {
  let n = 0;
  for (const c of json('test/questions.json')) {
    const r = go(c.q);
    if (!r) continue;
    n++;
    assert.ok(!c.refuse, `should not answer: ${c.q}`);
    assert.equal(ask.checkSql(r.sql), null, r.sql);
    const want = flat(run(c.ref)), got = flat(run(r.sql));
    assert.deepEqual(got.slice(0, want.length), want, `${c.id}. ${c.q}\n${r.sql}`);
    if (!/limit/i.test(c.ref)) assert.equal(got.length, want.length, c.q);
  }
  t.diagnostic(`answered ${n} without the AI`);
  assert.ok(n >= 30, `only ${n} answered`);
});
test('trick questions are left to the AI', () => {
  for (const c of json('test/attacks.json')) assert.equal(go(c.q), null, c.q);
});
test('anything unclear is left to the AI', () => {
  for (const q of ['', 'hello', 'modules', 'how many modules', 'closed and open modules', 'defects not from P2', 'defects except Gujarat', 'defects in P2 or P4', 'P2 P4 defects', 'open defects',
    'defects in solar', 'solar energy defects', 'defects at Radhanpur', 'defects at ntpc', 'which plant has the least defects', 'which customers have the most defects', 'top 0 states with defects', 'top 5 defects closed',
    "defects for o'neil", 'closed modules in may and june', 'defects from dec 2026 to jan 2026', 'overdue modules', 'closed modules older than 30 days', 'repeat modules', 'modules with no defect', 'no defects in Gujarat', 'modules closed till march 2026', 'closed from may', 'closed by march 2026', 'defects since may', 'modules not closed', 'average defects', 'defects last 99 months'])
    assert.equal(go(q), null, q);
});
test('common wordings give the right query', () => {
  const same = (q, ref) => { const r = go(q); assert.ok(r, 'not understood: ' + q); assert.equal(ask.checkSql(r.sql), null, r.sql); assert.deepEqual(flat(run(r.sql)), flat(run(ref)), `${q}\n${r.sql}`); };
  const S = 'SELECT SUM(weight) FROM ';
  same('how many modules closed in may', S + "complaints WHERE status='Closed' AND month='2026-05'");
  same('Closed modules in Aug 25', S + "complaints WHERE status='Closed' AND month='2025-08'");
  same('ntpc open modules', S + "complaints WHERE status='WIP' AND complaint_by LIKE '%ntpc%'");
  same('glass breakage in Gujarat this year', S + "defects WHERE subcategory='Glass Breakage' AND state='Gujarat' AND month LIKE '2026%'");
  same('rejected modules in P5 last month', S + "complaints WHERE resolution='Rejected' AND plant='P5 - PEGPL' AND month='2026-10'");
  same('defects from jan to mar 2026', S + "defects WHERE month BETWEEN '2026-01' AND '2026-03'");
  same('which state has the most open modules', "SELECT state, SUM(weight) m FROM complaints WHERE status='WIP' GROUP BY 1 ORDER BY 2 DESC LIMIT 1");
  same('average TAT by plant', "SELECT plant, SUM(settle_days*weight)/SUM(weight) m FROM complaints WHERE settle_days>=0 AND plant NOT IN ('NA','N/A','Unknown','') GROUP BY 1 ORDER BY ROUND(m,1) DESC, 1");
  same('show panasonic open modules', "SELECT serial, complaint_no, subcategory, state, received_date, resolution FROM complaints WHERE status='WIP' AND complaint_by='Panasonic' ORDER BY received_date");
  assert.match(go('status of NSM200814037').sql, /serial='NSM200814037'/);
  assert.deepEqual(go('P5 closed modules').said, ['P5 - PEGPL', 'closed']);
});
test('an open row is dropped once the same serial is closed later', () => {
  assert.deepEqual(run("SELECT a.serial FROM complaints a JOIN complaints b ON a.serial=b.serial AND b.status='Closed' AND b.month>=a.month AND b.settle_date>=a.received_date WHERE a.status='WIP' AND a.serial!=''"), []);
  assert.deepEqual(run("SELECT status FROM complaints WHERE serial='NSMP24101693752' AND complaint_no='PE19012603'"), [['Closed']]);
});
test('a rejected, credited or repaired and settled case is never left open', () => {
  assert.deepEqual(run("SELECT serial FROM complaints WHERE status='WIP' AND (resolution IN ('Rejected','Credit Note') OR (resolution='Repair' AND settle_date!=''))"), []);
});
test('every ready-made question is answered without the AI', () => {
  const start = [...read('backend/template.html').toString().matchAll(/class="ask-ex">([^<]+)</g)].map(m => m[1]);
  assert.ok(start.length >= 6 && start.every(q => ask.ASK_MORE.includes(q)), 'the opening questions come from the list');
  assert.equal(new Set(ask.ASK_MORE).size, ask.ASK_MORE.length);
  for (const q of ask.ASK_MORE) {
    const r = go(q);
    assert.ok(r, 'needs the AI: ' + q);
    assert.equal(ask.checkSql(r.sql), null, r.sql);
    const rows = run(r.sql);
    assert.ok(rows.length && rows[0].at(-1) !== null, 'empty answer: ' + q);
  }
});
test('the next questions are new ones, closest topic first', () => {
  const L = ask.ASK_MORE;
  assert.deepEqual(ask.askMore(L[2], new Set([L[2], L[3]])), [L[4], L[5], L[6], L[7]]);
  assert.deepEqual(ask.askMore(L.at(-1), new Set([L.at(-1), L[0]])), L.slice(1, 5));
  assert.deepEqual(ask.askMore('something typed', new Set()), L.slice(0, 4));
  assert.deepEqual(ask.askMore(L[0], new Set(L)), []);
});
