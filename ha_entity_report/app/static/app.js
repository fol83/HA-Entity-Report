import { LOCALE, VERSION } from './sprache.js';
import { KOMMA, $, api, btn, de, eur, fill, frage, h, icon, iconBtn, kurztag, marke, mehrfach, mit, MON, schalter, seg, sheet, tag, toast, tu } from './teile.js';
import { diagramm, rang } from './diagramm.js';
import { zaehlerSeite } from './zaehler.js';
import { baukastenSeite } from './baukasten.js';
import { ansehen, designer, entwerfen, loescheEntwuerfe } from './entwurf.js';
import { vorlagenSeite } from './vorlagen.js';
import { zuordnen } from './messgeraete.js';
import { grunddatenSeite } from './grunddaten.js';
import { kostenSeite } from './kosten.js';
import { klimaSeite } from './klima.js';
import { entitaetenSeite } from './entitaeten.js';
import { KARTE, dashboardSeite, karte } from './karte.js';
import { anlageFelder, dcFragen, plaetze, ratDc } from './anlagen.js';
import { gewaehlt, hat, setzeThemen, sichtbar, startseite, THEMEN, themenSheet, vorlagePasst } from './themen.js';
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
  basis = b; setzeThemen(b.themen); const weg = new Set(b.weg || []), ja = (f) => !weg.has(f) && !(f.startsWith('haus_') && weg.has('pkw_kwh'));
  B = !weg.size ? ALLES : Object.fromEntries(Object.entries(ALLES).map(([k, x]) => [k, { ...x, ber: x.ber.filter((y) => hat(y)), kosten: k === 'strom' && weg.has('pkw_kwh') ? [['Strom', 'strom', 'strom_eur']] : x.kosten.filter((y) => !weg.has(y[2])), menge: k === 'strom' && weg.has('pkw_kwh') ? ['kWh', 1, [['Strom', 'strom', 'strom_kwh']]] : x.menge && [x.menge[0], x.menge[1], x.menge[2].filter((y) => !weg.has(y[2]))], spalten: x.spalten.filter((y) => ja(y[1])) }]));
  return b;
}
/** Seiten, die nur aus Bausteinen bestehen und sich nach den Geräten richten */
const TSEITE = { pv: 'Solaranlage', heizung: 'Heizung' };
const bereiche = () => Object.entries(BERNAME).filter(([k]) => hat(k));
const ZEICHEN = { strom: 'bolt', gas: 'gas', wasser: 'wasser', pkw: 'auto' }, BERNAME = { strom: 'Strom', gas: 'Gas', wasser: 'Wasser', pkw: 'Firmenwagen' };
// Das Menü folgt dem Ablauf: auswerten, erfassen, berichten, einstellen
const NAV = [{ key: 'uebersicht', name: 'Übersicht', ic: 'grid' }, { key: 'neben', name: 'Auswerten', ic: 'chart', subs: [['strom', 'Strom'], ['pv', 'Solaranlage'], ['heizung', 'Heizung'], ['gas', 'Gas'], ['wasser', 'Wasser'], ['pkw', 'Firmenwagen'], ['klima', 'Raumklima']] }, { key: 'entitaeten', name: 'Entitäten', ic: 'suche' }, { key: 'hand', name: 'Manuelle Ablesungen', kurz: 'Ablesen', ic: 'zaehler', subs: [['zaehler', 'Alle Zähler']] }, { key: 'kosten', name: 'Kosten', ic: 'euro' }, { key: 'berichte', name: 'Berichte', ic: 'bericht', subs: [['berichte', 'Erstellen'], ['baukasten', 'Zusammenstellen'], ['entwerfen', 'Entwerfen'], ['vorlagen', 'Vorlagen'], ['dashboard', 'Dashboard']] }, { key: 'mehr', name: 'Einstellungen', ic: 'gear', subs: [['einrichtung', 'Einrichtung'], ['grunddaten', 'Grunddaten'], ['quellen', 'Messgeräte'], ['preise', 'Preise'], ['automatik', 'Automatik'], ['hilfe', 'Hilfe']] }];
const letzt = {}, ansicht = { art: 'saeulen', wert: 'kosten', aus: new Set() };
let basis, zeit, seite, welcher, neuerZaehler = false, lauf = 0;

