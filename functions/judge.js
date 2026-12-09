'use strict';
/**
 * Sandboxed execution.
 *
 *  PRODUCTION  -> Judge0 (self-hosted, or a hosted Judge0 API). Judge0 runs every program in an
 *                 isolate sandbox (no network, separate process/file limits, CPU/wall/memory caps).
 *  EMULATOR    -> an optional local runner used ONLY by automated tests on a developer machine.
 *                 It is NOT a sandbox and refuses to start unless FUNCTIONS_EMULATOR=true.
 */
const { execFile } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

// Judge0 CE language ids. Check GET <JUDGE0_URL>/languages on your server and adjust if needed.
const LANGS = {
  python:     { id: 71, name: 'Python 3',   file: 'main.py',   mult: 3 },
  javascript: { id: 63, name: 'JavaScript', file: 'main.js',   mult: 3 },
  java:       { id: 62, name: 'Java',       file: 'Main.java', mult: 2 },
  cpp:        { id: 54, name: 'C++',        file: 'main.cpp',  mult: 1 },
  c:          { id: 50, name: 'C',          file: 'main.c',    mult: 1 }
};
const MEMORY_LIMIT_KB = 256 * 1024;   // 256 MB
const MAX_OUTPUT_KB = 1024;           // stdout cap 1 MB

// Normalised result: { kind: 'ok'|'compile'|'runtime'|'timeout'|'memory'|'internal', stdout, stderr, time, memory }
const b64 = s => Buffer.from(String(s == null ? '' : s), 'utf8').toString('base64');
const unb64 = s => (s ? Buffer.from(s, 'base64').toString('utf8') : '');

function judge0Headers() {
  const h = { 'Content-Type': 'application/json' };
  if (process.env.JUDGE0_KEY) {
    h[process.env.JUDGE0_KEY_HEADER || 'X-Auth-Token'] = process.env.JUDGE0_KEY;
    if (process.env.JUDGE0_HOST) h['X-RapidAPI-Host'] = process.env.JUDGE0_HOST; // RapidAPI style
  }
  return h;
}

async function runJudge0(lang, code, stdin, tlSec) {
  const base = (process.env.JUDGE0_URL || '').replace(/\/+$/, '');
  if (!base) throw Object.assign(new Error('Code execution service is not configured.'), { code: 'not-configured' });
  const L = LANGS[lang];
  const body = {
    language_id: L.id,
    source_code: b64(code),
    stdin: b64(stdin),
    cpu_time_limit: Math.min(tlSec * L.mult, 15),
    wall_time_limit: Math.min(tlSec * L.mult * 3, 30),
    memory_limit: MEMORY_LIMIT_KB,
    max_file_size: MAX_OUTPUT_KB,
    max_processes_and_or_threads: 60,
    enable_network: false
  };
  const ctl = new AbortController(); const to = setTimeout(() => ctl.abort(), 60000);
  let res;
  try {
    res = await fetch(base + '/submissions?base64_encoded=true&wait=true', { method: 'POST', headers: judge0Headers(), body: JSON.stringify(body), signal: ctl.signal });
  } catch (e) {
    throw Object.assign(new Error('Execution service unreachable.'), { code: 'unavailable' });
  } finally { clearTimeout(to); }
  if (!res.ok) throw Object.assign(new Error('Execution service error ' + res.status), { code: 'unavailable' });
  const j = await res.json();
  const id = j.status && j.status.id;
  const out = { stdout: unb64(j.stdout), stderr: unb64(j.stderr), message: unb64(j.message),
                compile: unb64(j.compile_output), time: parseFloat(j.time || 0), memory: j.memory || 0 };
  if (id === 6) return { ...out, kind: 'compile', stderr: out.compile || out.stderr };
  if (id === 5) return { ...out, kind: 'timeout' };
  if (id >= 7 && id <= 12) {
    // Judge0 reports memory-limit hits as a SIGSEGV/NZEC with memory at the cap; treat that as memory.
    if (out.memory >= MEMORY_LIMIT_KB * 0.98) return { ...out, kind: 'memory' };
    return { ...out, kind: 'runtime', stderr: out.stderr || out.message };
  }
  if (id === 3 || id === 4) return { ...out, kind: 'ok' };
  return { ...out, kind: 'internal' };
}

// ---------- local runner (tests on a developer machine only) ----------
function sh(cmd, args, opts) {
  return new Promise(resolve => {
    const t0 = Date.now();
    const p = execFile(cmd, args, { ...opts, maxBuffer: 8 * 1024 * 1024, encoding: 'utf8' }, (err, stdout, stderr) =>
      resolve({ err, stdout, stderr, ms: Date.now() - t0 }));
    if (opts && opts.input != null) { p.stdin.on('error', () => {}); p.stdin.end(opts.input); }
  });
}
async function runLocal(lang, code, stdin, tlSec) {
  if (process.env.FUNCTIONS_EMULATOR !== 'true' && process.env.ALLOW_LOCAL_JUDGE !== 'test')
    throw Object.assign(new Error('Local runner is for tests only.'), { code: 'not-configured' });
  const L = LANGS[lang];
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'sb-'));
  try {
    fs.writeFileSync(path.join(dir, L.file), code);
    let runCmd, runArgs;
    if (lang === 'python') { runCmd = 'python3'; runArgs = [L.file]; }
    else if (lang === 'javascript') { runCmd = 'node'; runArgs = [L.file]; }
    else {
      let c;
      if (lang === 'java') c = await sh('javac', [L.file], { cwd: dir, timeout: 60000 });
      else if (lang === 'cpp') c = await sh('g++', ['-O2', '-std=c++17', '-o', 'a.out', L.file], { cwd: dir, timeout: 60000 });
      else c = await sh('gcc', ['-O2', '-o', 'a.out', L.file, '-lm'], { cwd: dir, timeout: 60000 });
      if (c.err) return { kind: 'compile', stdout: '', stderr: (c.stderr || String(c.err)).slice(0, 2000), time: 0, memory: 0 };
      if (lang === 'java') { runCmd = 'java'; runArgs = ['-Xmx256m', 'Main']; } else { runCmd = './a.out'; runArgs = []; }
    }
    const r = await sh(runCmd, runArgs, { cwd: dir, input: stdin, timeout: tlSec * L.mult * 1000 });
    const time = r.ms / 1000;
    if (r.err && (r.err.killed || r.err.signal === 'SIGTERM')) return { kind: 'timeout', stdout: '', stderr: '', time, memory: 0 };
    if (r.err && r.err.code === 'ENOBUFS') return { kind: 'runtime', stdout: '', stderr: 'Output limit exceeded', time, memory: 0 };
    if (r.err) return { kind: 'runtime', stdout: r.stdout || '', stderr: (r.stderr || String(r.err)).slice(0, 2000), time, memory: 0 };
    return { kind: 'ok', stdout: r.stdout, stderr: r.stderr, time, memory: 0 };
  } finally { try { fs.rmSync(dir, { recursive: true, force: true }); } catch (e) {} }
}

const useLocal = () => process.env.JUDGE_MODE === 'local';
const execute = (lang, code, stdin, tl) => (useLocal() ? runLocal : runJudge0)(lang, code, stdin, tl);

module.exports = { LANGS, execute };
