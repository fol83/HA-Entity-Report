// Kleiner DOM-Baukasten. Texte laufen immer über textContent.
import { KOMMA, LANG, LOCALE, t as T } from './sprache.js';
export { KOMMA, LANG, T };
const TEXTE = ['placeholder', 'title', 'aria-label', 'alt', 'label'];
export function h(tag, props = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'class') el.className = v;
    else if (k === 'style') el.style.cssText = v;
    else if (['value', 'checked', 'disabled', 'selected', 'hidden'].includes(k)) el[k] = v;
    else el.setAttribute(k, v === true ? '' : TEXTE.includes(k) ? T(v) : v);
  }
  el.append(...(tag === 'textarea' || tag === 'pre' ? kids.flat(9).filter((x) => typeof x === 'string') : sauber(kids))); return el;
}
const sauber = (l) => l.flat(9).filter((x) => x !== null && x !== undefined && x !== false).map((x) => (typeof x === 'string' ? T(x) : x));
export const $ = (s, r = document) => r.querySelector(s);
export const fill = (el, ...kids) => { el.replaceChildren(...sauber(kids)); return el; };
const ICONS = {
  punkte: 'M5 12h.01M12 12h.01M19 12h.01',
  klima: 'M3.500 5.500h17v7.500h-17ZM7 10h10M7.500 16c0 2-1.500 1.800-1.500 3.500M12 16v3.500M16.500 16c0 2 1.500 1.800 1.500 3.500',
  fluss: 'M4 12h5M9 12c4 0 3-6 7-6h4M9 12c4 0 3 6 7 6h4M9 12h11', schloss: 'M6.500 10.500h11v9h-11ZM8.500 10.500V8a3.500 3.500 0 0 1 7 0v2.500', flamme: 'M12 3.500c.5 3.500 5.500 5.500 5.500 10.500a5.500 5.500 0 0 1-11 0c0-2 1-3.500 2-4.500.3 1.200 1 2 1.800 2.200C10 8.500 10.500 5.500 12 3.500Z', tonne: 'M5 7h14M9 7V4.500h6V7M7 7l1 13h8l1-13', schild: 'M12 3.500 19 6v6c0 4.500-3 7.500-7 8.500-4-1-7-4-7-8.500V6Z', kalender: 'M4 6h16v14H4ZM4 10h16M8.500 3.500V8M15.500 3.500V8', baum: 'M12 20.500v-7M12 13.500a5 5 0 1 0 0-10 5 5 0 0 0 0 10ZM8.500 20.500h7',
  batterie: 'M4 8h14v8H4ZM18 10.500h2v3h-2M7 10.500v3M10 10.500v3', warnung: 'M12 4 3.500 19h17ZM12 10v4.500M12 16.800h.01', archiv: 'M4 4.500h16v4H4ZM5.500 8.500V19.500h13V8.500M10 12h4', karte: 'M3.500 5h17v14h-17ZM3.500 9h17M7 12.500h4v3.500H7ZM14 12.500h3.500M14 16h3.500', regler: 'M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6ZM12 3.500v2.500M12 18v2.500M3.500 12H6M18 12h2.500M6 6l1.800 1.800M16.200 16.200 18 18M6 18l1.800-1.800M16.200 7.800 18 6', ziehen: 'M4 5h7v5H4ZM4 14h7v5H4ZM14.500 7.500H20v9h-5.500M17 14l-2.500 2.500L17 19', blitz: 'M12 3.500l1.800 5 5 1.800-5 1.800-1.800 5-1.800-5-5-1.800 5-1.800ZM18.500 15.500l.8 2.200 2.200.8-2.200.8-.8 2.200-.8-2.200-2.200-.8 2.200-.8Z',
  frage: 'M12 3.500a8.500 8.500 0 1 0 0 17 8.500 8.500 0 0 0 0-17ZM9.600 9.700a2.450 2.450 0 1 1 3.500 2.200c-.75.4-1.100.9-1.100 1.700M12 16.600h.01',
  sonne: 'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8ZM12 3v1.500M12 19.500V21M3 12h1.500M19.500 12H21M5.600 5.600l1.100 1.100M17.300 17.300l1.100 1.100M5.600 18.400l1.100-1.100M17.300 6.700l1.100-1.100', uhr: 'M12 3.500a8.500 8.500 0 1 0 0 17 8.500 8.500 0 0 0 0-17ZM12 7.500V12l3 2', person: 'M12 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8ZM4.500 20.500c.6-4 3.700-6 7.500-6s6.900 2 7.500 6', brief: 'M3.500 6h17v12h-17ZM3.500 7l8.500 6.500L20.500 7',
  tank: 'M7 4h10a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2ZM5 12.500c2.300-1.600 4.700-1.600 7 0s4.700 1.600 7 0', undo: 'M8.500 5 4 9.500 8.500 14M4 9.500h10a5 5 0 0 1 0 10h-3',
  fenster: 'M5 3.500h14v17H5ZM12 3.500v17M5 12h14', euro: 'M17.500 7a6.500 6.500 0 1 0 0 10M4.500 10.500h8M4.500 13.500h8', haken: 'm5 12.500 4.500 4.500L19 7', werkzeug: 'M14.500 6.500a4 4 0 0 1 5-2.500l-2.500 2.500.5 1.500 1.500.5L21.500 6a4 4 0 0 1-5.500 4.800L8 19a2 2 0 0 1-3-3l8.200-8a4 4 0 0 1 1.300-1.500Z', stern: 'm12 3.500 2.600 5.400 5.900.8-4.300 4.100 1 5.900L12 16.900l-5.200 2.800 1-5.900L3.500 9.700l5.900-.8Z',
  grid: 'M4 5h7v6H4ZM13 5h7v6h-7ZM4 13h7v6H4ZM13 13h7v6h-7Z', home: 'M4 11.500 12 4.500l8 7V20h-5.500v-5.500h-5V20H4Z', gear: 'M4 7h9M17 7h3M4 17h3M11 17h9M15 9.200a2.200 2.200 0 1 0 0-4.400 2.200 2.200 0 0 0 0 4.400ZM9 19.200a2.200 2.200 0 1 0 0-4.400 2.200 2.200 0 0 0 0 4.400Z',
  bericht: 'M5 3.500h14v17H5ZM8.500 8h7M8.500 11.500h7M8.500 15h4', bolt: 'M13 3 5 14h6l-1 7 8-11h-6Z', gas: 'M12 3.500c.5 3.500 5.500 5.500 5.500 10.500a5.500 5.500 0 0 1-11 0c0-2 1-3.500 2-4.500.3 1.200 1 2 1.800 2.200C10 8.500 10.500 5.500 12 3.500Z', wasser: 'M12 3.500s6 6.300 6 10.700a6 6 0 0 1-12 0C6 9.800 12 3.500 12 3.500ZM9 14.500a3 3 0 0 0 3 3',
  auto: 'M4 16.500v-4l2-5.500h12l2 5.500v4ZM4 12.500h16M7 16.500v2M17 16.500v2M7.500 14.500h.01M16.500 14.500h.01', close: 'm6 6 12 12M18 6 6 18', hoch: 'm5 15 7-7 7 7', runter: 'm5 9 7 7 7-7', back: 'M15 5l-7 7 7 7', next: 'm9 5 7 7-7 7', trash: 'M4.500 7h15M9.500 7V4.500h5V7M6.500 7l1 13h9l1-13M10 11v5M14 11v5', download: 'M12 4v11m-4.500-4.500L12 15l4.500-4.500M5 19.500h14', share: 'M12 15V4M8 7.500 12 4l4 3.500M6 11H5v9h14v-9h-1', plus: 'M12 5v14M5 12h14', chart: 'M4 20h16M6.500 16.500v-5M11 16.500V6M15.500 16.500V9M20 16.500v-3', zaehler: 'M12 20.500a8.500 8.500 0 1 0 0-17 8.500 8.500 0 0 0 0 17ZM12 12l3.500-3.500M7.500 12h.01M12 7.500h.01', kamera: 'M4 8h3.500L9 5.500h6L16.500 8H20a1 1 0 0 1 1 1v9.500a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1Zm8 9a3.700 3.700 0 1 0 0-7.400 3.700 3.700 0 0 0 0 7.400Z', bilder: 'M7 4h13v13H7ZM4 8v12h12M7 14l4-4 5 5 2-2 2 2', edit: 'M4 20l1-4L16 5l3 3L8 19ZM14 7l3 3', waerme: 'M6 6v12M10 6v12M14 6v12M18 6v12M4 9h16M4 15h16', formel: 'M18 5H6l6 7-6 7h12', liste: 'M9 6h11M9 12h11M9 18h11M4.500 6h.01M4.500 12h.01M4.500 18h.01', linie: 'M4 20h16M4 15l5-5 4 3.500L20 6', kreis: 'M12 3.500a8.500 8.500 0 1 0 8.500 8.500H12ZM15.500 4.200a8.500 8.500 0 0 1 4.500 4.600h-4.500Z', rang: 'M4 6h14M4 12h9M4 18h5', tabelle: 'M4 5h16v14H4ZM4 10h16M4 14.500h16M10 5v14', text: 'M5 6.500V5h14v1.500M12 5v14M9.500 19h5', griff: 'M9 6h.01M15 6h.01M9 12h.01M15 12h.01M9 18h.01M15 18h.01', undo: 'M8.500 5 4 9.500 8.500 14M4 9.500h10a5.500 5.500 0 0 1 0 11h-3', redo: 'm15.500 5 4.500 4.500-4.500 4.500M20 9.500H10a5.500 5.500 0 0 0 0 11h3', kopie: 'M9 9h11v11H9ZM15 9V4H4v11h5', geraet: 'M5 4.500h14v6H5ZM5 13.500h14v6H5ZM8 7.500h.01M8 16.500h.01', suche: 'M11 17.500a6.500 6.500 0 1 0 0-13 6.500 6.500 0 0 0 0 13ZM20 20l-4.300-4.300', hoch: 'm6 14 6-6 6 6', ordner: 'M3.500 6h6l2 2.500h9v10h-17Z', neu: 'M19.500 12a7.500 7.500 0 1 1-2.200-5.300L20 9M20 4.500V9h-4.500',
};
export function icon(n) { const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), p = document.createElementNS(s.namespaceURI, 'path'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('class', 'icon'); s.setAttribute('aria-hidden', 'true'); p.setAttribute('d', ICONS[n]); s.append(p); return s; }
export const btn = (t, onclick, { cls = '', ic, type = 'button', ...r } = {}) => h('button', { type, class: `btn ${cls}`, onclick, ...r }, ic && icon(ic), h('span', {}, t));
export const iconBtn = (ic, t, onclick, r = {}) => h('button', { type: 'button', class: 'ibtn', 'aria-label': t, title: t, onclick, ...r }, icon(ic));
export const seg = (l, cur, wahl, name) => h('div', { class: 'seg', role: 'group', 'aria-label': name }, l.map(([k, t]) => h('button', { type: 'button', 'aria-pressed': String(k === cur), onclick: () => k !== cur && wahl(k) }, t)));
export const schalter = (t, klein, an, onchange) => h('label', { class: 'switch' }, h('span', {}, t, klein && h('small', {}, klein)), h('input', { type: 'checkbox', checked: an, onchange: onchange && ((e) => onchange(e.target.checked)) }));

