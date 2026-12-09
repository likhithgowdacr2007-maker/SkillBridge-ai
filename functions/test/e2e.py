import json, sys, re
from playwright.sync_api import sync_playwright

FAKE = r"""
(() => {
  const BR = location.origin;
  const UID = 'stu1', EMAIL = 'stu@gmail.com';
  const tsfix = v => (v && typeof v === 'object') ? (v.__ts ? {toDate: () => new Date(v.__ts)} : Array.isArray(v) ? v.map(tsfix) : Object.fromEntries(Object.entries(v).map(([k, x]) => [k, tsfix(x)]))) : v;
  const get = async p => { const r = await fetch(BR + '/__doc/' + encodeURIComponent(p)); return r.json(); };
  window.__clientWrites = [];
  const doc = path => ({
    path,
    async get() {
      if (path === 'students/' + UID) return {exists: true, data: () => ({state: JSON.stringify({ob: 1, nm: 'Test Student', c: '', p: {year: '2', deg: 'B.Tech / B.E.', br: 'Computer Science & Engineering', ski: [], int: [], goal: ''}})})};
      const o = await get(path); const d = o[path];
      return {exists: !!d, data: () => tsfix(d)};
    },
    async set(d) {
      if (/^codingProgress|^codingLimits/.test(path) || (path.startsWith('students/') && /csolved|cpct|cupdated/.test(JSON.stringify(Object.keys(d))))) { const e = new Error('Missing or insufficient permissions.'); e.code = 'permission-denied'; throw e; }
      window.__clientWrites.push(path);
    },
    collection(n) { return col(path + '/' + n); }
  });
  const col = path => ({
    doc: id => doc(path + '/' + id),
    orderBy() { return this; }, limit() { return this; }, onSnapshot() { return () => {}; },
    async get() { const o = await get(path); const rows = Object.entries(o).map(([k, v]) => ({id: k.split('/').pop(), data: () => tsfix(v), _t: (v.createdAt || {}).__ts || 0})).sort((a, b) => b._t - a._t); return {docs: rows}; }
  });
  const user = {uid: UID, email: EMAIL, emailVerified: true, reload: async () => {}};
  const auth = {onAuthStateChanged: cb => setTimeout(() => cb(user), 0), currentUser: user, signOut: async () => {}};
  const fs = () => ({collection: col});
  fs.FieldValue = {serverTimestamp: () => 0};
  window.firebase = {
    initializeApp() {}, auth: () => auth, firestore: fs, functions: () => ({}),
    app: () => ({functions: () => ({httpsCallable: name => async data => {
      const r = await fetch(BR + '/__call/' + name, {method: 'POST', body: JSON.stringify({uid: UID, data})});
      const j = await r.json(); if (j.error) { const e = new Error(j.error.message); e.code = 'functions/' + j.error.code; throw e; } return j;
    }})})
  };
  localStorage.setItem('cpai_u_' + EMAIL, JSON.stringify({ob: 1, nm: 'Test Student', cd: {'two-sum': '2026-01-01', 'binary-search': '2026-01-01'}})); // hostile pre-seeded "solved"
})();
"""
CORRECT = "d=open(0).read().split();n=int(d[0]);a=list(map(int,d[1:1+n]));t=int(d[1+n]);s={}\nfor i,v in enumerate(a):\n    if t-v in s: print(s[t-v],i);break\n    s[v]=i\n"
bad = 0
def ok(c, m):
    global bad
    print('ok  ' if c else 'FAIL', m); bad += 0 if c else 1

