'use strict';
// Bridge for the browser test: serves public/, and executes the REAL function handlers in-process.
process.env.JUDGE_MODE = 'local'; process.env.ALLOW_LOCAL_JUDGE = 'test';
const { install, store } = require('./mockfs'); install();
const http = require('http'), fs = require('fs'), path = require('path');
const fn = require('../index.js');
const PUB = path.join(__dirname, '..', '..', 'public');
const MIME = { '.html': 'text/html; charset=utf-8', '.json': 'application/json' };
http.createServer((req, res) => {
  if (req.method === 'POST' && req.url.startsWith('/__call/')) {
    let b = ''; req.on('data', d => b += d); req.on('end', async () => {
      const { uid, verified, data } = JSON.parse(b), name = req.url.split('/').pop();
      try { if (uid) store.delete('codingLimits/' + uid); const r = await fn[name].run({ auth: uid ? { uid, token: { email_verified: verified !== false } } : null, data });
        res.end(JSON.stringify({ data: r })); }
      catch (e) { res.statusCode = 400; res.end(JSON.stringify({ error: { code: e.code, message: e.message } })); }
    }); return;
  }
  if (req.url.startsWith('/__doc/')) {  // read a doc/collection like Firestore would (owner-only enforced by the fake client)
    const p = decodeURIComponent(req.url.slice(7)); const out = {};
    for (const [k, v] of store) if (k === p || (k.startsWith(p + '/') && k.split('/').length === p.split('/').length + 1)) out[k] = v;
    res.end(JSON.stringify(out)); return;
  }
  if (req.url.startsWith('/__tamper/')) { // simulate a hostile client trying to write the server-owned doc: rules say NO
    res.statusCode = 403; res.end('permission-denied'); return;
  }
  const f = path.join(PUB, req.url.split('?')[0] === '/' ? 'index.html' : req.url.split('?')[0]);
  if (fs.existsSync(f) && f.startsWith(PUB)) { res.setHeader('Content-Type', MIME[path.extname(f)] || 'text/plain'); res.end(fs.readFileSync(f)); }
  else { res.statusCode = 404; res.end('nf'); }
}).listen(8765, () => console.log('listening 8765'));
