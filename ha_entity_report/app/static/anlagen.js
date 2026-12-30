// Geräte und Angaben zu Solaranlage und Heizung: gemeinsam benutzt vom Assistenten und den Einstellungen
import { KOMMA, api, btn, h, icon, iconBtn, schalter, tu } from './teile.js';
import { wertSheet } from './abrechnung.js';
import { hat, heizt } from './themen.js';

/** Überschrift, Thema, [Schlüssel, Name, Art, Hinweis]. Zusätzliche gleiche Geräte erscheinen erst bei Bedarf. */
export const PLAETZE = [
  ['Strom', ['strom', 'pv'], [['strom', 'Netzbezug', 'energie', 'Hauptzähler'], ['strom_nt', 'Netzbezug Niedertarif', 'energie', 'Zählwerk 1.8.2']]],
  ['Solaranlage', ['pv'], [['pv', 'Erzeugung', 'energie', 'Zähler am Wechselrichter'], ['pv2', 'Erzeugung, zweite Anlage', 'energie'], ['pv3', 'Erzeugung, dritte Anlage', 'energie'], ['einspeisung', 'Einspeisung', 'energie', 'Zählwerk 2.8.0'], ['einspeisung2', 'Einspeisung, zweiter Zähler', 'energie', 'zum Beispiel einer Anlage mit Volleinspeisung']]],
  ['Speicher', ['akku'], [1, 2, 3, 4, 5, 6].flatMap((i) => [[`akku${i}_ein`, `${i > 1 ? `Speicher ${i}, ` : ''}Laden`, 'energie'], [`akku${i}_aus`, `${i > 1 ? `Speicher ${i}, ` : ''}Entladen`, 'energie']])],
  ['Gas', ['gas'], [['gas', 'Gaszähler', 'volumen']]],
  ['Wärmepumpe', ['wp'], [['wp_strom', 'Strom', 'energie', 'Aufgenommene Energie'], ['wp_waerme', 'Wärme', 'energie', 'Erzeugte Wärme, für die Arbeitszahl']]],
  ['Elektroheizung', ['ofen'], [1, 2, 3, 4, 5, 6].map((i) => [`ofen${i}`, `Ofen ${i}`, 'energie'])],
  ['Heizöl', ['oel'], [['oel', 'Heizöl', 'menge', 'Ölzähler oder Tankstand']]],
  ['Flüssiggas', ['fluessig'], [['fluessig', 'Flüssiggas', 'menge', 'Tankstand von Hand oder per Sensor']]],
  ['Pellets', ['pellets'], [['pellets', 'Pellets', 'menge', 'Vorrat von Hand ablesen']]],
  ['Fernwärme', ['fern'], [['fern', 'Wärmezähler', 'energie']]],
  ['Wasser', ['wasser'], [['wasser', 'Wasser', 'volumen'], ['garten', 'Gartenwasser', 'volumen', 'Wird beim Abwasser abgezogen']]],
  ['Auto', ['pkw'], [['pkw', 'Ladestrom', 'energie'], ['auto_aus', 'Auto gibt zurück', 'energie', 'Strom aus dem Auto ins Haus'], ['km', 'Kilometerstand', 'strecke']]],
  ['Außentemperatur', ['gas', 'wp', 'ofen', 'oel', 'fluessig', 'pellets', 'fern'], [['temperatur', 'Wetterstation', 'temperatur', 'Damit rechnet die App das Wetter heraus'], ['temperatur2', 'Ersatz', 'temperatur', 'Springt ein, wenn der erste Sensor nichts liefert']]],
];
export const artPasst = (a, x) => a === x || (a === 'menge' && x === 'volumen');
export const plaetze = () => PLAETZE.filter(([, t]) => hat(...t));
/** Weitere gleiche Geräte: pv2, akku2_ein, ofen2 … werden erst gezeigt, wenn das vorige belegt ist */
let OPT = {}; export const setzeOptionen = (o) => { OPT = o || {}; };
export const zeigePlatz = (k, q) => { if (k === 'strom_nt') return OPT.htnt; if (k === 'auto_aus') return OPT.rueck; if (k.startsWith('einspeisung') && OPT.null) return false; if (k === 'einspeisung2') return Boolean(q.einspeisung2 || (q.einspeisung && q.pv2)); const m = k.match(/^(pv|akku|ofen)(\d)(.*)$/); if (!m || m[2] === '1') return true; const vor = m[1] === 'pv' ? (m[2] === '2' ? 'pv' : 'pv2') : `${m[1]}${m[2] - 1}${m[3]}`; return Boolean(q[k] || q[vor]); };

