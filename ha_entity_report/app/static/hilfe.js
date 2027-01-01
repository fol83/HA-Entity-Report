// Hilfe: liest hilfe/<sprache>.md. Kapitel beginnen mit „## [kennung] Titel“, Gruppen mit „# “.
import { LANG, api, btn, fill, h, icon, sheet } from './teile.js';
import { VERSION } from './sprache.js';
import { TOUREN, starte } from './touren.js';
const roh = (s) => document.createTextNode(s), BILD = 's/hilfe/';
let text;
/** **fett** und `Kennung` in einer Zeile */
const zeile = (s) => s.split(/(\*\*.+?\*\*|`.+?`)/).filter(Boolean).map((x) => (x.startsWith('**') ? h('b', {}, roh(x.slice(2, -2))) : x.startsWith('`') ? h('code', {}, roh(x.slice(1, -1))) : roh(x)));
function bild(alt, src) {
  const i = h('img', { src: BILD + src, loading: 'lazy' }); i.alt = alt;
  i.addEventListener('error', () => i.parentElement?.remove());
  const b = h('button', { type: 'button', class: 'hbild', onclick: () => { const g = h('img', { src: BILD + src }); g.alt = alt; sheet('Bild', h('div', { class: 'hgross' }, g), h('p', { class: 'small soft' }, roh(alt))); } }, i); b.setAttribute('aria-label', alt); return b;
}
function absatz(md) {
  return md.trim().split(/\n\n+/).map((b) => {
    const l = b.split('\n'), m = b.match(/^!\[([^\]]*)\]\(([^)]+)\)$/);
    if (m) return bild(m[1], m[2]);
    if (l[0].startsWith('|')) { const r = l.map((x) => x.slice(1, -1).split('|').map((y) => y.trim())); return h('div', { class: 'tab' }, h('table', { class: 'htab' }, h('thead', {}, h('tr', {}, r[0].map((x) => h('th', {}, zeile(x))))), h('tbody', {}, r.slice(2).map((z) => h('tr', {}, z.map((x) => h('td', {}, zeile(x)))))))); }
    if (l.every((x) => x.startsWith('- '))) return h('ul', {}, l.map((x) => h('li', {}, zeile(x.slice(2)))));
    if (l.every((x) => /^\d+\. /.test(x))) return h('ol', {}, l.map((x) => h('li', {}, zeile(x.replace(/^\d+\. /, '')))));
    return h('p', {}, zeile(l.join(' ')));
  });
}
/** Vollständige Lizenztexte, erst beim Aufklappen geladen */
const lizenzen = () => [['GNU AGPL-3.0', 'AGPL-3.0'], ['Bausteine anderer', 'DRITTE']].map(([n, d]) => { const p = h('pre', { class: 'lizenz' }); return h('details', { ontoggle: async (e) => { if (e.target.open && !p.textContent) { const r = await fetch(`s/lizenz/${d}.txt`); p.textContent = r.ok ? await r.text() : '–'; } } }, h('summary', {}, n), p); });
async function lade() {
  if (!text) { let r = await fetch(`${BILD}${LANG}.md`); if (!r.ok) r = await fetch(`${BILD}en.md`); if (!r.ok) throw new Error('Das Handbuch konnte nicht geladen werden.'); text = await r.text(); }
  return text.split(/^# /m).slice(1).map((g) => { const [kopf, ...l] = g.split(/^## /m); return { name: kopf.trim(), kapitel: l.map((t) => { const i = t.indexOf('\n'), m = t.slice(0, i).match(/^\[([\w-]+)\] (.*)$/); return { id: m[1], name: m[2], md: t.slice(i + 1) }; }) }; });
}
export async function hilfeSeite(main, { noch, welcher, zeit }) {
  const G = await lade(); if (!noch()) return;
  const suche = h('input', { type: 'search', placeholder: 'Hilfe durchsuchen', 'aria-label': 'Hilfe durchsuchen' }), zu = (id) => document.getElementById(`h-${id}`)?.scrollIntoView({ block: 'start' });
  const teile = [], verz = h('nav', { class: 'hverz', 'aria-label': 'Inhalt' }), leer = h('p', { class: 'soft', hidden: true }, 'Dazu steht nichts im Handbuch. Versuch ein anderes Wort.');
  const inhalt = G.map((g) => {
    const links = [], l = g.kapitel.map((k) => { const el = h('section', { class: 'panel hkap', id: `h-${k.id}` }, h('h2', {}, roh(k.name)), absatz(k.md), k.id === 'lizenzen' && lizenzen()), a = h('a', { href: `#/hilfe/${zeit}/${k.id}`, onclick: (e) => { e.preventDefault(); history.replaceState(null, '', e.currentTarget.href); zu(k.id); } }, roh(k.name)); links.push(a); teile.push([`${k.name} ${k.md}`.toLowerCase(), el, a]); return el; });
    const kopf = h('h2', { class: 'hgruppe' }, roh(g.name)); const v = h('div', {}, h('b', {}, roh(g.name)), links); verz.append(v); return h('div', { class: 'stack hblock' }, kopf, l);
  });
  const touren = h('section', { class: 'panel stack htouren' }, h('h2', {}, 'Schritt für Schritt erklärt'), h('p', { class: 'soft' }, 'Eine Tour führt dich durch die App und zeigt auf die passenden Stellen.'), h('div', { class: 'aliste' }, Object.entries(TOUREN).map(([k, t]) => h('button', { type: 'button', class: 'awahl', onclick: () => starte(k) }, h('span', { class: 'mark' }, icon('next')), h('span', { class: 'grow' }, h('b', {}, t.name), h('small', {}, t.info))))));
  suche.addEventListener('input', () => {
    const w = suche.value.toLowerCase().split(/\s+/).filter(Boolean); let n = 0;
    for (const [t, el, a] of teile) { const ja = w.every((x) => t.includes(x)); el.hidden = a.hidden = !ja; n += ja; }
    document.querySelectorAll('.hblock').forEach((b, i) => { const x = !b.querySelector('.hkap:not([hidden])'); b.hidden = x; verz.children[i].hidden = x; }); touren.hidden = main.querySelector('details').hidden = w.length > 0; leer.hidden = n > 0;
  });
  fill(main, h('div', { class: 'row hsuche' }, h('div', { class: 'grow' }, suche), btn('Drucken', () => print(), { cls: 'small', ic: 'bericht' })), touren, h('details', { class: 'panel', open: innerWidth > 900 }, h('summary', {}, 'Inhalt'), verz), leer, inhalt, version());
  if (welcher) setTimeout(() => zu(welcher), 60);
}
/** Welche Hilfe passt zu welcher Seite: [Kapitel, Tour] */
const ZU = { zuhause: ['zuhause', 'aufbau'], aenderungen: ['aenderungen'], modern: ['modern', 'versprechen'], sonne: ['sonne'], split: ['split'], topologie: ['topologie'], dashboard: ['dashboard'], archiv: ['archiv'], zaehlerwerte: ['zaehlerwerte'], einstellungen: ['auswahl', 'einrichten'], entitaeten: ['entitaeten'], baukasten: ['baukasten'], uebersicht: ['ueberblick', 'rundgang'], strom: ['auswerten', 'rundgang'], gas: ['auswerten', 'rundgang'], wasser: ['auswerten', 'rundgang'], pkw: ['firmenwagen'], pv: ['solar'], heizung: ['heizung'], klima: ['raumklima'], zaehler: ['zaehler', 'zaehler'], kosten: ['kosten', 'kosten'], berichte: ['erstellen', 'bericht'], entwerfen: ['designer', 'bericht'], entwurf: ['designer'], vorlagen: ['vorlagen', 'bericht'], neu: ['einrichtung', 'bericht'], einrichtung: ['auswahl', 'einrichten'], grunddaten: ['grunddaten', 'einrichten'], quellen: ['messgeraete', 'einrichten'], preise: ['preise', 'einrichten'], automatik: ['automatik', 'einrichten'] };
export function hilfeZu(seite, zeit) {
  const [k, t] = ZU[seite] || ['designer'], kapitel = () => { location.hash = `#/hilfe/${zeit}/${k}`; };
  if (!t) return kapitel();
  const d = sheet('Hilfe zu dieser Seite', h('div', { class: 'aliste' }, h('button', { type: 'button', class: 'awahl', onclick: () => { d.close(); starte(t); } }, h('span', { class: 'mark' }, icon('next')), h('span', { class: 'grow' }, h('b', {}, 'Zeig es mir'), h('small', {}, TOUREN[t].info))), h('button', { type: 'button', class: 'awahl', onclick: () => { d.close(); kapitel(); } }, h('span', { class: 'mark' }, icon('bericht')), h('span', { class: 'grow' }, h('b', {}, 'Im Handbuch nachlesen'), h('small', {}, 'Mit Suche und Bildern')))));
}
const version = () => VERSION && h('p', { class: 'small soft version' }, `HA Entity Report, Version ${VERSION}`);
/** Sprache der Oberfläche und der Berichte */
export async function sprachwahl() {
  const s = await api('GET', 'api/sprache'), wahl = (feld, wert, leer) => h('select', { onchange: async (e) => { await api('PUT', 'api/sprache', { [feld]: e.target.value }); location.reload(); } }, h('option', { value: '' }, leer), Object.entries(s.sprachen).map(([k, n]) => { const o = h('option', { value: k, selected: k === wert }); o.textContent = n; return o; }));
  return h('section', { class: 'panel stack' }, h('h2', {}, 'Sprache'), h('label', { class: 'f' }, 'Oberfläche', wahl('sprache', s.gewaehlt, 'Wie in Home Assistant')), h('label', { class: 'f' }, 'Berichte', h('small', {}, 'Gilt für PDF und Excel. Im Designer kannst du sie je Bericht ändern.'), wahl('bericht', s.bericht, 'Wie die Oberfläche')), version());
}
