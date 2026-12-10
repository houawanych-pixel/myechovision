// Optional Cloudflare Worker that keeps the model key on a server instead of in a browser.
// Use it before letting other people use My Echo Vision: they then need no key of their own.
//
// Set these in the Worker's settings (Variables and Secrets):
//   UPSTREAM  https://api.x.ai/v1 for Grok, or https://api.groq.com/openai/v1 for Groq (any OpenAI-compatible service)
//   API_KEY   the service key, stored as a Secret
//   ALLOW     the site(s) allowed to call this, comma-separated:
//             https://myechovision.com,https://chronicleclashgame.com
//             (Chronicle Clash's village chat uses this same brain.)
//   GEMINI_KEY   (optional) a free Google AI Studio key, stored as a Secret. When set, the Gemini
//                model below is added to the model list and any request for a "gemini-…" model goes to
//                Google instead of UPSTREAM. I Odin uses it as the backup eyes when Llama hits its limit.
//   GEMINI_MODEL (optional) which Gemini model to offer, default gemini-2.5-flash
// Then in My Echo Vision choose "My own server or computer", enter this Worker's address,
// leave the key empty, and tap "Check and list models".
export default {
  async fetch(request, env) {
    const origin = request.headers.get('Origin') || '';
    const allowed = String(env.ALLOW || '').split(',').map(s => s.trim().replace(/\/+$/, '')).filter(Boolean);
    const ok = allowed.includes(origin);
    const cors = {
      'Access-Control-Allow-Origin': ok ? origin : (allowed[0] || ''),
      'Access-Control-Allow-Headers': 'Content-Type, Authorization',
      'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
      'Cross-Origin-Resource-Policy': 'cross-origin',
      'Vary': 'Origin',
    };
    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors });
    if (!ok) return new Response('Not allowed', { status: 403, headers: cors });
    const path = new URL(request.url).pathname.replace(/\/+$/, '');
    const isModels = request.method === 'GET' && path.endsWith('/models');
    const isChat = request.method === 'POST' && path.endsWith('/chat/completions');
    if (!isModels && !isChat) return new Response('Not found', { status: 404, headers: cors });
    let body;
    if (isChat) {
      const text = await request.text();
      if (text.length > 60000) return new Response('Too large', { status: 413, headers: cors });
      const json = JSON.parse(text);
      json.max_tokens = Math.min(json.max_tokens || 300, 2000); // keep replies short and costs predictable
      body = JSON.stringify(json);
    }
    const GEM = 'https://generativelanguage.googleapis.com/v1beta/openai', gemModel = env.GEMINI_MODEL || 'gemini-2.5-flash';
    const toGemini = isChat && env.GEMINI_KEY && /^gemini/i.test(JSON.parse(body).model || '');
    const upstream = await fetch((toGemini ? GEM : env.UPSTREAM.replace(/\/+$/, '')) + (isModels ? '/models' : '/chat/completions'), {
      method: request.method,
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${toGemini ? env.GEMINI_KEY : env.API_KEY}` },
      body,
    });
    if (isModels && env.GEMINI_KEY && upstream.ok) {   // add the Gemini model to the list
      const list = await upstream.json().catch(() => ({ data: [] }));
      list.data = [...(list.data || []), { id: gemModel, object: 'model', owned_by: 'google' }];
      return new Response(JSON.stringify(list), { status: 200, headers: { ...cors, 'Content-Type': 'application/json' } });
    }
    const headers = new Headers(cors);
    headers.set('Content-Type', upstream.headers.get('Content-Type') || 'application/json');
    return new Response(upstream.body, { status: upstream.status, headers });
  },
};