/** Menü mit den selbst entworfenen Berichten: je Rubrik ein Punkt, darunter die Berichte */
const RUBRIKEN = [['neben', 'Auswerten'], ['zaehler', 'Manuelle Ablesungen'], ['berichte', 'Berichte']];
const rubriken = () => [...RUBRIKEN, ...[...new Set(basis.entwuerfe.map((e) => e.rubrik))].filter((r) => r !== 'Eigene Berichte' && !RUBRIKEN.some(([k]) => k === r)).map((r) => [r, r])];
function menue() {
  const E = basis.einrichtung, l = NAV.filter((g) => !(E.neu && !basis.themen) || g.key === 'mehr').filter((g) => g.subs || sichtbar(g.key, E)).map((g) => ({ ...g, subs: g.subs?.filter(([k]) => sichtbar(k, E)) })).filter((g) => !g.subs || g.subs.length || g.key === 'neben');
  // Jeder Zähler von Hand steht einzeln im Menü, dahinter geht es zum Anlegen
  l.find((g) => g.key === 'hand')?.subs.push(...(E.hand || []).map((z) => ['zaehler', z.name, z.id]), ['zaehler', 'Neuer Zähler', 'neu']);
  for (const e of basis.entwuerfe) {
    let g = l.find((x) => x.key === (e.rubrik === 'zaehler' ? 'hand' : e.rubrik) || (x.eigen && x.name === e.rubrik));
    if (!g) l.splice(l.length - 1, 0, g = { key: `rubrik:${e.rubrik}`, name: e.rubrik, ic: 'ordner', eigen: true, subs: [] });
    if (!g.subs) g.subs = [[g.key, g.name]];
    g.subs.push([`e:${e.id}`, e.name]);
  }
  return l.filter((g) => !g.subs || g.subs.length);
}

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
function rahmen(titel, unter, aktion, leiste) {
  const NAV = menue();
  const offen = (k, i) => k === seite && (k !== 'zaehler' || (i || null) === welcher); // Zähler teilen sich eine Seite
  const drin = (g) => g.key === seite || g.subs?.some(([k]) => k === seite), ziel = (k, i) => `#/${k}/${zeit}${i ? `/${encodeURIComponent(i)}` : ''}`, link = (k, t, cls, on = k === seite, i = null) => h('a', { href: ziel(k, i), class: cls, 'aria-current': on ? 'page' : null }, t);
  const side = h('nav', { class: 'side', 'aria-label': 'Bereiche' }, h('a', { class: 'brand', href: ziel('uebersicht') }, icon('chart'), h('b', {}, 'HA Entity Report')), h('a', { class: 'neuaus', href: ziel('neu'), 'aria-current': seite === 'neu' ? 'page' : null }, icon('plus'), 'Neue Auswertung'), NAV.map((g) => (g.subs ? h('div', { class: 'group' }, h('p', { class: 'cap' }, icon(g.ic), g.name), g.subs.map(([k, n, i]) => link(k, i === 'neu' ? [icon('plus'), n] : n, `sub ${i === 'neu' ? 'neusub' : ''}`, offen(k, i), i))) : link(g.key, [icon(g.ic), g.name], 'top'))), VERSION && h('p', { class: 'version' }, `Version ${VERSION}`));
  const dock = h('nav', { class: `adock ${NAV.length > 5 ? 'viele' : ''}`, 'aria-label': 'Bereiche' }, NAV.map((g) => link(g.subs ? letzt[g.key] || g.subs[0][0] : g.key, [icon(g.ic), h('span', {}, g.kurz || g.name)], '', drin(g))));
  const hier = NAV.find(drin); if (hier?.subs) letzt[hier.key] = seite;
  const bar = h('header', { class: 'bar' }, h('div', { class: 'stack' }, h('div', { class: 'row kopf' }, h('div', { class: 'grow' }, h('h1', {}, titel), unter && h('p', { class: 'small soft' }, unter)), aktion, seite !== 'hilfe' && iconBtn('frage', 'Hilfe zu dieser Seite', () => hilfeZu(eigener()?.std ? seite : basis.entwuerfe.some((e) => `e:${e.id}` === seite) ? 'entwerfen' : seite, zeit), { 'data-k': 'hilfe' })), hier?.subs && h('div', { class: 'seg subs' }, hier.subs.map(([k, n, i]) => link(k, n, '', offen(k, i), i))), leiste));
  let main = $('main', app);
  if (!main) { main = h('main', {}); fill(app, side, h('div', { class: 'page' }, bar, main), dock); } else { $('.side', app).replaceWith(side); $('.bar', app).replaceWith(bar); const x = $('.adock', app).scrollLeft; $('.adock', app).replaceWith(dock); dock.scrollLeft = x; }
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
  if (!tage || s[b.haupt] === undefined) return main && fill(main, h('div', { class: 'panel empty' }, h('h2', {}, basis.erst[b.ber[0]] || Object.keys(basis.erst).length > 1 ? 'Für diesen Zeitraum gibt es keine Messwerte' : 'Noch keine Messwerte'), !Object.keys(basis.erst).length ? h('p', { class: 'soft' }, 'Richte zuerst einen Zähler ein, dann erscheinen hier Verbrauch und Kosten.') : h('p', { class: 'soft' }, `Die ersten Werte stammen vom ${tag(basis.anfang)}.`), Object.keys(basis.erst).length ? btn('Zum aktuellen Jahr', () => gehe(seite, basis.heute.slice(0, 4)), { cls: 'main' }) : btn('Jetzt einrichten', () => zuSeite('einrichtung'), { cls: 'main' })));
  const x = v[b.haupt], egal = seite === 'pkw' ? 'egal' : 'weniger';
  const menge = { uebersicht: gewaehlt() ? bereiche().filter(([k]) => k !== 'pkw').map(([, t]) => t).join(', ') : 'Strom, Gas, Wasser und Abwasser', strom: mit(s.strom_kwh, 'kWh'), gas: `${mit(s.gas_m3, 'm³', 1)}, ${mit(s.gas_kwh, 'kWh')}`, wasser: mit(s.wasser_m3, 'm³', 1), pkw: mit(s.pkw_kwh, 'kWh', 1) }[seite];
  const viertes = A.prognose?.[b.haupt] ? fact('Hochrechnung', eur(A.prognose[b.haupt], 0), `bis ${tag(A.bis)}`) : A.vorname ? fact(`Im ${A.vorname}`, eur(A.vor[b.haupt]), A.vor[b.haupt] ? h('span', {}, 'seitdem ', aendern({ neu: s[b.haupt], alt: A.vor[b.haupt] }, egal)) : '') : null;
  const schnitt = seite === 'wasser' ? fact('Je Tag', mit(s.wasser_m3 * 1000 / tage, 'Liter'), 'im Durchschnitt') : seite === 'pkw' ? fact('Gefahren', mit(s.km, 'km'), 'laut Kilometerstand') : A.stufe === 'monat' ? fact('Schnitt je Monat', eur(s[b.haupt] / tage * 30.4375, 0), `aus ${tage} Tagen`) : fact('Schnitt je Tag', eur(s[b.haupt] / tage), `aus ${tage} Tagen`);
  const facts = h('div', { class: 'facts' }, fact(seite === 'pkw' ? 'Erstattung' : 'Kosten', eur(s[b.haupt]), menge), fact('Zum Vorjahr', x?.alt ? aendern(x, egal) : '–', x ? `${x.ab ? `seit ${kurztag(x.ab)}: ` : ''}${eur(x.neu, 0)} statt ${eur(x.alt, 0)}` : 'keine Vorjahreswerte'), schnitt, viertes);

  const haupt = h('section', { class: 'panel' });
  const zeichne = () => {
    const w = b.menge && ansicht.wert === 'menge', [e, d, r] = w ? b.menge : ['€', 2, b.kosten];
    fill(haupt, h('header', {}, h('h2', {}, w ? 'Verbrauch' : seite === 'pkw' ? 'Erstattung' : 'Kosten'), h('div', { class: 'row' }, b.menge && seg([['kosten', '€'], ['menge', b.menge[0]]], w ? 'menge' : 'kosten', (k) => { ansicht.wert = k; zeichne(); }, 'Einheit'), seg([['saeulen', A.stufe === 'monat' ? 'Je Monat' : 'Je Tag'], ['verlauf', 'Aufsummiert']], ansicht.art, (k) => { ansicht.art = k; zeichne(); }, 'Darstellung'))),
      diagramm({ keys: A.keys, reihen: r.map(([name, farbe, f]) => ({ name, farbe, werte: A.werte[f] })), vorjahrReihen: r.map(([, , f]) => A.vorjahr[f]), einheit: e, d, art: ansicht.art, oeffnen, name: `${b.name} ${A.titel}`, aus: ansicht.aus }));
  };
  zeichne();
  const zweit = [], T = { kennzahlen: () => facts };
  if (seite === 'uebersicht') {
    const zeile = (k, f, z) => h('a', { class: 'step', href: `#/${k}/${zeit}` }, h('span', { class: 'mark', style: `background:var(--${k})` }, icon(ZEICHEN[k])), h('span', { class: 'grow' }, h('b', {}, BERNAME[k]), h('small', {}, z)), h('span', { class: 'wert' }, eur(s[f]), h('small', {}, aendern(v[f], k === 'pkw' ? 'egal' : 'weniger'))), icon('next'));
    zweit.push(h('section', { class: 'panel liste' }, h('header', {}, h('h2', {}, 'Nach Bereich')), hat('strom') && zeile('strom', 'strom_eur', mit(s.strom_kwh, 'kWh')), hat('gas') && zeile('gas', 'gas_eur', mit(s.gas_m3, 'm³', 1)), hat('wasser') && zeile('wasser', 'wasser_eur', mit(s.wasser_m3, 'm³', 1)), hat('pkw') && zeile('pkw', 'erst_eur', `Erstattung für ${mit(s.pkw_kwh, 'kWh')}`)),
      (hat('pkw') || s.eigen_eur > 0) && h('section', { class: 'panel' }, h('h2', {}, 'Unterm Strich'), zeileWert('Nebenkosten', eur(s.summe_eur)), hat('pkw') && [zeileWert('Erstattung Ladestrom', eur(-(s.erst_eur || 0))), zeileWert('Bleibt', eur(s.netto_eur), true)], s.eigen_eur > 0 && h('p', { class: 'small soft' }, `Das Balkonkraftwerk hat dir zusätzlich ${eur(s.eigen_eur)} Strombezug erspart.`)));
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
    zweit.push(T.ab = h('section', { class: 'panel' }, h('h2', {}, 'Abrechnung für den Arbeitgeber'), h('p', {}, `Das PDF enthält die ${A.stufe === 'tag' ? 'Tageswerte' : 'Monatswerte'}, den Ladepunkt, deine Bestätigung zum Zähler und ein Feld für die Unterschrift.`), zeileWert('Zeitraum', A.titel), zeileWert('Betrag', eur(s.erst_eur), true), btn('Abrechnung als PDF', tu(async () => fertig(await erzeuge(['pkw'], ['pdf'])))  , { cls: 'main', ic: 'download' })));
  }
  const hinweise = [];
  const f = (w, d) => (w === null || w === undefined ? '–' : de(w, d)), sp = A.stufe === 'tag' ? b.spalten.filter((y) => y[1] !== 'kwh_hgt') : b.spalten;
  const tabelle = h('details', { class: 'panel' }, h('summary', {}, 'Alle Werte als Tabelle'), h('div', { class: 'tab' }, h('table', {}, h('thead', {}, h('tr', {}, h('th', {}, A.stufe === 'tag' ? 'Tag' : 'Monat'), sp.map(([t, , e]) => h('th', {}, t, h('br'), e)))), h('tbody', {}, A.keys.map((k, i) => A.tage[i] > 0 && h('tr', {}, h('td', {}, k.length === 7 ? marke(k) : tag(k)), sp.map(([, y, , d]) => h('td', {}, f(A.werte[y][i], d)))))), h('tfoot', {}, h('tr', {}, h('td', {}, 'Summe'), sp.map(([, y, , d]) => h('td', {}, f(s[y], d))))))));
  const ab = !['uebersicht', 'pkw'].includes(seite) && A.abschlag[seite] > 0 && art(zeit) !== 'frei' ? A.abschlag[seite] * (art(zeit) === 'jahr' ? 12 : 1) : 0, soll = A.prognose?.[b.haupt] ?? s[b.haupt];
  hinweise.push(A.luecken.length > 0 && h('p', { class: 'note' }, `Datenlücken: ${A.luecken.join('; ')}.`), ab > 0 && h('p', { class: 'note' }, `Abschläge ${eur(ab)}, erwartete Kosten ${eur(soll)}: ${soll > ab ? `voraussichtlich ${eur(soll - ab)} Nachzahlung` : `voraussichtlich ${eur(ab - soll)} Guthaben`}.`));
  if (!main) return { kennzahlen: h('div', { class: 'stack', style: 'gap:14px' }, facts, hinweise), verbraucher: T.verbraucher?.(), abrechnung: T.ab };
  const E = basis.einrichtung, offen = Object.values(E.schritte).filter((x) => !x).length, karte = seite === startseite(E) && E.karte && offen > 0 && h('section', { class: 'panel liste' }, h('header', {}, h('h2', {}, 'Einrichtung abschließen'), btn('Ausblenden', tu(async () => { basis.einrichtung = (await api('PUT', 'api/eingerichtet', { ja: true })).einrichtung; route(); }), { cls: 'small' })), schrittliste(E.schritte, zuSeite));
  return fill(main, karte, facts, hinweise[0], haupt, hinweise[1], zweit.length > 1 ? h('div', { class: 'cols' }, zweit) : zweit, tabelle);
}
const zeileWert = (t, w, fett) => h('div', { class: 'row', style: 'justify-content:space-between' }, h('span', { class: fett ? '' : 'soft' }, fett ? h('b', {}, t) : t), h('b', { style: `font-variant-numeric:tabular-nums${fett ? ';font-size:1.25rem' : ''}` }, w));

