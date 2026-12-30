// Eigene Berichte: ansehen und im Designer zusammenstellen (ziehen mit Maus oder Finger, alles auch per Antippen)
import { SPRACHEN } from './sprache.js';
import { $, api, btn, de, fill, frage, h, icon, iconBtn, marke, mehrfach, schalter, seg, sheet, tag, toast, tu } from './teile.js';
import { holeGrunddaten, textSheet } from './grunddaten.js';
import { diagramm, rang, ring } from './diagramm.js';
import { vorlagenWahl, zuordnungSheet } from './vorlagen.js';
import { terme } from './rechner.js';
import { jetzt, neueSuche, sucht, suchkopf, trefferBaum } from './suche.js';
import { abrEinstellen, abrInhalt, abrNeu, platzhalter, position, wertSheet } from './abrechnung.js';

export const TYPEN = { kennzahl: ['Kennzahl', 'zaehler', 6, 1], saeulen: ['Säulen', 'chart', 6, 2], linie: ['Linie', 'linie', 6, 2], kreis: ['Kreis', 'kreis', 6, 2], rang: ['Rangliste', 'rang', 6, 2], tabelle: ['Tabelle', 'tabelle', 12, 2], text: ['Text', 'text', 12, 1],
  rechnung: ['Rechnung', 'bericht', 12, 2], zaehler: ['Zählerstände', 'zaehler', 12, 1], angaben: ['Angaben', 'liste', 12, 1], formel: ['Rechner', 'formel', 12, 1], fotos: ['Zählerfotos', 'kamera', 12, 2], unterschrift: ['Unterschrift', 'edit', 12, 1], briefkopf: ['Briefkopf', 'brief', 12, 2], gruss: ['Grußformel', 'edit', 12, 1], klima: ['Raumklima', 'fenster', 12, 2], analyse: ['Auswertung', 'suche', 12, 2] };
const BRIEF = ['briefkopf', 'text', 'gruss', 'unterschrift'], ABR = ['rechnung', 'zaehler', 'angaben', 'formel', 'fotos', 'unterschrift', 'briefkopf', 'gruss', 'klima', 'analyse'], NIMMT = ['rechnung', 'zaehler', 'formel', 'fotos'], DIA = ['kennzahl', 'saeulen', 'linie', 'kreis', 'rang', 'tabelle'], OHNE = ['text', 'fest', 'angaben', 'unterschrift', 'briefkopf', 'gruss', 'klima', 'analyse'];
const FEST = { kennzahlen: 'Kennzahlen', verbraucher: 'Wer verbraucht was?', abrechnung: 'Abrechnung für den Arbeitgeber' };
const typname = (b) => (b.typ === 'fest' ? FEST[b.teil] : TYPEN[b.typ][0]), typbild = (b) => (b.typ === 'fest' ? { kennzahlen: 'zaehler', verbraucher: 'rang', abrechnung: 'auto' }[b.teil] : TYPEN[b.typ][1]);
const GEMISCHT = ['kennzahl', 'tabelle', 'rang'], RNAME = { summe: 'Summe', mittel: 'Mittelwert', min: 'Minimum', max: 'Maximum', stand: 'Zählerstand' };
export const schl = (w) => w.id + (w.kosten ? '|eur' : ''), kopie = (x) => JSON.parse(JSON.stringify(x)), neueId = () => Math.random().toString(36).slice(2, 10);
/** Beschriftung aus dem Baum: Gerät und Wert, je einmal */
export const schild = (w) => (w.id.startsWith('app:') || ['Statistiken', 'Ohne Gerät'].includes(w.geraet) ? w.name : `${w.geraet.trim()} ${w.name}`).replace(/\s+/g, ' ').slice(0, 80);
/** Eigenes Diagramm für einen Wert, wenn er außerhalb des Designers eingefügt wird */
export const wertBaustein = (w) => ({ id: neueId(), typ: w.art === 'mittel' ? 'linie' : 'saeulen', titel: schild(w).slice(0, 60), breite: 6, hoehe: 2, werte: [{ id: w.id, name: schild(w), farbe: 1, kosten: false }], gestapelt: true, vergleich: false });
const stellen = (x, e) => (x === null ? 0 : e === '€' ? 2 : Math.abs(x) >= 1000 ? 0 : Math.abs(x) >= 10 ? 1 : 2);
export const zeig = (x, e) => (x === null || x === undefined ? '–' : `${de(x, stellen(x, e))} ${e}`.trim());
const rechnung = (b, v) => (b.rechnung && !(b.rechnung === 'summe' && v.art === 'mittel') && !(b.rechnung === 'stand' && v.stand === null) ? b.rechnung : v.art === 'summe' ? 'summe' : 'mittel');

/** Inhalt eines Bausteins mit fertigen Daten. fest(teil) liefert die Teile der Standardseiten */
const fuelle = (t, k) => t.replace(/\{(\w+)\}/g, (m, w) => (k && w.toLowerCase() in k ? k[w.toLowerCase()] || '–' : m));
function inhalt(b, D, oeffnen, fest, teil, k) {
  if (b.typ === 'fest') return fest(b.teil, b.seite);
  if (ABR.includes(b.typ)) return teil(b);
  if (b.typ === 'text') return h('div', { class: b.gross ? 'btext gross' : 'btext' }, b.text ? fuelle(b.text, k) : h('span', { class: 'soft' }, 'Leerer Text'));
  if (!b.werte.length) return h('p', { class: 'bleer' }, icon(TYPEN[b.typ][1]), 'Zieh einen Wert hierher');
  if (!D || b.werte.some((w) => !D.werte[schl(w)])) return h('p', { class: 'bleer' }, h('span', { class: 'liest' }, 'Werte werden geladen'));
  const W = b.werte.map((w) => ({ name: w.name || D.werte[schl(w)].name, farbe: `r${w.farbe}`, v: D.werte[schl(w)] })), e = W[0].v.einheit, hoch = { 1: 150, 2: 240, 3: 380 }[b.hoehe];
  const alles = W.flatMap((x) => x.v.reihe).filter((x) => x !== null), d = Math.max(0, ...alles.map(Math.abs)) >= 1000 ? 0 : e === '€' ? 2 : Math.max(0, ...alles.map(Math.abs)) >= 100 ? 1 : 2;
  const vj = b.vergleich && W.some((x) => x.v.vorjahr.some((y) => y !== null));
  if (b.typ === 'kennzahl') return h('div', { class: 'bkenn' }, W.map(({ name, v }) => { const r = rechnung(b, v), p = b.vergleich && v.alt && ['summe', 'mittel'].includes(r) ? (v.neu - v.alt) / Math.abs(v.alt) * 100 : null; return h('div', {}, h('span', {}, name), h('b', {}, zeig(v[r], v.einheit)), h('small', {}, `${RNAME[r]}${p === null ? '' : `, Vorjahr ${p > 0 ? '+' : ''}${de(p, 1)} %`}`)); }));
  if (b.typ === 'kreis') return ring(W.map(({ name, farbe, v }) => ({ name, farbe, wert: v[rechnung(b, v)] })), e, stellen(Math.max(...W.map((x) => x.v[rechnung(b, x.v)] || 0)), e));
  if (b.typ === 'rang') return rang(W.map(({ name, farbe, v }) => { const x = v[rechnung(b, v)] || 0; return { name, farbe, kwh: x, einheit: v.einheit, d: stellen(x, v.einheit) }; }).sort((a, c) => c.kwh - a.kwh));
  if (b.typ === 'tabelle') {
    const kopf = (l) => h('thead', {}, h('tr', {}, l.map((x) => h('th', {}, x))));
    if (b.inhalt === 'summen') return h('div', { class: 'tab' }, h('table', {}, kopf(['Wert', 'Zeitraum', 'Vorjahr', 'Änderung']), h('tbody', {}, W.map(({ name, v }) => h('tr', {}, h('td', {}, name), h('td', {}, zeig(v[rechnung(b, v)], v.einheit)), h('td', {}, zeig(v.alt, v.einheit)), h('td', {}, v.alt ? `${v.neu > v.alt ? '+' : ''}${de((v.neu - v.alt) / Math.abs(v.alt) * 100, 1)} %` : '–'))))));
    const f = (x, ei) => (x === null || x === undefined ? '–' : de(x, stellen(x, ei))), vjs = b.vergleich;
    const farbig = ({ farbe, v }, x) => { const l = v.reihe.filter((y) => y !== null), lo = Math.min(...l), hi = Math.max(...l), a = x === null || hi === lo ? 0.5 : (x - lo) / (hi - lo); if (!b.bedingt || x === null) return {}; return b.bedingt === 'balken' ? { style: `background:linear-gradient(to left,color-mix(in srgb,var(--${farbe}) 30%,transparent) ${Math.max(0, x / (hi || 1)) * 100}%,transparent 0)` } : b.bedingt === 'farben' ? { style: `background:color-mix(in srgb,${a > 0.5 ? '#ec4647' : '#00b894'} ${Math.abs(a - 0.5) * 60}%,transparent)` } : { 'data-pfeil': a > 0.67 ? '↑' : a > 0.33 ? '→' : '↓' }; };
    return h('div', { class: 'tab' }, h('table', {}, h('thead', {}, h('tr', {}, h('th', {}, D.stufe === 'tag' ? 'Tag' : 'Monat'), W.map(({ name, v }) => [h('th', {}, name, h('br'), v.einheit), vjs && h('th', {}, 'Vorjahr', h('br'), v.einheit)]))), h('tbody', {}, D.keys.map((k, i) => D.tage[i] > 0 && h('tr', {}, h('td', {}, k.length === 7 ? marke(k) : tag(k)), W.map((w) => [h('td', farbig(w, w.v.reihe[i]), f(w.v.reihe[i], w.v.einheit)), vjs && h('td', { class: 'soft' }, f(w.v.vorjahr[i], w.v.einheit))])))), b.summenzeile !== false && h('tfoot', {}, h('tr', {}, h('td', {}, 'Gesamt'), W.map(({ v }) => [h('td', {}, f(v.art === 'summe' ? v.summe : v.mittel, v.einheit)), vjs && h('td', {}, '')])))));
  }
  if (['saeulen', 'linie'].includes(b.typ) && !alles.length) return h('p', { class: 'soft' }, W.some((_, i) => b.werte[i].id === 'app:kwh_hgt') && D.stufe === 'tag' ? 'Diesen Wert gibt es nur je Monat. Wähl oben ein Jahr.' : 'Keine Werte in diesem Zeitraum.');
  if (b.typ === 'saeulen' && b.prozent && W.length > 1) { const su = D.keys.map((_, i) => W.reduce((a, w) => a + (w.v.reihe[i] || 0), 0)); return diagramm({ keys: D.keys, reihen: W.map(({ name, farbe, v }) => ({ name, farbe, werte: v.reihe.map((x, i) => (x === null || !su[i] ? null : x / su[i] * 100)) })), einheit: '%', d: 0, art: 'saeulen', oeffnen, name: b.titel || 'Diagramm', hoch }); }
  const auf = (l) => { let a = 0; return l.map((x) => (x === null ? null : (a += x))); }, f = b.typ === 'linie' && b.summiert ? auf : (l) => l, neg = alles.some((x) => x < 0);
  return diagramm({ keys: D.keys, reihen: W.map(({ name, farbe, v }) => ({ name, farbe, werte: f(v.reihe) })), vorjahrReihen: vj ? W.map(({ v }) => f(v.vorjahr)) : undefined, einheit: e, d, art: b.typ === 'linie' ? 'linie' : (b.gestapelt || W.length === 1) && !neg ? 'saeulen' : 'gruppe', oeffnen, name: b.titel || 'Diagramm', hoch, fuellen: b.gefuellt });
}
const hole = (l, [von, bis], stufe) => api('POST', 'api/entwurfsdaten', { werte: l, von, bis, stufe });
const alleWerte = (l) => [...new Map(l.flatMap((b) => b.werte).map((w) => [schl(w), { id: w.id, kosten: w.kosten }])).values()];

