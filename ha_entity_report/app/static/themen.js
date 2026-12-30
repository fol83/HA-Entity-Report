// Was will ich auswerten? Die Antwort bestimmt, was Menü, Assistent, Einstellungen und Vorlagen zeigen.
import { api, btn, h, icon, sheet, toast, tu } from './teile.js';
/** Name, Erklärung, Zeichen, Farbe, Schritt in der Einrichtung, Ziel */
export const THEMEN = {
  strom: ['Strom', 'Verbrauch, Kosten, Grundlast', 'bolt', 'strom', 'Stromzähler und Preis eintragen', ['neu', 'strom']],
  wasser: ['Wasser', 'Frischwasser, Abwasser, Garten', 'wasser', 'wasser', 'Wasserzähler und Preis eintragen', ['neu', 'wasser']],
  heizung: ['Heizung', 'Gas, Öl, Wärmepumpe, Elektroöfen …', 'waerme', 'gas', 'Heizung einrichten', ['neu', 'heizung']],
  pv: ['Solaranlage', 'Autarkie, Speicher, Amortisation', 'sonne', 'pv', 'Solaranlage einrichten', ['neu', 'pv']],
  pkw: ['Firmenwagen', 'Ladestrom beim Arbeitgeber abrechnen', 'auto', 'pkw', 'Ladestrom für den Firmenwagen einrichten', ['neu', 'wagen']],
  mieter: ['Nebenkosten für Mieter', 'Kosten auf Wohnungen verteilen', 'home', 'aw', 'Wohnungen für die Nebenkosten eintragen', ['neu', 'mieter']],
  klima: ['Lüften und Raumklima', 'Fenster, Feuchte, Schimmelrisiko', 'fenster', 'fw', 'Räume für das Raumklima auswählen', ['neu', 'klima']],
  split: ['Klima und Wärmepumpen', 'COP für Klimaanlage und Warmwasser', 'klima', 'fw', 'Gerät mit Herstellerangaben anlegen', ['split']],
  kosten: ['Weitere Kosten', 'Versicherung, Müll, Wartung', 'euro', 'gas', 'Erste Kosten eintragen', ['kosten']],
  betrieb: ['Maschinen und Betrieb', 'Kosten je Maschine und Stunde', 'werkzeug', 'aw', 'Erste Maschine anlegen', ['neu', 'maschine']],
  zaehler: ['Zähler von Hand ablesen', 'Betriebsstunden, Druckluft, Stückzahl …', 'zaehler', 'waerme', 'Ersten Zähler anlegen', ['zaehler']],
};
/** Womit geheizt wird. In der Auswahl gespeichert werden diese Kennungen, „heizung“ ist nur die Karte. */
export const HEIZ = {
  gas: ['Gas', 'Therme oder Kessel', 'gas', 'gas'], wp: ['Wärmepumpe', 'Luft, Erde oder Wasser', 'waerme', 'fw'], ofen: ['Elektroheizung', 'Heizlüfter, Infrarot, Nachtspeicher', 'bolt', 'strom'],
  oel: ['Heizöl', 'mit Tank', 'tank', 'aw'], fluessig: ['Flüssiggas', 'mit eigenem Tank', 'tank', 'gas'], pellets: ['Pellets', 'mit Vorrat', 'waerme', 'pv'], fern: ['Fernwärme', 'mit Wärmezähler', 'home', 'fw'],
};
let da = null; // null: keine Auswahl getroffen, dann ist alles sichtbar
let aus = new Set(); // gelöschte Standardauswertungen, zurückholbar
export const setzeAus = (l) => { aus = new Set(l || []); };
let offen = 0;
export const setzeOffen = (n) => { offen = n || 0; };
export const setzeThemen = (l) => { da = l ? new Set(l) : null; };
export const hat = (...k) => !da || k.some((x) => da.has(x));
export const heizt = () => Object.keys(HEIZ).filter((k) => da?.has(k));
export const gewaehlt = () => (da ? Object.keys(THEMEN).filter((k) => (k === 'heizung' ? heizt().length : da.has(k))) : null);
/** Eintrag im Menü zeigen? E: Stand der Einrichtung, damit schon Erfasstes nie verschwindet */
export function sichtbar(seite, E = {}) {
  const v = ['strom', 'gas', 'wasser', 'pkw'];
  if (aus.has(seite)) return false;
  if (v.includes(seite) || seite === 'klima' || seite === 'split') return hat(seite);
  if (seite === 'pv') return hat('pv');
  if (seite === 'heizung') return !da ? false : heizt().some((k) => k !== 'gas'); // nur Gas: dafür gibt es schon eine Seite
  if (seite === 'uebersicht') return !da || v.filter((x) => da.has(x)).length > 1;
  if (seite === 'kosten') return hat('kosten', 'mieter', 'betrieb') || E.buchungen > 0;
  if (seite === 'aenderungen') return E.zuhause || offen > 0;
  if (seite === 'topologie') return hat('strom', 'wasser', 'gas', 'pv');
  if (seite === 'quellen' || seite === 'preise') return hat(...v, 'pv', ...Object.keys(HEIZ));
  return true;
}
export const startseite = (E) => ['uebersicht', 'strom', 'pv', 'gas', 'heizung', 'wasser', 'pkw', 'klima', 'kosten', 'zaehlerwerte', 'berichte'].find((s) => sichtbar(s, E));
/** Karten zum An- und Abwählen; l ist ein Set und wird direkt geändert */
export function themenKarten(l, neu, karten = THEMEN) {
  const box = h('div', { class: 'aliste themen' });
  const mal = () => box.replaceChildren(...Object.entries(karten).map(([k, [t, u, ic, f]]) => h('button', { type: 'button', class: 'awahl', 'data-thema': k, 'aria-pressed': String(l.has(k)), onclick: () => { if (l.has(k)) l.delete(k); else l.add(k); mal(); neu?.(); box.querySelector(`[data-thema=${k}]`).focus(); } }, h('span', { class: 'mark', style: `background:var(--${f})` }, icon(ic)), h('span', { class: 'grow' }, h('b', {}, t), h('small', {}, u)), h('span', { class: `thaken ${l.has(k) ? 'an' : ''}` }, l.has(k) && icon('haken')))));
  mal(); return box;
}
/** Nachfragen zu Heizung und Solaranlage; d: { heiz: Set, akku: true, false oder null } */
export const nachfragen = (l, d) => [
  l.has('heizung') && h('div', { class: 'stack' }, h('h3', {}, 'Womit heizt du?'), h('p', { class: 'small soft' }, 'Mehreres geht auch, zum Beispiel Gas und ein Heizlüfter.'), themenKarten(d.heiz, null, HEIZ)),
  l.has('pv') && h('div', { class: 'stack' }, h('h3', {}, 'Hast du einen Speicher?'), h('div', { class: 'wahl eine' }, [[true, 'Ja', 'dann mit Wirkungsgrad und Vollzyklen'], [false, 'Nein', 'dann rechnet die App aus, ob sich einer lohnt']].map(([w, t, u]) => h('label', {}, h('input', { type: 'radio', name: 'akku', checked: d.akku === w, onchange: () => { d.akku = w; } }), h('span', {}, t, h('small', {}, u)))))),
];
export const vorgabeNachfragen = () => ({ heiz: new Set(heizt()), akku: da ? da.has('akku') : null });
/** Prüfen und speichern: Karten plus Nachfragen */
export async function speichereThemen(l, d) {
  if (!l.size) throw new Error('Wähl mindestens einen Punkt aus.');
  if (l.has('heizung') && !d.heiz.size) throw new Error('Wähl aus, womit du heizt.');
  if (l.has('pv') && d.akku === null) throw new Error('Sag noch, ob du einen Speicher hast.');
  const alle = [...[...l].filter((k) => k !== 'heizung'), ...(l.has('heizung') ? d.heiz : []), ...(l.has('pv') && d.akku ? ['akku'] : [])];
  await api('PUT', 'api/themen', { themen: alle }); setzeThemen(alle);
}
/** Ein Thema dazunehmen, sobald man es im Assistenten einrichtet. Sagt, ob sich etwas geändert hat. */
export async function mitThema(...k) {
  if (!da || k.every((x) => da.has(x))) return false;
  const alle = [...new Set([...da, ...k])]; await api('PUT', 'api/themen', { themen: alle }); setzeThemen(alle); return true;
}
/** Auswahl nachträglich ändern */
export function themenSheet(fertig) {
  const l = new Set(gewaehlt() || Object.keys(THEMEN)), d = vorgabeNachfragen(), mehr = h('div', { class: 'stack' }), mal = () => mehr.replaceChildren(...nachfragen(l, d).filter(Boolean));
  const s = sheet('Was willst du auswerten?', h('p', { class: 'soft' }, 'Abgewähltes wird nur ausgeblendet. Deine Daten bleiben erhalten.'), themenKarten(l, mal), mehr, btn('Speichern', tu(async () => { await speichereThemen(l, d); s.close(); toast('Gespeichert, das Menü ist angepasst'); await fertig(); }), { cls: 'main wide' })); mal();
}
export const vorlagePasst = (v) => !da || !v.themen?.length || hat(...v.themen);
