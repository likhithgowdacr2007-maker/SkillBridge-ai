'use strict';
// Pure grading logic (no Firebase). The only thing that can produce "Accepted" is this file:
// every test (samples + hidden) must run cleanly and match the expected output.
const fs = require('fs');
const path = require('path');
const { execute, LANGS } = require('./judge');
const { same } = require('./compare');

const DIR = path.join(__dirname, 'data', 'tests');
const META = JSON.parse(fs.readFileSync(path.join(__dirname, 'data', 'meta.json'), 'utf8'));
const SLUGS = new Set(META.map(m => m.id));
const cache = new Map();

function loadTests(slug) {
  if (!SLUGS.has(slug)) return null;
  if (!cache.has(slug)) cache.set(slug, JSON.parse(fs.readFileSync(path.join(DIR, slug + '.json'), 'utf8')));
  return cache.get(slug);
}
const cut = (s, n) => { s = String(s == null ? '' : s); return s.length > n ? s.slice(0, n) + '…' : s; };
const NAMES = { compile: 'Compilation Error', runtime: 'Runtime Error', timeout: 'Time Limit Exceeded', memory: 'Memory Limit Exceeded', wrong: 'Wrong Answer' };

async function pool(items, size, fn) {
  const out = new Array(items.length); let next = 0;
  await Promise.all(Array.from({ length: Math.min(size, items.length) }, async () => {
    while (true) { const i = next++; if (i >= items.length) return; out[i] = await fn(items[i], i); }
  }));
  return out;
}

/**
 * grade({slug, lang, code, samplesOnly})
 * -> { verdict, accepted, passed, total, results[], message, maxTime, maxMemory }
 */
async function grade({ slug, lang, code, samplesOnly }) {
  const T = loadTests(slug);
  if (!T) throw Object.assign(new Error('Unknown problem.'), { code: 'invalid-argument' });
  if (!LANGS[lang]) throw Object.assign(new Error('Unsupported language.'), { code: 'invalid-argument' });
  const cases = T.cases.filter(c => !samplesOnly || !c.hidden);
  const conc = process.env.JUDGE_MODE === 'local' ? 2 : 4;
  let abort = false, timeouts = 0;

  // Compile / smoke check on the first sample so a compile error stops everything immediately.
  const first = await execute(lang, code, cases[0].input, T.tl);
  if (first.kind === 'internal') throw Object.assign(new Error('Execution service failed. Please try again.'), { code: 'unavailable' });
  if (first.kind === 'compile') {
    return { verdict: NAMES.compile, accepted: false, passed: 0, total: cases.length, results: [], message: cut(first.stderr, 1500), maxTime: 0, maxMemory: 0 };
  }

  const rs = await pool(cases, conc, async (c, i) => {
    if (abort) return { n: i + 1, hidden: c.hidden, status: 'skipped', ok: false };
    const r = i === 0 ? first : await execute(lang, code, c.input, T.tl);
    if (r.kind === 'internal') { abort = true; return { n: i + 1, hidden: c.hidden, status: 'internal', ok: false }; }
    if (r.kind === 'timeout' && ++timeouts >= 2) abort = true;   // do not burn judge time on endless loops
    let status = r.kind, ok = false;
    if (r.kind === 'ok') { ok = same(r.stdout, c.output, T.float); status = ok ? 'passed' : 'wrong'; }
    const row = { n: i + 1, hidden: c.hidden, ok, status, time: +(r.time || 0).toFixed(3), memory: r.memory || 0 };
    if (!c.hidden && !ok) {     // sample tests are public, so students may see what went wrong on them
      row.input = cut(c.input, 400); row.expected = cut(c.output, 400);
      row.actual = cut(r.stdout, 400); if (r.stderr) row.error = cut(r.stderr, 800);
    }
    if (c.hidden && !ok && r.kind === 'runtime') row.error = 'The program crashed on a hidden test.';
    return row;
  });

  if (rs.some(x => x.status === 'internal')) throw Object.assign(new Error('Execution service failed. Please try again.'), { code: 'unavailable' });
  const passed = rs.filter(x => x.ok).length;
  const accepted = passed === cases.length;
  const failing = rs.find(x => !x.ok);
  const verdict = accepted ? 'Accepted' : NAMES[failing.status === 'skipped' ? 'timeout' : failing.status];
  return {
    verdict, accepted, passed, total: cases.length, results: rs, message: '',
    maxTime: Math.max(0, ...rs.map(x => x.time || 0)), maxMemory: Math.max(0, ...rs.map(x => x.memory || 0))
  };
}

module.exports = { grade, META, SLUGS, loadTests };
