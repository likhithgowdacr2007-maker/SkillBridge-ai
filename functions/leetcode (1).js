'use strict';
/**
 * LeetCode link + sync (no judge server needed).
 *
 * Students solve on LeetCode (its own judge). This file lets the website VERIFY that the student owns a LeetCode
 * account and then READ that account's public "recent accepted submissions" to mark problems Solved here.
 *   1. linkLeetCode {action:'start', username}  -> returns a one-time code (e.g. SB-A1B2C3)
 *      The student pastes that code into LeetCode > Profile > Edit > Summary (public "about me").
 *   2. linkLeetCode {action:'verify'}           -> server reads the public profile and checks the code is there.
 *   3. syncLeetCode                             -> server reads the last accepted submissions and marks matching problems solved.
 * Only the server writes progress. A LeetCode username can be linked to ONE student account only.
 * LeetCode shows only the most recent ~20 accepted submissions, so students should sync after they solve.
 */
const { onCall, HttpsError } = require('firebase-functions/v2/https');
const crypto = require('crypto');

module.exports = function build({ db, FieldValue, Timestamp, need, throttle, META, SLUGS, opts }) {
  const DIFF = Object.fromEntries(META.map(m => [m.id, m.diff]));
  const UA = 'Mozilla/5.0 (compatible; SkillBridgeAI/1.0)';
  const nameOk = u => /^[A-Za-z0-9_.-]{1,40}$/.test(u);

  async function gql(query, variables) {
    let lastErr;
    for (let attempt = 0; attempt < 2; attempt++) {
      if (attempt) await new Promise(r => setTimeout(r, 1500));
      const ctl = new AbortController(); const to = setTimeout(() => ctl.abort(), 20000);
      try {
        const res = await fetch('https://leetcode.com/graphql', {
          method: 'POST', signal: ctl.signal,
          headers: { 'Content-Type': 'application/json', Accept: 'application/json', Origin: 'https://leetcode.com',
                     Referer: 'https://leetcode.com/', 'Accept-Language': 'en-US,en;q=0.9', 'User-Agent': UA },
          body: JSON.stringify({ query, variables })
        });
        if (res.status === 403 || res.status === 429) { lastErr = 'LeetCode blocked the request (status ' + res.status + '). Try again in a few minutes.'; continue; }
        if (!res.ok) { lastErr = 'LeetCode did not answer (status ' + res.status + '). Try again later.'; continue; }
        let j; try { j = await res.json(); } catch (e) { lastErr = 'LeetCode sent an unreadable reply. Try again later.'; continue; }
        return j;
      } catch (e) { lastErr = 'Could not reach LeetCode. Try again in a minute.'; }
      finally { clearTimeout(to); }
    }
    throw new HttpsError('unavailable', lastErr);
  }
  const profile = async u => ((await gql('query p($u:String!){matchedUser(username:$u){username profile{realName aboutMe}}}', { u })).data || {}).matchedUser;
  const recent = async u => {
    const q = 'query r($u:String!,$n:Int!){recentAcSubmissionList(username:$u,limit:$n){title titleSlug timestamp}}';
    for (const n of [50, 20]) {                         // try a longer history first, fall back to the normal 20
      const j = await gql(q, { u, n });
      if (j.data && Array.isArray(j.data.recentAcSubmissionList)) return j.data.recentAcSubmissionList;
    }
    return [];
  };

  const linkRef = uid => db.collection('codingLinks').doc(uid);
  const ownerRef = name => db.collection('codingLinkOwners').doc(name.toLowerCase());

  const linkLeetCode = onCall(opts, async req => {
    const uid = need(req); const d = req.data || {};
    await throttle(uid, 'lcv');
    const cur = (await linkRef(uid).get()).data() || {};
    if (d.action === 'start') {
      const name = String(d.username || '').trim();
      if (!nameOk(name)) throw new HttpsError('invalid-argument', 'Enter your LeetCode username (letters, numbers, _ . - only).');
      const owner = (await ownerRef(name).get()).data();
      if (owner && owner.uid !== uid) throw new HttpsError('already-exists', 'That LeetCode username is already linked to another student.');
      const p = await profile(name);
      if (!p) throw new HttpsError('not-found', 'No LeetCode user with that username. Check the spelling.');
      const token = 'SB-' + crypto.randomBytes(3).toString('hex').toUpperCase();
      await linkRef(uid).set({ username: p.username, token, verified: false, createdAt: FieldValue.serverTimestamp() });
      return { username: p.username, token, verified: false };
    }
    if (d.action === 'verify') {
      if (!cur.username || !cur.token) throw new HttpsError('failed-precondition', 'Enter your LeetCode username first.');
      if (cur.verified) return { username: cur.username, verified: true };
      const p = await profile(cur.username);
      if (!p) throw new HttpsError('not-found', 'LeetCode user not found any more.');
      const about = String((p.profile && p.profile.aboutMe) || '');
      if (!about.includes(cur.token)) throw new HttpsError('failed-precondition', 'The code ' + cur.token + ' was not found in your LeetCode Summary. Paste it there, save, wait a few seconds, then press Verify again.');
      const lower = cur.username.toLowerCase();
      await db.runTransaction(async tx => {
        const o = (await tx.get(ownerRef(lower))).data();
        if (o && o.uid !== uid) throw new HttpsError('already-exists', 'That LeetCode username is already linked to another student.');
        tx.set(ownerRef(lower), { uid, at: FieldValue.serverTimestamp() });
        tx.set(linkRef(uid), { verified: true, verifiedAt: FieldValue.serverTimestamp(), token: FieldValue.delete ? FieldValue.delete() : null }, { merge: true });
      });
      return { username: cur.username, verified: true };
    }
    throw new HttpsError('invalid-argument', 'Unknown action.');
  });

  const syncLeetCode = onCall(opts, async req => {
    const uid = need(req);
    await throttle(uid, 'lc');
    const link = (await linkRef(uid).get()).data() || {};
    if (!link.verified || !link.username) throw new HttpsError('failed-precondition', 'Link and verify your LeetCode account first.');
    const list = await recent(link.username);
    const found = new Map();                                   // slug -> earliest accepted timestamp (seconds)
    for (const s of list) {
      if (!s || !SLUGS.has(s.titleSlug)) continue;
      const t = parseInt(s.timestamp, 10) || Math.floor(Date.now() / 1000);
      if (!found.has(s.titleSlug) || t < found.get(s.titleSlug)) found.set(s.titleSlug, t);
    }
    const prog = db.collection('codingProgress').doc(uid);
    let newly = [], stats;
    await db.runTransaction(async tx => {
      newly = [];
      const cur = (await tx.get(prog)).data() || {};
      const solved = cur.solved || {}, attempts = cur.attempts || {};
      for (const [slug, t] of found) {
        if (solved[slug]) continue;
        const day = new Date((t + 19800) * 1000).toISOString().slice(0, 10);   // India date (UTC+5:30)
        solved[slug] = { date: day, lang: 'leetcode', via: 'leetcode', at: Timestamp.now() };
        newly.push(slug);
      }
      const keys = Object.keys(solved).filter(k => DIFF[k]);
      const by = d => keys.filter(k => DIFF[k] === d).length;
      stats = { count: keys.length, easy: by('Easy'), medium: by('Medium'), hard: by('Hard'), total: META.length, pct: Math.round(keys.length / META.length * 100) };
      tx.set(prog, { solved, attempts, ...stats, updated: FieldValue.serverTimestamp() }, { merge: true });
      tx.set(db.collection('students').doc(uid), { csolved: stats.count, cpct: stats.pct, cupdated: FieldValue.serverTimestamp() }, { merge: true });
      tx.set(linkRef(uid), { lastSync: FieldValue.serverTimestamp() }, { merge: true });
    });
    return { checked: list.length, newlySolved: newly, total: stats.count, of: META.length };
  });

  return { linkLeetCode, syncLeetCode };
};