export async function api(method, url, body) {
  let r;
  try { r = await fetch(url, { method, headers: body === undefined ? {} : { 'Content-Type': 'application/json' }, body: body === undefined ? undefined : JSON.stringify(body) }); } catch { throw new Error('Keine Verbindung zur App.'); }
  const d = await r.json().catch(() => null);
  if (!r.ok) throw new Error(d?.error || 'Die App antwortet nicht.');
  return d;
}
let uhr;
/** aktion: [Beschriftung, Funktion], zum Beispiel zum Rückgängigmachen */
export function toast(text, bad, aktion) {
  let t = $('#toast');
  if (!t) document.body.append(t = h('div', { id: 'toast', role: 'status', popover: 'manual' }));
  t.textContent = T(text); t.className = bad ? 'bad' : ''; if (aktion) t.append(h('button', { type: 'button', onclick: tu(async () => { t.classList.remove('on'); await aktion[1](); }) }, aktion[0]));
  try { t.hidePopover?.(); t.showPopover?.(); } catch { /* ältere Browser */ }
  t.classList.add('on'); clearTimeout(uhr); uhr = setTimeout(() => { t.classList.remove('on'); try { t.hidePopover?.(); } catch { /* egal */ } }, aktion ? 8000 : bad ? 5000 : 2600);
}
/** Knopf sperren, solange die Aktion läuft, und Fehler als Hinweis zeigen */
export const tu = (fn) => async (e) => { const b = e?.currentTarget; if (b?.tagName === 'BUTTON') b.disabled = true; try { return await fn(e); } catch (x) { console.error(x); toast(x.message, true); } finally { if (b?.tagName === 'BUTTON') b.disabled = false; } };
export function sheet(titel, ...body) {
  const d = h('dialog', { class: 'sheet', 'aria-label': titel }, h('div', { class: 'sheet-in' }, h('header', {}, h('h2', {}, titel), iconBtn('close', 'Schließen', () => d.close())), body));
  d.addEventListener('click', (e) => { if (e.target === d) d.close(); }); d.addEventListener('close', () => d.remove());
  document.body.append(d); d.showModal(); return d;
}
export const frage = (titel, text, ja) => new Promise((ok) => { let j = false; const d = sheet(titel, h('p', {}, text), h('div', { class: 'two' }, btn('Abbrechen', () => d.close()), btn(ja, () => { j = true; d.close(); }, { cls: 'danger' }))); d.addEventListener('close', () => ok(j)); });

