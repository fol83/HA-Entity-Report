// Geführte Touren: Eine Karte erklärt Schritt für Schritt, ein Rahmen zeigt auf die Stelle. Die Seite bleibt bedienbar.
import { T, btn, fill, h, iconBtn } from './teile.js';
import { touren } from './touren-texte.js';
export const TOUREN = touren(T);
let jetzt = null, karte, ring, takt, war = '';
const sichtbar = (el) => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
function zeige() {
  const s = TOUREN[jetzt.key].schritte[jetzt.i], el = [...document.querySelectorAll(s.auf)].find(sichtbar), zu = document.querySelector('dialog[open]');
  karte.hidden = Boolean(zu); ring.hidden = !el || Boolean(zu); if (!el || zu) return;
  const m = `${jetzt.key}${jetzt.i}`, unten = innerHeight - karte.offsetHeight - 40;
  if (war !== m && !document.querySelector('main.laedt')) { war = m; const r = el.getBoundingClientRect(), oben = (document.querySelector('.bar')?.getBoundingClientRect().bottom || 0) + 16; if (!el.closest('.bar, .side, .adock') && (r.top < oben || r.bottom > unten)) scrollBy({ top: r.top - Math.max(oben, (oben + unten - r.height) / 2), behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); }
  const r = el.getBoundingClientRect(), o = Math.max(4, r.top - 6), l = Math.max(4, r.left - 6);
  Object.assign(ring.style, { left: `${l}px`, top: `${o}px`, width: `${Math.min(innerWidth - 4, r.right + 6) - l}px`, height: `${Math.min(innerHeight - 4, r.bottom + 6) - o}px` });
  karte.classList.toggle('hoch', Boolean(el.closest('.adock')));
}
export function beende() { clearInterval(takt); removeEventListener('scroll', zeige); karte?.remove(); ring?.remove(); karte = ring = jetzt = null; }
function schritt(i) {
  const t = TOUREN[jetzt.key], s = t.schritte[i], z = location.hash.split('/')[2] || ''; jetzt.i = i; war = '';
  if (location.hash.split('/')[1] !== s.geh) location.hash = `#/${s.geh}/${z}`;
  const letzter = i === t.schritte.length - 1, titel = h('b', { tabindex: '-1' }, t.name);
  fill(karte, h('div', { class: 'row', style: 'flex-wrap:nowrap' }, h('div', { class: 'grow' }, titel, h('p', { class: 'small soft' }, `Schritt ${i + 1} von ${t.schritte.length}`)), iconBtn('close', 'Tour beenden', beende)), h('p', { 'aria-live': 'polite' }, s.text),
    h('div', { class: 'row' }, i > 0 && btn('Zurück', () => schritt(i - 1), { cls: 'small' }), h('span', { class: 'grow' }), btn(letzter ? 'Fertig' : 'Weiter', () => (letzter ? beende() : schritt(i + 1)), { cls: 'small main' })));
  titel.focus({ preventScroll: true }); zeige();
}
export function starte(key) {
  if (!TOUREN[key]) return; beende(); jetzt = { key, i: 0 };
  ring = h('div', { class: 'tourring', 'aria-hidden': 'true', hidden: true }); karte = h('section', { class: 'tourkarte', 'aria-label': 'Tour' }); document.body.append(ring, karte);
  takt = setInterval(zeige, 250); addEventListener('scroll', zeige, { passive: true }); schritt(0);
}
