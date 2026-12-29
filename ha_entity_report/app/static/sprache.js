// Übersetzung: Der deutsche Text ist zugleich der Schlüssel, gleiche Regeln wie in sprache.py
let S = { sprache: 'de', woerter: {}, sprachen: { de: 'Deutsch' } };
try { const r = await fetch('api/sprache'); if (r.ok) S = await r.json(); } catch { /* dann eben Deutsch */ }
export const VERSION = S.version || '', LANG = S.sprache, SPRACHEN = S.sprachen, LOCALE = { de: 'de-DE', en: 'en-GB' }[LANG] || LANG, KOMMA = LANG === 'en' ? '.' : ',';
document.documentElement.lang = LANG;
const D = new Map(), M = [], cache = new Map(), flucht = (x) => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), MONATE = 'Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember';
for (const [k, v] of Object.entries(S.woerter)) D.set(k, v);
for (const [k, v] of Object.entries(S.woerter)) { const a = k.split('\n'), b = v.split('\n'); if (a.length > 1 && a.length === b.length) a.forEach((x, i) => { if (x.trim() && !D.has(x)) D.set(x, b[i]); }); }
for (const [k, v] of D) {
  const fest = k.replace(/\{\w+\}/g, ''); if (fest === k || k.includes('\n') || (fest.match(/[A-Za-zÄÖÜäöüß]/g) || []).length < 3) continue;
  const da = new Set(); M.push([fest.length, new RegExp(`^${k.split(/(\{\w+\})/).map((x) => { const m = x.match(/^\{(\w+)\}$/); if (!m) return flucht(x); if (da.has(m[1])) return `\\k<f${m[1]}>`; da.add(m[1]); return `(?<f${m[1]}>.+?)`; }).join('')}$`, 's'), v]);
}
M.sort((a, b) => b[0] - a[0]);
const NAMENDE = new RegExp(`^(.+?),? ((?:(?:${MONATE}) )?(?:19|20)\\d\\d|in (?:kWh|€|m³|km|Kd|min|%|L|kg|ct|kWh\/Kd))$`);
const datum = (s) => s.replace(/\b(ab|bis) (?=\d\d\.\d\d\.)/g, (_, m) => `${D.get(m) || m} `).replace(/^(\d\d)\.$/, '$1').replace(/\b(\d\d)\.(\d\d)\.(?=\d{4}\b)/g, '$1/$2/').replace(/\b(\d\d)\.(\d\d)\.(?!\d)/g, '$1/$2').replace(new RegExp(`(^|[^\\wäöüß])(${MONATE})(?= \\d{4}\\b)`, 'g'), (_, a, m) => a + (D.get(m) || m));
/** Text für die Anzeige. Unbekanntes bleibt stehen. */
export function t(s) {
  if (LANG === 'de' || typeof s !== 'string' || !s) return s;
  let r = cache.get(s); if (r !== undefined) return r;
  r = rechne(s); if (cache.size > 20000) cache.clear(); cache.set(s, r); return r;
}
function rechne(s) {
  if (D.has(s)) return D.get(s);
  const k = s.trim(); if (!/[A-Za-zÄÖÜäöüß]{2}/.test(k)) return datum(s);
  if (k !== s) return s.slice(0, s.length - s.trimStart().length) + t(k) + s.slice(s.trimEnd().length);
  if (s.includes('\n')) return s.split(/(\n+)/).map((y, i) => (i % 2 ? y : t(y))).join('');
  for (let i = s.lastIndexOf(', '); i > 0; i = s.lastIndexOf(', ', i - 1)) if (D.has(s.slice(0, i))) return `${D.get(s.slice(0, i))}, ${t(s.slice(i + 2))}`;
  const satz = /[.!?:] +\S/.test(s);
  for (const [n, x, v] of M) { if (satz && n < 12) break; const m = s.match(x); if (m) return v.replace(/\{(\w+)\}/g, (_, n) => t(m.groups[`f${n}`])); }
  const j = s.match(NAMENDE); if (j && t(j[1]) !== j[1]) return `${t(j[1])} ${datum(j[2])}`;
  const w = s.match(/^([^\d(]+?) (\d.*)$/s); if (w && D.has(w[1])) return `${D.get(w[1])} ${t(w[2])}`;
  for (const x of [/((?<=[.!?:]) +)/, /(; )/, /(, )/, /( \()/]) { const l = s.split(x); if (l.length > 1) return l.map((y, i) => (i % 2 ? y : t(y))).join(''); }
  const neu = datum(s); if (neu === s && globalThis.FEHLT) globalThis.FEHLT.add(s); return neu;
}
/** Eingetippte Zahl lesen: 1.234,5 und 1,234.5 und 1234.5 */
export function lies(v) {
  let x = String(v ?? '').trim().replace(/[€\s]/g, ''); if (!x) return null;
  const k = x.lastIndexOf(','), p = x.lastIndexOf('.');
  if (k >= 0 && p >= 0) x = k > p ? x.replaceAll('.', '').replace(',', '.') : x.replaceAll(',', ''); else if (k >= 0) x = LANG === 'en' && /^\d{1,3}(,\d{3})+$/.test(x) ? x.replaceAll(',', '') : x.replace(',', '.'); else if (LANG !== 'en' && /^\d{1,3}(\.\d{3}){2,}$/.test(x)) x = x.replaceAll('.', '');
  return Number.isFinite(Number(x)) ? Number(x) : null;
}
