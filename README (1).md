# SkillBridge AI

Placement, hackathon, jobs, scholarships and coding-practice website for students.

## How it works
- `index.html` is the whole website (hosted on Firebase Hosting and GitHub Pages).
- Daily GitHub Actions bots update the data files (`listings.json`, `scholarships-live.json`,
  `scholarships-status.json`, `update-status.json`), and "Deploy website to Firebase" publishes them.
- Coding practice: students solve on LeetCode, link their account on the Coding page and press Sync.
  The Cloud Functions in `functions/` verify the account and record the solves.

## Folders
- `.github/workflows/` - daily bots and the Firebase deploy
- `scripts/` - Python scripts used by the bots
- `functions/` - Firebase Cloud Functions (deploy: `firebase deploy --only functions`)

## Deploy by hand
- Website: `firebase deploy --only hosting`
- Functions and rules: `firebase deploy --only functions,firestore:rules`

Never publish `functions/` on the website: it holds the hidden coding tests (`firebase.json` already ignores it).