/** Liste, in der man mehrere Einträge auswählen und zusammen löschen kann */
export function mehrfach(titel, knopf, l, zeile, name, loesche, leer) {
  const box = h('section', { class: 'panel liste' }), an = new Set(); let wahl = false;
  const mal = () => fill(box, h('header', {}, h('h2', {}, titel), h('div', { class: 'row' }, l.length > 1 && btn(wahl ? 'Abbrechen' : 'Auswählen', () => { wahl = !wahl; an.clear(); mal(); }, { cls: 'small' }), !wahl && knopf)),
    !l.length ? leer : !wahl ? l.map(zeile) : [l.map((x) => h('label', { class: 'step mwahl' }, h('input', { type: 'checkbox', checked: an.has(x), onchange: (e) => { if (e.target.checked) an.add(x); else an.delete(x); mal(); } }), h('span', { class: 'grow' }, h('b', {}, name(x))))),
      h('div', { class: 'two' }, btn(an.size === l.length ? 'Keine auswählen' : 'Alle auswählen', () => { if (an.size === l.length) an.clear(); else l.forEach((x) => an.add(x)); mal(); }), btn(an.size ? `${an.size} löschen` : 'Löschen', tu(() => loesche([...an])), { cls: 'danger', ic: 'trash', disabled: !an.size }))]);
  mal(); return box;
}

