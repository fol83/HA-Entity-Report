// Zählerauswertung: alle Zähler auf einen Blick, von Hand abgelesene und feste Messgeräte
import { LOCALE } from './sprache.js';
import { api, btn, de, fill, h, icon, mit, seg, tag, tu } from './teile.js';
import { diagramm } from './diagramm.js';
import { roh } from './suche.js';

const M = (j) => Array.from({ length: 12 }, (_, i) => `${j}-${String(i + 1).padStart(2, '0')}`), summe = (z, l) => l.reduce((s, k) => s + (z.monate[k] ?? 0), 0);
let jahr = null, sicht = 'monat';
const zname = (z) => (z.hand ? roh(z.name) : z.name);
export async function zaehlerwerteSeite(main, { noch, gehe, nachweis }) {
  const D = await api('GET', 'api/zaehlerwerte'); if (!noch()) return;
  const Z = D.zaehler, hier = D.heute.slice(0, 4), jetzt = D.heute.slice(0, 7);
  // Zähler ohne einen einzigen Stand erscheinen nur als Hinweis, nicht als leere Kachel
  const voll = Z.filter((z) => !z.hand || z.zeit), W = voll.length ? voll : Z;
  if (!Z.length) { fill(main, h('section', { class: 'panel empty' }, h('h2', {}, 'Noch kein Zähler da'), h('p', { class: 'soft', style: 'max-width:46ch' }, 'Leg einen Zähler zum Ablesen an oder ordne ein Messgerät aus Home Assistant zu. Danach siehst du hier alle nebeneinander.'), btn('Zähler anlegen', () => gehe('zaehler', 'neu'), { cls: 'main', ic: 'plus' }), btn('Messgerät zuordnen', () => gehe('entitaeten'), { ic: 'ziehen' }))); return; }
  const jahre = [...new Set(Z.flatMap((z) => Object.keys(z.monate).map((k) => k.slice(0, 4))))].sort().reverse(); if (!jahre.includes(jahr)) jahr = jahre[0] || hier;
  const box = h('div', { class: 'stack' });
  /** Vergleich nur über Monate, die in beiden Jahren vollständig sind */
  const vergleich = (z) => { const ks = Object.keys(z.monate).sort(), erste = ks[0], letzte = ks.at(-1), l = M(jahr).filter((k) => { const v = `${Number(jahr) - 1}${k.slice(4)}`; return k < jetzt && z.monate[k] !== undefined && z.monate[v] !== undefined && v > erste && (k < letzte || !z.hand); }); const neu = summe(z, l), alt = summe(z, l.map((k) => `${Number(jahr) - 1}${k.slice(4)}`)); return l.length && alt > 0 ? { p: (neu - alt) / alt * 100, l } : null; };
  /** Bei Solarstrom ist mehr gut, beim Ladestrom ist es egal */
  const klasse = (z, p) => (z.id === 'pkw' ? '' : (p > 0) === ['pv', 'einspeisung'].includes(z.id) ? 'gut' : 'schlecht');
  const wort = (v, z) => (!v ? h('span', { class: 'soft' }, 'kein Vorjahr') : Math.abs(v.p) < 0.5 ? 'wie im Vorjahr' : h('span', { class: `wort ${klasse(z, v.p)}` }, `${v.p > 0 ? '↑' : '↓'} ${de(Math.abs(v.p), 0)} %`));
  const alter = (z) => Math.floor((new Date(D.heute) - new Date(z.zeit.slice(0, 10))) / 864e5), faellig = Z.filter((z) => z.hand && (!z.zeit || alter(z) > 35));
  function karte(z) {
    const s = summe(z, M(jahr)), v = vergleich(z), max = Math.max(...M(jahr).map((k) => z.monate[k] || 0), 1e-9), auf = z.hand ? () => gehe('zaehler', z.id) : () => gehe({ strom: 'strom', gas: 'gas', wasser: 'wasser', garten: 'wasser', pkw: 'pkw' }[z.id] || 'pv');
    return h('button', { type: 'button', class: 'panel wkarte', onclick: auf }, h('span', { class: 'row wkopf' }, h('span', { class: 'mark', style: `background:var(--${z.farbe})` }, icon(z.zeichen)), h('span', { class: 'grow' }, h('b', {}, zname(z)), h('small', {}, z.hand ? 'von Hand abgelesen' : roh(z.art)))),
      h('span', { class: 'wzahl' }, mit(s, z.einheit, s < 100 ? 1 : 0)), h('span', { class: 'small' }, wort(v, z), v && Math.abs(v.p) >= 0.5 && h('span', { class: 'soft' }, ' zum Vorjahr')),
      h('span', { class: 'wsaeulen', 'aria-hidden': 'true' }, M(jahr).map((k) => h('i', { style: `height:${Math.max(3, (z.monate[k] || 0) / max * 100)}%;background:var(--${z.farbe});opacity:${z.monate[k] === undefined ? 0.15 : k === jetzt ? 0.5 : 1}` }))),
      h('span', { class: 'small soft' }, z.stand === null || z.stand === undefined ? 'Noch kein Stand' : roh(`${z.stand.toLocaleString(LOCALE, { maximumFractionDigits: 1 })} ${z.standeinheit || z.einheit}`), z.zeit && `, abgelesen am ${tag(z.zeit.slice(0, 10))}`));
  }
  function verlauf() {
    const gr = new Map(); for (const z of W) gr.set(z.einheit, [...(gr.get(z.einheit) || []), z]);
    return [...gr].map(([e, l]) => { const lang = sicht === 'jahr', keys = lang ? [...jahre].reverse() : M(jahr), wert = (z, k) => (lang ? summe(z, M(k)) || null : z.monate[k] ?? null), farben = ['r1', 'r2', 'r3', 'r4', 'r5', 'r6', 'r7', 'r8'], doppelt = new Set(l.map((z) => z.farbe)).size < l.length;
      return h('section', { class: 'panel' }, h('h2', {}, l.length === 1 ? zname(l[0]) : e === 'kWh' ? 'Strom und Energie' : e === 'm³' ? 'Gas und Wasser' : roh(e)), diagramm({ keys, reihen: l.map((z, i) => ({ name: z.name, farbe: doppelt ? farben[i % 8] : z.farbe, werte: keys.map((k) => wert(z, k)) })), vorjahrReihen: !lang && l.length === 1 ? [keys.map((k) => l[0].monate[`${Number(jahr) - 1}${k.slice(4)}`] ?? null)] : undefined, einheit: e, d: 1, art: l.length > 3 ? 'linie' : l.length > 1 ? 'gruppe' : 'saeulen', name: `Zähler ${e}` })); });
  }
  function male() {
    fill(box, h('div', { class: 'row wleiste' }, h('select', { 'aria-label': 'Jahr', onchange: (e) => { jahr = e.target.value; male(); } }, jahre.map((j) => h('option', { value: j, selected: j === jahr }, j))), btn('Zählerstände als PDF', tu(nachweis), { cls: 'small', ic: 'download' }), btn('Ablesen', () => gehe('zaehler'), { cls: 'small main', ic: 'kamera' })),
      faellig.length > 0 && jahr === jahre[0] && h('button', { type: 'button', class: 'note wfaellig', onclick: () => gehe('zaehler', faellig[0].id) }, icon('kamera'), h('span', { class: 'grow' }, faellig.length === 1 ? `${faellig[0].name}: ${faellig[0].zeit ? `Die letzte Ablesung ist ${alter(faellig[0])} Tage her.` : 'Noch nicht abgelesen.'}` : `${faellig.length} Zähler wurden seit über einem Monat nicht abgelesen.`), icon('next')),
      h('div', { class: 'wkarten' }, W.map(karte)),
      h('div', { class: 'row', style: 'justify-content:space-between' }, h('h2', {}, 'Verlauf'), jahre.length > 1 && seg([['monat', 'Je Monat'], ['jahr', 'Je Jahr']], sicht, (k) => { sicht = k; male(); }, 'Darstellung')), verlauf(),
      h('section', { class: 'panel' }, h('h2', {}, `Alle Zähler ${jahr}`), h('div', { class: 'tab' }, h('table', {}, h('thead', {}, h('tr', {}, ['Zähler', 'Verbrauch', 'Schnitt je Monat', 'Höchster Monat', 'Zum Vorjahr'].map((t) => h('th', {}, t)))), h('tbody', {}, W.map((z) => { const l = M(jahr).filter((k) => z.monate[k] !== undefined), voll = l.filter((k) => k < jetzt), top = l.reduce((a, k) => (a === null || z.monate[k] > z.monate[a] ? k : a), null), v = vergleich(z); return h('tr', {}, h('td', {}, zname(z)), h('td', {}, mit(summe(z, l), z.einheit, 1)), h('td', {}, voll.length ? mit(summe(z, voll) / voll.length, z.einheit, 1) : '–'), h('td', {}, top ? roh(`${new Date(`${top}-15`).toLocaleDateString(LOCALE, { month: 'long' })}, ${de(z.monate[top], 1)}`) : '–'), h('td', {}, wort(v, z))); })))), h('p', { class: 'small soft' }, 'Verglichen werden nur Monate, für die es in beiden Jahren Werte gibt.')));
  }
  fill(main, box); male();
}