const eigener = () => (seite.startsWith('e:') ? basis.entwuerfe.find((e) => e.id === seite.slice(2)) : TSEITE[seite] ? { id: `std-${seite}`, name: TSEITE[seite], std: true } : basis.seiten.includes(seite) ? { id: `std-${seite}`, name: B[seite].name, std: true } : null);
const entwurfsid = () => (seite.startsWith('e:') ? seite.slice(2) : `std-${seite}`);

/* ---------- Export ---------- */
const erzeuge = async (bereiche, formate, z = zeit, mehr = {}) => { const [von, bis] = spanne(z); return (await api('POST', 'api/berichte', { bereiche, formate, von, bis, ...mehr })).dateien; };
const pfad = (n) => `api/berichte/${encodeURIComponent(n)}`;
const bername = (n) => { const eig = basis.entwuerfe.find((e) => n.startsWith(`${e.datei}_`)); if (eig) n = `${eig.name.replaceAll('_', ' ')}_${n.slice(eig.datei.length + 1)}`; const [w, ...z] = n.replace(/\.\w+$/, '').split('_'); return `${w.replace('Zaehlerstaende', 'Zählerstände').replace('Uebersicht', 'Übersicht')} ${z.length > 1 ? z.map(tag).join(' bis ') : z[0].length === 10 ? tag(z[0]) : zname(z[0])}`; };
/** Datei im Browser herunterladen */
const herunter = async (n) => { const a = h('a', { href: `${pfad(n)}?dl=1`, download: n }); document.body.append(a); a.click(); a.remove(); };
function dateizeile(n, unter, weg) {
  const pdf = n.endsWith('.pdf');
  const teilen = tu(async () => { const b = await (await fetch(pfad(n))).blob(), f = new File([b], n, { type: b.type }); if (!navigator.canShare?.({ files: [f] })) throw new Error('Teilen geht auf diesem Gerät nicht. Lade die Datei herunter.'); try { await navigator.share({ files: [f] }); } catch (e) { if (e.name !== 'AbortError') throw e; } });
  return h('div', { class: 'step' }, h('span', { class: 'mark' }, h('b', { class: 'small' }, pdf ? 'PDF' : 'XLS')), h('span', { class: 'grow' }, h('b', {}, bername(n)), unter && h('small', {}, unter)), navigator.canShare && iconBtn('share', 'Teilen', teilen), h('a', { class: 'ibtn', href: `${pfad(n)}?dl=1`, download: n, 'aria-label': `${n} herunterladen`, title: 'Herunterladen' }, icon('download')), weg);
}
const fertig = (l) => sheet(l.length > 1 ? 'Berichte sind fertig' : 'Bericht ist fertig', h('div', { class: 'stack liste' }, l.map((n) => dateizeile(n, n.endsWith('.pdf') ? 'zum Ansehen und Drucken' : 'mit Diagrammen und Summenformeln'))), h('p', { class: 'small soft' }, 'Du findest sie auch unter Berichte.'));
function exportieren() {
  const eig = eigener(), name = eig ? eig.name : B[seite].name; let partei = ''; const wohn = eig && !eig.std && basis.parteien.length > 1 && h('label', { class: 'f' }, 'Wohnung', h('select', { onchange: (e) => { partei = e.target.value; } }, h('option', { value: '' }, 'Wie im Bericht eingestellt'), h('option', { value: 'alle' }, `Alle ${basis.parteien.length}, je eine Datei`), basis.parteien.map((p) => h('option', { value: p.id }, p.name)))), los = (fo) => tu(async () => { const l = eig ? await erzeuge([], fo, zeit, { art: 'eigen', entwurf: eig.id, partei }) : await erzeuge(B[seite].ber, fo); d.close(); fertig(l); });
  const d = sheet(`${name} exportieren`, h('p', {}, `Zeitraum: ${zname(zeit)}`), wohn, h('div', { class: 'two' }, btn('PDF', los(['pdf']), { cls: 'main', ic: 'bericht' }), btn('Excel', los(['xlsx']), { cls: 'main', ic: 'grid' })), btn('Beides', los(['pdf', 'xlsx'])), h('h3', {}, 'Aussehen ändern'), h('div', { class: 'two' }, ...[['pdf', 'PDF gestalten'], ['excel', 'Excel gestalten']].map(([k, t]) => btn(t, () => { d.close(); location.hash = `#/entwurf/${zeit}/${entwurfsid()}/${k}`; }, { cls: 'small', ic: 'edit' }))));
}

