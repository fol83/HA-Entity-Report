// Versprechen-Check: Prognose gegen gemessene Ersparnis, gerechnet in versprechen.py
import { diagramm } from './diagramm.js';
import { api, btn, de, eur, fill, frage, h, icon, schalter, sheet, tag, toast, tu } from './teile.js';

const STATUS = { geplant: ['Gemerkt', 'uhr', 'neutral'], frueh: ['Noch zu früh', 'uhr', 'mittel'], fehlt: ['Messwerte fehlen', 'warnung', 'mittel'], besser: ['Übertroffen', 'haken', 'gut'], gehalten: ['Gehalten', 'haken', 'gut'], eher: ['Wahrscheinlich gehalten', 'haken', 'gut'], offen: ['Nicht eindeutig', 'warnung', 'mittel'], nicht: ['Nicht gehalten', 'close', 'schlecht'] };
const eu = (x) => eur(x, 0), wert = (t, v, u) => h('div', {}, h('small', {}, t), h('b', {}, v), u && h('small', {}, u)), offen = new Set();

/** Knopf bei einer Maßnahme im Rechner */
export const merkeKnopf = (x, neu) => btn('Versprechen merken', tu(async () => { await api('POST', 'api/versprechen', { variante: x.id }); toast('Gemerkt. Trag nach dem Umbau das Datum ein, dann prüft die App die Ersparnis'); await neu(); }), { cls: 'small', ic: 'stern' });

function eigenes(neu) {
  const f = (name, t, u, r = {}) => h('label', { class: 'f' }, t, u && h('small', {}, u), h('input', { name, ...r }));
  const form = h('form', { class: 'stack', onsubmit: (e) => { e.preventDefault(); sende(); } }, h('p', {}, 'Zum Beispiel aus dem Angebot oder vom Energieberater. Auch für Maßnahmen, die schon fertig sind, solange es Messwerte von vorher gibt.'),
    f('name', 'Name', '', { maxlength: 60, placeholder: 'Dachdämmung' }), h('div', { class: 'cols' }, f('heiz', 'Spart Heizenergie in %', '', { inputmode: 'decimal', placeholder: '15' }), f('strom', 'Spart Strom in kWh im Jahr', '', { inputmode: 'decimal', placeholder: '300' })),
    f('fertig', 'Fertig seit', 'leer lassen, wenn der Umbau noch kommt', { type: 'date' }), btn('Versprechen merken', undefined, { cls: 'main', ic: 'stern', type: 'submit' }));
  const d = sheet('Eigenes Versprechen', form), sende = tu(async () => { await api('POST', 'api/versprechen', Object.fromEntries(new FormData(form))); d.close(); toast('Gemerkt'); await neu(); });
}

function balken(r) {
  const S = r.versprochen, a = r.gemessen - r.spanne, b = r.gemessen + r.spanne, lo = Math.min(0, a, ...Object.values(S)), hi = Math.max(1, b, ...Object.values(S)), ort = (x) => `${(x - lo) / (hi - lo) * 100}%`;
  return h('div', { class: 'mspanne', role: 'img', 'aria-label': `Gemessen ${eu(r.gemessen)}, versprochen ${eu(S.erwartet)}` }, h('i', { class: 'mnull', style: `left:${ort(0)}` }), h('i', { class: 'mband', style: `left:${ort(a)};right:calc(100% - ${ort(b)})` }), h('i', { class: 'mziel', style: `left:${ort(S.erwartet)}` }), h('i', { class: 'mpunkt', style: `left:${ort(r.gemessen)}` }));
}

