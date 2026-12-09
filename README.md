# Verified coding practice: setup guide

What changed
- `public/index.html`: "Mark solved" is gone. New editor page (Run Code / Submit), results, submission history, dashboard card.
- `public/coding-problems.json`: problem statements + the 2 sample tests per problem (the only tests students can see).
- `functions/`: Cloud Functions `runCode` and `submitCode` (sandboxed execution, grading, progress writes).
- `functions/data/tests/*.json`: hidden tests. Deployed with the functions, NEVER with hosting.
- `firestore.rules`: makes `codingProgress`, its `submissions`, and the `csolved/cpct` fields read-only for browsers.
- `tools/gen_problems.py`: regenerates problems/tests (32 problems, 16 tests each: 2 sample + 14 hidden).

## One-time setup (about 30 minutes)
1. Firebase plan: Cloud Functions need the Blaze (pay-as-you-go) plan. Cost for a college is normally pennies.
2. Judge0 (the sandbox that actually runs student code). Pick one:
   - Self-host Judge0 CE on any VPS with Docker (https://github.com/judge0/judge0), or
   - Use a hosted Judge0 API. Then set `JUDGE0_URL` (and the key below).
   Check `GET <JUDGE0_URL>/languages` and make sure the ids in `functions/judge.js` (Python 71, JavaScript 63, Java 62, C++ 54, C 50) exist on your server; edit if they differ.
3. Configure and deploy:
   ```
   cp functions/.env.example functions/.env        # put your JUDGE0_URL in it
   cd functions && npm install && cd ..
   firebase functions:secrets:set JUDGE0_KEY        # API key, or any placeholder if your server has no auth
   firebase deploy --only functions,firestore:rules
   firebase deploy --only hosting                   # or upload public/index.html + public/coding-problems.json as you do today
   ```
4. Region: the functions run in `asia-south1` (Mumbai). It is set in `functions/index.js` (REGION) and in `public/index.html` (CODE_REGION). Keep them equal.
5. `firestore.rules` REPLACES your current rules. Before publishing, copy your other existing rules (listings etc.) into the marked section.

## How verification works
Student writes code -> Submit -> `submitCode` (checks login + verified email + limits) -> every test runs in Judge0 with
2 s CPU (x3 Python/JS, x2 Java), 256 MB memory, no network -> output compared with expected -> only if all 16 tests pass
the server writes `codingProgress/{uid}.solved[problem]`. The browser can only read that document.
Run Code runs the 2 samples (or a custom input) and can never change status.

## Tests (already run during development)
```
cd functions
node test/judge.test.js     # grader: 32 correct solutions accepted; cheating/broken code rejected
node test/api.test.js       # real handlers + in-memory Firestore: auth, limits, per-student progress
node test/e2e-server.js &   # then: python3 test/e2e.py   (real page in Chromium)
```
These use a local runner that only works with `JUDGE_MODE=local` on a developer machine. It is not a sandbox and
the deployed functions refuse to use it.