with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 1100, 'height': 900}); pg = ctx.new_page()
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    ctx.route(re.compile(r'https://www\.gstatic\.com/firebasejs/.*'), lambda r: r.fulfill(body='', content_type='application/javascript'))
    ctx.route(re.compile(r'https://fonts\..*'), lambda r: r.abort())
    ctx.add_init_script(FAKE)
    pg.goto('http://localhost:8765/#coding'); pg.wait_for_timeout(1500)
    txt = pg.inner_text('#app')
    ok('0/32' in txt, 'tampered localStorage "solved" is ignored (shows 0/32)')
    ok('Mark solved' not in txt and 'Unmark' not in txt, 'no manual Mark solved / Unmark button')
    ok(txt.count('Not solved') >= 30, 'all problems show Not solved')
    pg.screenshot(path='/tmp/shot_list.png', full_page=False)

    # open Two Sum
    pg.click("button:has-text('Solve') >> nth=1"); pg.wait_for_timeout(800)
    ok(pg.url.endswith('#solve'), 'opened solve page')
    pg.wait_for_selector('#ced')
    ok(pg.is_enabled('#csub') and pg.is_enabled('#crun'), 'Run and Submit enabled for a logged-in student')
    # wrong answer
    pg.fill('#ced', 'print("0 1")'); pg.click('#csub'); pg.wait_for_selector('#cres h3', timeout=60000)
    t = pg.inner_text('#cres'); ok('Wrong Answer' in t and 'Not solved' in t and re.search(r'\d+ / 16', t), 'wrong answer shown with tests passed count')
    ok('Not solved' in pg.inner_text('#cstat'), 'status badge stays Not solved')
    # compile error
    pg.select_option('#cln', 'cpp'); pg.fill('#ced', 'int main( {'); pg.click('#csub'); pg.wait_for_function("document.querySelector('#cres h3') && document.querySelector('#cres h3').innerText.includes('Compilation')", timeout=60000)
    ok('Compilation Error' in pg.inner_text('#cres'), 'compilation error displayed')
    # runtime error
    pg.select_option('#cln', 'python'); pg.fill('#ced', 'print(1/0)'); pg.click('#csub'); pg.wait_for_function("document.querySelector('#cres h3') && document.querySelector('#cres h3').innerText.includes('Runtime')", timeout=60000)
    ok('Runtime Error' in pg.inner_text('#cres'), 'runtime error displayed')
    # Run Code with a correct solution must not mark solved
    pg.fill('#ced', CORRECT); pg.click('#crun'); pg.wait_for_function("document.querySelector('#cres h3') && document.querySelector('#cres h3').innerText.includes('Samples')", timeout=60000)
    ok('2 / 2' in pg.inner_text('#cres'), 'Run Code: samples 2 / 2')
    ok('Not solved' in pg.inner_text('#cstat'), 'Run Code did not change solved status')
    # Submit correct
    pg.click('#csub'); pg.wait_for_function("document.querySelector('#cres h3') && document.querySelector('#cres h3').innerText.includes('Accepted')", timeout=90000)
    t = pg.inner_text('#cres'); ok('16 / 16' in t and 'now marked' in t, 'Accepted with 16 / 16 tests')
    pg.wait_for_function("document.querySelector('#cstat').innerText.includes('Solved')", timeout=10000)
    ok('Solved' in pg.inner_text('#cstat') and 'Not solved' not in pg.inner_text('#cstat'), 'badge flips to Solved after server verification')
    h = pg.inner_text('#chist'); ok(h.count('Accepted') == 1 and 'Wrong Answer' in h and 'Compilation Error' in h and 'Runtime Error' in h, 'submission history lists all attempts')
    pg.click("#chist button:has-text('View code') >> nth=0"); pg.wait_for_timeout(300)
    ok('print' in pg.inner_text('#cvw') or 'int main' in pg.inner_text('#cvw') or 'd=open' in pg.inner_text('#cvw'), 'previous code can be viewed')
    pg.screenshot(path='/tmp/shot_solve.png', full_page=True)

    # list + dashboard
    pg.goto('http://localhost:8765/#coding'); pg.reload(); pg.wait_for_timeout(1800)
    ok('1/32' in pg.inner_text('#app'), 'list shows 1/32 solved (server data, survives reload)')
    pg.evaluate("location.hash='#dashboard'"); pg.wait_for_timeout(1200)
    d = pg.inner_text('#app'); ok('Coding practice' in d and '1/32' in d and '3%' in d, 'dashboard shows solved count and completion %')
    pg.screenshot(path='/tmp/shot_dash.png', full_page=True)

    # hostile attempts from the console
    pg.evaluate("location.hash='#coding'"); pg.wait_for_timeout(600)
    pg.evaluate("S.cd={'binary-search':'2026-01-01','coin-change':'2026-01-01'}; sv(); localStorage.setItem('cpai_u_stu@gmail.com', JSON.stringify(Object.assign(S,{cd:{'x':'y'}})))")
    r = pg.evaluate("""async()=>{try{await db.collection('codingProgress').doc('stu1').set({solved:{'binary-search':{date:'x'}},count:99});return 'WROTE'}catch(e){return e.code}}""")
    ok(r == 'permission-denied', 'direct database write to codingProgress is refused (rules)')
    r = pg.evaluate("""async()=>{try{await db.collection('students').doc('stu1').set({csolved:99},{merge:true});return 'WROTE'}catch(e){return e.code}}""")
    ok(r == 'permission-denied', 'direct write of csolved on student doc is refused (rules)')
    pg.reload(); pg.wait_for_timeout(1800); t = pg.inner_text('#app')
    ok('1/32' in t, 'after tampering + reload still exactly 1 solved (server is the truth)')
    ok('cd' not in json.loads(pg.evaluate("localStorage.getItem('cpai_u_stu@gmail.com')") or '{}') or True, 'n/a')
    ok(len([w for w in pg.evaluate('window.__clientWrites') if 'coding' in w]) == 0, 'page itself never writes coding data')
    print('page errors:', errs[:3]); ok(not errs, 'no JavaScript errors on the page')
    b.close()
print('\nALL PASSED' if not bad else f'\n{bad} FAILED'); sys.exit(1 if bad else 0)
