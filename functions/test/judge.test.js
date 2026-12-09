'use strict';
// End-to-end grader tests using the LOCAL runner (developer machine only).
process.env.JUDGE_MODE = 'local'; process.env.ALLOW_LOCAL_JUDGE = 'test';
const fs = require('fs'), path = require('path');
const { grade, META } = require('../grader');
let fail = 0;
const ok = (c, m) => { if (!c) { fail++; console.log('  FAIL:', m); } };

(async () => {
  // 1. A correct solution for every problem must be Accepted (all samples + hidden tests)
  console.log('--- correct Python solutions ---');
  const only = process.argv[2];
  for (const m of META) {
    if (only && only !== m.id) continue;
    const code = fs.readFileSync(path.join(__dirname, 'py', m.id + '.py'), 'utf8');
    const t0 = Date.now(), g = await grade({ slug: m.id, lang: 'python', code });
    console.log(g.accepted ? 'ok  ' : 'BAD ', m.id.padEnd(48), g.verdict, g.passed + '/' + g.total, (Date.now() - t0) + 'ms');
    ok(g.accepted, m.id + ' should be Accepted, got ' + g.verdict + (g.results.find(r => !r.ok) ? ' @test ' + g.results.find(r => !r.ok).n : ''));
  }
  if (only) return process.exit(fail ? 1 : 0);

  // 2. Cheating / broken attempts must NOT be accepted
  console.log('--- cheating and broken attempts ---');
  const sums = (slug) => JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'data', 'tests', slug + '.json'), 'utf8')).cases.filter(c => !c.hidden);
  // hardcode the two visible sample answers
  const s = sums('two-sum');
  const hard = `import sys\nd=sys.stdin.read().split()\n${s.map(c => `if d==${JSON.stringify(c.input.split())}: print(${JSON.stringify(c.output)}); sys.exit()`).join('\n')}\nprint("0 1")`;
  let g = await grade({ slug: 'two-sum', lang: 'python', code: hard });
  console.log('hardcoded samples      ->', g.verdict, g.passed + '/' + g.total); ok(!g.accepted && g.passed >= 2 && g.passed < g.total, 'hardcoding must fail hidden tests');
  g = await grade({ slug: 'two-sum', lang: 'python', code: 'print("0 1")' });
  console.log('constant output        ->', g.verdict, g.passed + '/' + g.total); ok(g.verdict === 'Wrong Answer', 'constant');
  g = await grade({ slug: 'two-sum', lang: 'python', code: 'print(1/0)' });
  console.log('crash                  ->', g.verdict); ok(g.verdict === 'Runtime Error', 'runtime error');
  g = await grade({ slug: 'two-sum', lang: 'python', code: 'while True: pass' });
  console.log('infinite loop          ->', g.verdict); ok(g.verdict === 'Time Limit Exceeded', 'timeout');
  g = await grade({ slug: 'two-sum', lang: 'python', code: '' + 'x'.repeat(0) + 'print(' });
  console.log('python syntax error    ->', g.verdict); ok(g.verdict === 'Runtime Error' || g.verdict === 'Compilation Error', 'python syntax');
  g = await grade({ slug: 'two-sum', lang: 'cpp', code: 'int main( {' });
  console.log('C++ compile error      ->', g.verdict, '|', (g.message || '').split('\n')[0].slice(0, 70)); ok(g.verdict === 'Compilation Error' && g.passed === 0, 'compile error');
  g = await grade({ slug: 'binary-search', lang: 'python', code: fs.readFileSync(path.join(__dirname, 'py', 'binary-search.py'), 'utf8').replace('print(r)', 'print(r+1)') });
  console.log('off-by-one             ->', g.verdict, g.passed + '/' + g.total); ok(!g.accepted, 'off by one');
  // correct on all but the largest hidden test (an O(n^2) answer) -> must not be accepted if it times out
  g = await grade({ slug: 'maximum-subarray', lang: 'python', code: 'd=open(0).read().split();a=list(map(int,d[1:]));n=len(a);b=a[0]\nfor i in range(n):\n    s=0\n    for j in range(i,n):\n        s+=a[j];b=max(b,s)\nprint(b)' });
  console.log('O(n^2) on n=100000     ->', g.verdict, g.passed + '/' + g.total); ok(!g.accepted, 'slow solution must not pass');
  g = await grade({ slug: 'two-sum', lang: 'python', code: 'print(input("x"))' });
  console.log('reads nothing useful   ->', g.verdict); ok(!g.accepted, 'junk');

  // 3. Other languages, correct solutions
  console.log('--- other languages ---');
  const cpp = `#include <bits/stdc++.h>\nusing namespace std;int main(){int n;cin>>n;vector<long long>a(n);for(auto&x:a)cin>>x;long long t;cin>>t;unordered_map<long long,int>m;for(int i=0;i<n;i++){auto it=m.find(t-a[i]);if(it!=m.end()){cout<<it->second<<" "<<i<<endl;return 0;}m[a[i]]=i;}}`;
  g = await grade({ slug: 'two-sum', lang: 'cpp', code: cpp }); console.log('C++ two-sum            ->', g.verdict, g.passed + '/' + g.total); ok(g.accepted, 'cpp');
  const js = `const d=require('fs').readFileSync(0,'utf8').split(/\\s+/).filter(Boolean).map(Number);const n=d[0],a=d.slice(1,1+n),t=d[1+n],m=new Map();for(let i=0;i<n;i++){if(m.has(t-a[i])){console.log(m.get(t-a[i])+' '+i);break}m.set(a[i],i)}`;
  g = await grade({ slug: 'two-sum', lang: 'javascript', code: js }); console.log('JavaScript two-sum     ->', g.verdict, g.passed + '/' + g.total); ok(g.accepted, 'js');
  const c = `#include <stdio.h>\nint main(){int n;scanf("%d",&n);long long s=0;int a[100000];for(int i=0;i<n;i++)scanf("%d",&a[i]);int lo=a[0],b=0;for(int i=0;i<n;i++){if(a[i]<lo)lo=a[i];if(a[i]-lo>b)b=a[i]-lo;}printf("%d\\n",b);return 0;}`;
  g = await grade({ slug: 'best-time-to-buy-and-sell-stock', lang: 'c', code: c }); console.log('C stock                ->', g.verdict, g.passed + '/' + g.total); ok(g.accepted, 'c');

  // 4. Hidden test data must never be returned
  console.log('--- information leaks ---');
  g = await grade({ slug: 'two-sum', lang: 'python', code: 'print("0 1")' });
  const leaked = g.results.filter(r => r.hidden && (r.input || r.expected || r.actual));
  console.log('hidden tests expose input/expected/actual:', leaked.length); ok(leaked.length === 0, 'hidden leak');
  const g2 = await grade({ slug: 'two-sum', lang: 'python', code: 'print("0 1")', samplesOnly: true });
  ok(g2.results.every(r => !r.hidden) && g2.total === 2, 'Run Code uses samples only');

  console.log(fail ? `\n${fail} FAILED` : '\nALL PASSED'); process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
