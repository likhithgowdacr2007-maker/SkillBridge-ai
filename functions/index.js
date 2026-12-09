'use strict';
const { onCall, HttpsError } = require('firebase-functions/v2/https');
const { setGlobalOptions } = require('firebase-functions/v2');
const { defineSecret } = require('firebase-functions/params');
const admin = require('firebase-admin');
admin.initializeApp();
const db = admin.firestore();
const { FieldValue, Timestamp } = admin.firestore;
const { grade, META, SLUGS } = require('./grader');
const { LANGS, execute } = require('./judge');

const REGION = 'asia-south1';                       // must match the region used by the website
const JUDGE0_KEY = defineSecret('JUDGE0_KEY');     // firebase functions:secrets:set JUDGE0_KEY
setGlobalOptions({ region: REGION, maxInstances: 20 });
const OPTS = { secrets: [JUDGE0_KEY], timeoutSeconds: 300, memory: '512MiB', cors: true };

const MAX_CODE_BYTES = 30000;
const LIMITS = { submit: { gap: 8, perHour: 40 }, run: { gap: 4, perHour: 120 } };
const DIFF = Object.fromEntries(META.map(m => [m.id, m.diff]));

function need(req) {
  const a = req.auth;
  if (!a) throw new HttpsError('unauthenticated', 'Please log in first.');
  if (!a.token.email_verified) throw new HttpsError('permission-denied', 'Verify your email before running code.');
  return a.uid;
}
function clean(d) {
  const slug = String(d && d.slug || ''), lang = String(d && d.lang || ''), code = typeof (d && d.code) === 'string' ? d.code : '';
  if (!SLUGS.has(slug)) throw new HttpsError('invalid-argument', 'Unknown problem.');
  if (!LANGS[lang]) throw new HttpsError('invalid-argument', 'Unsupported language.');
  if (!code.trim()) throw new HttpsError('invalid-argument', 'Write some code first.');
  if (Buffer.byteLength(code, 'utf8') > MAX_CODE_BYTES) throw new HttpsError('invalid-argument', 'Code is too long (30 KB max).');
  return { slug, lang, code };
}
// Server-side throttle so the judge cannot be flooded. State lives in a collection clients cannot touch.
async function throttle(uid, kind) {
  const ref = db.collection('codingLimits').doc(uid), L = LIMITS[kind], now = Date.now(), hour = Math.floor(now / 3600000);
  await db.runTransaction(async tx => {
    const s = (await tx.get(ref)).data() || {}, k = s[kind] || {};
    if (k.t && now - k.t < L.gap * 1000) throw new HttpsError('resource-exhausted', `Please wait ${L.gap} seconds between ${kind === 'run' ? 'runs' : 'submissions'}.`);
    const n = k.h === hour ? (k.n || 0) : 0;
    if (n >= L.perHour) throw new HttpsError('resource-exhausted', 'Hourly limit reached. Try again later.');
    tx.set(ref, { [kind]: { t: now, h: hour, n: n + 1 } }, { merge: true });
  });
}
function wrap(e) {
  if (e instanceof HttpsError) return e;
  if (e && e.code === 'not-configured') return new HttpsError('failed-precondition', 'The code execution service is not set up yet. Ask your admin.');
  if (e && e.code === 'unavailable') return new HttpsError('unavailable', e.message || 'Execution service unavailable. Try again.');
  if (e && e.code === 'invalid-argument') return new HttpsError('invalid-argument', e.message);
  console.error(e);
  return new HttpsError('internal', 'Something went wrong while judging. Your progress was not changed.');
}

// Run Code: sample tests only (or one custom input). NEVER changes solved status.
exports.runCode = onCall(OPTS, async req => {
  try {
    const uid = need(req); const { slug, lang, code } = clean(req.data);
    await throttle(uid, 'run');
    const custom = typeof req.data.stdin === 'string' ? req.data.stdin.slice(0, 20000) : null;
    if (custom !== null && custom.length) {
      const r = await execute(lang, code, custom, 2);
      if (r.kind === 'internal') throw new HttpsError('unavailable', 'Execution service failed. Try again.');
      return { mode: 'custom', kind: r.kind, stdout: String(r.stdout || '').slice(0, 5000), error: String(r.stderr || '').slice(0, 1500), time: r.time || 0 };
    }
    const g = await grade({ slug, lang, code, samplesOnly: true });
    return { mode: 'samples', ...g, accepted: undefined, verdict: g.accepted ? 'Samples passed' : g.verdict };
  } catch (e) { throw wrap(e); }
});

// Submit: all tests (samples + hidden). The ONLY place a problem can become solved.
exports.submitCode = onCall(OPTS, async req => {
  try {
    const uid = need(req); const { slug, lang, code } = clean(req.data);
    await throttle(uid, 'submit');
    const g = await grade({ slug, lang, code, samplesOnly: false });
    const prog = db.collection('codingProgress').doc(uid), subRef = prog.collection('submissions').doc();
    const light = g.results.map(r => ({ n: r.n, hidden: r.hidden, ok: r.ok, status: r.status, time: r.time }));
    let firstSolve = false, solvedNow = false;
    await db.runTransaction(async tx => {
      const cur = (await tx.get(prog)).data() || {};
      const solved = cur.solved || {}, attempts = cur.attempts || {};
      attempts[slug] = (attempts[slug] || 0) + 1;
      if (g.accepted && !solved[slug]) {
        const day = new Date().toISOString().slice(0, 10);
        solved[slug] = { date: day, lang, sub: subRef.id, at: Timestamp.now() };
        firstSolve = true;
      }
      solvedNow = !!solved[slug];
      const keys = Object.keys(solved).filter(k => DIFF[k]);
      const by = d => keys.filter(k => DIFF[k] === d).length;
      const stats = { count: keys.length, easy: by('Easy'), medium: by('Medium'), hard: by('Hard'), total: META.length, pct: Math.round(keys.length / META.length * 100) };
      tx.set(prog, { solved, attempts, ...stats, updated: FieldValue.serverTimestamp() }, { merge: true });
      tx.set(subRef, { slug, lang, code, verdict: g.verdict, accepted: g.accepted, passed: g.passed, total: g.total,
                       results: light, message: g.message || '', time: g.maxTime, memory: g.maxMemory, createdAt: FieldValue.serverTimestamp() });
      // admin table / dashboards read these two plain fields from the student document
      tx.set(db.collection('students').doc(uid), { csolved: stats.count, cpct: stats.pct, cupdated: FieldValue.serverTimestamp() }, { merge: true });
    });
    return { verdict: g.verdict, accepted: g.accepted, passed: g.passed, total: g.total, results: g.results, message: g.message,
             time: g.maxTime, memory: g.maxMemory, submissionId: subRef.id, firstSolve, solved: solvedNow };
  } catch (e) { throw wrap(e); }
});