/* ---------- Ansehen ---------- */
/** karte: Bericht fürs Dashboard, kommt fertig gerechnet in einem Stück. nur: Kennungen der gewünschten Bausteine */
export async function ansehen(main, { id, spanne, noch, oeffnen, bearbeiten, fest, karte, nur }) {
  const K = karte && await api('GET', `api/karte/${id}?von=${spanne[0]}&bis=${spanne[1]}`), E = K || await api('GET', `api/entwurf/${encodeURIComponent(id)}`);
  if (nur?.length) { const l = E.bausteine.filter((b) => nur.includes(b.id)); if (l.length) E.bausteine = l; } // Teile, die es nicht mehr gibt: dann der ganze Bericht
  if (!E.bausteine.length) { if (karte) throw new Error('Dieser Bericht ist leer.'); if (noch()) fill(main, h('section', { class: 'panel empty' }, h('h2', {}, 'Dieser Bericht ist noch leer'), h('p', { class: 'soft' }, 'Zieh im Designer Diagramme und Werte auf die Fläche.'), btn('Jetzt entwerfen', bearbeiten, { cls: 'main', ic: 'edit' }))); return; }
  const ab = E.bausteine.filter((b) => ABR.includes(b.typ)), [D, teile] = K ? [K.D, K.teile] : await Promise.all([hole(alleWerte(E.bausteine), spanne), ab.length || E.bausteine.some((b) => b.text?.includes('{')) ? api('POST', 'api/bausteindaten', { name: E.name, partei: E.partei, von: spanne[0], bis: spanne[1], bausteine: ab }) : {}]); if (!noch()) return;
  fill(main, h('div', { class: 'raster' }, E.bausteine.map((b) => h('section', { class: `panel bs ${b.typ === 'text' ? 'flach' : b.typ === 'fest' ? 'fest' : ''}`, style: `--b:${b.breite}` }, b.titel && h('h2', {}, b.titel), inhalt(b, D, D.stufe === 'monat' ? oeffnen : null, fest, (x) => abrInhalt(x, teile[x.id]), teile._k)))));
  return E;
}

/* ---------- Übersicht der eigenen Berichte ---------- */
const VORLAGEN = [['Leerer Bericht', 'Du stellst alles selbst zusammen.', []],
  ['Nebenkosten auf einen Blick', 'Kosten, Anteile und Verlauf als Ausgangspunkt.', [['kennzahl', 'Kosten', 12, 1, ['app:summe_eur', 'app:strom_eur', 'app:gas_eur', 'app:wasser_eur'], { vergleich: true }], ['saeulen', 'Kosten im Verlauf', 8, 2, ['app:strom_eur', 'app:gas_eur', 'app:wasser_eur'], { vergleich: true }], ['kreis', 'Anteile', 4, 2, ['app:strom_eur', 'app:gas_eur', 'app:wasser_eur']], ['tabelle', 'Alle Werte', 12, 2, ['app:strom_kwh', 'app:gas_m3', 'app:wasser_m3', 'app:summe_eur']]]]];
/** Entwürfe löschen, mit der Möglichkeit, es rückgängig zu machen. Liefert true, wenn gelöscht wurde */
export async function loescheEntwuerfe(l, neuGeladen, danach) {
  if (!l.length || (l.length > 1 && !await frage(`${l.length} Berichte löschen?`, 'Bereits erstellte PDF- und Excel-Dateien bleiben im Berichtsarchiv.', 'Löschen'))) return false;
  const alt = await Promise.all(l.map((b) => api('GET', `api/entwurf/${encodeURIComponent(b.id)}`))), platz = [];
  for (const b of l) { const r = await api('DELETE', `api/entwurf/${encodeURIComponent(b.id)}`); platz.push({ platz: r.platz, plaene: r.plaene }); neuGeladen(r.entwuerfe, r.seiten); }
  toast(l.length > 1 ? `${l.length} Berichte gelöscht` : `„${l[0].name}“ gelöscht`, false, ['Rückgängig', async () => { for (let i = alt.length - 1; i >= 0; i -= 1) { const r = await api('POST', 'api/entwurf', { ...alt[i], zurueck: true, ...platz[i] }); neuGeladen(r.entwuerfe, r.seiten); } toast(l.length > 1 ? 'Die Berichte sind wieder da' : 'Der Bericht ist wieder da'); danach?.(alt); }]);
  return true;
}
/** Neuen Bericht anlegen: Name, Rubrik und womit es losgeht */
export function neuerEntwurf({ rubriken, gehe, neuGeladen, vorlagen }) {
  {
    let v = 0, name = '', rubrik = 'Eigene Berichte'; const wahl = h('div', { class: 'wahl eine' }), rub = rubrikwahl(rubrik, rubriken, (w) => { rubrik = w; });
    const mal = () => fill(wahl, VORLAGEN.map(([t, k], i) => h('label', {}, h('input', { type: 'radio', name: 'vorlage', checked: i === v, onchange: () => { v = i; } }), h('span', {}, t, h('small', {}, k))))); mal();
    const d = sheet('Neuer Bericht', h('label', { class: 'f' }, 'Name', h('input', { maxlength: 60, placeholder: 'Serverschrank', oninput: (e) => { name = e.target.value; } })), rub, h('h3', {}, 'Womit fängst du an?'), wahl, btn('Fertige Vorlage aussuchen', () => { d.close(); vorlagen(); }, { ic: 'kopie' }), btn('Anlegen und entwerfen', tu(async () => {
      const r = await api('POST', 'api/entwurf', { name, rubrik, bausteine: VORLAGEN[v][2].map(([typ, titel, breite, hoehe, w, mehr = {}]) => ({ id: neueId(), typ, titel, breite, hoehe, werte: w.map((id, i) => ({ id, farbe: i + 1 })), ...mehr })) }); d.close(); neuGeladen(r.entwuerfe); gehe('entwurf', r.entwurf.id);
    }), { cls: 'main wide' }));
  }
}
/** Liste der eigenen Berichte zum Öffnen, Ändern und Löschen */
export function berichtsliste({ berichte, rubriken, gehe, neuGeladen, symbole }) {
  const loesche = async (l) => { if (await loescheEntwuerfe(l, neuGeladen, () => gehe('berichte'))) gehe('berichte'); };
  return mehrfach('Meine Berichte', null, berichte, (b) => h('div', { class: 'step' }, h('span', { class: 'mark', style: `background:var(--${symbole[b.symbol]})` }, icon(b.symbol)), h('button', { type: 'button', class: 'grow blank', onclick: () => gehe(`e:${b.id}`) }, h('b', {}, b.name), h('small', {}, `im Menü unter ${b.rubrik === 'Eigene Berichte' ? 'Meine Berichte' : rubriken.find(([k]) => k === b.rubrik)?.[1] || b.rubrik}`)), iconBtn('edit', `${b.name} bearbeiten`, () => gehe('entwurf', b.id)), iconBtn('trash', 'Löschen', tu(() => loesche([b])))), (b) => b.name, loesche,
    h('p', { class: 'soft' }, 'Noch keine. Such dir oben einen Weg aus, der fertige Bericht steht danach links im Menü.'));
}
export function rubrikwahl(wert, rubriken, setz) {
  const fest = [...new Map([['Eigene Berichte', 'Meine Berichte'], ...rubriken]).entries()], da = fest.some(([k]) => k === wert), eig = h('label', { class: 'f', hidden: da }, 'Name der neuen Rubrik', h('input', { maxlength: 24, value: da ? '' : wert, oninput: (e) => setz(e.target.value) }));
  return h('div', { class: 'stack' }, h('label', { class: 'f' }, 'Hauptrubrik im Menü', h('select', { onchange: (e) => { eig.hidden = e.target.value !== '+'; if (e.target.value === '+') eig.querySelector('input').focus(); else setz(e.target.value); } }, fest.map(([k, n]) => h('option', { value: k, selected: k === wert }, n)), h('option', { value: '+', selected: !da }, 'Neue Rubrik …'))), eig);
}

/** Welcher Wert eines Geräts passt am besten zu einem, der schon verwendet wird? */
export function aehnlichste(m, l) {
  const w = (t) => new Set((t || '').toLowerCase().split(/[^a-zäöüß0-9]+/).filter((x) => x.length > 2)), a = w(m?.name), ende = m?.id.split('_').at(-1), punkte = (x) => (x.einheit === m?.einheit ? 4 : 0) + (x.art === m?.art ? 2 : 0) + (x.id.split('_').at(-1) === ende ? 2 : 0) + [...w(x.name)].filter((y) => a.has(y)).length * 2 - (x.weg ? 1 : 0);
  return l.reduce((g, x) => (punkte(x) > punkte(g) ? x : g), l[0]);
}
const RANGFOLGE = ['kWh', 'm³', 'L', '€', '°C', '%', 'W'];
/** Nachfragen, welche Messgröße eines Geräts verwendet werden soll. nimm bekommt eine Liste */
export function geraetSheet(name, l, nimm, hinweis) {
  const wert = (x) => (x.art === 'summe' ? 0 : 20) + (RANGFOLGE.includes(x.einheit) ? RANGFOLGE.indexOf(x.einheit) : 10), s = [...l].sort((a, b) => wert(a) - wert(b)), an = new Set([s[0]]);
  const sagt = (x) => (x.art === 'summe' ? { kWh: 'Energie, für Verbrauch und Kosten', 'm³': 'Menge, für Verbrauch und Kosten' }[x.einheit] || 'Zählerwert, wird aufsummiert' : 'Messwert, als Verlauf');
  const d = sheet('Was soll verwendet werden?', h('p', { class: 'soft' }, document.createTextNode(name.trim())), hinweis && h('p', { class: 'note' }, hinweis), h('div', { class: 'wahl eine' }, s.map((x) => h('label', {}, h('input', { type: 'checkbox', checked: an.has(x), onchange: (e) => (e.target.checked ? an.add(x) : an.delete(x)) }), h('span', { class: 'grow' }, document.createTextNode(x.name), h('small', {}, x === s[0] ? `Empfohlen: ${sagt(x)}` : sagt(x))), jetzt(x)))),
    h('p', { class: 'small soft' }, 'Ziehst du danach ein weiteres Gerät in dasselbe Diagramm, nimmt die App von selbst den gleichen Wert.'), btn('Übernehmen', () => { if (!an.size) return toast('Wähl mindestens einen Wert aus.', true); d.close(); return nimm(s.filter((x) => an.has(x))); }, { cls: 'main wide' }));
}