/* ---------- Berichte ---------- */
async function berichte(main, n) {
  const l = await api('GET', 'api/berichte'); if (n !== lauf) return;
  const vm = weiter(basis.heute.slice(0, 7), -1); let z = art(zeit) === 'frei' ? vm : zeit, a = bereiche().length ? 'bericht' : 'zaehler';
  const ber = new Set(bereiche().map(([k]) => k)), fo = new Set(['pdf']);
  const wahl = (set, ein) => h('div', { class: 'wahl' }, ein.map(([k, t]) => h('label', {}, h('input', { type: 'checkbox', checked: set.has(k), onchange: (e) => (e.target.checked ? set.add(k) : set.delete(k)) }), t)));
  const form = h('section', { class: 'panel' });
  const monate = []; for (let m = basis.heute.slice(0, 7); m >= basis.anfang.slice(0, 7); m = weiter(m, -1)) monate.push(m);
  const jahre = [...new Set(monate.map((m) => m.slice(0, 4)))];
  let v1 = `${basis.heute.slice(0, 4)}-01-01`, v2 = basis.heute, tarife = true;
  const datum = (t, w, set) => h('label', { class: 'f' }, t, h('input', { type: 'date', value: w, min: basis.anfang, max: basis.heute, onchange: (e) => set(e.target.value) }));
  const male = () => fill(form, h('h2', {}, 'Neuer Bericht'), seg([['bericht', 'Auswertung'], ['zaehler', 'Zählerstände']], a, (k) => { a = k; male(); }, 'Art'),
    a === 'bericht' ? [h('h3', {}, 'Bereiche'), wahl(ber, bereiche()), h('h3', {}, 'Zeitraum'), seg([['monat', 'Monat'], ['jahr', 'Jahr'], ['frei', 'Frei']], z === 'frei' ? 'frei' : art(z), (k) => { z = k === 'frei' ? 'frei' : k === 'jahr' ? jahre[0] : vm; male(); }, 'Zeitraum'),
      z === 'frei' ? h('div', { class: 'two' }, datum('Von', v1, (w) => { v1 = w; }), datum('Bis', v2, (w) => { v2 = w; })) : h('select', { 'aria-label': 'Zeitraum', onchange: (e) => { z = e.target.value; } }, (art(z) === 'jahr' ? jahre : monate).map((m) => h('option', { value: m, selected: m === z }, zname(m) + (m === basis.heute.slice(0, m.length) ? ' (läuft noch)' : '')))),
      schalter('Preise und Hinweise anhängen', null, tarife, (w) => { tarife = w; })] : [h('p', { class: 'soft' }, 'Nachweis aller Zählerstände an einem Tag, zum Beispiel für die Jahresablesung.'), datum('Ablesetag', v2, (w) => { v2 = w; })],
    h('h3', {}, 'Format'), wahl(fo, [['pdf', 'PDF'], ['xlsx', 'Excel']]),
    btn('Bericht erstellen', tu(async () => { const f = a === 'zaehler' ? await erzeuge([], [...fo], `${v2}_${v2}`, { art: 'zaehler' }) : await erzeuge([...ber], [...fo], z === 'frei' ? `${v1}_${v2}` : z, { tarife }); await berichte(main, n); fertig(f); }), { cls: 'main', ic: 'plus' }));
  male();
  const loesche = async (w) => { if (!w.length || !await frage(w.length > 1 ? `${w.length} Berichte löschen?` : 'Bericht löschen?', w.length > 1 ? 'Die ausgewählten Dateien werden endgültig gelöscht. Du kannst sie jederzeit neu erstellen.' : `${bername(w[0].name)} wird endgültig gelöscht. Du kannst den Bericht jederzeit neu erstellen.`, 'Löschen')) return; for (const x of w) await api('DELETE', pfad(x.name)); toast(w.length > 1 ? `${w.length} Berichte gelöscht` : 'Bericht gelöscht'); if (n === lauf) await berichte(main, n); };
  const weg = (x) => iconBtn('trash', 'Löschen', tu(() => loesche([x])));
  fill(main, h('div', { class: 'cols' }, form, mehrfach('Fertige Berichte', null, l, (x) => dateizeile(x.name, `${new Date(x.am * 1000).toLocaleDateString(LOCALE, { day: 'numeric', month: 'short', year: 'numeric' })}, ${Math.max(1, Math.round(x.bytes / 1024))} KB`, weg(x)), (x) => bername(x.name), loesche, h('p', { class: 'soft' }, 'Noch keine. Stell hier deinen ersten Bericht zusammen.'))));
}

