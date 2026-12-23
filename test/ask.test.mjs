import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync, mkdtempSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import api from '../api/chat.mjs';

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
