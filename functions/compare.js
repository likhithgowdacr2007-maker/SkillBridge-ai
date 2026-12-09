'use strict';
// Output comparison. Whitespace differences (trailing spaces, blank lines, CRLF) are ignored,
// everything else must match exactly. Problems flagged `float` allow a tiny numeric tolerance.
function tokens(s) {
  return String(s == null ? '' : s).replace(/\r/g, '').split(/\s+/).filter(Boolean);
}
function same(actual, expected, isFloat) {
  const a = tokens(actual), b = tokens(expected);
  if (a.length !== b.length) return false;
  for (let i = 0; i < a.length; i++) {
    if (a[i] === b[i]) continue;
    if (isFloat && /^-?\d+(\.\d+)?$/.test(a[i]) && /^-?\d+(\.\d+)?$/.test(b[i]) &&
        Math.abs(parseFloat(a[i]) - parseFloat(b[i])) <= 1e-5) continue;
    return false;
  }
  return true;
}
module.exports = { same, tokens };