/** Auswahlkarten für Geräte. q wird direkt geändert, E: Antwort von api/einstellungen */
export function geraeteWahl(gruppen, q, E, neu) {
  const box = h('div', { class: 'stack' }), arten = Object.fromEntries(E.auswahl.map((x) => [x.id, x.art])), name = (i) => E.auswahl.find((x) => x.id === i)?.name || i; let baum = null;
  const waehle = (k, n, a) => tu(async () => { baum = baum || await api('GET', 'api/werte'); wertSheet(baum, n, (w) => { q[k] = w.id; if (!E.auswahl.some((x) => x.id === w.id)) E.auswahl.push({ id: w.id, name: `${w.geraet} ${w.name}`, art: a }); mal(); neu?.(); }, (w) => artPasst(a, arten[w.id]), { platz: k, name: n }); });
  const mal = () => box.replaceChildren(...gruppen.map(([t, , l]) => h('div', { class: 'slots' }, h('h3', {}, t), l.filter(([k]) => zeigePlatz(k, q)).map(([k, n, a, z]) => h('div', { class: `eplatz ${q[k] ? '' : 'leer'}` }, h('button', { type: 'button', class: 'grow', onclick: waehle(k, n, a) }, h('small', {}, n), h('b', {}, q[k] ? name(q[k]) : 'Antippen zum Auswählen'), h('small', {}, q[k] ? (E.vorschlag[k] === q[k] && !E.quellen[k] ? 'Vorschlag, bitte prüfen' : '') : z || 'freiwillig')), q[k] && iconBtn('close', `${n} entfernen`, () => { q[k] = ''; mal(); neu?.(); }))))));
  mal(); return box;
}
/** Vorschläge übernehmen, wo noch nichts zugeordnet ist */
export const mitVorschlag = (E, gruppen) => { const q = { ...E.quellen }; for (const [, , l] of gruppen) for (const [k] of l) if (!q[k] && E.vorschlag[k]) q[k] = E.vorschlag[k]; return q; };
/** Speicher, die vor dem Wechselrichter hängen, zählen anders */
export const dcFragen = (q, a) => [1, 2, 3, 4, 5, 6].filter((i) => q[`akku${i}_aus`] || q[`akku${i}_ein`]).map((i) => schalter(`Speicher ${i} hängt direkt an den Modulen`, 'Dann misst der Solarzähler erst hinter dem Speicher. Typisch für Speicher am Balkonkraftwerk.', Boolean(a[`akku${i}_dc`]), (w) => { a[`akku${i}_dc`] = w; }));
/** Bei neu vorgeschlagenen Speichern raten wir die Bauart aus dem Namen */
export const ratDc = (q, a, E) => { for (const i of [1, 2, 3, 4, 5, 6]) { const id = q[`akku${i}_aus`]; if (id && !E.quellen[`akku${i}_aus`] && /b2500|_dc_|solarbank|solarflow/i.test(id)) a[`akku${i}_dc`] = true; } };

const FELDER = [['kwp', 'Leistung in kWp', 'steht auf der Rechnung'], ['start', 'In Betrieb seit', '', 'date'], ['kosten', 'Kosten der Solaranlage in €', 'mit Einbau, ohne Speicher'], ['foerderung', 'Förderung in €', 'freiwillig'], ['laufend', 'Laufende Kosten in €/Jahr', 'Versicherung, Zählermiete, Wartung'], ['akku_kwh', 'Speicher in kWh', 'nutzbare Kapazität'], ['akku_kosten', 'Kosten der Speicher in €', 'mit Einbau'], ['akku_start', 'Speicher seit', 'nur wenn später dazugekommen', 'date']];
/** Angaben zur Solaranlage. a wird direkt geändert */
export const anlageFelder = (a) => h('div', { class: 'cols' }, FELDER.filter(([k]) => !k.startsWith('akku') || hat('akku')).map(([k, t, z, typ]) => h('label', { class: 'f' }, t, z && h('small', {}, z), h('input', { type: typ || 'text', inputmode: typ ? null : 'decimal', value: a[k] === null || a[k] === undefined ? '' : typ ? a[k] : String(a[k]).replace('.', KOMMA), oninput: (e) => { a[k] = e.target.value; } }))));

/** Preise, die eine Heizung oder Solaranlage braucht: [Feld, Name, Faktor] */
export const PREISFELDER = { pv: [['e_ap', 'Einspeisevergütung in ct/kWh', 100]], gas: [['g_ap', 'Gas, Arbeitspreis in ct/kWh', 100], ['g_gp', 'Gas, Grundpreis in €/Monat', 1], ['g_bw', 'Brennwert', 1], ['g_zz', 'Zustandszahl', 1]], wp: [['h_ap', 'Eigener Wärmepumpentarif in ct/kWh', 100], ['h_gp', 'Grundpreis dafür in €/Monat', 1]], ofen: [], oel: [['o_ap', 'Heizöl in €/L', 1]], fluessig: [['t_ap', 'Flüssiggas in €/L', 1]], pellets: [['l_ap', 'Pellets in €/kg', 1]], fern: [['f_ap', 'Fernwärme, Arbeitspreis in ct/kWh', 100], ['f_gp', 'Fernwärme, Grundpreis in €/Monat', 1]] };
export const heizGruppen = () => PLAETZE.filter(([t, k]) => t === 'Außentemperatur' || k.some((x) => heizt().includes(x)));
