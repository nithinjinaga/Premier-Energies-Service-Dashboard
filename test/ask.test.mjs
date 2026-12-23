import test from 'node:test';
import assert from 'node:assert/strict';
import api from '../api/chat.mjs';

test('GET is refused', async () => {
  const r = await api.fetch(new Request('https://x.test/api/chat'));
  assert.equal(r.status, 405);
  assert.deepEqual(await r.json(), { error: 'method' });
});
