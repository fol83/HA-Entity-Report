import { VERSION } from './sprache.js';
import { KOMMA, $, api, btn, de, eur, fill, frage, h, icon, iconBtn, kurztag, marke, mit, schalter, seg, sheet, tag, toast, tu } from './teile.js';
import { diagramm, rang } from './diagramm.js';
import { zaehlerSeite } from './zaehler.js';
import { baukastenSeite } from './baukasten.js';
import { ansehen, berichtsliste, designer, loescheEntwuerfe, neuerEntwurf } from './entwurf.js';
import { archivSeite, bildchen, teile } from './archiv.js';
import { zaehlerwerteSeite } from './zaehlerwerte.js';
import { schnellsuche } from './schnellsuche.js';
import { vorlagenSeite } from './vorlagen.js';
import { zuordnen } from './messgeraete.js';
import { grunddatenSeite } from './grunddaten.js';
import { kostenSeite } from './kosten.js';
import { klimaSeite } from './klima.js';
import { entitaetenSeite } from './entitaeten.js';
import { KARTE, dashboardSeite, karte } from './karte.js';
import { anlageFelder, dcFragen, plaetze, ratDc, setzeOptionen } from './anlagen.js';
import { gewaehlt, hat, setzeAus, setzeOffen, setzeThemen, sichtbar, startseite, THEMEN, themenSheet, vorlagePasst } from './themen.js';
import { zuhauseSeite } from './zuhause.js';
import { topologieSeite } from './topologie.js';
import { aenderungenSeite } from './aenderungen.js';
import { modernSeite } from './modern.js';
import { sonneSeite } from './sonne.js';
import { splitSeite } from './split.js';
import { automatikSeite, planFuer } from './plan.js';
import { hilfeSeite, hilfeZu, sprachwahl } from './hilfe.js';
import { assistentSeite, naechster, schrittliste } from './assistent.js';

const app = $('#app');
const ALLES = {
  uebersicht: { name: 'Übersicht', haupt: 'summe_eur', ber: ['strom', 'gas', 'wasser', 'pkw'], kosten: [['Strom', 'strom', 'strom_eur'], ['Frischwasser', 'fw', 'fw_eur'], ['Abwasser', 'aw', 'aw_eur'], ['Gas', 'gas', 'gas_eur']], spalten: [['Strom', 'strom_kwh', 'kWh', 0], ['Gas', 'gas_m3', 'm³', 1], ['Wasser', 'wasser_m3', 'm³', 1], ['Strom', 'strom_eur', '€', 2], ['Gas', 'gas_eur', '€', 2], ['Wasser', 'wasser_eur', '€', 2], ['Summe', 'summe_eur', '€', 2]] },
  strom: { name: 'Strom', haupt: 'strom_eur', ber: ['strom'], kosten: [['Haushalt', 'haus', 'haus_eur'], ['Ladestrom', 'pkw', 'pkw_eur']], menge: ['kWh', 1, [['Haushalt', 'haus', 'haus_kwh'], ['Ladestrom', 'pkw', 'pkw_kwh']]], spalten: [['Netzbezug', 'strom_kwh', 'kWh', 1], ['Ladestrom', 'pkw_kwh', 'kWh', 1], ['Balkon-PV', 'pv_kwh', 'kWh', 1], ['Einspeisung', 'einsp_kwh', 'kWh', 1], ['Haushalt', 'haus_eur', '€', 2], ['Ladestrom', 'pkw_eur', '€', 2], ['Gesamt', 'strom_eur', '€', 2]] },
  gas: { name: 'Gas', haupt: 'gas_eur', ber: ['gas'], kosten: [['Gas', 'gas', 'gas_eur']], menge: ['kWh', 0, [['Gas', 'gas', 'gas_kwh']]], spalten: [['Verbrauch', 'gas_m3', 'm³', 1], ['Energie', 'gas_kwh', 'kWh', 0], ['Heizgradtage', 'hgt', 'Kd', 0], ['je Heizgradtag', 'kwh_hgt', 'kWh', 2], ['Kosten', 'gas_eur', '€', 2]] },
  wasser: { name: 'Wasser', haupt: 'wasser_eur', ber: ['wasser'], kosten: [['Frischwasser', 'fw', 'fw_eur'], ['Abwasser', 'aw', 'aw_eur']], menge: ['m³', 2, [['Wasser', 'wasser', 'wasser_m3']]], spalten: [['Verbrauch', 'wasser_m3', 'm³', 2], ['Frischwasser', 'fw_eur', '€', 2], ['Abwasser', 'aw_eur', '€', 2], ['Gesamt', 'wasser_eur', '€', 2]] },
  pkw: { name: 'Firmenwagen', haupt: 'erst_eur', ber: ['pkw'], kosten: [['Erstattung', 'pkw', 'erst_eur']], menge: ['kWh', 2, [['Ladestrom', 'pkw', 'pkw_kwh']]], spalten: [['Ladestrom', 'pkw_kwh', 'kWh', 2], ['Erstattung', 'erst_eur', '€', 2], ['Gefahren', 'km', 'km', 0]] },
};
/** Aufbau der Standardseiten ohne die Werte, die nicht ausgewählt sind */
let B = ALLES;
function ordne(b) {
  basis = b; setzeThemen(b.themen); setzeOffen(b.aenderungen); setzeOptionen(b.optionen); const privat = b.optionen?.privat; BERNAME.pkw = privat ? 'E-Auto' : 'Firmenwagen'; NAV[0].subs.find(([k]) => k === 'pkw')[1] = BERNAME.pkw; setzeAus(b.ausgeblendet); const weg = new Set(b.weg || []), ja = (f) => !weg.has(f) && !(f.startsWith('haus_') && weg.has('pkw_kwh'));
  B = !weg.size ? ALLES : Object.fromEntries(Object.entries(ALLES).map(([k, x]) => [k, { ...x, ber: x.ber.filter((y) => hat(y)), kosten: k === 'strom' && weg.has('pkw_kwh') ? [['Strom', 'strom', 'strom_eur']] : x.kosten.filter((y) => !weg.has(y[2])), menge: k === 'strom' && weg.has('pkw_kwh') ? ['kWh', 1, [['Strom', 'strom', 'strom_kwh']]] : x.menge && [x.menge[0], x.menge[1], x.menge[2].filter((y) => !weg.has(y[2]))], spalten: x.spalten.filter((y) => ja(y[1])) }]));
  if (privat) B = { ...B, pkw: { ...B.pkw, name: 'E-Auto', haupt: 'pkw_eur', kosten: [['Ladekosten', 'pkw', 'pkw_eur']], menge: ALLES.pkw.menge, spalten: [['Ladestrom', 'pkw_kwh', 'kWh', 2], ['Kosten', 'pkw_eur', '€', 2], ['Gefahren', 'km', 'km', 0]] } };
  return b;
}
/** Seiten, die nur aus Bausteinen bestehen und sich nach den Geräten richten */
const TSEITE = { pv: 'Solaranlage', heizung: 'Heizung' };
const bereiche = () => Object.entries(BERNAME).filter(([k]) => hat(k));
const ZEICHEN = { strom: 'bolt', gas: 'gas', wasser: 'wasser', pkw: 'auto' }, BERNAME = { strom: 'Strom', gas: 'Gas', wasser: 'Wasser', pkw: 'Firmenwagen' };
// Menü: oben anlegen und zuordnen, dann ansehen, unten einstellen. subs: [Seite, Name, Zeichen, Farbe, Kennung]
const NAV = [
  { key: 'neben', name: 'Auswertungen', kurz: 'Auswerten', ic: 'chart', subs: [['zuhause', 'Mein Zuhause', 'home', 'aw'], ['uebersicht', 'Übersicht', 'grid'], ['strom', 'Strom', 'bolt', 'strom'], ['pv', 'Solaranlage', 'sonne', 'pv'], ['heizung', 'Heizung', 'waerme', 'waerme'], ['gas', 'Gas', 'gas', 'gas'], ['wasser', 'Wasser', 'wasser', 'wasser'], ['pkw', 'Firmenwagen', 'auto', 'pkw'], ['klima', 'Raumklima', 'fenster', 'fw'], ['split', 'Klima und Wärmepumpen', 'klima', 'fw'], ['kosten', 'Kosten', 'euro', 'gas'], ['modern', 'Modernisieren', 'werkzeug', 'aw'], ['sonne', 'Solarertrag', 'sonne', 'pv']] },
  { key: 'hand', name: 'Meine Zähler', kurz: 'Zähler', ic: 'zaehler', subs: [['zaehlerwerte', 'Zählerauswertung', 'chart'], ['topologie', 'Verteilung im Haus', 'fluss'], ['zaehler', 'Zähler ablesen', 'kamera']] },
  { key: 'berichte', name: 'Berichte', ic: 'bericht', subs: [['berichte', 'Bericht erstellen', 'plus'], ['archiv', 'Berichtsarchiv', 'archiv'], ['automatik', 'Berichtsautomatik', 'uhr'], ['dashboard', 'Entity Report Card', 'karte']] },
  { key: 'mehr', name: 'Einstellungen', kurz: 'Mehr', ic: 'gear', unten: true, subs: [['einstellungen', 'Übersicht', 'gear'], ['einrichtung', 'Einrichtung', 'haken'], ['aenderungen', 'Änderungen bestätigen', 'undo'], ['grunddaten', 'Grunddaten', 'person'], ['quellen', 'Messgeräte', 'geraet'], ['preise', 'Preise', 'euro']] }];
/** Seiten, die über „Bericht erstellen“ erreicht werden */
const ELTERN = { vorlagen: 'berichte', baukasten: 'berichte', entwerfen: 'berichte' };
const letzt = {}, ansicht = { art: 'saeulen', wert: 'kosten', aus: new Set() };
let basis, zeit, seite, welcher, neuerZaehler = false, lauf = 0;

