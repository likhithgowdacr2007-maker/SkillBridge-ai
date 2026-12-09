'use strict';
process.env.JUDGE_MODE = 'local'; process.env.ALLOW_LOCAL_JUDGE = 'test';
const { install, store } = require('./mockfs');
install();
const fs = require('fs'), path = require('path');
const fn = require('../index.js');
let bad = 0; const ok = (c, m) => { console.log(c ? 'ok  ' : 'FAIL', m); if (!c) bad++; };
const user = (uid, verified = true) => ({ uid, token: { email_verified: verified } });
const call = (f, uid, data, verified) => fn[f].run({ auth: uid ? user(uid, verified) : null, data });
const py = s => fs.readFileSync(path.join(__dirname, 'py', s + '.py'), 'utf8');
const fail = async (p) => { try { await p; return null; } catch (e) { return e.code || String(e); } };
// speed: bypass the human-scale cooldown for functional tests (it is tested separately below)
const clear = uid => store.delete('codingLimits/' + uid);

(async () => {
  console.log('--- auth ---');
  ok(await fail(call('submitCode', null, { slug: 'two-sum', lang: 'python', code: py('two-sum') })) === 'unauthenticated', 'anonymous cannot submit');
  ok(await fail(call('submitCode', 'u0', { slug: 'two-sum', lang: 'python', code: py('two-sum') }, false)) === 'permission-denied', 'unverified email cannot submit');
  ok(await fail(call('runCode', null, { slug: 'two-sum', lang: 'python', code: 'x' })) === 'unauthenticated', 'anonymous cannot run');

  console.log('--- validation ---');
  ok(await fail(call('submitCode', 'u1', { slug: '../../etc/passwd', lang: 'python', code: 'x' })) === 'invalid-argument', 'path-traversal slug rejected');
  clear('u1'); ok(await fail(call('submitCode', 'u1', { slug: 'two-sum', lang: 'ruby', code: 'x' })) === 'invalid-argument', 'unsupported language rejected');
  clear('u1'); ok(await fail(call('submitCode', 'u1', { slug: 'two-sum', lang: 'python', code: 'a'.repeat(40000) })) === 'invalid-argument', 'oversized code rejected');
  clear('u1'); ok(await fail(call('submitCode', 'u1', { slug: 'two-sum', lang: 'python', code: '   ' })) === 'invalid-argument', 'empty code rejected');

  console.log('--- wrong / broken attempts never mark solved ---');
  clear('u1'); let r = await call('submitCode', 'u1', { slug: 'two-sum', lang: 'python', code: 'print("0 1")' });
  ok(r.verdict === 'Wrong Answer' && !r.accepted && !r.solved, 'wrong answer -> Not solved');
  ok(!store.get('codingProgress/u1').solved['two-sum'], 'nothing written to solved map');
  clear('u1'); r = await call('submitCode', 'u1', { slug: 'two-sum', lang: 'python', code: 'print(1/0)' });
  ok(r.verdict === 'Runtime Error' && !r.solved, 'runtime error -> Not solved');
  clear('u1'); r = await call('submitCode', 'u1', { slug: 'two-sum', lang: 'cpp', code: 'int main(' });
  ok(r.verdict === 'Compilation Error' && !r.solved, 'compilation error -> Not solved');
  clear('u1'); r = await call('runCode', 'u1', { slug: 'two-sum', lang: 'python', code: py('two-sum') });
  ok(r.verdict === 'Samples passed' && r.total === 2, 'Run Code passes samples only');
  ok(!store.get('codingProgress/u1').solved['two-sum'], 'Run Code with a correct solution does NOT mark solved');
  ok(store.get('codingProgress/u1').attempts['two-sum'] === 3, 'attempts counted for submissions only');

  console.log('--- correct solution ---');
  clear('u1'); r = await call('submitCode', 'u1', { slug: 'two-sum', lang: 'python', code: py('two-sum') });
  ok(r.verdict === 'Accepted' && r.accepted && r.firstSolve && r.passed === r.total && r.total === 16, 'Accepted 16/16');
  let pg = store.get('codingProgress/u1');
  ok(pg.solved['two-sum'] && pg.count === 1 && pg.easy === 1 && pg.pct === 3 && pg.total === 32, 'progress doc: count/easy/pct/total');
  ok(store.get('students/u1').csolved === 1, 'student doc csolved updated for admin table');
  const subs = [...store.keys()].filter(k => k.startsWith('codingProgress/u1/submissions/'));
  ok(subs.length === 4, 'every submission stored (' + subs.length + ')');
  const acc = subs.map(k => store.get(k)).find(s => s.accepted);
  ok(acc && acc.code === py('two-sum') && acc.lang === 'python' && acc.results.length === 16 && acc.createdAt, 'stored code, language, time, per-test results');
  ok(acc.results.every(x => !x.input && !x.expected), 'stored results contain no test data');

  console.log('--- idempotent + separate accounts ---');
  clear('u1'); r = await call('submitCode', 'u1', { slug: 'two-sum', lang: 'python', code: py('two-sum') });
  ok(r.accepted && !r.firstSolve && store.get('codingProgress/u1').count === 1, 'solving twice does not double count');
  clear('u1'); r = await call('submitCode', 'u1', { slug: 'two-sum', lang: 'python', code: 'print("0 1")' });
  ok(!r.accepted && r.solved && store.get('codingProgress/u1').solved['two-sum'], 'a later wrong submission does not un-solve');
  ok(!store.get('codingProgress/u2'), 'other student has no progress');
  clear('u2'); await call('submitCode', 'u2', { slug: 'binary-search', lang: 'python', code: py('binary-search') });
  ok(store.get('codingProgress/u2').count === 1 && store.get('codingProgress/u1').count === 1, 'progress kept per student');

  console.log('--- throttle ---');
  clear('u3'); await call('runCode', 'u3', { slug: 'two-sum', lang: 'python', code: 'print(1)' });
  ok(await fail(call('runCode', 'u3', { slug: 'two-sum', lang: 'python', code: 'print(1)' })) === 'resource-exhausted', 'rapid second run is throttled');
  clear('u3'); await call('submitCode', 'u3', { slug: 'two-sum', lang: 'python', code: 'print(1)' });
  ok(await fail(call('submitCode', 'u3', { slug: 'two-sum', lang: 'python', code: 'print(1)' })) === 'resource-exhausted', 'rapid second submit is throttled');

  console.log('--- custom input ---');
  clear('u3'); r = await call('runCode', 'u3', { slug: 'two-sum', lang: 'python', code: 'print(sum(map(int,input().split())))', stdin: '2 3 4\n' });
  ok(r.mode === 'custom' && r.stdout.trim() === '9', 'custom input run');

  console.log('--- judge not configured (production without Judge0) ---');
  process.env.JUDGE_MODE = ''; process.env.FUNCTIONS_EMULATOR = ''; process.env.ALLOW_LOCAL_JUDGE = ''; delete process.env.JUDGE0_URL;
  clear('u4'); const e = await fail(call('submitCode', 'u4', { slug: 'two-sum', lang: 'python', code: py('two-sum') }));
  ok(e === 'failed-precondition', 'no execution service -> error, never "Accepted"');
  ok(!store.get('codingProgress/u4') || !store.get('codingProgress/u4').solved || !store.get('codingProgress/u4').solved['two-sum'], 'nothing marked solved when service is down');

  console.log(bad ? `\n${bad} FAILED` : '\nALL PASSED'); process.exit(bad ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