/* Zahlen und Daten */
export const de = (x, d = 2) => (x === null || x === undefined ? '–' : (Math.abs(x) < 0.5 * 10 ** -d ? 0 : x).toLocaleString(LOCALE, { minimumFractionDigits: d, maximumFractionDigits: d }));
export const mit = (x, e, d = 0) => (x === null || x === undefined ? '–' : `${de(x, d)} ${e}`);
export const eur = (x, d = 2) => mit(x, '€', d);
export const MON = ['Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember'].map(T);
export const tag = (s) => s.split('-').reverse().join(LANG === 'de' ? '.' : '/'), kurztag = (s) => (LANG === 'de' ? tag(s).slice(0, 6) : tag(s).slice(0, 5));
const WTAG = ['Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag', 'Samstag', 'Sonntag'];
export const marke = (k) => (k.length === 4 ? k : k[0] === 'w' ? WTAG[k[1]] : k[0] === 'h' ? `${Number(k.slice(1))} bis ${Number(k.slice(1)) + 1} Uhr` : k.length === 7 ? `${MON[k.slice(5) - 1]} ${k.slice(0, 4)}` : new Date(`${k}T12:00`).toLocaleDateString(LOCALE, { weekday: 'short', day: 'numeric', month: 'long', year: 'numeric' }));
export const kurz = (k) => (k.length === 4 ? k.slice(2) : k[0] === 'w' ? T(WTAG[k[1]]).slice(0, 2) : k[0] === 'h' ? String(Number(k.slice(1))) : k.length === 7 ? MON[k.slice(5) - 1].slice(0, 3) : String(Number(k.slice(8))));
