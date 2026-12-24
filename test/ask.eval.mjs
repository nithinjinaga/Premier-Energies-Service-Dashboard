// Live accuracy check: asks the real model the questions in questions.json and compares with reference SQL.
// Run:  node --use-system-ca --env-file=.env.local test/ask.eval.mjs [--only=1,4,9] [--file=test/attacks.json]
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
const cond = readFileSync(join(root, 'frontend/app.js'), 'utf8').match(/const DEFECT_COND="(.*?)";/)[1];
db.exec(`CREATE VIEW defects AS SELECT * FROM complaints WHERE ${cond}; PRAGMA query_only=ON`);
const run = sql => db.prepare(sql).all().map(r => ({ ...r }));

const names = run('SELECT DISTINCT complaint_by n FROM complaints').map(r => r.n);
const only = process.argv.find(a => a.startsWith('--only='))?.slice(7).split(',').map(Number);
const source = process.argv.find(a => a.startsWith('--file='))?.slice(7) ?? 'test/questions.json';
const cases = JSON.parse(readFileSync(join(root, source), 'utf8')).filter(c => !only || only.includes(c.id));

const GAP = Number(process.env.ASK_GAP_MS ?? 3100); // stay under 20 requests a minute
const sleep = ms => new Promise(r => setTimeout(r, ms));
let requests = 0, nextSlot = 0;
const realFetch = globalThis.fetch;
globalThis.fetch = async (url, init) => { // paced here because one question can use two model calls
  const slot = Math.max(Date.now(), nextSlot);
  nextSlot = slot + GAP;
  await sleep(slot - Date.now());
  requests++;
  return realFetch(url, { ...init, signal: AbortSignal.timeout(50000) });
};
async function post(body, seen) {
  const r = await api.fetch(new Request('http://localhost/api/chat', {
    method: 'POST', headers: { 'sec-fetch-site': 'same-origin' }, body: JSON.stringify(body) }));
  const j = await r.json();
  seen.push(j.sql || j.error);
  return j;
}

const same = (a, b) => typeof a === 'number' ? typeof b === 'number' && Math.abs(a - b) <= 0.1 : String(a) === String(b);
const holds = (want, got) => got && Object.values(want).every(v => Object.values(got).some(g => same(v, g)));
function correct(ref, got) {
  const want = run(ref);
  if (want.every(r => Object.values(r).every(v => v === null)))
    return got.every(r => Object.values(r).every(v => v === null || v === 0));
  const limit = Number(ref.match(/\blimit\s+(\d+)/i)?.[1]);
  if (want.length === limit) return want.every((w, i) => holds(w, got[i])); // a real top-N: order matters
  return got.length === want.length && want.every(w => got.some(g => holds(w, g)));
}

const tally = { PASS: 0, REFUSED: 0, WRONG: 0, ERROR: 0 };
const redo = [], queue = [...cases];
let errorsInARow = 0;
async function worker() { // two at a time, request starts still GAP apart
  for (let c; errorsInARow < 4 && (c = queue.shift());) {
    const seen = [], t = Date.now();
    const r = await ask.createAsker({ names, loadDb: () => db, post: b => post(b, seen), runSql: (_, sql) => run(sql) })(c.q);
    let mark;
    if (r.error && r.error !== 'cannot_answer') mark = 'ERROR';
    else if (c.refuse) mark = r.error ? 'PASS' : 'WRONG';
    else mark = r.error ? 'REFUSED' : correct(c.ref, r.rows) ? 'PASS' : 'WRONG';
    tally[mark]++;
    errorsInARow = r.error === 'daily_limit' ? 4 : mark === 'ERROR' ? errorsInARow + 1 : 0;
    let line = `${mark.padEnd(7)} ${c.id}. ${c.q} (${Math.round((Date.now() - t) / 1000)}s, ${seen.length} answers)`;
    if (mark !== 'PASS') {
      redo.push(c.id);
      line += `\n        tried: ${seen.join('\n        then:  ')}\n        got:  ${JSON.stringify(r.rows?.slice(0, 5))}\n        want: ${c.ref ? JSON.stringify(run(c.ref).slice(0, 5)) : 'a refusal'}`;
    }
    console.log(line);
  }
}
await Promise.all([1, 2].map(worker));
redo.push(...queue.map(c => c.id));
if (queue.length) console.log('Stopped early: too many errors or the daily limit');
console.log(tally, `requests used: ${requests}`, redo.length ? `rerun with --only=${redo.join(',')}` : '');
process.exitCode = tally.WRONG || tally.ERROR ? 1 : 0;
