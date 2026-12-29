// Gemeinsame Suche im Gerätebaum: Text, Bereich, Label und Integration, wie auf der Seite „Entitäten“
import { LOCALE } from './sprache.js';
import { btn, h, icon } from './teile.js';

/** Namen aus Home Assistant werden nie übersetzt */
export const roh = (s) => document.createTextNode(s ?? '');
/** Aktueller Wert neben einer Entität, sonst nur die Einheit */
export const jetzt = (x) => (x.jetzt === undefined ? h('small', {}, x.einheit) : ['unavailable', 'unknown', ''].includes(x.jetzt) ? h('small', { class: 'weg' }, 'nicht erreichbar') : h('small', { class: 'jetzt' }, roh(`${/^-?\d+(\.\d+)?$/.test(x.jetzt) ? Number(x.jetzt).toLocaleString(LOCALE, { maximumFractionDigits: 2 }) : x.jetzt.slice(0, 24)} ${x.je || ''}`.trim())));
export const neueSuche = () => ({ q: '', bereich: '', label: '', integration: '', offen: false });
export const sucht = (S) => Boolean(S.q.trim() || S.bereich || S.label || S.integration);
const FELDER = [['bereich', 'Bereich'], ['label', 'Label'], ['integration', 'Integration']];
const von = (k, g, w) => (k === 'bereich' ? [g.name] : k === 'label' ? w.labels || [] : w.integration ? [w.integration] : []);

/** Nur was zur Suche passt, leere Geräte und Bereiche fallen weg */
export function trefferBaum(baum, S, erlaubt = () => true, ohne = '') {
  const w = S.q.trim().toLowerCase().split(/\s+/).filter(Boolean);
  return (baum || []).map((g) => ({ ...g, geraete: g.geraete.map((d) => ({ ...d, werte: d.werte.filter((x) => erlaubt(x) && FELDER.every(([k]) => k === ohne || !S[k] || von(k, g, x).includes(S[k])) && (!w.length || w.every((y) => `${g.name} ${d.name} ${x.name} ${x.id} ${(x.labels || []).join(' ')}`.toLowerCase().includes(y)))) })).filter((d) => d.werte.length) })).filter((g) => g.geraete.length);
}
/** Suchfeld mit aufklappbaren Filtern. baum: Funktion, weil er erst später geladen ist */
export function suchkopf(S, baum, mal, { platz = 'Gerät oder Wert suchen', erlaubt } = {}) {
  const filter = h('div', { class: 'sfilter', hidden: !S.offen });
  const zahl = () => FELDER.filter(([k]) => S[k]).length, knopf = btn('Filter', () => { S.offen = !S.offen; filter.hidden = !S.offen; zeichne(); }, { cls: 'small', 'aria-expanded': String(S.offen) });
  function zeichne() {
    knopf.setAttribute('aria-expanded', String(S.offen)); knopf.lastChild.textContent = zahl() ? `Filter (${zahl()})` : 'Filter'; if (!S.offen) return;
    filter.replaceChildren(...FELDER.map(([k, name]) => {
      const n = {}; for (const g of trefferBaum(baum(), S, erlaubt, k)) for (const d of g.geraete) for (const x of d.werte) for (const w of von(k, g, x)) n[w] = (n[w] || 0) + 1;
      if (S[k] && !n[S[k]]) n[S[k]] = 0; if (!Object.keys(n).length) return '';
      const l = Object.keys(n); if (k !== 'bereich') l.sort((a, b) => a.localeCompare(b));
      return h('select', { 'aria-label': name, onchange: (e) => { S[k] = e.target.value; zeichne(); mal(); } }, h('option', { value: '' }, `${name}: alle`), l.map((w) => { const o = h('option', { value: w, selected: S[k] === w }); o.append(roh(`${w} (${n[w]})`)); return o; }));
    }), zahl() ? btn('Filter löschen', () => { S.bereich = S.label = S.integration = ''; zeichne(); mal(); }, { cls: 'small' }) : '');
  }
  zeichne();
  return h('div', { class: 'skopf' }, h('div', { class: 'szeile' }, h('div', { class: 'esuche' }, icon('suche'), h('input', { type: 'search', placeholder: platz, 'aria-label': platz, value: S.q, oninput: (e) => { S.q = e.target.value; zeichne(); mal(); } })), knopf), filter);
}
