// POST /api/chat: turns a plain-language question into one SQL query.
const json = (status, body) => Response.json(body, { status, headers: { 'Cache-Control': 'no-store' } });

export default {
  async fetch(request) {
    if (request.method !== 'POST') return json(405, { error: 'method' });
    return json(501, { error: 'not_ready' });
  },
};