/* ---------- Designer ---------- */
export async function designer(app, { symbole = {}, laden, id, zeitname, spanne, rubriken, zurueck, neuGeladen, fest, start = 'bericht' }) {
  const std = id.startsWith('std-'), FESTE = { 'std-uebersicht': ['kennzahlen', 'verbraucher'], 'std-strom': ['kennzahlen', 'verbraucher'], 'std-gas': ['kennzahlen'], 'std-wasser': ['kennzahlen'], 'std-pkw': ['kennzahlen', 'abrechnung'] }[id] || [];
  const E = await api('GET', `api/entwurf/${encodeURIComponent(id)}`); 
  /* Bericht, PDF und Excel bleiben verbunden: Wer im Bericht etwas ändert, sieht es auch in den Layouts.
     Was dort selbst geändert wurde (eigen), bleibt unangetastet. */
  const inhaltVon = (b) => { const { id: _i, breite: _b, hoehe: _h, quelle: _q, eigen: _e, ...r } = b; return r; };
  const kopien = (x = E) => ['pdf', 'excel'].flatMap((t) => (x[t]?.blaetter || []).flatMap((bl) => bl.bausteine));
  const symbolwahl = () => h('div', { class: 'f' }, h('b', { style: 'font-weight:600' }, 'Zeichen im Menü'), h('div', { class: 'symbole', role: 'group', 'aria-label': 'Zeichen im Menü' }, [['', null], ...Object.entries(symbole)].map(([k, f]) => h('button', { type: 'button', 'aria-pressed': String((E.symbol || '') === k), 'aria-label': k || 'Automatisch', title: k ? null : 'Automatisch', onclick: () => aendere(() => { E.symbol = k; }) }, k ? (() => { const i = icon(k); i.style.color = `var(--${f})`; return i; })() : h('small', {}, 'Auto')))));
  const js = (b) => JSON.stringify(inhaltVon(b)), ursprung = (k) => k.quelle && E.bausteine.find((b) => b.id === k.quelle);
  const verbinde = () => { for (const k of kopien()) if (!k.quelle) { const q = E.bausteine.find((b) => js(b) === js(k)) || E.bausteine.find((b) => b.typ === k.typ && b.titel && b.titel === k.titel); if (q) { k.quelle = q.id; k.eigen = js(q) !== js(k); } } };
  let unveraendert = E.original; delete E.original; verbinde(); let gesichert = JSON.stringify(E), letzter = gesichert, uhrSp = 0, laeuft = null, fehler = '';
  function uebertrage() {
    const jetzt = JSON.stringify(E); if (jetzt === letzter) return; const vor = JSON.parse(letzter);
    if (modus === 'bericht') {
      V = {}; const da = new Map(E.bausteine.map((b) => [b.id, b])), frueher = new Set(vor.bausteine.map((b) => b.id));
      for (const t of ['pdf', 'excel']) for (const bl of E[t]?.blaetter || []) bl.bausteine = bl.bausteine.filter((k) => !(k.quelle && !k.eigen && !da.has(k.quelle) && frueher.has(k.quelle))).map((k) => (k.quelle && !k.eigen && da.has(k.quelle) ? { ...kopie(inhaltVon(da.get(k.quelle))), id: k.id, breite: k.breite, hoehe: k.hoehe, quelle: k.quelle, eigen: false } : k));
      for (const b of E.bausteine) if (!frueher.has(b.id)) for (const t of ['pdf', 'excel']) if (E[t] && !E[t].blaetter.some((bl) => bl.bausteine.some((k) => k.quelle === b.id))) E[t].blaetter.at(t === 'pdf' ? -1 : 0).bausteine.push({ ...kopie(b), id: neueId(), quelle: b.id, eigen: false });
    } else for (const k of kopien()) if (k.quelle) { const q = ursprung(k); k.eigen = !q || js(q) !== js(k); }
    letzter = JSON.stringify(E); if (letzter !== gesichert) { clearTimeout(uhrSp); uhrSp = setTimeout(speichere, 900); }
  }
  /** Speichert von selbst, kurz nach der letzten Änderung */
  async function speichere() {
    clearTimeout(uhrSp); if (laeuft) await laeuft; const s = JSON.stringify(E); if (s === gesichert) return true;
    laeuft = api('POST', 'api/entwurf', JSON.parse(s)).then((r) => { gesichert = s; unveraendert = false; fehler = ''; neuGeladen(r.entwuerfe, r.seiten); return true; }, (e) => { fehler = e.message; toast(e.message, true); return false; });
    kopfzeile(); const ok = await laeuft; laeuft = null; kopfzeile(); return ok;
  }

  let modus = start, blatt = E[start]?.blaetter?.[0]?.id, ansicht = false;
  /** Der Bericht, jedes Excel-Blatt und jede PDF-Seite sind je eine Liste von Bausteinen */
  const X = () => modus !== 'bericht', XL = () => modus === 'excel', C = () => (X() ? E[modus] || (V[modus] !== 'leer' && V[modus]) || null : null), L = () => (X() ? C()?.blaetter.find((b) => b.id === blatt)?.bausteine || [] : E.bausteine), stufe = () => C()?.stufe || '';
  const Ds = {}; let D = null, wahl = null, baum = null, tab = 'typen', auf = new Set(), schmal = innerWidth < 1000, zu = false, laedt = 0; const alt = [], neu = [];
  const flaeche = h('div', { class: 'raster entwurfsflaeche' }), links = h('aside', { class: 'eleiste links' }), rechts = h('aside', { class: 'eleiste rechts' }), unten = h('div', { class: 'eunten' }), kopf = h('header', { class: 'bar ekopf' }), mitte = h('div', { class: 'emitte' }, flaeche);
  const find = (i) => L().find((b) => b.id === i), geaendert = () => JSON.stringify(E) !== gesichert;
  const merke = () => { alt.push(JSON.stringify(E)); if (alt.length > 80) alt.shift(); neu.length = 0; if (X() && !E[modus] && C()) E[modus] = C(); };
  /** Jede Änderung läuft hier durch, damit Rückgängig immer passt */
  const aendere = (fn, nur) => { merke(); fn(); male(nur); };
  const springe = (von, nach) => { if (!von.length) return; nach.push(JSON.stringify(E)); const x = JSON.parse(von.pop()); for (const k of Object.keys(E)) delete E[k]; Object.assign(E, x); V = {}; if (!C()?.blaetter.some((b) => b.id === blatt)) blatt = C()?.blaetter[0]?.id; if (!find(wahl)) wahl = null; male(); };
    const ende = async () => { if (!(await speichere()) && !(await frage('Trotzdem schließen?', `Die letzten Änderungen sind nicht gespeichert: ${fehler}`, 'Schließen'))) return; auf_raeumen(); zurueck(); };

  /** Gerechnete Abrechnungsbausteine: sammeln, gemeinsam holen, bis dahin das letzte Ergebnis zeigen */
  const fertigT = new Map(), letzt = {}, offen = new Map(); let uhrT = 0;
  function teil(b) {
    const k = JSON.stringify([E.name, E.partei, b]), da = fertigT.get(k); if (da) { letzt[b.id] = da; return abrInhalt(b, da); }
    const ort = h('div', {}, abrInhalt(b, letzt[b.id])); offen.set(k, { b: kopie(b), ort }); clearTimeout(uhrT);
    uhrT = setTimeout(async () => { const l = [...offen]; offen.clear(); try { const r = await api('POST', 'api/bausteindaten', { name: E.name, partei: E.partei, von: spanne[0], bis: spanne[1], bausteine: l.map(([, x]) => x.b) }); if (fertigT.size > 200) fertigT.clear(); for (const [k2, x] of l) { fertigT.set(k2, r[x.b.id]); letzt[x.b.id] = r[x.b.id]; fill(x.ort, abrInhalt(x.b, r[x.b.id])); } } catch (e) { toast(e.message, true); } }, 250);
    return ort;
  }
  /** Echte PDF-Seiten als Bilder, wird beim Ändern neu geholt */
  let worte = null, wortStand = '', uhrW = 0, G = null;
  /** Platzhalter füllen, {betrag} stammt aus der ersten Rechnung */
  const holeWorte = () => { const l = X() && C() ? C().blaetter.flatMap((z) => z.bausteine) : E.bausteine, r = [l.find((b) => b.typ === 'briefkopf'), l.find((b) => b.typ === 'rechnung')].filter(Boolean), st = JSON.stringify([E.name, E.partei, r]); if (st === wortStand) return; wortStand = st; clearTimeout(uhrW); uhrW = setTimeout(() => api('POST', 'api/bausteindaten', { name: E.name, partei: E.partei, von: spanne[0], bis: spanne[1], bausteine: r }).then((x) => { worte = x._k; maleFlaeche(); }).catch(() => {}), worte ? 500 : 0); };
  const neuG = () => holeGrunddaten().then((x) => { G = x; fertigT.clear(); wortStand = ''; holeWorte(); maleLeisten(); }).catch(() => {});
  const parteiWahl = () => (G?.parteien.length ? h('label', { class: 'f' }, 'Für welche Wohnung?', h('small', {}, 'Bestimmt Anteil, Vorauszahlung und Empfänger.'), h('select', { onchange: (e) => aendere(() => { E.partei = e.target.value; }) }, h('option', { value: '' }, 'Gesamtes Haus'), G.parteien.map((p) => h('option', { value: p.id, selected: p.id === E.partei }, p.name)))) : null);
  let uhrS = 0, stand = 0; const blick = h('div', { class: 'eseiten' });
  const holeSeiten = () => { clearTimeout(uhrS); uhrS = setTimeout(async () => { const n = ++stand; blick.classList.add('laedt'); try { const r = await api('POST', 'api/vorschau', { entwurf: E, von: spanne[0], bis: spanne[1] }); if (n === stand) fill(blick, r.seiten.map((x, i) => h('img', { src: `data:image/png;base64,${x}`, alt: `Seite ${i + 1}` })), r.anzahl > r.seiten.length && h('p', { class: 'soft' }, `Dazu kommen ${r.anzahl - r.seiten.length} weitere Seiten.`)); } catch (e) { if (n === stand) fill(blick, h('p', { class: 'note' }, e.message)); } if (n === stand) blick.classList.remove('laedt'); }, 400); };
  const zeigeAnsicht = (an) => { ansicht = an; wahl = null; mitte.scrollTop = 0; male(); };
  async function daten() {
    const st = stufe(); D = Ds[st] || null; const fehlt = alleWerte(L()).filter((w) => !D?.werte[schl(w)]); if (!fehlt.length) return; const n = ++laedt;
    try { const r = await hole(fehlt, spanne, st), da = Ds[st]; Ds[st] = da ? { ...da, werte: { ...da.werte, ...r.werte } } : r; if (st === stufe()) D = Ds[st]; if (n === laedt) maleFlaeche(); } catch (e) { toast(e.message, true); }
  }
  const hilfeAuf = (m) => open(`#/hilfe/${spanne[0].slice(0, 4)}/${{ bericht: 'designer', pdf: 'brief', excel: 'excel' }[m]}`, '_blank');
  function kopfzeile() {
    uebertrage(); const sagt = fehler ? 'nicht gespeichert' : laeuft || geaendert() ? 'speichert …' : 'gespeichert';
    fill(kopf, h('div', { class: 'row kopf' }, iconBtn('back', 'Designer schließen', ende), h('div', { class: 'grow' }, h('h1', {}, E.name), h('p', { class: 'small soft' }, schmal ? sagt : `Vorschau ${zeitname}, ${sagt}`)), !schmal && seg([['bericht', 'Bericht'], ['pdf', 'PDF'], ['excel', 'Excel']], modus, wechsel, 'Ansicht'), iconBtn('undo', 'Rückgängig', () => springe(alt, neu), { disabled: !alt.length }), iconBtn('redo', 'Wiederholen', () => springe(neu, alt), { disabled: !neu.length }), !schmal && iconBtn('frage', 'Im Handbuch nachlesen', () => { hilfeAuf(modus); }), btn('Fertig', ende, { cls: 'small main' })), schmal && h('div', { class: 'emodus' }, seg([['bericht', 'Bericht'], ['pdf', 'PDF'], ['excel', 'Excel']], modus, wechsel, 'Ansicht')));
  }
  const wechsel = (k) => { modus = k; ansicht = false; wahl = null; mitte.scrollTop = 0; blatt = C()?.blaetter[0]?.id; zu = false; male(); };
  const stufenVorgabe = { gestapelt: true, summenzeile: true, legende: 'unten', bedingt: '' };
  /** Layout, das die App zum Bericht vorschlägt. Es gehört erst dem Nutzer, wenn er etwas daran ändert (siehe merke) */
  let V = {}, holtV = 0;
  const holeVorschlag = async () => { const m = modus, n = ++holtV; try { const { layout } = await api('POST', 'api/vorschlag', { entwurf: { ...E, pdf: null, excel: null }, art: m }); if (n !== holtV || m !== modus || E[m]) return; V[m] = layout || 'leer'; blatt = C()?.blaetter[0]?.id; male(); } catch (e) { toast(e.message, true); } };
  const pdfLeer = (bausteine) => ({ stufe: '', quer: false, kopf: 'bericht', betreff: '', absender: '', empfaenger: '', fuss: '', akzent: 0, seitenzahl: true, logo: '', blaetter: [{ id: neueId(), name: 'Seite 1', bausteine: kopie(bausteine).map((b) => ({ ...b, quelle: b.id, id: neueId() })) }] });
  /** Erste Seite: Briefkopf, Text, Gruß. Der Bericht folgt ab Seite zwei */
  const anschreiben = () => aendere(() => {
    if (!E.pdf) E.pdf = pdfLeer(E.bausteine);
    const y = E.pdf, t = neuerBaustein('text'), k = neuerBaustein('text'); t.text = '{anrede}\n\nanbei erhalten Sie die Auswertung für den Zeitraum {von} bis {bis}.'; Object.assign(k, { text: '{bericht}\n{zeitraum}', gross: true });
    if (y.kopf !== 'ohne') y.blaetter[0].bausteine.unshift(k); y.kopf = 'ohne';
    const s = { id: neueId(), name: 'Anschreiben', quer: false, bausteine: [neuerBaustein('briefkopf'), t, neuerBaustein('gruss')] }; y.blaetter.unshift(s); blatt = s.id; wahl = s.bausteine[0].id; zu = false; ansicht = false; tab = 'eigenschaften';
  });
  const mitBrief = () => C()?.blaetter.some((z) => z.bausteine.some((b) => b.typ === 'briefkopf'));
  const blaetter = h('nav', { class: 'eblaetter', 'aria-label': 'Blätter' });
  function maleBlaetter() {
    blaetter.hidden = !(X() && C()) && !ansicht; if (blaetter.hidden) return blaetter.replaceChildren();
    return fill(blaetter, (C()?.blaetter || []).map((b) => h('button', { type: 'button', 'aria-current': b.id === blatt && !ansicht ? 'true' : null, onclick: () => { blatt = b.id; ansicht = false; wahl = null; mitte.scrollTop = 0; male(); } }, b.name)), C() && iconBtn('plus', XL() ? 'Blatt hinzufügen' : 'Seite hinzufügen', () => aendere(() => { let n = C().blaetter.length + 1; const wort = XL() ? 'Blatt' : 'Seite'; while (C().blaetter.some((b) => b.name === `${wort} ${n}`)) n += 1; const b = { id: neueId(), name: `${wort} ${n}`, quer: Boolean(C().blaetter.at(-1)?.quer), bausteine: [] }; C().blaetter.push(b); blatt = b.id; ansicht = false; wahl = null; })), !XL() && h('button', { type: 'button', class: 'eblick', 'aria-pressed': String(ansicht), onclick: () => zeigeAnsicht(!ansicht) }, icon(ansicht ? 'edit' : 'bericht'), ansicht ? 'Bearbeiten' : 'Seitenansicht'));
  }
  function male(nur) { if (X() && !C() && !V[modus]) holeVorschlag(); holeWorte(); D = Ds[stufe()] || null; kopfzeile(); maleBlaetter(); if (nur !== 'eigenschaften') maleFlaeche(); if (nur !== 'flaeche') maleLeisten(); daten(); }

  /* Fläche */
  function maleFlaeche() {
    flaeche.classList.toggle('blatt', XL()); flaeche.classList.toggle('papier', modus === 'pdf' && !ansicht);
    if (ansicht && modus === 'pdf') { fill(flaeche, blick); holeSeiten(); return; }
    if (X() && !C()) { fill(flaeche, V[modus] === 'leer' ? h('div', { class: 'eleer' }, icon('bericht'), h('b', {}, 'Der Bericht ist noch leer'), h('span', {}, 'Stell zuerst den Bericht zusammen. PDF und Excel schlägt die App dann passend dazu vor.'), btn('Zum Bericht', () => wechsel('bericht'), { cls: 'main', ic: 'edit' })) : h('p', { class: 'liest eleer' }, 'Vorschlag wird erstellt')); return; }
    const pl = modus === 'pdf' && C().blaetter.find((b) => b.id === blatt), ersteS = pl && C().blaetter[0] === pl, dinS = pl && (pl.bausteine.some((b) => b.typ === 'briefkopf') || (ersteS && C().kopf === 'brief'));
    flaeche.classList.toggle('quer', Boolean(pl?.quer)); flaeche.classList.toggle('dinseite', Boolean(dinS)); masse();
    if (!L().length) { fill(flaeche, h('div', { class: 'eleer' }, icon('plus'), h('b', {}, 'Zieh hier etwas hin'), h('span', {}, schmal ? 'Unten findest du Bausteine und Werte. Antippen geht auch.' : 'Links findest du Bausteine und die Werte deiner Geräte.'))); return; }
    const seitenkopf = pl && ersteS && C().kopf === 'bericht' && h('header', { class: 'pkopf' }, C().logo && h('img', { src: C().logo, alt: 'Logo' }), h('h1', {}, C().betreff ? fuelle(C().betreff, worte) : `${E.name} ${zeitname}`)), nr = pl && C().blaetter.indexOf(pl) + 1;
    fill(flaeche, pl && C().akzent > 0 && h('i', { class: 'pstreif', style: `background:var(--r${C().akzent})` }), seitenkopf, pl && ersteS && C().kopf === 'brief' && h('div', { class: 'pbrief' }, abrInhalt({ typ: 'briefkopf' }, briefAlt(C()))), L().map((b) => {
      const el = h('section', { class: `panel bs ${b.typ === 'text' ? 'flach' : ''} ${b.typ === 'briefkopf' ? 'bbrief' : ''} ${b.id === wahl ? 'gewaehlt' : ''}`, style: `--b:${b.breite}`, 'data-bs': b.id, tabindex: 0, 'aria-label': `${typname(b)} ${b.titel}`, onclick: () => waehle(b.id), onkeydown: (e) => { if (e.target !== el) return; if (e.key === 'Delete' || e.key === 'Backspace') { e.preventDefault(); loesche(b.id); } else if (e.key === 'Enter') waehle(b.id); else if (e.altKey && ['ArrowLeft', 'ArrowRight'].includes(e.key)) { e.preventDefault(); schiebe(b.id, e.key === 'ArrowLeft' ? -1 : 1); } } },
        h('div', { class: 'egriffe' }, h('button', { type: 'button', class: 'ibtn egriff', 'aria-label': 'Verschieben', title: 'Verschieben', onpointerdown: (e) => ziehe(e, { art: 'schieben', id: b.id, name: b.titel || typname(b), ic: typbild(b) }, true) }, icon('griff')), h('h2', { class: 'grow' }, b.titel || h('span', { class: 'soft' }, typname(b))), b.typ !== 'fest' && iconBtn('kopie', 'Verdoppeln', (e) => { e.stopPropagation(); aendere(() => { const k = { ...kopie(b), id: neueId() }; L().splice(L().indexOf(b) + 1, 0, k); wahl = k.id; }); }), iconBtn('trash', 'Löschen', (e) => { e.stopPropagation(); loesche(b.id); })),
        h('div', { class: 'einhalt' }, inhalt(b, D, null, fest, teil, worte), XL() && zusatz(b)), h('span', { class: 'eecke', 'aria-hidden': 'true', onpointerdown: (e) => groesse(e, b, el) }));
      return el;
    }), pl && h('footer', { class: 'pfuss' }, h('span', {}, dinS ? '' : C().fuss ? fuelle(C().fuss, worte) : `${E.name} ${zeitname}`), C().seitenzahl && h('span', {}, `Seite ${nr}`)));
  }
  /** Ein Millimeter auf dem gezeichneten Blatt, damit Ränder und Briefkopf maßstäblich sind */
  const masse = () => { if (flaeche.classList.contains('papier')) flaeche.style.setProperty('--m', `${flaeche.clientWidth / (flaeche.classList.contains('quer') ? 297 : 210)}px`); };
  const zeilen = (t) => (t || '').split('\n').map((x) => x.trim()).filter(Boolean);
  /** Kopfart „Brief“ aus älteren Layouts */
  const briefAlt = (y) => { const a = G?.absender, ab = zeilen(y.absender); return { form: 'a', absender: ab.length ? ab : a?.name ? [a.name, a.zusatz, a.strasse, `${a.plz} ${a.ort}`.trim()].filter(Boolean) : ['Erika Mustermann', 'Musterstraße 12', '12345 Musterstadt'], an: zeilen(y.empfaenger).length ? zeilen(y.empfaenger) : ['Muster GmbH', 'Frau Martina Beispiel', 'Beispielweg 34', '54321 Beispielstadt'], logo: y.logo, info: [['Unser Zeichen', worte?.nummer || ''], ['Datum', worte?.heute || '']], betreff: y.betreff ? fuelle(y.betreff, worte) : `${E.name} ${zeitname}`, muster: [] }; };
  /** Was erst in der Excel-Datei zu sehen ist */
  const zusatz = (b) => { const d = ['saeulen', 'linie', 'kreis'].includes(b.typ), l = [d && b.beschriftung && 'Zahlen am Diagramm', ['saeulen', 'linie'].includes(b.typ) && b.trend && 'Trendlinie', b.typ === 'linie' && b.punkte && 'Punkte', b.typ === 'linie' && b.glatt && 'geglättet', b.typ === 'kreis' && b.voll && 'ohne Loch', d && b.legende !== 'unten' && (b.legende === 'keine' ? 'ohne Legende' : `Legende ${b.legende}`), b.typ === 'saeulen' && b.werte.length > 1 && b.werte.some((w) => w.linie) && 'Linie über Säulen', b.typ === 'tabelle' && b.inhalt === 'verlauf' && b.filter && 'Filter', b.typ === 'tabelle' && b.inhalt === 'summen' && b.verlauf_klein && 'Minidiagramme'].filter(Boolean); return l.length ? h('p', { class: 'small soft' }, `In der Datei zusätzlich: ${l.join(', ')}`) : null; };
  const muster = tu(async () => { await speichere(); const r = await api('POST', 'api/berichte', { art: 'eigen', entwurf: id, von: spanne[0], bis: spanne[1], formate: ['xlsx'] }); await laden(r.dateien[0]); toast('Excel-Datei ist erstellt'); });
  const loesche = (i) => aendere(() => { L().splice(L().findIndex((b) => b.id === i), 1); if (wahl === i) wahl = null; });
  const schiebe = (i, r) => { const a = L().findIndex((b) => b.id === i), n = a + r; if (n < 0 || n >= L().length) return; aendere(() => { const [b] = L().splice(a, 1); L().splice(n, 0, b); }); flaeche.querySelector(`[data-bs="${i}"]`)?.focus(); };
  function waehle(i) { if (wahl === i) return; wahl = i; flaeche.querySelectorAll('.bs').forEach((x) => x.classList.toggle('gewaehlt', x.dataset.bs === i)); if (schmal && i) { tab = 'eigenschaften'; zu = false; } maleLeisten(); }
  /** Rechte untere Ecke: Breite in Spalten, Höhe in drei Stufen */
  function groesse(e, b, el) {
    e.preventDefault(); e.stopPropagation(); const r = el.getBoundingClientRect(), f = flaeche.getBoundingClientRect(), sp = (f.width + 16) / 12, y0 = e.clientY, h0 = b.hoehe, vor = JSON.stringify(E), g = e.currentTarget; g.setPointerCapture(e.pointerId); let br = b.breite, ho = h0;
    const m = (x) => { br = Math.max(3, Math.min(12, Math.round((x.clientX - r.left + 16) / sp))); ho = Math.max(1, Math.min(3, h0 + Math.round((x.clientY - y0) / 90))); el.style.setProperty('--b', br); el.dataset.mass = `${br} von 12, Höhe ${ho}`; };
    const u = () => { g.removeEventListener('pointermove', m); g.removeEventListener('pointerup', u); g.removeEventListener('pointercancel', u); delete el.dataset.mass; if (br !== b.breite || ho !== h0) { alt.push(vor); neu.length = 0; b.breite = br; b.hoehe = ho; wahl = b.id; male(); } };
    g.addEventListener('pointermove', m); g.addEventListener('pointerup', u); g.addEventListener('pointercancel', u);
  }

  /* Hinzufügen */
  const neuerBaustein = (typ) => ({ id: neueId(), typ, titel: '', breite: TYPEN[typ][2], hoehe: TYPEN[typ][3], werte: [], text: '', gross: false, rechnung: '', vergleich: false, gestapelt: true, summiert: false, gefuellt: false, inhalt: 'verlauf', ...stufenVorgabe, ...abrNeu(typ) });
  const einfuegen = (b, stelle = L().length) => (ansicht ? zeigeAnsicht(false) : X() && !C() ? null : aendere(() => { if (schmal) { tab = OHNE.includes(b.typ) ? 'eigenschaften' : 'werte'; zu = false; } L().splice(stelle, 0, b); wahl = b.id; setTimeout(() => flaeche.querySelector('.gewaehlt')?.scrollIntoView({ block: 'nearest', behavior: 'smooth' }), 30); }));
  const farbe = (b) => [1, 2, 3, 4, 5, 6, 7, 8].find((f) => !b.werte.some((w) => w.farbe === f)) || (b.werte.length % 8) + 1;
  const einheitVon = (b) => { const w = b.werte[0]; return w && (w.kosten ? '€' : D?.werte[schl(w)]?.einheit ?? wertInfo(w.id)?.einheit); };
  function wertInfo(i) { for (const g of baum || []) for (const d of g.geraete) for (const w of d.werte) if (w.id === i) return { ...w, geraet: d.name }; return null; }
  const passt = (b, w) => (NIMMT.includes(b.typ) ? (b.typ === 'fotos' ? w.id.startsWith('auswertungen:') : w.art === 'summe' || b.typ === 'formel') : !OHNE.includes(b.typ) && (GEMISCHT.includes(b.typ) || !b.werte.length || einheitVon(b) === w.einheit));
  function wertDazu(i, w) {
    const b = find(i); if (!b || OHNE.includes(b.typ)) return wertNeu(w);
    if (NIMMT.includes(b.typ) && !passt(b, w)) return toast(b.typ === 'fotos' ? 'Fotos gibt es nur zu Zählern, die du von Hand abliest.' : 'Hier passen nur Zählerwerte, die sich aufsummieren.', true);
    if (b.typ === 'rechnung') return aendere(() => { b.zeilen.push(position(w, schild(w))); wahl = b.id; });
    if (b.typ === 'formel') return aendere(() => { const l = b.zeilen.at(-1); if (l) { l.terme = [...terme(l), '+', w.id]; l.a = l.b = ''; l.faktor = 1; } else b.zeilen.push({ name: schild(w), terme: [w.id], a: '', op: 'geteilt', b: '', faktor: 1, einheit: w.einheit, stellen: 1, hinweis: '' }); wahl = b.id; toast(l ? 'Dazugezählt. Rechts tippst du die Berechnung an und änderst sie.' : 'Rechts tippst du die Berechnung an und rechnest damit weiter.'); });
    if (b.werte.some((x) => x.id === w.id)) return toast('Dieser Wert ist hier schon enthalten.');
    if (!passt(b, w)) { toast(`${w.einheit || 'Ohne Einheit'} passt nicht zu ${einheitVon(b)}. Der Wert bekommt ein eigenes Diagramm.`); return wertNeu(w, L().indexOf(b) + 1, w.art === 'mittel' ? 'linie' : b.typ); }
    if (!['tabelle', 'rang', 'zaehler', 'fotos'].includes(b.typ) && b.werte.length >= 8) return toast('Mehr als acht Werte sind in einem Diagramm nicht mehr zu unterscheiden. Nimm eine Rangliste oder Tabelle.', true);
    // Ein Gerät steckt meist schon im Gesamtwert: gestapelt würde es doppelt zählen
    const doppelt = b.typ === 'saeulen' && b.gestapelt && !w.id.startsWith('app:') && b.werte.length && b.werte.every((x) => x.id.startsWith('app:'));
    if (doppelt) toast('Die Säulen stehen jetzt nebeneinander, sonst würde das Gerät doppelt gezählt.');
    return aendere(() => { if (doppelt) b.gestapelt = false; b.werte.push({ id: w.id, name: schild(w), farbe: farbe(b), kosten: false }); wahl = b.id; });
  }
  /** Ein ganzes Gerät ablegen. Steht im Baustein schon etwas, nehmen wir vom neuen Gerät dieselbe Messgröße, sonst wird gefragt */
  function geraetRein(d, z = {}) {
    const b = z.rein && find(z.rein), da = b?.werte.length ? b.werte.at(-1) : null, l = d.werte.map((w) => ({ ...w, geraet: d.name })), rein = (w) => { if (b) wertDazu(b.id, w); else wertNeu(w, z.stelle); };
    const frei = b ? l.filter((w) => passt(b, w) && !b.werte.some((x) => x.id === w.id)) : l;
    if (l.length === 1) return rein(l[0]);
    if (da && frei.length) { const gut = aehnlichste(wertInfo(da.id), frei); rein(gut); return frei.length > 1 ? toast(`„${gut.name}“ übernommen, wie beim ersten Gerät`, false, ['Anderen Wert', () => { aendere(() => { const y = find(b.id); y.werte = y.werte.filter((x) => x.id !== gut.id); }); fragWert(d, frei, rein); }]) : undefined; }
    return fragWert(d, frei.length ? frei : l, rein, da && !frei.length ? 'Dieses Gerät misst nicht dasselbe. Der Wert bekommt ein eigenes Diagramm.' : '');
  }
  const fragWert = (d, l, rein, hinweis) => geraetSheet(d.name, l, (w) => w.forEach((x, i) => { if (i && !find(wahl)) wertNeu(x); else rein(x); }), hinweis);
  const wertNeu = (w, stelle, typ) => { const b = neuerBaustein(typ || (w.art === 'mittel' ? 'linie' : 'saeulen')); b.titel = w.geraet && !['Statistiken', 'Ohne Gerät'].includes(w.geraet) && w.id.slice(0, 4) !== 'app:' ? w.geraet : w.name; b.werte.push({ id: w.id, name: schild(w), farbe: 1, kosten: false }); einfuegen(b, stelle); };

  /* Ziehen: ein Weg für Maus, Stift und Finger */
  function ziehe(e, was, sofort) {
    if (e.button) return; const x0 = e.clientX, y0 = e.clientY, quelle = e.currentTarget, finger = e.pointerType === 'touch'; let an = false, geist, ziel = null, uhr, rollen = 0;
    const start = () => { an = true; geist = h('div', { class: 'egeist' }, icon(was.ic), was.name); document.body.append(geist); app.classList.add('zieht'); navigator.vibrate?.(10); beweg({ clientX: x0, clientY: y0 }); };
    const markiere = (n) => { if (ziel?.el) ziel.el.classList.remove('ziel', 'vor', 'nach', 'nein'); ziel = n; if (n?.el) n.el.classList.add(n.wie); };
    const beweg = (p) => {
      if (!an) { const w = Math.hypot(p.clientX - x0, p.clientY - y0); if (finger && !sofort) { if (w > 9) stopp(); return; } if (w > 4) start(); return; }
      geist.style.translate = `${p.clientX + 12}px ${p.clientY + 12}px`;
      const r = mitte.getBoundingClientRect(); clearInterval(rollen); const s = p.clientY < r.top + 60 ? -12 : p.clientY > r.bottom - 60 ? 12 : 0; if (s && p.clientX > r.left && p.clientX < r.right) rollen = setInterval(() => mitte.scrollBy(0, s), 16);
      const u = document.elementFromPoint(p.clientX, p.clientY); if (!u || !mitte.contains(u)) return markiere(null);
      const el = u.closest('[data-bs]'); if (!el) { const v = ziel?.el?.getBoundingClientRect(), nah = v && p.clientX > v.left - 30 && p.clientX < v.right + 30 && p.clientY > v.top - 30 && p.clientY < v.bottom + 30; return markiere(nah && !ziel.rein ? ziel : { stelle: L().length }); }
      const b = find(el.dataset.bs), i = L().indexOf(b), q = el.getBoundingClientRect();
      if (was.art === 'wert' && !OHNE.includes(b.typ)) return markiere({ el, wie: passt(b, was.wert) ? 'ziel' : 'nein', rein: b.id });
      if (was.art === 'geraet' && !OHNE.includes(b.typ)) return markiere({ el, wie: was.geraet.werte.some((w) => passt(b, w)) ? 'ziel' : 'nein', rein: b.id });
      const quer = b.breite < 12 && q.width < r.width * 0.9, nach = quer ? p.clientX > q.left + q.width / 2 : p.clientY > q.top + q.height / 2; return markiere({ el, wie: nach ? 'nach' : 'vor', quer, stelle: i + (nach ? 1 : 0) });
    };
    const kein = (t) => { if (an) t.preventDefault(); };
    const stopp = () => { clearTimeout(uhr); clearInterval(rollen); document.removeEventListener('pointermove', beweg); document.removeEventListener('pointerup', los); document.removeEventListener('pointercancel', stopp); document.removeEventListener('keydown', esc); quelle.removeEventListener('touchmove', kein); geist?.remove(); app.classList.remove('zieht'); const z = ziel; markiere(null); an = false; return z; };
    const esc = (t) => { if (t.key === 'Escape') stopp(); };
    const los = () => {
      const war = an, z = stopp(); if (!war) return; const kl = (t) => { t.stopImmediatePropagation(); t.preventDefault(); }; document.addEventListener('click', kl, true); setTimeout(() => document.removeEventListener('click', kl, true), 60); if (!z) return;
      if (was.art === 'typ') einfuegen(was.teil ? festBaustein(was.teil) : neuerBaustein(was.typ), z.stelle); else if (was.art === 'geraet') geraetRein(was.geraet, z); else if (was.art === 'wert') { if (z.rein) wertDazu(z.rein, was.wert); else wertNeu(was.wert, z.stelle); } else { const a = L().findIndex((b) => b.id === was.id), n = z.stelle > a ? z.stelle - 1 : z.stelle; if (n !== a) aendere(() => { const [b] = L().splice(a, 1); L().splice(n, 0, b); wahl = b.id; }); }
    };
    document.addEventListener('pointermove', beweg); document.addEventListener('pointerup', los); document.addEventListener('pointercancel', stopp); document.addEventListener('keydown', esc); quelle.addEventListener('touchmove', kein, { passive: false });
    if (finger && !sofort) uhr = setTimeout(start, 220); else if (sofort) { e.preventDefault(); if (finger) start(); }
  }

  /* Leisten */
  const festBaustein = (t) => ({ ...neuerBaustein('text'), typ: 'fest', teil: t, seite: id.slice(4), breite: t === 'kennzahlen' ? 12 : 6, hoehe: t === 'kennzahlen' ? 1 : 2 });
  const typen = () => [typengruppe(DIA), h('h3', {}, 'Abrechnung'), typengruppe(ABR.filter((t) => !BRIEF.includes(t))), h('h3', {}, 'Brief und Text'), typengruppe(BRIEF)];
  const typengruppe = (l) => h('div', { class: 'etypen' }, Object.entries(TYPEN).filter(([k]) => l.includes(k)).map(([k, [n, ic]]) => h('button', { type: 'button', onpointerdown: (e) => ziehe(e, { art: 'typ', typ: k, name: n, ic }), onclick: () => einfuegen(neuerBaustein(k)) }, icon(ic), XL() && k === 'rang' ? 'Balken' : n)), l === DIA && FESTE.filter((t) => !L().some((b) => b.teil === t)).map((t) => { const b = { typ: 'fest', teil: t }; return h('button', { type: 'button', onpointerdown: (e) => ziehe(e, { art: 'typ', teil: t, name: FEST[t], ic: typbild(b) }), onclick: () => einfuegen(festBaustein(t)) }, icon(typbild(b)), { kennzahlen: 'Eckwerte', verbraucher: 'Verbraucher', abrechnung: 'Abrechnung' }[t]); }));
  let baumliste; const suche = neueSuche();
  function werte() {
    baumliste = h('div', { class: 'ebaum' });
    if (!baum) { fill(baumliste, h('p', { class: 'liest' }, 'Geräte werden geladen')); } else maleBaum();
    return [suchkopf(suche, () => baum, maleBaum, { platz: 'Suchen' }), h('p', { class: 'small soft' }, 'Zieh ein Gerät auf die Seite. Die App fragt, welchen Wert du brauchst.'), baumliste];
  }
  function maleBaum() {
    const offenAlle = sucht(suche), drin = new Set(L().flatMap((b) => b.werte.map((x) => x.id))); let n = 0;
    const blatt = (d) => (x) => { n += 1; return h('button', { type: 'button', class: `ewert ${drin.has(x.id) ? 'drin' : ''}`, title: x.id, onpointerdown: (e) => ziehe(e, { art: 'wert', wert: { ...x, geraet: d.name }, name: x.name, ic: x.art === 'mittel' ? 'linie' : 'chart' }), onclick: () => { const v = { ...x, geraet: d.name }; if (wahl) wertDazu(wahl, v); else wertNeu(v); } }, h('span', {}, x.name), jetzt(x)); };
    const zweig = (k, kopf2, kinder, cls, zug) => { const offen = offenAlle || auf.has(k), box = h('div', { class: 'ekinder', hidden: !offen }); if (offen) fill(box, kinder()); const b = h('button', { type: 'button', class: cls, 'aria-expanded': String(offen), onpointerdown: zug ? (e) => ziehe(e, zug) : null, onclick: () => { const o = box.hidden; if (o) { auf.add(k); fill(box, kinder()); } else { auf.delete(k); box.replaceChildren(); } box.hidden = !o; b.setAttribute('aria-expanded', String(o)); } }, icon('next'), ...kopf2); return [zug ? h('div', { class: 'egzeile' }, b, iconBtn('plus', 'Gerät einfügen', () => { const x = find(wahl); geraetRein(zug.geraet, x && !OHNE.includes(x.typ) ? { rein: x.id } : {}); })) : b, box]; };
    const teile = trefferBaum(baum, suche).map((g) => {
      const ger = g.geraete; if (n > 400) return null;
      return zweig(g.name, [h('span', {}, g.name), h('small', {}, ger.length)], () => ger.map((d) => (n > 400 ? null : zweig(`${g.name}/${d.name}`, [icon('geraet'), h('span', {}, d.name)], () => d.werte.map(blatt(d)), 'egeraet', { art: 'geraet', geraet: d, name: d.name, ic: 'geraet' }))), 'ebereich');
    });
    fill(baumliste, teile, !teile.some(Boolean) && h('p', { class: 'soft small' }, 'Nichts gefunden. Aufgeführt sind alle Sensoren mit Langzeitstatistik.'));
  }
  const original = tu(async () => { if (!(await frage('Original wiederherstellen?', `Deine Anpassungen an der Seite „${E.name}“ werden gelöscht, auch das Excel-Layout.`, 'Wiederherstellen'))) return; const r = await api('DELETE', `api/entwurf/${id}`); neuGeladen(r.entwuerfe, r.seiten); toast('Die Seite sieht wieder aus wie am Anfang'); auf_raeumen(); zurueck(); });
  function eigenschaften() {
    const b = find(wahl), feld = (t, el, z) => h('label', { class: 'f' }, t, el, z && h('small', {}, z));
    /** Tippen im Textfeld zählt als eine Änderung */
    const tippen = (hol, setz, nur = 'flaeche') => { let vor = null; return { oninput: (e) => { if (vor === null) { vor = 1; merke(); } setz(e.target.value); kopfzeile(); if (nur === 'flaeche') maleFlaeche(); }, onchange: () => { vor = null; } }; };
    if (!b && modus === 'pdf') return pdfTeil(feld, tippen);
    if (!b && X() && !C()) return [];
    if (!b && X()) {
      const bl = C().blaetter.find((y) => y.id === blatt);
      return [vorschlagHinweis(), h('h3', {}, 'Blatt'), feld('Name', h('input', { value: bl.name, maxlength: 31, ...tippen(null, (w) => { bl.name = w; maleBlaetter(); }) })), feld('Seite beim Drucken', seg([[false, 'Hochformat'], [true, 'Querformat']], bl.quer, (k) => aendere(() => { bl.quer = k; }), 'Seite')),
        h('div', { class: 'two' }, btn('Verdoppeln', () => aendere(() => { const k = { ...kopie(bl), id: neueId(), name: `${bl.name.slice(0, 24)} Kopie` }; k.bausteine.forEach((y) => { y.id = neueId(); }); C().blaetter.splice(C().blaetter.indexOf(bl) + 1, 0, k); blatt = k.id; }), { cls: 'small' }), btn('Löschen', () => aendere(() => { C().blaetter.splice(C().blaetter.indexOf(bl), 1); blatt = C().blaetter[0].id; }), { cls: 'small danger', disabled: C().blaetter.length < 2 })),
        h('h3', {}, 'Ganze Datei'), feld('Zeilen in Tabellen und Diagrammen', seg([['', 'Auto'], ['tag', 'Tage'], ['monat', 'Monate']], C().stufe, (k) => aendere(() => { C().stufe = k; }), 'Auflösung')), schalter('Datenblätter zeigen', 'Blätter „Werte“ und „Kennzahlen“ am Ende', C().daten, (w) => aendere(() => { C().daten = w; }, 'flaeche')),
        btn('Muster herunterladen', muster, { cls: 'small', ic: 'download' }), vorlagenknoepfe(), E.excel && btn('Zurück zum Vorschlag', () => aendere(() => { E.excel = null; V = {}; }), { cls: 'small danger' })];
    }
    if (!b && std) return [h('h3', {}, E.name), h('p', { class: 'small soft' }, 'Diese Standardseite kannst du frei umbauen. Zieh Werte in die Diagramme oder ergänze eigene Bausteine. PDF, Excel und die Automatik übernehmen das Ergebnis.'), id === 'std-pkw' && h('p', { class: 'small soft' }, 'Die Abrechnung für den Arbeitgeber behält immer ihre feste Form.'), vorlagenknoepfe(), btn('Original wiederherstellen', original, { cls: 'small danger', disabled: unveraendert })];
    if (!b) return [h('h3', {}, 'Bericht'), feld('Name', h('input', { value: E.name, maxlength: 60, ...tippen(null, (w) => { E.name = w; }) })), rubrikwahl(E.rubrik, rubriken, (w) => { merke(); E.rubrik = w; kopfzeile(); }), symbolwahl(), parteiWahl(), feld('Sprache in PDF und Excel', h('select', { onchange: (e) => aendere(() => { E.sprache = e.target.value; }) }, [['', 'Wie eingestellt'], ...Object.entries(SPRACHEN)].map(([k, n]) => h('option', { value: k, selected: k === (E.sprache || '') }, n)))), vorlagenknoepfe(), h('p', { class: 'small soft' }, 'Wähl einen Baustein auf der Fläche, um ihn einzustellen.')];
    const s = (k, t, z) => schalter(t, z, b[k], (w) => aendere(() => { b[k] = w; }, 'flaeche')), zahlen = b.werte.map((w) => D?.werte[schl(w)]).filter(Boolean);
    const wert = (w, i) => { const v = D?.werte[schl(w)], info = wertInfo(w.id); return h('div', { class: 'ezeile' }, h('button', { type: 'button', class: 'efarbe', style: `--c:var(--r${w.farbe})`, 'aria-label': 'Farbe wechseln', title: 'Farbe wechseln', onclick: () => aendere(() => { w.farbe = (w.farbe % 8) + 1; }) }), h('input', { value: w.name, placeholder: v?.name || info?.name || w.id, 'aria-label': 'Beschriftung', title: w.id, ...tippen(null, (x) => { w.name = x; }) }), iconBtn('neu', 'Anderen Wert wählen', () => tausche(b, w)), i > 0 && iconBtn('hoch', 'Nach oben', () => aendere(() => { b.werte.splice(i - 1, 0, b.werte.splice(i, 1)[0]); })), iconBtn('close', 'Entfernen', () => aendere(() => { b.werte.splice(i, 1); }))); };
    const kwh = b.werte.length > 0 && b.werte.every((w) => w.id.slice(0, 4) !== 'app:' && (w.kosten || (D?.werte[schl(w)]?.einheit === 'kWh' && D.werte[schl(w)].art === 'summe')));
    const rl = [['', 'Automatisch'], ['summe', 'Summe'], ['mittel', 'Mittelwert'], ['min', 'Minimum'], ['max', 'Maximum'], ['stand', 'Zählerstand']];
    return [h('div', { class: 'row', style: 'flex-wrap:nowrap' }, h('h3', { class: 'grow' }, typname(b)), btn('Übernehmen', () => { wahl = null; male(); }, { cls: 'small' })),
      modus !== 'bericht' && b.eigen && ursprung(b) && btn('An den Bericht angleichen', () => aendere(() => { Object.assign(b, kopie(inhaltVon(ursprung(b)))); }), { cls: 'small', ic: 'undo' }),
      feld('Titel', h('input', { value: b.titel, maxlength: 100, placeholder: 'ohne Titel', ...tippen(null, (w) => { b.titel = w; }) })),
      b.typ === 'fest' ? h('p', { class: 'small soft' }, 'Dieser Teil gehört zur Standardseite. Du kannst ihn verschieben, in der Größe ändern oder löschen und später wieder einfügen.') : b.typ === 'text' ? [feld('Text', h('textarea', { rows: 5, maxlength: 4000, ...tippen(null, (w) => { b.text = w; }) }, b.text)), btn('Textbaustein einfügen', tu(() => textSheet((t) => aendere(() => { b.text = b.text.trim() ? `${b.text.trimEnd()}\n\n${t}` : t; }), b.text)), { cls: 'small', ic: 'liste' }), s('gross', 'Als Überschrift'), platzhalter()] : ABR.includes(b.typ) ? [['zaehler', 'fotos'].includes(b.typ) && [h('h3', {}, 'Zähler'), h('div', { class: 'stack', style: 'gap:8px' }, b.werte.map(wert)), btn('Zähler hinzufügen', () => wertSheet(baum, 'Zähler wählen', (w) => wertDazu(b.id, w), (w) => passt(b, w)), { cls: 'small', ic: 'plus' })], abrEinstellen(b, { G, partei: parteiWahl(), neuG, aendere, tippen, baum: () => baum, name: wertname, zeitname, rechne: async (z) => (await api('POST', 'api/bausteindaten', { name: E.name, partei: E.partei, von: spanne[0], bis: spanne[1], bausteine: [{ ...neuerBaustein('formel'), id: 'probe', zeilen: [z] }] })).probe.zeilen[0] })] : [
        h('div', { class: 'etypwahl', role: 'group', 'aria-label': 'Art des Diagramms' }, Object.entries(TYPEN).filter(([k]) => DIA.includes(k)).map(([k, [n, ic]]) => iconBtn(ic, XL() && k === 'rang' ? 'Balken' : n, () => { if (k !== b.typ) { const ein = new Set(zahlen.map((v) => v.einheit)); if (!GEMISCHT.includes(k) && ein.size > 1) return toast('Dafür müssen alle Werte dieselbe Einheit haben.', true); aendere(() => { b.typ = k; }); } return null; }, { 'aria-pressed': String(k === b.typ) }))),
        h('h3', {}, 'Werte'), b.werte.length ? h('div', { class: 'stack', style: 'gap:8px' }, b.werte.map(wert)) : h('p', { class: 'small soft' }, 'Noch keiner. Zieh einen Wert auf den Baustein.'), schmal && btn('Wert hinzufügen', () => { tab = 'werte'; maleLeisten(); }, { cls: 'small', ic: 'plus' }),
        h('h3', {}, 'Darstellung'), kwh && schalter('Als Kosten in €', 'zum Strom-Arbeitspreis', b.werte.every((w) => w.kosten), (x) => aendere(() => { b.werte.forEach((w) => { w.kosten = x; }); })),
        ['kennzahl', 'kreis', 'rang'].includes(b.typ) || (b.typ === 'tabelle' && b.inhalt === 'summen') ? feld('Angezeigt wird', h('select', { onchange: (e) => aendere(() => { b.rechnung = e.target.value; }, 'flaeche') }, rl.map(([k, t]) => h('option', { value: k, selected: k === b.rechnung }, t)))) : null,
        (['kennzahl', 'saeulen', 'linie'].includes(b.typ) || (b.typ === 'tabelle' && b.inhalt === 'verlauf')) && s('vergleich', 'Mit Vorjahr vergleichen'), b.typ === 'saeulen' && b.werte.length > 1 && s('gestapelt', 'Übereinander stapeln'), b.typ === 'saeulen' && b.werte.length > 1 && s('prozent', 'Als Anteile in Prozent'), b.typ === 'linie' && [s('summiert', 'Aufsummieren'), s('gefuellt', 'Fläche füllen')],
        b.typ === 'tabelle' && seg([['verlauf', 'Verlauf'], ['summen', 'Nur Summen']], b.inhalt, (k) => aendere(() => { b.inhalt = k; }), 'Inhalt'),
        XL() && excelTeil(b, s, feld)],
      h('h3', {}, 'Größe'), seg([[3, '¼'], [4, '⅓'], [6, '½'], [8, '⅔'], [12, 'Voll']], b.breite, (k) => aendere(() => { b.breite = k; }), 'Breite'), ['saeulen', 'linie'].includes(b.typ) && seg([[1, 'Flach'], [2, 'Mittel'], [3, 'Hoch']], b.hoehe, (k) => aendere(() => { b.hoehe = k; }), 'Höhe'),
      h('div', { class: 'two' }, btn('Nach vorn', () => schiebe(b.id, -1), { cls: 'small' }), btn('Nach hinten', () => schiebe(b.id, 1), { cls: 'small' })), btn('Baustein löschen', () => loesche(b.id), { cls: 'small danger' })];
  }
  const wertname = (i) => { const w = wertInfo(i); return w ? schild(w) : i.startsWith('platz:') ? 'noch nicht zugeordnet' : i; };
  const tausche = (b, w) => wertSheet(baum, 'Anderen Wert wählen', (n) => aendere(() => { Object.assign(w, { id: n.id, name: schild(n), kosten: false }); }), (n) => (NIMMT.includes(b.typ) ? passt(b, n) : GEMISCHT.includes(b.typ) || b.werte.length === 1 || !einheitVon(b) || n.einheit === einheitVon(b)));
  /* Vorlagen */
  const vorlagenknoepfe = () => h('div', { class: 'stack', style: 'gap:8px' }, h('h3', {}, 'Vorlagen'), btn('Vorlage anwenden', () => vorlageNehmen(), { cls: 'small', ic: 'kopie' }), btn('Als Vorlage speichern', alsVorlage, { cls: 'small', ic: 'plus' }));
  function alsVorlage() {
    let name = E.name, was = ''; const mit = new Set(['bericht', E.pdf && 'pdf', E.excel && 'excel'].filter(Boolean)), haken = (k, t) => h('label', {}, h('input', { type: 'checkbox', checked: mit.has(k), onchange: (e) => (e.target.checked ? mit.add(k) : mit.delete(k)) }), t);
    const d = sheet('Als Vorlage speichern', h('label', { class: 'f' }, 'Name', h('input', { value: name, maxlength: 60, oninput: (e) => { name = e.target.value; } })), h('label', { class: 'f' }, 'Wofür ist sie gut?', h('input', { maxlength: 200, placeholder: 'freiwillig', oninput: (e) => { was = e.target.value; } })), h('div', { class: 'wahl' }, haken('bericht', 'Bericht'), E.pdf && haken('pdf', 'PDF-Layout'), E.excel && haken('excel', 'Excel-Layout')), h('p', { class: 'small soft' }, 'Du findest sie unter Berichte, Vorlagen. Dort kannst du sie auch als Datei weitergeben.'),
      btn('Speichern', tu(async () => { if (!mit.size) throw new Error('Wähl mindestens einen Teil aus.'); await api('POST', 'api/vorlagen', { name, was, bausteine: mit.has('bericht') ? E.bausteine : [], pdf: mit.has('pdf') ? E.pdf : null, excel: mit.has('excel') ? E.excel : null }); d.close(); toast('Vorlage gespeichert'); }), { cls: 'main wide' }));
  }
  function vorlageNehmen() {
    vorlagenWahl(modus, (v) => zuordnungSheet(v, { baum, teile: true, modus, knopf: 'Übernehmen', fertig: (n, mit) => { aendere(() => { if (mit.has('bericht')) E.bausteine = n.bausteine; for (const t of ['excel', 'pdf']) if (mit.has(t)) { E[t] = n[t] || null; if (!n[t] && !mit.has('bericht') && n.bausteine.length) holeLayout(n, t); } V = {}; wahl = null; zu = false; blatt = C()?.blaetter[0]?.id; }); toast('Vorlage übernommen. Mit Rückgängig kommst du zurück.'); } }));
  }
  /** Einstellungen des ganzen PDFs */
  function pdfTeil(feld, tippen) {
    if (!C()) return [];
    const y = C(), bl = y.blaetter.find((z) => z.id === blatt) || y.blaetter[0], setz = (k) => (w) => aendere(() => { y[k] = w; }), text = (k, zeilen, platz, n) => (zeilen > 1 ? h('textarea', { rows: zeilen, maxlength: n, placeholder: platz, ...tippen(null, (w) => { y[k] = w; }) }, y[k]) : h('input', { value: y[k], maxlength: n, placeholder: platz, ...tippen(null, (w) => { y[k] = w; }) }));
    const logo = h('input', { type: 'file', accept: 'image/png,image/jpeg,image/webp', hidden: true, onchange: tu(async (e) => { const f = e.target.files[0]; if (!f) return; const b = await createImageBitmap(f), m = Math.min(1, 700 / Math.max(b.width, b.height)), c = h('canvas', { width: Math.round(b.width * m), height: Math.round(b.height * m) }); c.getContext('2d').drawImage(b, 0, 0, c.width, c.height); const u = c.toDataURL('image/png'); if (u.length > 390000) throw new Error('Das Logo ist zu groß. Nimm ein einfacheres Bild.'); aendere(() => { y.logo = u; }); }) });
    return [vorschlagHinweis(), !mitBrief() && btn('Anschreiben voranstellen', anschreiben, { cls: 'small main', ic: 'brief' }), h('h3', {}, 'Kopf'), seg([['bericht', 'Titel'], ['brief', 'Brief'], ['ohne', 'Ohne']], y.kopf, setz('kopf'), 'Kopf'), y.kopf !== 'ohne' && feld('Überschrift', text('betreff', 1, 'Name und Zeitraum', 160), 'zum Beispiel Stromabrechnung {zeitraum}'), y.kopf === 'brief' && [feld('Absender', text('absender', 3, 'leer: aus den Grunddaten', 400)), feld('Empfänger', text('empfaenger', 4, 'Firma\nStraße\nOrt', 400))],
      h('div', { class: 'two' }, btn(y.logo ? 'Logo ändern' : 'Logo wählen', () => logo.click(), { cls: 'small', ic: 'bilder' }), y.logo && btn('Entfernen', () => setz('logo')(''), { cls: 'small' })), logo,
      h('h3', {}, 'Seite'), seg([[false, 'Hochformat'], [true, 'Querformat']], Boolean(bl.quer), (k) => aendere(() => { bl.quer = k; }), 'Ausrichtung'), y.blaetter.some((z) => Boolean(z.quer) !== Boolean(bl.quer)) && btn(bl.quer ? 'Alle Seiten quer' : 'Alle Seiten hoch', () => aendere(() => { y.blaetter.forEach((z) => { z.quer = bl.quer; }); }), { cls: 'small' }), bl.quer && bl.bausteine.some((z) => z.typ === 'briefkopf') && h('p', { class: 'small soft' }, 'Für den Fensterumschlag nimm das Hochformat. Nur dafür gelten die Falzmarken der DIN 5008.'), feld('Name im Designer', h('input', { value: bl.name, maxlength: 31, ...tippen(null, (w) => { bl.name = w; maleBlaetter(); }) })), h('div', { class: 'two' }, btn('Verdoppeln', () => aendere(() => { const k = { ...kopie(bl), id: neueId(), name: `${bl.name.slice(0, 24)} Kopie` }; k.bausteine.forEach((z) => { z.id = neueId(); }); y.blaetter.splice(y.blaetter.indexOf(bl) + 1, 0, k); blatt = k.id; }), { cls: 'small' }), btn('Löschen', () => aendere(() => { y.blaetter.splice(y.blaetter.indexOf(bl), 1); blatt = y.blaetter[0].id; }), { cls: 'small danger', disabled: y.blaetter.length < 2 })),
      h('h3', {}, 'Ganzes PDF'), feld('Werte in Tabellen und Diagrammen', seg([['', 'Auto'], ['tag', 'Tage'], ['monat', 'Monate']], y.stufe, setz('stufe'), 'Auflösung')), h('div', { class: 'f' }, 'Farbstreifen oben', h('div', { class: 'efarben' }, [0, 1, 2, 3, 4, 5, 6, 7, 8].map((f) => h('button', { type: 'button', class: 'efarbe', style: f ? `--c:var(--r${f})` : null, 'aria-pressed': String(y.akzent === f), 'aria-label': f ? `Farbe ${f}` : 'Kein Streifen', onclick: () => setz('akzent')(f) })))),
      feld('Fußzeile', text('fuss', 1, 'Name und Zeitraum', 300)), schalter('Seitenzahlen', null, y.seitenzahl, setz('seitenzahl')), platzhalter(), vorlagenknoepfe(), E.pdf && btn('Zurück zum Vorschlag', () => aendere(() => { E.pdf = null; V = {}; ansicht = false; }), { cls: 'small danger' })];
  }
  const vorschlagHinweis = () => !E[modus] && h('p', { class: 'note vhin' }, icon('blitz'), h('span', {}, 'Vorschlag der App, passend zu deinem Bericht. Ändere, was du möchtest. Danach bleibt das Layout, wie du es gestaltest.'));
  /** Layout einer Vorlage übernehmen, die selbst keines mitbringt */
  const holeLayout = (n, art) => api('POST', 'api/vorschlag', { entwurf: { ...E, bausteine: n.bausteine }, art }).then(({ layout }) => { if (layout) { E[art] = layout; blatt = C()?.blaetter[0]?.id; male(); } }).catch((e) => toast(e.message, true));
  /** Einstellungen, die es nur in Excel gibt */
  function excelTeil(b, s, feld) {
    const l = [];
    if (['saeulen', 'linie', 'kreis'].includes(b.typ)) l.push(s('beschriftung', 'Zahlen am Diagramm'), feld('Legende', h('select', { onchange: (e) => aendere(() => { b.legende = e.target.value; }, 'flaeche') }, [['unten', 'Unten'], ['rechts', 'Rechts'], ['oben', 'Oben'], ['keine', 'Keine']].map(([k, t]) => h('option', { value: k, selected: k === b.legende }, t)))));
    if (b.typ === 'linie') l.push(s('punkte', 'Punkte auf der Linie'), s('glatt', 'Linie glätten'));
    if (['saeulen', 'linie'].includes(b.typ)) l.push(s('trend', 'Trendlinie', b.typ === 'saeulen' && b.werte.length > 1 && (b.gestapelt || b.prozent) ? 'nur bei Säulen nebeneinander' : null));
    if (b.typ === 'kreis') l.push(s('voll', 'Voller Kreis ohne Loch'));
    if (b.typ === 'saeulen' && b.werte.length > 1) l.push(feld('Als Linie über den Säulen', h('div', { class: 'wahl eine' }, b.werte.map((w) => h('label', {}, h('input', { type: 'checkbox', checked: w.linie, onchange: (e) => aendere(() => { w.linie = e.target.checked; }, 'flaeche') }), w.name || D?.werte[schl(w)]?.name || w.id)))));
    if (b.typ === 'tabelle') l.push(feld('Zellen hervorheben', h('select', { onchange: (e) => aendere(() => { b.bedingt = e.target.value; }, 'flaeche') }, [['', 'Nicht'], ['balken', 'Datenbalken'], ['farben', 'Farbverlauf'], ['pfeile', 'Pfeile']].map(([k, t]) => h('option', { value: k, selected: k === b.bedingt }, t)))), b.inhalt === 'verlauf' ? [s('summenzeile', 'Summenzeile'), s('filter', 'Filter im Tabellenkopf', 'einer je Blatt')] : s('verlauf_klein', 'Minidiagramm je Zeile'));
    return l.length ? [h('h3', {}, 'Nur in Excel'), ...l] : null;
  }
  function maleLeisten() {
    const merk = [links, rechts, unten.querySelector('.einnen')].map((x) => x?.scrollTop || 0);
    if (schmal) fill(unten, h('div', { class: 'row etabs' }, seg([['typen', 'Bausteine'], ['werte', 'Werte'], ['eigenschaften', find(wahl) ? 'Einstellen' : modus === 'pdf' ? 'Seite' : X() ? 'Blatt' : std ? 'Seite' : 'Bericht']], zu ? '' : tab, (k) => { tab = k; zu = false; maleLeisten(); }, 'Werkzeuge'), iconBtn(zu ? 'hoch' : 'next', zu ? 'Werkzeuge öffnen' : 'Werkzeuge schließen', () => { zu = !zu; maleLeisten(); }, { class: `ibtn ${zu ? '' : 'runter'}` })), !zu && h('div', { class: 'einnen stack' }, tab === 'typen' ? typen() : tab === 'werte' ? werte() : eigenschaften()));
    else { fill(links, h('h3', {}, 'Bausteine'), typen(), h('h3', {}, 'Geräte und Werte'), werte()); fill(rechts, h('div', { class: 'stack' }, eigenschaften())); }
    links.scrollTop = merk[0]; rechts.scrollTop = merk[1]; const i = unten.querySelector('.einnen'); if (i) i.scrollTop = merk[2];
  }

  /* Aufbau und Tasten */
  const tasten = (e) => { if (!(e.metaKey || e.ctrlKey) || document.querySelector('dialog[open]')) return; const k = e.key.toLowerCase(); if (k === 's') { e.preventDefault(); speichere(); } if (e.target.matches('input, textarea')) return; if (k === 'z') { e.preventDefault(); if (e.shiftKey) springe(neu, alt); else springe(alt, neu); } if (k === 'y') { e.preventDefault(); springe(neu, alt); } };
  const weg = (e) => { if (geaendert()) { e.preventDefault(); e.returnValue = ''; } }, breite = () => { const s = innerWidth < 1000; masse(); if (s !== schmal) { schmal = s; aufbau(); male(); } };
  const auf_raeumen = () => { removeEventListener('keydown', tasten); removeEventListener('beforeunload', weg); removeEventListener('resize', breite); app.classList.remove('designer'); app.replaceChildren(); };
  const aufbau = () => fill(app, kopf, ...(schmal ? [mitte, blaetter, unten] : [links, h('div', { class: 'espalte' }, mitte, blaetter), rechts]));
  mitte.addEventListener('click', (e) => { if (e.target === mitte || e.target === flaeche) { wahl = null; maleFlaeche(); maleLeisten(); } });
  addEventListener('keydown', tasten); addEventListener('beforeunload', weg); addEventListener('resize', breite);
  neuG(); api('GET', 'api/werte').then((x) => { baum = x; maleLeisten(); }).catch((e) => toast(e.message, true));
  const ro = new ResizeObserver(masse); ro.observe(flaeche); app.classList.add('designer'); auf.add('Auswertung'); aufbau(); male();
  return auf_raeumen;
}
