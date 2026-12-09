'use strict';
// Minimal in-memory stand-in for firebase-admin (Firestore) so the REAL functions/index.js can be tested offline.
const Module = require('module');
const store = new Map();            // path -> data
let auto = 0;
const clone = o => JSON.parse(JSON.stringify(o, (k, v) => (v && v.__ts ? { __ts: v.__ts } : v)));
const isObj = v => v && typeof v === 'object' && !Array.isArray(v) && !v.__ts;
function merge(a, b) { const o = { ...a }; for (const k in b) o[k] = isObj(b[k]) && isObj(o[k]) ? merge(o[k], b[k]) : b[k]; return o; }
class Ref {
  constructor(path) { this.path = path; this.id = path.split('/').pop(); }
  collection(n) { return new Col(this.path + '/' + n); }
  async get() { const d = store.get(this.path); return { exists: d !== undefined, data: () => (d === undefined ? undefined : clone(d)) }; }
}
class Col { constructor(p) { this.path = p; } doc(id) { return new Ref(this.path + '/' + (id || 'auto' + (++auto))); } }
const fs = {
  collection: n => new Col(n),
  async runTransaction(fn) {
    const writes = [];
    const tx = { get: async r => r.get(), set: (r, d, o) => { writes.push([r, d, o]); } };
    const res = await fn(tx);
    for (const [r, d, o] of writes) store.set(r.path, o && o.merge ? merge(store.get(r.path) || {}, d) : d);
    return res;
  }
};
function firestore() { return fs; }
firestore.FieldValue = { serverTimestamp: () => ({ __ts: Date.now() }) };
firestore.Timestamp = { now: () => ({ __ts: Date.now() }) };
const admin = { initializeApp() {}, firestore };
function install() {
  const orig = Module._load;
  Module._load = function (req, ...rest) { return req === 'firebase-admin' ? admin : orig.call(this, req, ...rest); };
  return store;
}
module.exports = { install, store };