/* ---------- Preise ---------- */
async function preise(main, n) {
  const [T, E] = await Promise.all([api('GET', 'api/tarife'), api('GET', 'api/einstellungen')]); if (n !== lauf) return;
  const aus = { preise: {}, neu: {}, ab: {}, ende: {}, abschlag: {}, texte: {} };
  const num = (w, set, t) => h('input', { inputmode: 'decimal', value: w === null || w === undefined ? '' : String(w).replace('.', KOMMA), 'aria-label': t, oninput: (e) => set(e.target.value) });
  const dat = (t, k, g) => h('label', { class: 'f' }, t, h('input', { type: 'date', value: T[k][g], onchange: (e) => { aus[k][g] = e.target.value; } }));
  const MEHR = { pv: ['Solaranlage', 'sonne', 'pv'], wp: ['Wärmepumpe', 'waerme', 'fw'], oel: ['Heizöl', 'wasser', 'aw'], pellets: ['Pellets', 'waerme', 'pv'], fern: ['Fernwärme', 'home', 'fw'] }, anlage = { ...E.anlage };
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
  fill(main, h('p', { class: 'soft' }, T.helfer ? 'Die Preise stehen in deinen Helfern in Home Assistant. Änderungen hier gelten deshalb auch für Dashboards, die sie anzeigen.' : 'Die Preise stehen auf deiner Rechnung. Trag sie mit Mehrwertsteuer ein.'), h('div', { class: 'cols' }, ['strom', 'pv', 'gas', 'wp', 'oel', 'pellets', 'fern', 'wasser', 'pkw'].filter((g) => hat(g) || (g === 'strom' && hat('pv', 'wp', 'ofen'))).map(gruppe)), h('div', { class: 'savebar' }, btn('Preise speichern', tu(async () => { const r = await api('PUT', 'api/tarife', aus); if (JSON.stringify(anlage) !== JSON.stringify(E.anlage)) { await api('PUT', 'api/einstellungen', { anlage }); r.geaendert += 1; } toast(r.geaendert ? 'Gespeichert, die Kosten sind neu berechnet' : 'Nichts geändert'); preise(main, n); }), { cls: 'main' })));
}