/** Menü mit den selbst entworfenen Berichten: je Rubrik eine Gruppe */
const RUBRIKEN = [['neben', 'Auswertungen'], ['zaehler', 'Meine Zähler'], ['berichte', 'Berichte']], MEINE = 'Eigene Berichte';
const rubriken = () => [...RUBRIKEN, ...[...new Set(basis.entwuerfe.map((e) => e.rubrik))].filter((r) => r !== MEINE && !RUBRIKEN.some(([k]) => k === r)).map((r) => [r, r])];
function menue() {
  const E = basis.einrichtung, frisch = E.neu && !basis.themen, l = NAV.filter((g) => !frisch || g.unten).map((g) => ({ ...g, subs: g.subs.filter(([k]) => sichtbar(k, E)) })), eigene = [];
  for (const e of basis.entwuerfe) {
    let g = l.find((x) => x.key === (e.rubrik === 'zaehler' ? 'hand' : e.rubrik)) || eigene.find((x) => x.rubrik === e.rubrik);
    if (!g) { g = { key: `rubrik:${e.rubrik}`, rubrik: e.rubrik, name: e.rubrik === MEINE ? 'Meine Berichte' : e.rubrik, ic: 'ordner', eigen: true, subs: [] }; if (e.rubrik === MEINE) eigene.unshift(g); else eigene.push(g); }
    g.subs.push([`e:${e.id}`, e.name, e.symbol, basis.symbole[e.symbol]]);
  }
  l.splice(1, 0, ...eigene); return l.filter((g) => g.subs.length);
}
/** Am Handy fünf Punkte: Eigene Berichte und Berichte teilen sich einen */
function handymenue(l) {
  const g = (k) => l.find((x) => x.key === k), b = g('berichte'); if (!b) return l;
  return [g('neben'), { key: 'entitaeten', name: 'Entitäten', ic: 'ziehen', subs: null }, g('hand'), { ...b, subs: [...b.subs.slice(0, 2), ...l.filter((x) => x.eigen).flatMap((x) => x.subs), ...b.subs.slice(2)] }, { ...g('mehr'), subs: [...g('mehr').subs, ['hilfe', 'Hilfe', 'frage']] }].filter(Boolean);
}
/** Alles, was die Schnellsuche anspringen kann */
function suchen() {
  const l = menue().flatMap((g) => g.subs.map(([k, n, ic, farbe]) => ({ name: k === 'einstellungen' ? 'Einstellungen' : n, info: g.name, ic, farbe, los: () => zuSeite(k) })));
  schnellsuche([{ name: 'Neue Auswertung', info: 'Assistent starten', ic: 'plus', wort: 'anlegen', los: () => zuSeite('neu') }, { name: 'Entitäten zuordnen', info: 'suchen und in Berichte ziehen', ic: 'ziehen', wort: 'Übersicht der Entitäten', los: () => zuSeite('entitaeten') }, ...l,
    { name: 'Leeren Bericht entwerfen', info: 'Bericht erstellen', ic: 'edit', wort: 'Designer', los: () => entwurfNeu() }, { name: 'Vorlagen', info: 'Bericht erstellen', ic: 'kopie', los: () => zuSeite('vorlagen') }, { name: 'Aus Kapiteln zusammenstellen', info: 'Bericht erstellen', ic: 'liste', los: () => zuSeite('baukasten') }, { name: 'Neuer Zähler', info: 'Zähler', ic: 'zaehler', wort: 'anlegen', los: () => zuSeite('zaehler', 'neu') }, { name: 'Messwerte neu laden', info: 'Aktion', ic: 'neu', los: neuLaden }, { name: 'Hilfe', info: 'Handbuch und Touren', ic: 'frage', los: () => zuSeite('hilfe') }], (id) => zuSeite('entitaeten', encodeURIComponent(`q=${id}`)));
}
addEventListener('keydown', (e) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k' && basis && $('.side', app)) { e.preventDefault(); suchen(); } });
const neuLaden = tu(async () => { ordne(await api('GET', 'api/basis?neu')); toast('Alle Werte sind neu geladen'); route(); });

/* ---------- Zeitraum ---------- */
const iso = (y, m, d) => `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`, ende = (y, m) => new Date(y, m, 0).getDate();
const art = (z) => (z.length === 4 ? 'jahr' : z.length === 7 ? 'monat' : 'frei');
const spanne = (z) => { const [y, m] = z.split('-').map(Number); return art(z) === 'jahr' ? [iso(y, 1, 1), iso(y, 12, 31)] : art(z) === 'monat' ? [iso(y, m, 1), iso(y, m, ende(y, m))] : z.split('_'); };
const gueltig = (z) => /^\d{4}(-(0[1-9]|1[0-2]))?$|^\d{4}-\d\d-\d\d_\d{4}-\d\d-\d\d$/.test(z || '');
const zname = (z) => (art(z) === 'jahr' ? z : art(z) === 'monat' ? marke(z) : spanne(z).map(tag).join(' bis '));
const weiter = (z, n) => { if (art(z) === 'jahr') return String(Number(z) + n); const d = new Date(Number(z.slice(0, 4)), Number(z.slice(5)) - 1 + n, 1); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`; };
const gehe = (s, z = zeit) => { location.hash = `#/${s}/${z}`; };
function zeitleiste() {
  const a = art(zeit), da = (z) => { const [v, b] = spanne(z); return b >= basis.anfang && v <= basis.heute; };
  const wechsel = (n) => { const [v, b] = spanne(zeit), t = b > basis.heute ? basis.heute : b; gehe(seite, n === 'jahr' ? t.slice(0, 4) : n === 'monat' ? t.slice(0, 7) : `${v}_${t}`); };
  const frei = () => { const [v, b] = spanne(zeit), i1 = h('input', { type: 'date', value: v, min: basis.anfang, max: basis.heute, 'aria-label': 'Von' }), i2 = h('input', { type: 'date', value: b, min: basis.anfang, max: basis.heute, 'aria-label': 'Bis' }); const neu = () => { if (i1.value && i2.value) { if (i1.value > i2.value) toast('Das Ende liegt vor dem Anfang.', true); else gehe(seite, `${i1.value}_${i2.value}`); } }; i1.onchange = i2.onchange = neu; return [i1, h('span', { class: 'soft' }, 'bis'), i2]; };
  return h('div', { class: `row zeit ${a}` }, seg([['monat', 'Monat'], ['jahr', 'Jahr'], ['frei', 'Frei']], a, wechsel, 'Zeitraum'), h('div', { class: 'wann' }, a === 'frei' ? frei() : [iconBtn('back', 'Früher', () => gehe(seite, weiter(zeit, -1)), { disabled: !da(weiter(zeit, -1)) }), h('b', {}, zname(zeit)), iconBtn('next', 'Später', () => gehe(seite, weiter(zeit, 1)), { disabled: !da(weiter(zeit, 1)) })]));
}

/* ---------- Rahmen ---------- */
let gefaltet = new Set(); try { gefaltet = new Set(JSON.parse(localStorage.getItem('menue') || '[]')); } catch { /* ohne Speicher bleibt alles offen */ }
function falte(k) { if (gefaltet.has(k)) gefaltet.delete(k); else gefaltet.add(k); try { localStorage.setItem('menue', JSON.stringify([...gefaltet])); } catch { /* egal */ } }
/** Der gewählte Punkt im Menü bleibt sichtbar, auch über der festen Fußzeile */
function imBlick(side) {
  const a = side.querySelector('.group [aria-current]'); if (!a || !side.clientHeight) return;
  const r = a.getBoundingClientRect(), s = side.getBoundingClientRect(), tief = r.bottom - (s.bottom - side.querySelector('.sunten').offsetHeight - 8), hoch = r.top - s.top - 8;
  if (tief > 0) side.scrollTop += tief; else if (hoch < 0) side.scrollTop += hoch;
}
/** Am Handy stehen seltene Aktionen hinter drei Punkten. l: [Zeichen, Name, Funktion, Klasse] */
function mehrKnopf(l) {
  const auf = () => { const d = sheet('Weitere Aktionen', h('div', { class: 'stack liste' }, l.map(([ic, t, los, cls]) => h('button', { type: 'button', class: `step ${cls || ''}`, onclick: () => { d.close(); los(); } }, h('span', { class: 'mark' }, icon(ic)), h('b', { class: 'grow' }, t))))); };
  return h('span', { class: 'nurhandy' }, iconBtn('punkte', 'Weitere Aktionen', auf, { 'data-k': 'mehr', 'aria-haspopup': 'dialog' }));
}
function rahmen(titel, unter, aktion, leiste) {
  const NAV = menue(), wo = ELTERN[seite] || seite, drin = (g) => g.key === wo || g.subs?.some(([k]) => k === wo), ziel = (k) => `#/${k}/${zeit}`;
  const link = (k, t, cls, on = k === wo) => h('a', { href: ziel(k), class: cls, 'aria-current': on ? 'page' : null }, t);
  const zeichen = (ic, farbe) => { const i = icon(ic); if (farbe) i.style.color = `var(--${farbe})`; return i; };
  const side = h('nav', { class: 'side', 'aria-label': 'Bereiche' }, h('a', { class: 'brand', href: ziel(startseite(basis.einrichtung)) }, icon('chart'), h('b', {}, 'HA Entity Report')),
    h('button', { type: 'button', class: 'ssuche', onclick: suchen }, icon('suche'), h('span', { class: 'grow' }, 'Suchen'), h('kbd', {}, /Mac|iPhone|iPad/.test(navigator.platform) ? '⌘ K' : 'Strg K')),
    h('a', { class: 'neuaus', href: ziel('neu'), 'aria-current': seite === 'neu' ? 'page' : null }, icon('plus'), 'Neue Auswertung'), link('entitaeten', [icon('ziehen'), 'Entitäten zuordnen'], 'top'), basis.aenderungen > 0 && link('aenderungen', [icon('undo'), h('span', { class: 'grow' }, 'Änderungen bestätigen'), h('b', { class: 'zahl' }, String(basis.aenderungen))], 'top offen'),
    NAV.filter((g) => !g.unten).map((g) => { const auf = !gefaltet.has(g.key) || drin(g), box = h('div', { class: 'gsubs', hidden: !auf }, g.subs.map(([k, n, ic, f]) => link(k, [zeichen(ic, f), h('span', {}, n)], 'sub'))), cap = h('button', { type: 'button', class: 'cap', 'aria-expanded': String(auf), onclick: () => { box.hidden = !box.hidden; cap.setAttribute('aria-expanded', String(!box.hidden)); falte(g.key); } }, h('span', { class: 'grow' }, g.name), icon('next')); return h('div', { class: 'group' }, cap, box); }),
    h('div', { class: 'sunten' }, NAV.some((g) => g.unten) && link('einstellungen', [icon('gear'), 'Einstellungen'], 'top', NAV.some((g) => g.unten && drin(g))), link('hilfe', [icon('frage'), 'Hilfe'], 'top'), VERSION && h('p', { class: 'version' }, `Version ${VERSION}`)));
  const DOCK = handymenue(NAV), dock = h('nav', { class: 'adock', 'aria-label': 'Bereiche' }, DOCK.map((g) => link(g.subs ? letzt[g.key] || g.subs[0][0] : g.key, [icon(g.ic), h('span', {}, g.kurz || g.name)], g.key === 'mehr' && basis.aenderungen > 0 ? 'punkt' : '', drin(g))));
  const hier = DOCK.find(drin); if (hier?.subs) letzt[hier.key] = wo; const haupt = ELTERN[seite];
  const bar = h('header', { class: 'bar' }, h('div', { class: 'stack' }, h('div', { class: 'row kopf' }, haupt && iconBtn('back', 'Zurück', () => zuSeite(haupt)), h('div', { class: 'grow' }, h('h1', {}, titel), unter && h('p', { class: 'small soft' }, unter)), aktion, h('span', { class: 'nurhandy' }, iconBtn('suche', 'Suchen', suchen)), seite !== 'hilfe' && iconBtn('frage', 'Hilfe zu dieser Seite', () => hilfeZu(eigener()?.std ? seite : basis.entwuerfe.some((e) => `e:${e.id}` === seite) ? 'entwerfen' : seite, zeit), { 'data-k': 'hilfe', class: `ibtn ${aktion ? 'nurpc' : ''}` })),
    hier?.subs?.length > 1 && !haupt && seite !== 'einstellungen' && h('div', { class: `seg subs ${hier.key === 'mehr' && seite !== 'hilfe' ? 'immer' : ''}` }, hier.subs.map(([k, n, ic]) => link(k, k === 'einstellungen' ? icon(ic) : n, k === 'hilfe' ? 'nurhandy' : ''))), leiste));
  let main = $('main', app);
  if (!main) { main = h('main', {}); fill(app, side, h('div', { class: 'page' }, bar, main), dock); } else { const y = $('.side', app).scrollTop; $('.side', app).replaceWith(side); side.scrollTop = y; $('.bar', app).replaceWith(bar); const x = $('.adock', app).scrollLeft; $('.adock', app).replaceWith(dock); dock.scrollLeft = x; }
  imBlick(side);
  dock.querySelector('[aria-current]')?.scrollIntoView({ block: 'nearest', inline: 'nearest' }); bar.querySelector('.subs [aria-current]')?.scrollIntoView({ block: 'nearest', inline: 'center' });
  return main;
}
const aendern = (x, gut = 'weniger') => { if (!x || !x.alt) return h('span', { class: 'soft' }, 'kein Vorjahr'); const p = (x.neu - x.alt) / x.alt * 100; return h('span', { class: Math.abs(p) < 0.05 ? '' : p > 0 ? (gut === 'egal' ? '' : 'mehr') : (gut === 'egal' ? '' : 'weniger') }, `${gut === 'egal' && p > 0 ? '+' : ''}${de(gut === 'egal' ? p : Math.abs(p), 1)} %`); };
const fact = (t, w, z) => h('div', { class: 'fact' }, t, h('b', {}, w), z && h('span', {}, z));

/* ---------- Auswertung ---------- */
/** main = null: nur die Teile der Seite liefern, für selbst gestaltete Seiten und den Designer */
async function auswertung(main, n, welche = seite) { return seitenteile(main, n, welche); }
async function seitenteile(main, n, seite) {
  const [von, bis] = spanne(zeit), A = await api('GET', `api/auswertung?von=${von}&bis=${bis}`);
  if (n !== lauf) return null;
  const b = B[seite], s = A.summe, v = A.vergleich, tage = A.tage.reduce((x, y) => x + y, 0), oeffnen = A.stufe === 'monat' ? (k) => gehe(seite, k) : null;
  if (!tage || s[b.haupt] === undefined) return main && fill(main, h('div', { class: 'panel empty' }, h('h2', {}, basis.erst[b.ber[0]] || Object.keys(basis.erst).length > 1 ? 'Für diesen Zeitraum gibt es keine Messwerte' : 'Noch keine Messwerte'), !Object.keys(basis.erst).length ? h('p', { class: 'soft' }, 'Richte zuerst einen Zähler ein, dann erscheinen hier Verbrauch und Kosten.') : h('p', { class: 'soft' }, `Die ersten Werte stammen vom ${tag(basis.anfang)}.`), Object.keys(basis.erst).length ? (zeit === basis.heute.slice(0, 4) ? weiter(zeit, -1) >= basis.anfang.slice(0, 4) && btn('Zum letzten Jahr', () => gehe(seite, weiter(zeit, -1)), { cls: 'main' }) : btn('Zum aktuellen Jahr', () => gehe(seite, basis.heute.slice(0, 4)), { cls: 'main' })) : btn('Jetzt einrichten', () => zuSeite('einrichtung'), { cls: 'main' })));
  const x = v[b.haupt], egal = seite === 'pkw' ? 'egal' : 'weniger';
  const menge = { uebersicht: gewaehlt() ? bereiche().filter(([k]) => k !== 'pkw').map(([, t]) => t).join(', ') : 'Strom, Gas, Wasser und Abwasser', strom: mit(s.strom_kwh, 'kWh'), gas: `${mit(s.gas_m3, 'm³', 1)}, ${mit(s.gas_kwh, 'kWh')}`, wasser: mit(s.wasser_m3, 'm³', 1), pkw: mit(s.pkw_kwh, 'kWh', 1) }[seite];
  const viertes = A.prognose?.[b.haupt] ? fact('Hochrechnung', eur(A.prognose[b.haupt], 0), `bis ${tag(A.bis)}`) : A.vorname ? fact(`Im ${A.vorname}`, eur(A.vor[b.haupt]), A.vor[b.haupt] ? h('span', {}, 'seitdem ', aendern({ neu: s[b.haupt], alt: A.vor[b.haupt] }, egal)) : '') : null;
  const schnitt = seite === 'wasser' ? fact('Je Tag', mit(s.wasser_m3 * 1000 / tage, 'Liter'), 'im Durchschnitt') : seite === 'pkw' ? fact('Gefahren', mit(s.km, 'km'), 'laut Kilometerstand') : A.stufe === 'monat' ? fact('Schnitt je Monat', eur(s[b.haupt] / tage * 30.4375, 0), `aus ${tage} ${tage === 1 ? 'Tag' : 'Tagen'}`) : fact('Schnitt je Tag', eur(s[b.haupt] / tage), `aus ${tage} ${tage === 1 ? 'Tag' : 'Tagen'}`);
  const facts = h('div', { class: 'facts' }, fact(seite === 'pkw' && b.haupt === 'erst_eur' ? 'Erstattung' : 'Kosten', eur(s[b.haupt]), menge), fact('Zum Vorjahr', x?.alt ? aendern(x, egal) : '–', x ? `${x.ab ? `seit ${kurztag(x.ab)}: ` : ''}${eur(x.neu, 0)} statt ${eur(x.alt, 0)}` : 'keine Vorjahreswerte'), schnitt, viertes);

  const haupt = h('section', { class: 'panel' });
  const zeichne = () => {
    const w = b.menge && ansicht.wert === 'menge', [e, d, r] = w ? b.menge : ['€', 2, b.kosten];
    fill(haupt, h('header', {}, h('h2', {}, w ? 'Verbrauch' : seite === 'pkw' ? 'Erstattung' : 'Kosten'), h('div', { class: 'row' }, b.menge && seg([['kosten', '€'], ['menge', b.menge[0]]], w ? 'menge' : 'kosten', (k) => { ansicht.wert = k; zeichne(); }, 'Einheit'), seg([['saeulen', A.stufe === 'monat' ? 'Je Monat' : 'Je Tag'], ['verlauf', 'Aufsummiert']], ansicht.art, (k) => { ansicht.art = k; zeichne(); }, 'Darstellung'))),
      diagramm({ keys: A.keys, reihen: r.map(([name, farbe, f]) => ({ name, farbe, werte: A.werte[f] })), vorjahrReihen: r.map(([, , f]) => A.vorjahr[f]), einheit: e, d, art: ansicht.art, oeffnen, name: `${b.name} ${A.titel}`, aus: ansicht.aus }));
  };
  zeichne();
  /** Das Wichtigste in Worten */
  const saetze = [], abst = x?.alt ? (x.neu - x.alt) / x.alt * 100 : null, reihe = A.werte[b.haupt], letzte = A.keys.findLastIndex((_, i) => A.tage[i] > 0), voll = A.keys.map((_, i) => i).filter((i) => A.tage[i] > 0 && (i < letzte || A.stufe === 'tag') && reihe?.[i] !== null);
  if (abst !== null && seite !== 'pkw') saetze.push(Math.abs(abst) < 2 ? 'Die Kosten liegen fast genau auf dem Niveau des Vorjahres.' : `Du zahlst ${eur(Math.abs(x.neu - x.alt), 0)} ${abst < 0 ? 'weniger' : 'mehr'} als im gleichen Zeitraum des Vorjahres, das sind ${de(Math.abs(abst), 1)} %.`);
  if (voll.length > 2 && seite !== 'pkw') { const top = voll.reduce((m, i) => (reihe[i] > reihe[m] ? i : m), voll[0]), tief = voll.reduce((m, i) => (reihe[i] < reihe[m] ? i : m), voll[0]), wann = (i) => (A.stufe === 'monat' ? marke(A.keys[i]) : tag(A.keys[i])); if (reihe[top] > reihe[tief]) saetze.push(`Am teuersten: ${wann(top)} mit ${eur(reihe[top])}. Am günstigsten: ${wann(tief)} mit ${eur(reihe[tief])}.`); }
  if (A.prognose?.[b.haupt]) saetze.push(`Geht es so weiter, werden es bis ${tag(A.bis)} rund ${eur(A.prognose[b.haupt], 0)}.`);
  const gesagt = saetze.length > 1 && h('section', { class: `panel gesagt ${abst < -2 ? 'gut' : ''}` }, icon('blitz'), h('div', {}, h('h2', {}, 'Kurz gesagt'), saetze.map((t) => h('p', {}, t.replaceAll(' €', '\u00a0€')))));
  const zweit = [], T = { kennzahlen: () => facts };
  if (seite === 'uebersicht') {
    const zeile = (k, f, z) => h('a', { class: 'step', href: `#/${k}/${zeit}` }, h('span', { class: 'mark', style: `background:var(--${k})` }, icon(ZEICHEN[k])), h('span', { class: 'grow' }, h('b', {}, BERNAME[k]), h('small', {}, z)), h('span', { class: 'wert' }, eur(s[f]), h('small', {}, aendern(v[f], k === 'pkw' ? 'egal' : 'weniger'))), icon('next'));
    zweit.push(h('section', { class: 'panel liste' }, h('header', {}, h('h2', {}, 'Nach Bereich')), hat('strom') && zeile('strom', 'strom_eur', mit(s.strom_kwh, 'kWh')), hat('gas') && zeile('gas', 'gas_eur', mit(s.gas_m3, 'm³', 1)), hat('wasser') && zeile('wasser', 'wasser_eur', mit(s.wasser_m3, 'm³', 1)), hat('pkw') && (basis.optionen?.privat ? zeile('pkw', 'pkw_eur', `${mit(s.pkw_kwh, 'kWh')}, im Strom enthalten`) : zeile('pkw', 'erst_eur', `Erstattung für ${mit(s.pkw_kwh, 'kWh')}`))),
      (hat('pkw') || s.eigen_eur > 0) && h('section', { class: 'panel' }, h('h2', {}, 'Unterm Strich'), zeileWert('Nebenkosten', eur(s.summe_eur)), hat('pkw') && !basis.optionen?.privat && [zeileWert('Erstattung Ladestrom', eur(-(s.erst_eur || 0))), zeileWert('Bleibt', eur(s.netto_eur), true)], s.eigen_eur > 0 && h('p', { class: 'small soft' }, `Das Balkonkraftwerk hat dir zusätzlich ${eur(s.eigen_eur)} Strombezug erspart.`)));
  }
  if (seite === 'strom' || (seite === 'uebersicht' && !main)) {
    const wer = h('section', { class: 'panel' }, h('h2', {}, 'Wer verbraucht was?'), h('p', { class: 'soft' }, 'Wird geladen …')); zweit.push(wer); T.verbraucher = () => wer;
    api('GET', `api/verbraucher?von=${von}&bis=${bis}`).then((V) => { let k = 'geraete'; const p = s.strom_kwh ? s.pkw_eur / s.pkw_kwh || 0 : 0, mal = () => fill(wer, h('header', {}, h('h2', {}, 'Wer verbraucht was?'), seg([['geraete', 'Geräte'], ['bereiche', 'Bereiche']], k, (n2) => { k = n2; mal(); }, 'Gliederung')), V[k].length ? rang(V[k].map((g) => ({ ...g, eur: p ? g.kwh * p : undefined }))) : h('p', { class: 'soft' }, 'Für diesen Zeitraum gibt es keine Einzelmessungen.'), h('p', { class: 'small soft' }, k === 'geraete' ? 'Einzelmessungen aus dem Energie-Dashboard, zum Arbeitspreis gerechnet.' : 'Nach den Bereichen in Home Assistant. Geräte an einem Stromkreis zählen nur einmal.')); mal(); }).catch((e) => fill(wer, h('h2', {}, 'Wer verbraucht was?'), h('p', { class: 'soft' }, e.message)));
    if (s.pv_kwh && main) zweit.push(h('section', { class: 'panel' }, h('h2', {}, 'Balkonkraftwerk'), diagramm({ keys: A.keys, reihen: [{ name: 'Selbst genutzt', farbe: 'pv', werte: A.werte.eigen_kwh }, { name: 'Eingespeist', farbe: 'fw', werte: A.werte.einsp_kwh }], einheit: 'kWh', d: 1, oeffnen, name: 'Balkonkraftwerk' }), zeileWert('Erzeugt', mit(s.pv_kwh, 'kWh')), zeileWert('Ersparter Strombezug', eur(s.eigen_eur), true)));
  }
  if (seite === 'wasser' && s.garten_m3 !== undefined) zweit.push(h('section', { class: 'panel' }, h('h2', {}, 'Gartenwasser'), diagramm({ keys: A.keys, reihen: [{ name: 'Gartenwasser', farbe: 'pv', werte: A.werte.garten_m3 }], einheit: 'm³', d: 2, oeffnen, name: 'Gartenwasser' }), zeileWert('Verbrauch im Garten', mit(s.garten_m3, 'm³', 1)), zeileWert('Gespartes Abwasser', eur(s.garten_eur), true), h('p', { class: 'small soft' }, 'Beim Abwasser schon abgezogen. Das gilt nur, wenn dein Entsorger den Abzugszähler anerkennt.')));
  if (seite === 'gas') {
    const hz = A.stufe === 'monat', f = hz ? 'kwh_hgt' : 'hgt';
    if (A.werte[f].some((y) => y !== null)) zweit.push(h('section', { class: 'panel' }, h('h2', {}, hz ? 'Witterungsbereinigt' : 'Heizgradtage'), h('p', { class: 'small soft' }, hz ? 'Gas je Heizgradtag. Sinkt der Wert, hast du bei gleichem Wetter sparsamer geheizt. In Sommermonaten gibt es keinen Wert.' : 'Je kälter der Tag, desto höher die Säule. So siehst du, ob ein hoher Verbrauch am Wetter lag.'), diagramm({ keys: A.keys, reihen: [{ name: hz ? 'kWh je Heizgradtag' : 'Heizgradtage', farbe: 'gas', werte: A.werte[f] }], vorjahrReihen: [A.vorjahr[f]], einheit: hz ? 'kWh' : 'Kd', d: hz ? 2 : 0, oeffnen, name: 'Heizgradtage' }), v.kwh_hgt && h('p', {}, `Im Zeitraum ${mit(v.kwh_hgt.neu, 'kWh', 2)} je Heizgradtag, im Vorjahr ${de(v.kwh_hgt.alt, 2)}: `, aendern(v.kwh_hgt))));
  }
  if (seite === 'pkw') {
    if (A.werte.km.some((y) => y)) zweit.push(h('section', { class: 'panel' }, h('h2', {}, 'Gefahrene Kilometer'), diagramm({ keys: A.keys, reihen: [{ name: 'Kilometer', farbe: 'fw', werte: A.werte.km }], einheit: 'km', d: 0, oeffnen, name: 'Kilometer' })));
    if (s.auto_aus) zweit.push(h('section', { class: 'panel' }, h('h2', {}, 'Auto als Speicher'), diagramm({ keys: A.keys, reihen: [{ name: 'Geladen', farbe: 'pkw', werte: A.werte.auto_ein }, { name: 'Zurückgegeben', farbe: 'pv', werte: A.werte.auto_aus }], einheit: 'kWh', d: 1, art: 'gruppe', oeffnen, name: 'Auto als Speicher' }), h('p', { class: 'small soft' }, 'Als Ladestrom zählt nur, was im Auto geblieben ist.')));
    if (!basis.optionen?.privat) zweit.push(T.ab = h('section', { class: 'panel' }, h('h2', {}, 'Abrechnung für den Arbeitgeber'), h('p', {}, `Das PDF enthält die ${A.stufe === 'tag' ? 'Tageswerte' : 'Monatswerte'}, den Ladepunkt, deine Bestätigung zum Zähler und ein Feld für die Unterschrift.`), zeileWert('Zeitraum', A.titel), zeileWert('Betrag', eur(s.erst_eur), true), btn('Abrechnung als PDF', tu(async () => fertig(await erzeuge(['pkw'], ['pdf'])))  , { cls: 'main', ic: 'download' })));
  }
  const hinweise = [];
  const f = (w, d) => (w === null || w === undefined ? '–' : de(w, d)), sp = A.stufe === 'tag' ? b.spalten.filter((y) => y[1] !== 'kwh_hgt') : b.spalten;
  const tabelle = h('details', { class: 'panel' }, h('summary', {}, 'Alle Werte als Tabelle'), h('div', { class: 'tab' }, h('table', {}, h('thead', {}, h('tr', {}, h('th', {}, A.stufe === 'tag' ? 'Tag' : 'Monat'), sp.map(([t, , e]) => h('th', {}, t, h('br'), e)))), h('tbody', {}, A.keys.map((k, i) => A.tage[i] > 0 && h('tr', {}, h('td', {}, k.length === 7 ? marke(k) : tag(k)), sp.map(([, y, , d]) => h('td', {}, f(A.werte[y][i], d)))))), h('tfoot', {}, h('tr', {}, h('td', {}, 'Summe'), sp.map(([, y, , d]) => h('td', {}, f(s[y], d))))))));
  const ab = !['uebersicht', 'pkw'].includes(seite) && A.abschlag[seite] > 0 && art(zeit) !== 'frei' ? A.abschlag[seite] * (art(zeit) === 'jahr' ? 12 : 1) : 0, soll = A.prognose?.[b.haupt] ?? s[b.haupt], fest = !A.laufend && !A.luecken.length, erg = soll > ab ? `${eur(soll - ab)} Nachzahlung` : `${eur(ab - soll)} Guthaben`;
  hinweise.push(A.luecken.length > 0 && h('p', { class: 'note' }, `Datenlücken: ${A.luecken.join('; ')}.`), ab > 0 && h('p', { class: 'note' }, fest ? `Abschläge ${eur(ab)}, Kosten ${eur(soll)}: ${erg}.` : `Abschläge ${eur(ab)}, erwartete Kosten ${eur(soll)}: voraussichtlich ${erg}.`));
  if (!main) return { kennzahlen: h('div', { class: 'stack', style: 'gap:14px' }, facts, hinweise), verbraucher: T.verbraucher?.(), abrechnung: T.ab };
  const E = basis.einrichtung, offen = Object.values(E.schritte).filter((x) => !x).length, karte = seite === startseite(E) && E.karte && offen > 0 && h('section', { class: 'panel liste' }, h('header', {}, h('h2', {}, 'Einrichtung abschließen'), btn('Ausblenden', tu(async () => { basis.einrichtung = (await api('PUT', 'api/eingerichtet', { ja: true })).einrichtung; route(); }), { cls: 'small' })), schrittliste(E.schritte, zuSeite));
  return fill(main, karte, facts, gesagt, hinweise[0], haupt, hinweise[1], zweit.length > 1 ? h('div', { class: 'cols' }, zweit) : zweit, tabelle);
}
const zeileWert = (t, w, fett) => h('div', { class: 'row', style: 'justify-content:space-between' }, h('span', { class: fett ? '' : 'soft' }, fett ? h('b', {}, t) : t), h('b', { style: `font-variant-numeric:tabular-nums${fett ? ';font-size:1.25rem' : ''}` }, w));

const eigener = () => (seite.startsWith('e:') ? basis.entwuerfe.find((e) => e.id === seite.slice(2)) : TSEITE[seite] ? { id: `std-${seite}`, name: TSEITE[seite], std: true } : basis.seiten.includes(seite) ? { id: `std-${seite}`, name: B[seite].name, std: true } : null);
const entwurfsid = () => (seite.startsWith('e:') ? seite.slice(2) : `std-${seite}`);

/* ---------- Export ---------- */
const erzeuge = async (bereiche, formate, z = zeit, mehr = {}) => { const [von, bis] = spanne(z); const r = await api('POST', 'api/berichte', { bereiche, formate, von, bis, ...mehr }); return Object.assign(r.dateien, { muster: r.muster }); };
const pfad = (n) => `api/berichte/${encodeURIComponent(n)}`;
const bername = (n) => { const wohn = basis.entwuerfe.find((e) => n.startsWith(`${e.datei}-`)); if (wohn) { const [k, ...r] = n.slice(wohn.datei.length + 1).split('_'); n = `${wohn.datei}_${r.join('_')}`; return `${bername(n)}, ${basis.parteien.find((p) => p.name.toLowerCase().replace(/[^a-z0-9]+/g, '_') === k)?.name || k.toUpperCase()}`; } const eig = basis.entwuerfe.find((e) => n.startsWith(`${e.datei}_`)); if (eig) n = `${eig.name.replaceAll('_', ' ')}_${n.slice(eig.datei.length + 1)}`; const [w, ...z] = n.replace(/\.\w+$/, '').split('_'); return `${w.replace('Zaehlerstaende', 'Zählerstände').replace('Uebersicht', 'Übersicht')} ${z.length > 1 ? z.map(tag).join(' bis ') : z[0].length === 10 ? tag(z[0]) : zname(z[0])}`; };
/** Datei im Browser herunterladen */
const herunter = async (n) => { const a = h('a', { href: `${pfad(n)}?dl=1`, download: n }); document.body.append(a); a.click(); a.remove(); };
function dateizeile(n, unter, vorher) {
  return h('div', { class: 'step' }, bildchen(n, Date.now() / 1000), h('span', { class: 'grow' }, h('b', {}, bername(n)), unter && h('small', {}, unter)), iconBtn('suche', 'Ansehen', () => { vorher?.(); zuSeite('archiv', encodeURIComponent(n)); }), navigator.canShare && iconBtn('share', 'Teilen', tu(() => teile(n))), h('a', { class: 'ibtn', href: `${pfad(n)}?dl=1`, download: n, 'aria-label': `${n} herunterladen`, title: 'Herunterladen' }, icon('download')));
}
const fertig = (l) => { const d = sheet(l.length > 1 ? 'Berichte sind fertig' : 'Bericht ist fertig', h('div', { class: 'stack liste' }, l.map((n) => dateizeile(n, n.endsWith('.pdf') ? 'zum Ansehen und Drucken' : 'mit Diagrammen und Summenformeln', () => d.close()))), l.muster && h('div', { class: 'note stack', style: 'gap:8px' }, h('span', {}, 'Im Briefkopf steht noch eine Musteradresse.'), btn('Adressen eintragen', () => { d.close(); zuSeite('grunddaten'); }, { cls: 'small' })), h('p', { class: 'small soft' }, 'Du findest sie jederzeit im Berichtsarchiv.')); return d; };
function exportieren() {
  const eig = eigener(), name = eig ? eig.name : B[seite].name; let partei = '', detail = true; const wohn = eig && !eig.std && basis.parteien.length > 1 && h('label', { class: 'f' }, 'Wohnung', h('select', { onchange: (e) => { partei = e.target.value; } }, h('option', { value: '' }, 'Wie im Bericht eingestellt'), h('option', { value: 'alle' }, `Alle ${basis.parteien.length}, je eine Datei`), basis.parteien.map((p) => h('option', { value: p.id }, p.name)))), los = (fo) => tu(async () => { const l = eig ? await erzeuge([], fo, zeit, { art: 'eigen', entwurf: eig.id, partei }) : await erzeuge(B[seite].ber, fo, zeit, { detail }); d.close(); fertig(l); });
  const d = sheet(`${name} exportieren`, h('p', {}, `Zeitraum: ${zname(zeit)}`), wohn, !eig && seite !== 'pkw' && schalter('Ausführlich mit Detailseiten', 'Erklärt Änderungen und vergleicht Jahre, Abschläge und Wochentage', detail, (w) => { detail = w; }), h('div', { class: 'two' }, btn('PDF', los(['pdf']), { cls: 'main', ic: 'bericht' }), btn('Excel', los(['xlsx']), { cls: 'main', ic: 'grid' })), btn('Beides', los(['pdf', 'xlsx'])), h('h3', {}, 'Aussehen ändern'), h('div', { class: 'two' }, ...[['pdf', 'PDF gestalten'], ['excel', 'Excel gestalten']].map(([k, t]) => btn(t, () => { d.close(); location.hash = `#/entwurf/${zeit}/${entwurfsid()}/${k}`; }, { cls: 'small', ic: 'edit' }))));
}

/* ---------- Berichte ---------- */
async function berichte(main) {
  const vm = weiter(basis.heute.slice(0, 7), -1); let z = art(zeit) === 'frei' ? vm : zeit, a = bereiche().length ? 'bericht' : 'zaehler';
  const ber = new Set(bereiche().map(([k]) => k)), fo = new Set(['pdf']);
  const wahl = (set, ein) => h('div', { class: 'wahl' }, ein.map(([k, t]) => h('label', {}, h('input', { type: 'checkbox', checked: set.has(k), onchange: (e) => (e.target.checked ? set.add(k) : set.delete(k)) }), t)));
  const form = h('section', { class: 'panel' });
  const monate = []; for (let m = basis.heute.slice(0, 7); m >= basis.anfang.slice(0, 7); m = weiter(m, -1)) monate.push(m);
  const jahre = [...new Set(monate.map((m) => m.slice(0, 4)))];
  let v1 = `${basis.heute.slice(0, 4)}-01-01`, v2 = basis.heute, tarife = true, detail = true;
  const datum = (t, w, set) => h('label', { class: 'f' }, t, h('input', { type: 'date', value: w, min: basis.anfang, max: basis.heute, onchange: (e) => set(e.target.value) }));
  const male = () => fill(form, h('h2', {}, 'Schnell exportieren'), h('p', { class: 'small soft' }, 'Fertige Auswertung als PDF oder Excel, ohne etwas zu gestalten.'), seg([['bericht', 'Auswertung'], ['zaehler', 'Zählerstände']], a, (k) => { a = k; male(); }, 'Art'),
    a === 'bericht' ? [h('h3', {}, 'Bereiche'), wahl(ber, bereiche()), h('h3', {}, 'Zeitraum'), seg([['monat', 'Monat'], ['jahr', 'Jahr'], ['frei', 'Frei']], z === 'frei' ? 'frei' : art(z), (k) => { z = k === 'frei' ? 'frei' : k === 'jahr' ? jahre[0] : vm; male(); }, 'Zeitraum'),
      z === 'frei' ? h('div', { class: 'two' }, datum('Von', v1, (w) => { v1 = w; }), datum('Bis', v2, (w) => { v2 = w; })) : h('select', { 'aria-label': 'Zeitraum', onchange: (e) => { z = e.target.value; } }, (art(z) === 'jahr' ? jahre : monate).map((m) => h('option', { value: m, selected: m === z }, zname(m) + (m === basis.heute.slice(0, m.length) ? ' (läuft noch)' : '')))),
      schalter('Ausführlich mit Detailseiten', 'Erklärt Änderungen und vergleicht Jahre, Abschläge und Wochentage', detail, (w) => { detail = w; }), schalter('Preise und Hinweise anhängen', null, tarife, (w) => { tarife = w; })] : [h('p', { class: 'soft' }, 'Nachweis aller Zählerstände an einem Tag, zum Beispiel für die Jahresablesung.'), datum('Ablesetag', v2, (w) => { v2 = w; })],
    h('h3', {}, 'Format'), wahl(fo, [['pdf', 'PDF'], ['xlsx', 'Excel']]),
    btn('Datei erstellen', tu(async () => { const f = a === 'zaehler' ? await erzeuge([], [...fo], `${v2}_${v2}`, { art: 'zaehler' }) : await erzeuge([...ber], [...fo], z === 'frei' ? `${v1}_${v2}` : z, { tarife, detail }); fertig(f); }), { cls: 'main', ic: 'download' }));
  male();
  const weg = (ic, farbe, t, u, los) => h('button', { type: 'button', class: 'panel weg', onclick: los }, h('span', { class: 'mark', style: `background:var(--${farbe})` }, icon(ic)), h('b', {}, t), h('small', {}, u));
  fill(main, h('div', { class: 'wege' }, weg('kopie', 'fw', 'Aus einer Vorlage', 'Fertige Berichte für Strom, Solar, Mieter und mehr', () => zuSeite('vorlagen')), weg('liste', 'pv', 'Aus Kapiteln', 'Haken setzen, die App stellt den Bericht zusammen', () => zuSeite('baukasten')), weg('edit', 'aw', 'Frei entwerfen', 'Diagramme und Entitäten selbst auf die Seite ziehen', entwurfNeu)),
    h('div', { class: 'cols' }, berichtsliste({ berichte: basis.entwuerfe, rubriken: rubriken(), gehe: zuSeite, neuGeladen, symbole: basis.symbole }), form));
}
const entwurfNeu = () => neuerEntwurf({ rubriken: rubriken(), neuGeladen, gehe: zuSeite, vorlagen: () => zuSeite('vorlagen') });
const archiv = (main, n) => archivSeite(main, { noch: () => n === lauf, welcher, bername, gehe: zuSeite });
const zuhause = (main, n) => zuhauseSeite(main, { noch: () => n === lauf, spanne: spanne(zeit), welcher, gehe: zuSeite, neuGeladen: (l, s) => { neuGeladen(l, s); zuhauseRahmen(); }, ordne: async () => { ordne(await api('GET', 'api/basis?neu')); zuhauseRahmen(); } });
const zuhauseRahmen = () => rahmen('Mein Zuhause', null, null, basis.einrichtung.zuhause && zeitleiste());
const topologie = (main, n) => topologieSeite(main, { noch: () => n === lauf, spanne: spanne(zeit), hat: (k) => hat(k) || (k === 'strom' && hat('pv')), gehe: zuSeite });
const zaehlerwerte = (main, n) => zaehlerwerteSeite(main, { noch: () => n === lauf, gehe: (s, id) => { if (!id && !sichtbar(s, basis.einrichtung)) return; zuSeite(s, id && encodeURIComponent(id)); }, nachweis: async () => fertig(await erzeuge([], ['pdf'], `${basis.heute}_${basis.heute}`, { art: 'zaehler' })) });
/** Alle Einstellungen auf einen Blick */
function einstellungen(main) {
  const E = basis.einrichtung, sch = Object.values(E.schritte), L = [['einrichtung', 'haken', 'pv', 'Einrichtung', sch.every(Boolean) ? 'Alles eingerichtet. Auswahl, Sprache und Sicherung' : `${sch.filter(Boolean).length} von ${sch.length} Schritten erledigt. Auswahl, Sprache und Sicherung`], ['grunddaten', 'person', 'fw', 'Grunddaten', 'Absender, Kontakte, Wohnungen und Textbausteine'], ['zuhause', 'home', 'strom', 'Mein Zuhause', 'Haus, Heizung, Solaranlage und laufende Kosten'], ['quellen', 'geraet', 'aw', 'Messgeräte', 'Mit welchen Sensoren die Auswertungen rechnen'], ['preise', 'euro', 'gas', 'Preise', 'Tarife, Abschläge und frühere Preise'], ['automatik', 'uhr', 'waerme', 'Berichtsautomatik', 'Berichte zu festen Zeiten von selbst erstellen'], ['dashboard', 'karte', 'strom', 'Entity Report Card', 'Berichte auf dem Dashboard und wer sie sehen darf']];
  fill(main, h('div', { class: 'wege' }, L.filter(([k]) => sichtbar(k, E)).map(([k, ic, f, t, u]) => h('button', { type: 'button', class: 'panel weg', onclick: () => zuSeite(k) }, h('span', { class: 'mark', style: `background:var(--${f})` }, icon(ic)), h('b', {}, t), h('small', {}, u)))));
}
/** Standardauswertung aus dem Menü nehmen. Messwerte und Einstellungen bleiben, deshalb geht es auch zurück */
async function holeZurueck(s) { basis.ausgeblendet = (await api('PUT', 'api/ausgeblendet', { seite: s, weg: false })).ausgeblendet; setzeAus(basis.ausgeblendet); }
const seitenname = (s) => (s === 'klima' ? 'Raumklima' : s === 'kosten' ? 'Kosten' : TSEITE[s] || B[s]?.name || s);
const loescheSeite = tu(async () => { const s = seite; basis.ausgeblendet = (await api('PUT', 'api/ausgeblendet', { seite: s, weg: true })).ausgeblendet; setzeAus(basis.ausgeblendet); for (const k of Object.keys(letzt)) if (letzt[k] === s) delete letzt[k]; toast(`Auswertung „${seitenname(s)}“ gelöscht`, false, ['Rückgängig', async () => { await holeZurueck(s); zuSeite(s); }]); zuSeite(startseite(basis.einrichtung)); });

/* ---------- Preise ---------- */
async function preise(main, n) {
  const [T, E] = await Promise.all([api('GET', 'api/tarife'), api('GET', 'api/einstellungen')]); if (n !== lauf) return;
  const aus = { preise: {}, neu: {}, ab: {}, ende: {}, abschlag: {}, texte: {} };
  const num = (w, set, t) => h('input', { inputmode: 'decimal', value: w === null || w === undefined ? '' : String(w).replace('.', KOMMA), 'aria-label': t, oninput: (e) => set(e.target.value) });
  const dat = (t, k, g) => h('label', { class: 'f' }, t, h('input', { type: 'date', value: T[k][g], onchange: (e) => { aus[k][g] = e.target.value; } }));
  const MEHR = { pv: ['Solaranlage', 'sonne', 'pv'], wp: ['Wärmepumpe', 'waerme', 'fw'], oel: ['Heizöl', 'tank', 'aw'], fluessig: ['Flüssiggas', 'tank', 'gas'], pellets: ['Pellets', 'waerme', 'pv'], fern: ['Fernwärme', 'home', 'fw'] }, anlage = { ...E.anlage };
  const gruppe = (g) => {
    const P = T.preise.filter((p) => p.gruppe === g), alt = T.frueher.filter((x) => x.gruppe === g);
    return h('section', { class: 'panel' }, h('div', { class: 'row' }, h('span', { class: 'mark', style: `background:var(--${MEHR[g]?.[2] || g})` }, icon(MEHR[g]?.[1] || ZEICHEN[g])), h('h2', {}, MEHR[g]?.[0] || BERNAME[g])), g === 'pv' && anlageFelder(anlage), g === 'wp' && h('p', { class: 'small soft' }, 'Nur ausfüllen, wenn sie einen eigenen Zähler und Vertrag hat.'),
      P.map((p) => h('label', { class: 'f' }, h('span', {}, p.name, h('small', {}, p.einheit && ` in ${p.einheit}`)), p.da ? num(p.wert, (w) => { aus.preise[p.feld] = w; }) : h('small', {}, 'Der Helfer fehlt in Home Assistant.'))),
      MEHR[g] ? null : g !== 'pkw' ? [h('div', { class: 'two' }, h('label', { class: 'f' }, 'Abschlag €/Monat', num(T.abschlag[g] || null, (w) => { aus.abschlag[g] = w; })), dat('Vertragsende', 'ende', g)),
        h('details', { open: Boolean(T.ab[g]) }, h('summary', {}, 'Preisänderung vormerken'), h('div', { class: 'stack' }, dat('Gilt ab', 'ab', g), P.filter((p) => p.hatneu).map((p) => h('label', { class: 'f' }, h('span', {}, `${p.name} neu`, h('small', {}, ` in ${p.einheit}`)), num(p.neu, (w) => { aus.neu[p.feld] = w; })))))] : [['kennzeichen', 'Kennzeichen'], ['ladepunkt_strasse', 'Ladepunkt, Straße'], ['ladepunkt_ort', 'Ladepunkt, Ort'], ['untertitel', 'Untertitel der Abrechnung'], ['bestaetigung', 'Bestätigung zum Zähler']].map(([k, t]) => h('label', { class: 'f' }, t, h('input', { value: T.texte[k], maxlength: 255, oninput: (e) => { aus.texte[k] = e.target.value; } }))),
      h('div', { class: 'stack liste' }, h('h3', {}, 'Frühere Preise'), alt.length ? alt.map((x) => h('div', { class: 'step' }, h('span', { class: 'grow' }, h('b', {}, `bis ${tag(x.bis)}`), h('small', {}, Object.entries(x.werte).map(([f, w]) => { const p = T.preise.find((y) => y.feld === f); return `${p.name} ${String(w).replace('.', KOMMA)} ${p.einheit}`; }).join(', '))), iconBtn('trash', 'Entfernen', tu(async () => { await api('PUT', 'api/frueher', T.frueher.filter((y) => y !== x)); preise(main, n); })))) : h('p', { class: 'small soft' }, 'Keine hinterlegt. Ohne frühere Preise rechnet die App auch alte Monate mit dem heutigen Preis.')), btn('Früheren Preis eintragen', () => frueher(g, P), { cls: 'small', ic: 'plus' }));
  };
  function frueher(g, P) {
    const w = {}; let bis = ''; const d = sheet(`${MEHR[g]?.[0] || BERNAME[g]}: früherer Preis`, h('label', { class: 'f' }, 'Galt bis einschließlich', h('input', { type: 'date', max: basis.heute, onchange: (e) => { bis = e.target.value; } })), P.map((p) => h('label', { class: 'f' }, h('span', {}, p.name, h('small', {}, p.einheit && ` in ${p.einheit}`)), num(null, (x) => { w[p.feld] = x; }))), h('p', { class: 'small soft' }, 'Leere Felder übernehmen den aktuellen Wert.'), btn('Speichern', tu(async () => { await api('PUT', 'api/frueher', [...T.frueher, { gruppe: g, bis, werte: w }]); d.close(); toast('Gespeichert, die Kosten sind neu berechnet'); preise(main, n); }), { cls: 'main wide' }));
  }
  fill(main, h('p', { class: 'soft' }, T.helfer ? 'Die Preise stehen in deinen Helfern in Home Assistant. Änderungen hier gelten deshalb auch für Dashboards, die sie anzeigen.' : 'Die Preise stehen auf deiner Rechnung. Trag sie mit Mehrwertsteuer ein.'), h('div', { class: 'cols' }, ['strom', 'pv', 'gas', 'wp', 'oel', 'fluessig', 'pellets', 'fern', 'wasser', 'pkw'].filter((g) => !(g === 'pkw' && basis.optionen?.privat)).filter((g) => hat(g) || (g === 'strom' && hat('pv', 'wp', 'ofen'))).map(gruppe)), h('div', { class: 'savebar' }, btn('Preise speichern', tu(async () => { const r = await api('PUT', 'api/tarife', aus); if (JSON.stringify(anlage) !== JSON.stringify(E.anlage)) { await api('PUT', 'api/einstellungen', { anlage }); r.geaendert += 1; } toast(r.geaendert ? 'Gespeichert, die Kosten sind neu berechnet' : 'Nichts geändert'); preise(main, n); }), { cls: 'main' })));
}

/* ---------- Messgeräte und Automatik ---------- */
async function quellen(main, n) {
  const E = await api('GET', 'api/einstellungen'); if (n !== lauf) return;
  const anlage = { ...E.anlage }, dc = h('div', { class: 'stack' }), malDc = () => { ratDc(q, anlage, E); fill(dc, hat('akku') && dcFragen(q, anlage).length > 0 && h('section', { class: 'panel stack' }, h('h2', {}, 'Bauart der Speicher'), dcFragen(q, anlage).map((x) => { x.addEventListener('change', () => { leiste.hidden = false; }); return x; }))); };
  const q = { ...E.quellen }, offen = Object.keys(E.vorschlag).filter((k) => plaetze().some(([, , l]) => l.some(([x]) => x === k))), knopf = btn('Messgeräte speichern', tu(async () => { await api('PUT', 'api/einstellungen', { quellen: q, anlage }); ordne(await api('GET', 'api/basis?neu')); leiste.hidden = true; toast('Gespeichert, alle Werte sind neu geladen'); }), { cls: 'main' }), leiste = h('div', { class: 'savebar', hidden: true }, knopf), ort = h('div');
  zuordnen(ort, { q, heute: basis.heute, arten: Object.fromEntries(E.auswahl.map((x) => [x.id, x.art])), geaendert: () => { leiste.hidden = JSON.stringify(q) === JSON.stringify(E.quellen); malDc(); }, plaetze: plaetze().map(([t, , l]) => [t, l]) });
  fill(main, h('p', { class: 'soft' }, 'Mit diesen Werten rechnen die Standardberichte. Am PC ziehst du ein Gerät auf den passenden Platz, am Handy tippst du den Platz an.'), offen.length > 0 && h('section', { class: 'panel stack' }, h('h2', {}, 'Vorschläge'), h('p', { class: 'soft' }, 'Zu diesen Plätzen habe ich ein passendes Gerät gefunden, meist aus deinem Energie-Dashboard.'), btn(`${offen.length} Vorschläge übernehmen`, tu(async () => { await api('PUT', 'api/einstellungen', { quellen: Object.fromEntries(offen.map((k) => [k, E.vorschlag[k]])) }); ordne(await api('GET', 'api/basis?neu')); toast('Übernommen. Prüfe den Verbrauch der letzten 30 Tage.'); quellen(main, n); }), { cls: 'small main', ic: 'haken' })), ort, dc, leiste); malDc();
}
/** Name und Zeichen zu der Kennung, die ein Plan oder eine Automatik benutzt */
function berichtInfo(k) {
  if (k === 'gesamt') return { name: 'Sammelbericht aller Bereiche', ic: 'grid', farbe: 'fw' }; if (k === 'zaehler') return { name: 'Zählerstände', ic: 'zaehler', farbe: 'waerme' };
  const e = basis.entwuerfe.find((x) => x.id === k); if (e) return { name: e.name, ic: e.symbol, farbe: basis.symbole[e.symbol] };
  const n = NAV[0].subs.find(([x]) => `std-${x}` === k); return n ? { name: n[1], ic: n[2], farbe: n[3] || 'fw' } : { name: 'Gelöschter Bericht', ic: 'bericht', farbe: 'fw' };
}
const planMehr = () => ({ parteien: basis.parteien, bereiche: bereiche() });
const automatik = (main, n) => automatikSeite(main, { ...planMehr(), noch: () => n === lauf, bericht: berichtInfo, gehe: zuSeite, fertig, berichte: [...basis.entwuerfe.map((e) => [e.id, e.name]), ...NAV[0].subs.filter(([k]) => (B[k] || TSEITE[k]) && sichtbar(k, basis.einrichtung)).map(([k, t]) => [k === 'uebersicht' ? 'gesamt' : `std-${k}`, k === 'uebersicht' ? 'Sammelbericht aller Bereiche' : `Auswertung ${t}`]), ['zaehler', 'Zählerstände']] });

const neuGeladen = (l, s) => { basis.entwuerfe = l; if (s) basis.seiten = s; };
/** Feste Teile einer Standardseite, einmal geladen und dann in jeden Baustein gesetzt */
function festeTeile(vorgabe) {
  const alle = {}, n = lauf;
  return (teil, welche = vorgabe || 'uebersicht') => { const ort = h('div', { class: 'efest' }, h('p', { class: 'liest' }, 'Wird geladen')); alle[welche] ||= seitenteile(null, n, welche); alle[welche].then((T) => { if (T?.[teil]) fill(ort, T[teil]); else fill(ort, h('p', { class: 'soft' }, 'Für diesen Zeitraum gibt es keine Messwerte.')); }).catch((e) => fill(ort, h('p', { class: 'soft' }, e.message))); return ort; };
}
function zuSeite(s, id, mehr) { if (basis.ausgeblendet?.includes(s)) { holeZurueck(s).then(() => zuSeite(s, id, mehr)); return; } const z = `#/${s}/${zeit}${id ? `/${id}` : ''}${mehr ? `/${mehr}` : ''}`; if (location.hash === z) route(); else location.hash = z; }
/** Letzter voller Monat */
const vormonat = () => { const d = new Date(`${basis.heute.slice(0, 7)}-01T12:00`); d.setMonth(d.getMonth() - 1); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`; };
const vorlagen = (main, n) => { const j = zeit.slice(0, 4), m = art(zeit) === 'monat' ? zeit : j === basis.heute.slice(0, 4) ? vormonat() : `${j}-12`; return vorlagenSeite(main, { passt: vorlagePasst, noch: () => n === lauf, gehe: zuSeite, rubriken: rubriken(), neuGeladen, spanne: { monat: spanne(m), jahr: spanne(j) } }); };
const baukasten = (main, n) => { const j = zeit.slice(0, 4); return baukastenSeite(main, { noch: () => n === lauf, gehe: zuSeite, rubriken: rubriken(), neuGeladen, passt: vorlagePasst, spanne: spanne(art(zeit) === 'frei' ? j : zeit), zeitname: zname(art(zeit) === 'frei' ? j : zeit) }); };
const eigen = (main, n) => ansehen(main, { id: entwurfsid(), fest: festeTeile(B[seite] ? seite : null), spanne: spanne(zeit), noch: () => n === lauf, oeffnen: (k) => gehe(seite, k), bearbeiten: () => { location.hash = `#/entwurf/${zeit}/${entwurfsid()}`; } });
let designerZu = null, gezeigt = false;
const neu_ = (main, n) => { const j = basis.heute.slice(0, 4); return assistentSeite(main, { noch: () => n === lauf, art: welcher, erst: !basis.einrichtung.schritte.bericht && basis.einrichtung.karte, themen: basis.themen, gehe: (z, ...m) => zuSeite(z === 'uebersicht' ? startseite(basis.einrichtung) : z, ...m), neuGeladen, ordne: async () => ordne(await api('GET', 'api/basis')), fertigeBasis: (e) => { if (e) basis.einrichtung = e; else api('GET', 'api/basis?neu').then(ordne).catch(() => {}); }, spanne: spanne(art(zeit) === 'frei' ? j : zeit), rubriken: rubriken(), laden: herunter }); };
/** Fertigen Bericht aus Kosten oder Raumklima anlegen und öffnen */
const schnell = async (was) => { const r = await api('POST', 'api/assistent', was); neuGeladen(r.entwuerfe, r.seiten); toast('Der Bericht steht jetzt im Menü unter „Meine Berichte“'); gehe(`e:${r.entwurf.id}`); };
const mitZeit = (fn) => (main, n) => fn(main, { noch: () => n === lauf, spanne: spanne(zeit), oeffnen: (k) => gehe(seite, k), bericht: schnell, aktion: $('#zaktion') });
const kosten = mitZeit(kostenSeite), klima = mitZeit(klimaSeite), grunddaten = (main, n) => grunddatenSeite(main, { noch: () => n === lauf, teil: welcher || 'ich', haus: hat('mieter') || basis.parteien.length > 0 });
/** Alle eigenen Daten als Datei sichern oder aus einer Datei übernehmen */
function sicherung() {
  const datei = h('input', { type: 'file', accept: '.json,application/json', hidden: true, onchange: tu(async (e) => {
    const f = e.target.files[0]; e.target.value = ''; if (!f || !await frage('Sicherung einspielen?', 'Alle Daten in dieser App werden durch die Sicherung ersetzt: Einstellungen, Berichte, Vorlagen, Zähler, Ablesungen, Kosten und Raumklima.', 'Einspielen')) return;
    const r = await fetch('api/sicherung', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: f }), d = await r.json().catch(() => ({})); if (!r.ok) throw new Error(d.error || 'Das hat nicht geklappt');
    toast('Die Sicherung ist eingespielt'); setTimeout(() => location.reload(), 900);
  }) });
  return h('section', { class: 'panel stack' }, h('h2', {}, 'Sichern und umziehen'), h('p', { class: 'soft' }, 'Eine Datei mit allem, was du in der App angelegt hast. Damit ziehst du auch in eine andere Installation um. Fotos und fertige Berichte liegen im Medienordner und sind nicht enthalten.'), h('p', { class: 'small soft' }, 'Die Datei enthält persönliche Angaben. Gib sie nicht weiter.'),
    h('div', { class: 'row' }, btn('Sicherung herunterladen', () => { const a = h('a', { href: 'api/sicherung', download: '' }); document.body.append(a); a.click(); a.remove(); }, { cls: 'small', ic: 'download' }), btn('Sicherung einspielen', () => datei.click(), { cls: 'small' }), datei));
}
async function einrichtung(main, n) { const E = basis.einrichtung.schritte, sw = await sprachwahl(); if (n !== lauf) return; fill(main, h('section', { class: 'panel liste' }, h('h2', {}, Object.values(E).every(Boolean) ? 'Alles eingerichtet' : 'Das fehlt noch'), welcher === 'plan' && h('p', { class: 'soft' }, 'Das ist dein Plan. Du musst nicht alles heute erledigen, die App merkt sich den Stand.'), schrittliste(E, zuSeite), naechster(E) && btn('Nächsten Schritt starten', () => zuSeite(...naechster(E)), { cls: 'main', ic: 'next' })), h('section', { class: 'panel stack' }, h('h2', {}, 'Was du auswertest'), h('p', {}, gewaehlt() ? gewaehlt().map((k) => THEMEN[k][0]).join(', ') : 'Noch nichts ausgewählt, deshalb zeigt die App alles.'), h('p', { class: 'small soft' }, 'Menü, Einstellungen und Vorlagen richten sich danach.'), btn('Auswahl ändern', () => themenSheet(async () => { ordne(await api('GET', 'api/basis')); route(); }), { cls: 'small', ic: 'edit' })), hat('strom') && h('section', { class: 'panel' }, h('h2', {}, 'Einführung'), h('p', { class: 'soft' }, 'Der Assistent zeigt am Beispiel des Stromzählers, wie du zu einem fertigen Bericht kommst.'), btn('Einführung starten', () => zuSeite('neu', 'strom'), { cls: 'main', ic: 'bolt' })), basis.ausgeblendet.length > 0 && h('section', { class: 'panel liste' }, h('h2', {}, 'Gelöschte Auswertungen'), h('p', { class: 'small soft' }, 'Die Messwerte sind noch da. Du kannst jede Auswertung zurückholen.'), basis.ausgeblendet.map((s) => h('div', { class: 'step' }, h('b', { class: 'grow' }, seitenname(s)), btn('Zurückholen', tu(async () => { await holeZurueck(s); toast('Die Auswertung ist wieder da'); route(); }), { cls: 'small', ic: 'undo' })))), sw, sicherung()); }
const zaehlerRahmen = () => rahmen('Zähler ablesen', null, h('div', { id: 'zaktion' }));
const zaehler = (main, n) => { const anlegen = neuerZaehler; neuerZaehler = false; return zaehlerSeite(main, { welcher, zeit, anlegen, noch: () => n === lauf, ordne: async () => ordne(await api('GET', 'api/basis?neu')), bekannt: (l) => { // Menü nachziehen, wenn ein Zähler dazukam, anders heißt oder weg ist
  const E = basis.einrichtung, neu = l.map((z) => ({ id: z.id, name: z.name })); if (JSON.stringify(neu) !== JSON.stringify(E.hand)) { E.hand = neu; E.zaehler = neu.length; zaehlerRahmen(); } } }); };

/** Neue Liste übernehmen und das Menü gleich nachziehen */
const menueNeu = (l, s) => { neuGeladen(l, s); if (seite === 'entitaeten') rahmen('Entitäten zuordnen'); };
const entitaeten = (main, n) => entitaetenSeite(main, { noch: () => n === lauf, fertig, gehe: zuSeite, neuGeladen: menueNeu, startFilter: welcher, symbole: basis.symbole, berichte: () => basis.entwuerfe, ordne: async () => ordne(await api('GET', 'api/basis?neu')), loesche: (b) => loescheEntwuerfe([b], menueNeu) });
const dashboard = (main, n) => dashboardSeite(main, { noch: () => n === lauf });
const aenderungen = (main, n) => aenderungenSeite(main, { noch: () => n === lauf, gehe: zuSeite, neuGeladen, ordne: async () => { ordne(await api('GET', 'api/basis?neu')); if (n === lauf) rahmen('Änderungen bestätigen'); } });
const modern = (main, n) => modernSeite(main, { noch: () => n === lauf, gehe: zuSeite, neuGeladen });
const sonne = (main, n) => sonneSeite(main, { noch: () => n === lauf, gehe: zuSeite });
const splitRahmen = () => rahmen('Klima und Wärmepumpen', 'COP aus Temperatur, Strom und Datenblatt', h('div', { id: 'zaktion', class: 'row', style: 'flex-wrap:nowrap;gap:4px' }), zeitleiste());
const split = (main, n) => splitSeite(main, { noch: () => n === lauf, spanne: spanne(zeit), aktion: $('#zaktion'), gehe: zuSeite, neuGeladen, ordne: async () => { ordne(await api('GET', 'api/basis?neu')); } });
const SEITEN = { split, modern, sonne, aenderungen, zuhause, topologie, dashboard, entitaeten, berichte, archiv, einstellungen, zaehlerwerte, baukasten, preise, quellen, automatik, zaehler, vorlagen, kosten, klima, grunddaten, einrichtung, neu: neu_, hilfe: (main, n) => hilfeSeite(main, { noch: () => n === lauf, welcher, zeit }) };

/* ---------- Start ---------- */
async function route() {
  const n = ++lauf;
  if (designerZu) { designerZu(); designerZu = null; }
  try {
    if (!basis) { fill(app, h('div', { class: 'empty', style: 'min-height:80dvh;align-content:center' }, h('h2', {}, 'Messwerte werden geladen'), h('p', { class: 'soft' }, 'Beim ersten Mal dauert das ein paar Sekunden.'))); ordne(await api('GET', 'api/basis')); app.replaceChildren(); }
    const [, s, z, dazu, mehr] = decodeURI(location.hash).split('/'); welcher = dazu ? decodeURIComponent(dazu) : null; zeit = gueltig(z) ? z : zeit || basis.heute.slice(0, 4); if (seite !== s) ansicht.aus = new Set(); 
    if (s === 'zaehler' && dazu === 'neu') { neuerZaehler = true; welcher = null; history.replaceState(null, '', `#/zaehler/${zeit}`); }
    if (s === 'entwerfen') { location.replace(`#/berichte/${zeit}`); return; }
    const std = dazu?.startsWith('std-') && (B[dazu.slice(4)] || TSEITE[dazu.slice(4)]) ? dazu.slice(4) : null;
    if (s === 'entwurf' && (std || basis.entwuerfe.some((e) => e.id === dazu))) { seite = s; app.replaceChildren(); designerZu = await designer(app, { symbole: basis.symbole, id: dazu, start: ['excel', 'pdf'].includes(mehr) ? mehr : 'bericht', fest: festeTeile(std), laden: herunter, zeitname: zname(zeit), spanne: spanne(zeit), rubriken: rubriken(), neuGeladen, zurueck: () => { designerZu = null; location.hash = std ? `#/${std}/${zeit}` : `#/e:${dazu}/${zeit}`; } }); return; }
    seite = B[s] || TSEITE[s] || basis.entwuerfe.some((e) => `e:${e.id}` === s) || SEITEN[s] ? s : startseite(basis.einrichtung); if ((seite === 'uebersicht' && !sichtbar(seite)) || basis.ausgeblendet.includes(seite)) seite = startseite(basis.einrichtung);
    if (!s && basis.einrichtung.neu) seite = 'neu';
    if (['einrichtung', 'neu', 'uebersicht'].includes(seite) && gezeigt) ordne(await api('GET', 'api/basis')); gezeigt = true; if (n !== lauf) return;
    const PC = { class: 'ibtn nurpc' }, hilf = ['frage', 'Hilfe zu dieser Seite', () => hilfeZu(eig && !eig.std ? 'entwerfen' : seite, zeit)], WEG = ['trash', 'Auswertung löschen', loescheSeite, 'rot'];
    const neu = iconBtn('neu', 'Messwerte neu laden', neuLaden, PC), weg = () => iconBtn('trash', 'Auswertung löschen', loescheSeite, PC);
    const eig = eigener(), kopfknopf = (...k) => h('div', { class: 'row', style: 'flex-wrap:nowrap;gap:4px' }, ...k);
    const planen = tu(() => planFuer(eig && !eig.std ? eig.id : seite === 'uebersicht' ? 'gesamt' : `std-${seite}`, eig?.name || B[seite]?.name || TSEITE[seite], planMehr())), uhr = () => iconBtn('uhr', 'Automatisch erstellen', planen, PC);
    const entwerfe = () => { location.hash = `#/entwurf/${zeit}/${entwurfsid()}`; }, stift = () => iconBtn('edit', 'Seite bearbeiten', entwerfe, PC);
    const berichtWeg = tu(async () => { if (await loescheEntwuerfe([eig], neuGeladen, () => zuSeite(`e:${eig.id}`))) zuSeite('berichte'); });
    const main = eig && !eig.std ? rahmen(eig.name, null, kopfknopf(iconBtn('trash', 'Bericht löschen', berichtWeg, PC), iconBtn('edit', 'Bericht bearbeiten', entwerfe, PC), uhr(), mehrKnopf([['edit', 'Bericht bearbeiten', entwerfe], ['uhr', 'Automatisch erstellen', planen], hilf, ['trash', 'Bericht löschen', berichtWeg, 'rot']]), btn('Export', exportieren, { cls: 'small main', ic: 'download' })), zeitleiste()) : B[seite] || TSEITE[seite] ? rahmen(TSEITE[seite] || B[seite].name, seite === 'pkw' ? basis.kennzeichen : null, kopfknopf(neu, weg(), stift(), uhr(), mehrKnopf([['edit', 'Seite bearbeiten', entwerfe], ['uhr', 'Automatisch erstellen', planen], ['neu', 'Messwerte neu laden', neuLaden], hilf, WEG]), seite === 'uebersicht' && h('span', { class: 'nurhandy' }, iconBtn('plus', 'Neue Auswertung', () => zuSeite('neu'), { 'data-k': 'neu' })), btn('Export', exportieren, { cls: 'small main', ic: 'download' })), zeitleiste()) : ['kosten', 'klima'].includes(seite) ? rahmen(seite === 'kosten' ? 'Kosten' : 'Raumklima', null, kopfknopf(weg(), mehrKnopf([hilf, WEG]), h('div', { id: 'zaktion', class: 'row', style: 'flex-wrap:nowrap;gap:4px' })), zeitleiste()) : seite === 'zuhause' ? zuhauseRahmen() : seite === 'topologie' ? rahmen('Verteilung im Haus', null, null, zeitleiste()) : seite === 'split' ? splitRahmen() : seite === 'modern' ? rahmen('Modernisieren', 'Was sich an Heizung und Strom lohnt') : seite === 'sonne' ? rahmen('Solarertrag', 'Was dein Dach liefert') : seite === 'zaehler' ? zaehlerRahmen() : rahmen({ dashboard: 'Entity Report Card', archiv: 'Berichtsarchiv', einstellungen: 'Einstellungen', zaehlerwerte: 'Zählerauswertung', entitaeten: 'Entitäten zuordnen', berichte: 'Bericht erstellen', baukasten: 'Aus Kapiteln zusammenstellen', preise: 'Preise', quellen: 'Messgeräte', automatik: 'Berichtsautomatik', aenderungen: 'Änderungen bestätigen', vorlagen: 'Vorlagen', grunddaten: 'Grunddaten', einrichtung: 'Einrichtung', neu: 'Neue Auswertung', hilfe: 'Hilfe' }[seite]);
    main.classList.add('laedt'); const wart = setTimeout(() => { if (n === lauf) document.body.append(h('div', { class: 'wartet', role: 'status' }, h('b', {}, 'Einen Moment noch'), h('span', {}, 'Home Assistant rechnet deine Messwerte zusammen. Beim ersten Mal dauert das bei vielen Geräten bis zu einer Minute.'))); }, 3500); document.querySelectorAll('.wartet').forEach((x) => x.remove());
    try { await (eig ? eigen : B[seite] ? auswertung : SEITEN[seite])(main, n); } catch (e) { if (n === lauf) fill(main, h('div', { class: 'panel empty' }, h('h2', {}, 'Das hat nicht geklappt'), h('p', { class: 'soft' }, e.message), btn('Noch einmal versuchen', route, { cls: 'main' }))); console.error(e); }
    clearTimeout(wart); if (n === lauf) main.classList.remove('laedt'); if (n === lauf || seite === 'entwurf') document.querySelectorAll('.wartet').forEach((x) => x.remove());
  } catch (e) { fill(app, h('div', { class: 'empty', style: 'min-height:80dvh;align-content:center' }, h('h2', {}, 'Keine Verbindung zu Home Assistant'), h('p', { class: 'soft' }, e.message), btn('Noch einmal versuchen', route, { cls: 'main' }))); }
}
if (KARTE) karte(app, { ordne: (b) => ordne({ ...b, entwuerfe: [], seiten: [], parteien: [], einrichtung: { schritte: {} } }), setz: (z, id) => { zeit = z; seite = id.startsWith('std-') && B[id.slice(4)] ? id.slice(4) : 'karte'; return ++lauf; }, noch: (n) => n === lauf, spanne, zname, gueltig, leiste: () => zeitleiste(), fest: () => festeTeile(B[seite] ? seite : null) });
else {
  addEventListener('hashchange', () => { document.querySelectorAll('dialog[open]').forEach((d) => d.close()); scrollTo(0, 0); route(); });
  route();
}