function karte(r, D, { neu, bericht }) {
  const [t, ic, f] = STATUS[r.status], mess = r.gemessen !== undefined, setz = (o) => tu(async () => { await api('PUT', `api/versprechen/${r.id}`, o); await neu(); });
  const datum = h('input', { type: 'date', value: r.fertig, 'aria-label': 'Fertig seit' });
  const weg = tu(async () => { if (!await frage('Versprechen löschen?', 'Die gespeicherte Prognose und die gesicherten Werte von vorher gehen verloren. Zähler und Entitäten bleiben unverändert.', 'Löschen')) return; await api('DELETE', `api/versprechen/${r.id}`); toast('Gelöscht'); await neu(); });
  const mehr = h('details', { class: 'vmehr', open: offen.has(r.id) }, h('summary', {}, 'Einzelheiten'), h('div', { class: 'stack' },
    r.monate && r.monate.keys.length > 1 && diagramm({ keys: r.monate.keys, reihen: [{ name: 'Versprochen', farbe: 'pv', werte: r.monate.soll }, { name: 'Gemessen', farbe: 'fw', werte: r.monate.ist }], einheit: '€', d: 0, art: 'gruppe', name: 'Ersparnis je Monat' }),
    r.teile.map((x) => h('div', { class: 'stack' }, h('h3', {}, x.name), x.fehlt ? h('p', { class: 'note' }, x.fehlt) : [x.frueh && h('p', { class: 'note' }, x.frueh), h('div', { class: 'facts' }, h('div', { class: 'fact' }, 'Gemessen gespart', h('b', {}, eu(x.gemessen)), h('span', {}, `versprochen ${eu(x.versprochen.erwartet)}`)), x.fakten.map(([a, b, c]) => h('div', { class: 'fact' }, a, h('b', {}, b), h('span', {}, c))))])),
    r.hinweise.map((x) => h('p', { class: 'mhin' }, icon('warnung'), h('span', {}, x))),
    r.gp_frage && schalter('Gasanschluss abgemeldet', 'dann zählt der gesparte Grundpreis mit', Boolean(r.gp_weg), (v) => setz({ gp_weg: v })()),
    r.status !== 'geplant' && h('div', { class: 'row vdatum' }, h('span', {}, 'Fertig seit'), datum, btn('Ändern', () => setz({ fertig: datum.value })(), { cls: 'small' })),
    h('div', { class: 'row' }, mess && btn('Als Bericht speichern', tu(() => bericht(r)), { cls: 'small', ic: 'bericht' }), btn('Löschen', weg, { cls: 'small', ic: 'trash' }))));
  mehr.addEventListener('toggle', () => { if (mehr.open) offen.add(r.id); else offen.delete(r.id); });
  return h('div', { class: 'stack vkarte' }, h('div', { class: 'mkopf' }, h('span', { class: 'grow' }, h('b', {}, r.name), h('small', {}, r.text)), h('span', { class: `murteil ${f}` }, icon(ic), t)),
    h('p', {}, r.satz, mess && h('span', { class: 'soft' }, ' ', r.jahr ? `Letzte zwölf Monate bis ${tag(r.bis)}.` : `Zeitraum: ${tag(r.von)} bis ${tag(r.bis)}.`)),
    mess && [balken(r), h('div', { class: 'mwerte' }, wert('Gemessen', eu(r.gemessen), `${eu(r.gemessen - r.spanne)} bis ${eu(r.gemessen + r.spanne)}`), wert('Versprochen', eu(r.versprochen.erwartet), `${eu(Math.min(...Object.values(r.versprochen)))} bis ${eu(Math.max(...Object.values(r.versprochen)))}`), r.quote !== null && wert('Erfüllt', `${de(r.quote, 0)} %`))],
    r.status === 'geplant' && h('div', { class: 'row vdatum' }, h('span', {}, 'Umbau fertig?'), datum, btn('Ab diesem Tag prüfen', tu(async () => { if (!datum.value) throw new Error('Trag zuerst das Datum ein.'); await setz({ fertig: datum.value })(); }), { cls: 'small main', ic: 'haken' })),
    (r.wetter_fehlt || r.wetter_noetig) && h('div', { class: 'note stack' }, h('p', {}, r.wetter_noetig ? `Die Außentemperatur kommt von Open-Meteo, geladen am ${tag(D.wetter)}. Neue Tage zählen erst nach dem Auffrischen.` : 'Dein Temperatursensor hat Lücken. Die App kann die Tagestemperaturen für deinen Standort bei Open-Meteo laden. Dabei geht der auf etwa einen Kilometer gerundete Standort ins Internet.'),
      h('div', { class: 'row' }, btn(D.wetter ? 'Wetterdaten auffrischen' : 'Wetterdaten laden', tu(async () => { await api('POST', 'api/versprechen/wetter', {}); toast('Wetterdaten geladen'); await neu(); }), { cls: 'small', ic: 'download' }))),
    mehr);
}

export function versprechenTeil(D, o) {
  return h('section', { class: 'panel stack', id: 'versprechen' }, h('header', {}, h('h2', {}, 'Versprechen-Check'), btn('Eigenes Versprechen', () => eigenes(o.neu), { cls: 'small', ic: 'plus' })),
    h('p', { class: 'soft' }, D.liste.length ? 'Punkt und Balken zeigen die gemessene Ersparnis mit Spanne, der Strich das Versprechen. Beides gilt für dieselben Tage, dasselbe Wetter und dieselben Preise.' : 'Spart der Umbau wirklich so viel wie versprochen? Öffne unten eine Maßnahme und tippe auf „Versprechen merken“. Nach dem Umbau vergleicht die App die Prognose mit deinen Messwerten.'),
    D.liste.map((r) => karte(r, D, o)));
}