/* ---------- Messgeräte und Automatik ---------- */
async function quellen(main, n) {
  const E = await api('GET', 'api/einstellungen'); if (n !== lauf) return;
  const anlage = { ...E.anlage }, dc = h('div', { class: 'stack' }), malDc = () => { ratDc(q, anlage, E); fill(dc, hat('akku') && dcFragen(q, anlage).length > 0 && h('section', { class: 'panel stack' }, h('h2', {}, 'Bauart der Speicher'), dcFragen(q, anlage).map((x) => { x.addEventListener('change', () => { leiste.hidden = false; }); return x; }))); };
  const q = { ...E.quellen }, offen = Object.keys(E.vorschlag).filter((k) => plaetze().some(([, , l]) => l.some(([x]) => x === k))), knopf = btn('Messgeräte speichern', tu(async () => { await api('PUT', 'api/einstellungen', { quellen: q, anlage }); ordne(await api('GET', 'api/basis?neu')); leiste.hidden = true; toast('Gespeichert, alle Werte sind neu geladen'); }), { cls: 'main' }), leiste = h('div', { class: 'savebar', hidden: true }, knopf), ort = h('div');
  zuordnen(ort, { q, heute: basis.heute, arten: Object.fromEntries(E.auswahl.map((x) => [x.id, x.art])), geaendert: () => { leiste.hidden = JSON.stringify(q) === JSON.stringify(E.quellen); malDc(); }, plaetze: plaetze().map(([t, , l]) => [t, l]) });
  fill(main, h('p', { class: 'soft' }, 'Mit diesen Werten rechnen die Standardberichte. Am PC ziehst du ein Gerät auf den passenden Platz, am Handy tippst du den Platz an.'), offen.length > 0 && h('section', { class: 'panel stack' }, h('h2', {}, 'Vorschläge'), h('p', { class: 'soft' }, 'Zu diesen Plätzen habe ich ein passendes Gerät gefunden, meist aus deinem Energie-Dashboard.'), btn(`${offen.length} Vorschläge übernehmen`, tu(async () => { await api('PUT', 'api/einstellungen', { quellen: Object.fromEntries(offen.map((k) => [k, E.vorschlag[k]])) }); ordne(await api('GET', 'api/basis?neu')); toast('Übernommen. Prüfe den Verbrauch der letzten 30 Tage.'); quellen(main, n); }), { cls: 'small main', ic: 'haken' })), ort, dc, leiste); malDc();
}
async function automatik(main, n) {
  const E = await api('GET', 'api/einstellungen'); if (n !== lauf) return;
  const a = E.auto, ber = new Set(a.bereiche), eig = new Set(a.eigene || []), setz = (k) => (w) => { a[k] = w; };
  fill(main, h('section', { class: 'panel' }, h('h2', {}, 'Berichte von selbst'), schalter('Jeden Monat', 'Am 1. ab 6 Uhr für den Vormonat', a.monat, setz('monat')), schalter('Jedes Jahr', 'Am 1. Januar für das ganze Vorjahr', a.jahr, setz('jahr')), schalter('In Home Assistant melden', 'Mitteilung, sobald ein Bericht fertig ist', a.melden, setz('melden')), bereiche().length > 0 && h('h3', {}, 'Bereiche'), h('div', { class: 'wahl' }, bereiche().map(([k, t]) => h('label', {}, h('input', { type: 'checkbox', checked: ber.has(k), onchange: (e) => (e.target.checked ? ber.add(k) : ber.delete(k)) }), t))), basis.entwuerfe.length > 0 && [h('h3', {}, 'Eigene Berichte'), h('div', { class: 'wahl' }, basis.entwuerfe.map((x) => h('label', {}, h('input', { type: 'checkbox', checked: eig.has(x.id), onchange: (e) => (e.target.checked ? eig.add(x.id) : eig.delete(x.id)) }), x.name)))], h('h3', {}, 'Format'), schalter('PDF', null, a.pdf, setz('pdf')), schalter('Excel', null, a.xlsx, setz('xlsx')), h('p', { class: 'small soft' }, `Alle Berichte liegen im Ordner ${E.ordner}.`)),
    h('div', { class: 'savebar' }, btn('Automatik speichern', tu(async () => { await api('PUT', 'api/einstellungen', { auto: { ...a, bereiche: [...ber].filter((k) => hat(k)), eigene: [...eig] } }); toast('Gespeichert'); }), { cls: 'main' })));
}

