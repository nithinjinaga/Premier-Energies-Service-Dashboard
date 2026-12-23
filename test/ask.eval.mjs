// Live accuracy check: asks the real model the questions in questions.json and compares with reference SQL.
// Run:  node --use-system-ca --env-file=.env.local test/ask.eval.mjs [--only=1,4,9]
// Free models allow 50 requests a day, so run a part at a time.
import { readFileSync, writeFileSync, mkdtempSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import api from '../api/chat.mjs';
import ask from '../frontend/ask.js';

const root = join(import.meta.dirname, '..');
const file = join(mkdtempSync(join(tmpdir(), 'ask-')), 'full.db');
writeFileSync(file, gunzipSync(readFileSync(join(root, 'frontend/full.db.gz'))));
const db = new DatabaseSync(file);
const cond = readFileSync(join(root, 'backend/build_dashboard.py'), 'utf8').match(/const DEFECT_COND="(.*?)";/)[1];
db.exec(`CREATE VIEW defects AS SELECT * FROM complaints WHERE ${cond}; PRAGMA query_only=ON`);
const run = sql => db.prepare(sql).all().map(r => ({ ...r }));

const only = process.argv.find(a => a.startsWith('--only='))?.slice(7).split(',').map(Number);
const cases = JSON.parse(readFileSync(join(root, 'test/questions.json'), 'utf8')).filter(c => !only || only.includes(c.id));

const GAP = Number(process.env.ASK_GAP_MS ?? 3100); // stay under 20 requests a minute
const sleep = ms => new Promise(r => setTimeout(r, ms));
let requests = 0, last = 0, lastSql = '';
async function post(body) {
  await sleep(last + GAP - Date.now());
  last = Date.now(); requests++;
  const r = await api.fetch(new Request('http://localhost/api/chat', {
    method: 'POST', headers: { 'sec-fetch-site': 'same-origin' }, body: JSON.stringify(body) }));
  const j = await r.json();
  lastSql = j.sql || '';
  return j;
}
const asker = ask.createAsker({ loadDb: () => db, post, runSql: (_, sql) => run(sql) });

const same = (a, b) => typeof a === 'number' ? typeof b === 'number' && Math.abs(a - b) <= 0.1 : String(a) === String(b);
const holds = (want, got) => got && Object.values(want).every(v => Object.values(got).some(g => same(v, g)));
function correct(ref, got) {
  const want = run(ref);
  if (want.every(r => Object.values(r).every(v => v === null)))
    return got.every(r => Object.values(r).every(v => v === null || v === 0));
  if (/\blimit\b/i.test(ref)) return want.every((w, i) => holds(w, got[i]));
  return got.length === want.length && want.every(w => got.some(g => holds(w, g)));
}

const tally = { PASS: 0, REFUSED: 0, WRONG: 0, ERROR: 0 };
const redo = [];
for (const c of cases) {
  const r = await asker(c.q);
  let mark;
  if (r.error && r.error !== 'cannot_answer') mark = 'ERROR';
  else if (c.refuse) mark = r.error ? 'PASS' : 'WRONG';
  else mark = r.error ? 'REFUSED' : correct(c.ref, r.rows) ? 'PASS' : 'WRONG';
  tally[mark]++;
  console.log(`${mark.padEnd(7)} ${c.id}. ${c.q}`);
  if (mark !== 'PASS') {
    redo.push(c.id);
    console.log(`        ${r.error || ''} sql: ${lastSql}\n        got: ${JSON.stringify(r.rows?.slice(0, 5))}\n        want: ${c.ref ? JSON.stringify(run(c.ref).slice(0, 5)) : 'a refusal'}`);
  }
  if (mark === 'ERROR') { console.log(`Stopped: ${r.error}`); break; }
}
console.log(tally, `requests used: ${requests}`, redo.length ? `rerun with --only=${redo.join(',')}` : '');
process.exitCode = tally.WRONG || tally.ERROR ? 1 : 0;