const neuGeladen = (l, s) => { basis.entwuerfe = l; if (s) basis.seiten = s; };
/** Feste Teile einer Standardseite, einmal geladen und dann in jeden Baustein gesetzt */
function festeTeile(vorgabe) {
  const alle = {}, n = lauf;
  return (teil, welche = vorgabe || 'uebersicht') => { const ort = h('div', { class: 'efest' }, h('p', { class: 'liest' }, 'Wird geladen')); alle[welche] ||= seitenteile(null, n, welche); alle[welche].then((T) => { if (T?.[teil]) fill(ort, T[teil]); else fill(ort, h('p', { class: 'soft' }, 'Für diesen Zeitraum gibt es keine Messwerte.')); }).catch((e) => fill(ort, h('p', { class: 'soft' }, e.message))); return ort; };
}
function zuSeite(s, id, mehr) { const z = `#/${s}/${zeit}${id ? `/${id}` : ''}${mehr ? `/${mehr}` : ''}`; if (location.hash === z) route(); else location.hash = z; }
/** Letzter voller Monat */
const vormonat = () => { const d = new Date(`${basis.heute.slice(0, 7)}-01T12:00`); d.setMonth(d.getMonth() - 1); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`; };
const entwerfenSeite = async (main) => entwerfen(main, { berichte: basis.entwuerfe, rubriken: rubriken(), neuGeladen, gehe: zuSeite, vorlagen: () => zuSeite('vorlagen') });
const vorlagen = (main, n) => { const j = zeit.slice(0, 4), m = art(zeit) === 'monat' ? zeit : j === basis.heute.slice(0, 4) ? vormonat() : `${j}-12`; return vorlagenSeite(main, { passt: vorlagePasst, noch: () => n === lauf, gehe: zuSeite, rubriken: rubriken(), neuGeladen, spanne: { monat: spanne(m), jahr: spanne(j) } }); };
const baukasten = (main, n) => { const j = zeit.slice(0, 4); return baukastenSeite(main, { noch: () => n === lauf, gehe: zuSeite, rubriken: rubriken(), neuGeladen, passt: vorlagePasst, spanne: spanne(art(zeit) === 'frei' ? j : zeit), zeitname: zname(art(zeit) === 'frei' ? j : zeit) }); };
const eigen = (main, n) => ansehen(main, { id: entwurfsid(), fest: festeTeile(B[seite] ? seite : null), spanne: spanne(zeit), noch: () => n === lauf, oeffnen: (k) => gehe(seite, k), bearbeiten: () => { location.hash = `#/entwurf/${zeit}/${entwurfsid()}`; } });
let designerZu = null, gezeigt = false;
const neu_ = (main, n) => { const j = basis.heute.slice(0, 4); return assistentSeite(main, { noch: () => n === lauf, art: welcher, erst: !basis.einrichtung.schritte.bericht && basis.einrichtung.karte, themen: basis.themen, gehe: (z, ...m) => zuSeite(z === 'uebersicht' ? startseite(basis.einrichtung) : z, ...m), neuGeladen, ordne: async () => ordne(await api('GET', 'api/basis')), fertigeBasis: (e) => { if (e) basis.einrichtung = e; else api('GET', 'api/basis?neu').then(ordne).catch(() => {}); }, spanne: spanne(art(zeit) === 'frei' ? j : zeit), rubriken: rubriken(), laden: herunter }); };
/** Fertigen Bericht aus Kosten oder Raumklima anlegen und öffnen */
const schnell = async (was) => { const r = await api('POST', 'api/assistent', was); neuGeladen(r.entwuerfe, r.seiten); toast('Der Bericht steht jetzt im Menü unter „Eigene Berichte“'); gehe(`e:${r.entwurf.id}`); };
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
async function einrichtung(main, n) { const E = basis.einrichtung.schritte, sw = await sprachwahl(); if (n !== lauf) return; fill(main, h('section', { class: 'panel liste' }, h('h2', {}, Object.values(E).every(Boolean) ? 'Alles eingerichtet' : 'Das fehlt noch'), welcher === 'plan' && h('p', { class: 'soft' }, 'Das ist dein Plan. Du musst nicht alles heute erledigen, die App merkt sich den Stand.'), schrittliste(E, zuSeite), naechster(E) && btn('Nächsten Schritt starten', () => zuSeite(...naechster(E)), { cls: 'main', ic: 'next' })), h('section', { class: 'panel stack' }, h('h2', {}, 'Was du auswertest'), h('p', {}, gewaehlt() ? gewaehlt().map((k) => THEMEN[k][0]).join(', ') : 'Noch nichts ausgewählt, deshalb zeigt die App alles.'), h('p', { class: 'small soft' }, 'Menü, Einstellungen und Vorlagen richten sich danach.'), btn('Auswahl ändern', () => themenSheet(async () => { ordne(await api('GET', 'api/basis')); route(); }), { cls: 'small', ic: 'edit' })), hat('strom') && h('section', { class: 'panel' }, h('h2', {}, 'Einführung'), h('p', { class: 'soft' }, 'Der Assistent zeigt am Beispiel des Stromzählers, wie du zu einem fertigen Bericht kommst.'), btn('Einführung starten', () => zuSeite('neu', 'strom'), { cls: 'main', ic: 'bolt' })), sw, sicherung()); }
const zaehlerRahmen = () => rahmen('Manuelle Ablesungen', null, h('div', { id: 'zaktion' }));
const zaehler = (main, n) => { const anlegen = neuerZaehler; neuerZaehler = false; return zaehlerSeite(main, { welcher, zeit, anlegen, noch: () => n === lauf, ordne: async () => ordne(await api('GET', 'api/basis?neu')), bekannt: (l) => { // Menü nachziehen, wenn ein Zähler dazukam, anders heißt oder weg ist
  const E = basis.einrichtung, neu = l.map((z) => ({ id: z.id, name: z.name })); if (JSON.stringify(neu) !== JSON.stringify(E.hand)) { E.hand = neu; E.zaehler = neu.length; zaehlerRahmen(); } } }); };

/** Neue Liste übernehmen und das Menü gleich nachziehen */
const menueNeu = (l, s) => { neuGeladen(l, s); if (seite === 'entitaeten') rahmen('Entitäten'); };
const entitaeten = (main, n) => entitaetenSeite(main, { noch: () => n === lauf, fertig, gehe: zuSeite, neuGeladen: menueNeu, startFilter: welcher, berichte: () => basis.entwuerfe, ordne: async () => ordne(await api('GET', 'api/basis?neu')), loesche: (b) => loescheEntwuerfe([b], menueNeu) });
const dashboard = (main, n) => dashboardSeite(main, { noch: () => n === lauf });
const SEITEN = { dashboard, entitaeten, berichte, baukasten, preise, quellen, automatik, zaehler, entwerfen: entwerfenSeite, vorlagen, kosten, klima, grunddaten, einrichtung, neu: neu_, hilfe: (main, n) => hilfeSeite(main, { noch: () => n === lauf, welcher, zeit }) };

/* ---------- Start ---------- */
async function route() {
  const n = ++lauf;
  if (designerZu) { designerZu(); designerZu = null; }
  try {
    if (!basis) { fill(app, h('div', { class: 'empty', style: 'min-height:80dvh;align-content:center' }, h('h2', {}, 'Messwerte werden geladen'), h('p', { class: 'soft' }, 'Beim ersten Mal dauert das ein paar Sekunden.'))); ordne(await api('GET', 'api/basis')); app.replaceChildren(); }
    const [, s, z, dazu, mehr] = decodeURI(location.hash).split('/'); welcher = dazu ? decodeURIComponent(dazu) : null; zeit = gueltig(z) ? z : zeit || basis.heute.slice(0, 4); if (seite !== s) ansicht.aus = new Set(); 
    if (s === 'zaehler' && dazu === 'neu') { neuerZaehler = true; welcher = null; history.replaceState(null, '', `#/zaehler/${zeit}`); }
    const std = dazu?.startsWith('std-') && (B[dazu.slice(4)] || TSEITE[dazu.slice(4)]) ? dazu.slice(4) : null;
    if (s === 'entwurf' && (std || basis.entwuerfe.some((e) => e.id === dazu))) { seite = s; app.replaceChildren(); designerZu = await designer(app, { id: dazu, start: ['excel', 'pdf'].includes(mehr) ? mehr : 'bericht', fest: festeTeile(std), laden: herunter, zeitname: zname(zeit), spanne: spanne(zeit), rubriken: rubriken(), neuGeladen, zurueck: () => { designerZu = null; location.hash = std ? `#/${std}/${zeit}` : `#/e:${dazu}/${zeit}`; } }); return; }
    seite = B[s] || TSEITE[s] || basis.entwuerfe.some((e) => `e:${e.id}` === s) || SEITEN[s] ? s : startseite(basis.einrichtung); if (seite === 'uebersicht' && !sichtbar(seite)) seite = startseite(basis.einrichtung);
    if (!s && basis.einrichtung.neu) seite = 'neu';
    if (['einrichtung', 'neu', 'uebersicht'].includes(seite) && gezeigt) ordne(await api('GET', 'api/basis')); gezeigt = true; if (n !== lauf) return;
    const neu = iconBtn('neu', 'Messwerte neu laden', tu(async () => { ordne(await api('GET', 'api/basis?neu')); toast('Alle Werte sind neu geladen'); route(); }));
    const eig = eigener(), kopfknopf = (...k) => h('div', { class: 'row', style: 'flex-wrap:nowrap;gap:4px' }, ...k);
    const stift = () => iconBtn('edit', 'Seite bearbeiten', () => { location.hash = `#/entwurf/${zeit}/${entwurfsid()}`; });
    const main = eig && !eig.std ? rahmen(eig.name, null, kopfknopf(iconBtn('trash', 'Bericht löschen', tu(async () => { if (await loescheEntwuerfe([eig], neuGeladen)) zuSeite('entwerfen'); })), iconBtn('edit', 'Bericht bearbeiten', () => { location.hash = `#/entwurf/${zeit}/${eig.id}`; }), btn('Export', exportieren, { cls: 'small main', ic: 'download' })), zeitleiste()) : B[seite] || TSEITE[seite] ? rahmen(TSEITE[seite] || B[seite].name, seite === 'pkw' ? basis.kennzeichen : null, kopfknopf(neu, stift(), seite === 'uebersicht' && iconBtn('plus', 'Neue Auswertung', () => zuSeite('neu'), { 'data-k': 'neu' }), btn('Export', exportieren, { cls: 'small main', ic: 'download' })), zeitleiste()) : ['kosten', 'klima'].includes(seite) ? rahmen(seite === 'kosten' ? 'Kosten' : 'Raumklima', null, h('div', { id: 'zaktion', class: 'row', style: 'flex-wrap:nowrap;gap:4px' }), zeitleiste()) : seite === 'zaehler' ? zaehlerRahmen() : rahmen({ dashboard: 'Berichte auf dem Dashboard', entitaeten: 'Entitäten', berichte: 'Berichte', baukasten: 'Bericht zusammenstellen', preise: 'Preise', quellen: 'Messgeräte', automatik: 'Automatik', entwerfen: 'Berichte entwerfen', vorlagen: 'Vorlagen', grunddaten: 'Grunddaten', einrichtung: 'Einrichtung', neu: 'Neue Auswertung', hilfe: 'Hilfe' }[seite]);
    main.classList.add('laedt');
    try { await (eig ? eigen : B[seite] ? auswertung : SEITEN[seite])(main, n); } catch (e) { if (n === lauf) fill(main, h('div', { class: 'panel empty' }, h('h2', {}, 'Das hat nicht geklappt'), h('p', { class: 'soft' }, e.message), btn('Noch einmal versuchen', route, { cls: 'main' }))); console.error(e); }
    if (n === lauf) main.classList.remove('laedt');
  } catch (e) { fill(app, h('div', { class: 'empty', style: 'min-height:80dvh;align-content:center' }, h('h2', {}, 'Keine Verbindung zu Home Assistant'), h('p', { class: 'soft' }, e.message), btn('Noch einmal versuchen', route, { cls: 'main' }))); }
}
if (KARTE) karte(app, { ordne: (b) => ordne({ ...b, entwuerfe: [], seiten: [], parteien: [], einrichtung: { schritte: {} } }), setz: (z, id) => { zeit = z; seite = id.startsWith('std-') && B[id.slice(4)] ? id.slice(4) : 'karte'; return ++lauf; }, noch: (n) => n === lauf, spanne, zname, gueltig, leiste: () => zeitleiste(), fest: () => festeTeile(B[seite] ? seite : null) });
else {
  addEventListener('hashchange', () => { document.querySelectorAll('dialog[open]').forEach((d) => d.close()); scrollTo(0, 0); route(); });
  route();
}
