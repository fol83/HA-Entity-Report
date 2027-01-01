// Berichtsautomatik: je Bericht festlegen, wann er entsteht und welchen Zeitraum er zeigt
import { LOCALE } from './sprache.js';
import { api, btn, fill, frage, h, icon, iconBtn, schalter, seg, sheet, tag, toast, tu } from './teile.js';

export const TAKT = [['tag', 'Täglich'], ['woche', 'Wöchentlich'], ['monat', 'Monatlich'], ['quartal', 'Quartal'], ['halbjahr', 'Halbjahr'], ['jahr', 'Jährlich']];
const WTAG = ['Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag', 'Samstag', 'Sonntag'];
const ZEIT = { gestern: 'Der Tag davor', vorwoche: 'Die letzte volle Woche', tage30: 'Die letzten 30 Tage', vormonat: 'Der letzte volle Monat', monat_bisher: 'Der laufende Monat', vorquartal: 'Das letzte volle Quartal', vorhalbjahr: 'Das letzte volle Halbjahr', monate12: 'Die letzten 12 Monate', vorjahr: 'Das letzte volle Jahr', jahr_bisher: 'Das laufende Jahr' };
const VORGABE = { tag: 'gestern', woche: 'vorwoche', monat: 'vormonat', quartal: 'vorquartal', halbjahr: 'vorhalbjahr', jahr: 'vorjahr' };
const neuer = () => ({ takt: 'monat', wochentag: 0, tag: 1, stunde: 6, minute: 0, zeitraum: 'vormonat', formate: ['pdf'], melden: true, detail: true, an: true, partei: '', bereiche: ['strom', 'gas', 'wasser', 'pkw'] });
const zwei = (n) => String(n).padStart(2, '0'), uhr = (p) => `${zwei(p.stunde)}:${zwei(p.minute)}`;
const wann = (s) => new Date(s).toLocaleString(LOCALE, { weekday: 'short', day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit' });
/** „Monatlich am 1. um 06:00 Uhr“ */
export const planText = (p) => (p.takt === 'tag' ? `Täglich um ${uhr(p)} Uhr` : p.takt === 'woche' ? `Jeden ${WTAG[p.wochentag]} um ${uhr(p)} Uhr` : `${{ monat: 'Jeden Monat', quartal: 'Jedes Quartal', halbjahr: 'Jedes Halbjahr', jahr: 'Jedes Jahr' }[p.takt]} am ${p.tag}. um ${uhr(p)} Uhr`);

/** Plan anlegen oder ändern. berichte: [[Kennung, Name]] zum Auswählen, wenn der Bericht noch nicht feststeht */
export function planSheet(alt, { name, berichte, parteien = [], bereiche = [], fertig }) {
  const p = { ...neuer(), ...(alt || {}) }; let selbst = Boolean(alt?.id), nr = 0; if (!p.bericht && berichte) p.bericht = berichte[0][0];
  const box = h('div', { class: 'stack' }), blick = h('div', { class: 'planblick' });
  const probe = async () => { const n = ++nr; try { const r = await api('POST', 'api/plaene/probe', p); if (n !== nr) return; fill(blick, icon('uhr'), h('div', {}, h('b', {}, wann(r.naechste)), h('small', {}, p.bericht === 'zaehler' ? `Zählerstände vom ${tag(r.bis)}` : `Inhalt: ${r.von === r.bis ? tag(r.von) : `${tag(r.von)} bis ${tag(r.bis)}`}`))); } catch (e) { fill(blick, h('p', { class: 'small soft' }, e.message)); } };
  const wahl = (l, w, set, t) => h('select', { 'aria-label': t, onchange: (e) => { set(e.target.value); mal(); } }, l.map(([k, n]) => h('option', { value: k, selected: String(k) === String(w) }, n)));
  const feld = (t, el, z) => h('label', { class: 'f' }, t, z && h('small', {}, z), el), haken = (l, k, t) => h('label', {}, h('input', { type: 'checkbox', checked: l.includes(k), onchange: (e) => { if (e.target.checked) l.push(k); else l.splice(l.indexOf(k), 1); probe(); } }), t);
  function mal() {
    p.formate = [...p.formate]; p.bereiche = [...(p.bereiche || [])];
    fill(box, berichte && feld('Bericht', wahl(berichte, p.bericht, (w) => { p.bericht = w; }, 'Bericht')), p.bericht === 'gesamt' && bereiche.length > 1 && h('div', { class: 'f' }, 'Bereiche', h('div', { class: 'wahl' }, bereiche.map(([k, t]) => haken(p.bereiche, k, t)))),
      h('div', { class: 'f' }, 'Wie oft?', h('div', { class: 'pchips', role: 'group', 'aria-label': 'Wie oft?' }, TAKT.map(([k, t]) => h('button', { type: 'button', 'aria-pressed': String(p.takt === k), onclick: () => { p.takt = k; if (!selbst || !ZEIT[p.zeitraum]) p.zeitraum = VORGABE[k]; mal(); } }, t)))),
      h('div', { class: p.takt === 'tag' ? '' : 'two' }, p.takt === 'woche' && feld('Wochentag', wahl(WTAG.map((t, i) => [i, t]), p.wochentag, (w) => { p.wochentag = Number(w); }, 'Wochentag')), !['tag', 'woche'].includes(p.takt) && feld(p.takt === 'monat' ? 'Am Tag' : p.takt === 'jahr' ? 'Tag im Januar' : 'Tag im ersten Monat', wahl(Array.from({ length: 28 }, (_, i) => [i + 1, `${i + 1}.`]), p.tag, (w) => { p.tag = Number(w); }, 'Tag')),
        feld('Uhrzeit', h('input', { type: 'time', value: uhr(p), onchange: (e) => { const [s, m] = (e.target.value || '06:00').split(':').map(Number); p.stunde = s; p.minute = m; probe(); } }))),
      p.bericht !== 'zaehler' && feld('Welcher Zeitraum?', wahl(Object.entries(ZEIT), p.zeitraum, (w) => { p.zeitraum = w; selbst = true; }, 'Zeitraum')),
      parteien.length > 0 && p.bericht && /^[0-9a-f]{8}$/.test(p.bericht) && feld('Wohnung', wahl([['', 'Wie im Bericht eingestellt'], ...(parteien.length > 1 ? [['alle', `Alle ${parteien.length}, je eine Datei`]] : []), ...parteien.map((x) => [x.id, x.name])], p.partei, (w) => { p.partei = w; }, 'Wohnung')),
      h('div', { class: 'f' }, 'Format', h('div', { class: 'wahl' }, haken(p.formate, 'pdf', 'PDF'), haken(p.formate, 'xlsx', 'Excel'))), /^(gesamt|std-(strom|gas|wasser))$/.test(p.bericht) && schalter('Ausführlich mit Detailseiten', 'Erklärt Änderungen und vergleicht Jahre, Abschläge und Wochentage', p.detail, (w) => { p.detail = w; }), schalter('In Home Assistant melden', 'Mitteilung, sobald der Bericht fertig ist', p.melden, (w) => { p.melden = w; }), h('h3', {}, 'Nächster Bericht'), blick); probe();
  }
  mal();
  const d = sheet(name ? `Automatisch: ${name}` : p.id ? 'Automatik ändern' : 'Neue Automatik', box, btn('Speichern', tu(async () => { await api('POST', 'api/plaene', p); d.close(); toast('Gespeichert, die App erstellt den Bericht ab jetzt von selbst'); await fertig?.(); }), { cls: 'main wide' }),
    p.id && btn('Automatik löschen', tu(async () => { d.close(); await api('DELETE', `api/plaene/${p.id}`); toast('Automatik gelöscht, die Berichte im Archiv bleiben'); await fertig?.(); }), { cls: 'danger' }));
}
/** Uhr-Knopf an einem Bericht: vorhandenen Plan ändern oder einen anlegen */
export async function planFuer(bericht, name, mehr) {
  const l = (await api('GET', 'api/plaene')).plaene.filter((p) => p.bericht === bericht);
  if (!l.length) return planSheet({ bericht }, { name, ...mehr });
  if (l.length === 1) return planSheet(l[0], { name, ...mehr });
  const d = sheet(`Automatisch: ${name}`, h('div', { class: 'aliste' }, l.map((p) => h('button', { type: 'button', class: 'awahl', onclick: () => { d.close(); planSheet(p, { name, ...mehr }); } }, h('span', { class: 'mark' }, icon('uhr')), h('span', { class: 'grow' }, h('b', {}, planText(p)), h('small', {}, ZEIT[p.zeitraum]))))), btn('Weitere Automatik', () => { d.close(); planSheet({ bericht }, { name, ...mehr }); }, { ic: 'plus' }));
  return undefined;
}
/** Seite „Berichtsautomatik“ */
export async function automatikSeite(main, { noch, bericht, berichte, parteien, bereiche, fertig, gehe }) {
  const D = await api('GET', 'api/plaene'); if (!noch()) return;
  const neu = () => automatikSeite(main, { noch, bericht, berichte, parteien, bereiche, fertig, gehe }), l = [...D.plaene].sort((a, b) => b.an - a.an || a.naechste.localeCompare(b.naechste)), mehr = { parteien, bereiche, fertig: neu };
  const anlegen = () => planSheet(null, { ...mehr, berichte });
  const karte = (p) => { const b = bericht(p.bericht);
    return h('section', { class: `panel plan ${p.an ? '' : 'ruht'}` }, h('div', { class: 'row', style: 'flex-wrap:nowrap' }, h('span', { class: 'mark', style: `background:var(--${b.farbe})` }, icon(b.ic)), h('button', { type: 'button', class: 'grow blank', onclick: () => planSheet(p, { ...mehr, name: b.name }) }, h('b', {}, b.name), h('small', {}, planText(p))), h('label', { class: 'switch nurs' }, h('input', { type: 'checkbox', checked: p.an, 'aria-label': `${b.name} automatisch erstellen`, onchange: tu(async (e) => { await api('POST', 'api/plaene', { ...p, an: e.target.checked }); neu(); }) }))),
      h('dl', { class: 'pdaten' }, h('dt', {}, 'Zeitraum'), h('dd', {}, p.bericht === 'zaehler' ? 'Zählerstände am Vortag' : ZEIT[p.zeitraum]), h('dt', {}, 'Format'), h('dd', {}, p.formate.map((f) => (f === 'pdf' ? 'PDF' : 'Excel')).join(', ')), h('dt', {}, 'Nächster'), h('dd', {}, p.an ? wann(p.naechste) : 'ausgeschaltet'), p.stand && [h('dt', {}, 'Zuletzt'), h('dd', { class: p.stand.ok ? '' : 'warn' }, p.stand.ok ? wann(p.stand.am) : `${wann(p.stand.am)}: ${p.stand.text}`)]),
      h('div', { class: 'row' }, btn('Ändern', () => planSheet(p, { ...mehr, name: b.name }), { cls: 'small', ic: 'edit' }), btn('Jetzt erstellen', tu(async () => { fertig((await api('POST', `api/plaene/${p.id}/jetzt`, {})).dateien); }), { cls: 'small', ic: 'bericht' }), h('span', { class: 'grow' }), iconBtn('trash', 'Automatik löschen', tu(async () => { if (!await frage('Automatik löschen?', 'Der Bericht selbst und schon erstellte Dateien bleiben erhalten.', 'Löschen')) return; await api('DELETE', `api/plaene/${p.id}`); neu(); })))); };
  fill(main, l.length ? [h('div', { class: 'row pkopf' }, h('p', { class: 'soft grow' }, 'Diese Berichte erstellt die App von selbst. Du findest sie danach im Berichtsarchiv.'), btn('Neue Automatik', anlegen, { cls: 'main', ic: 'plus' })), h('div', { class: 'plaene' }, l.map(karte))]
    : h('section', { class: 'panel empty' }, h('h2', {}, 'Berichte, die von selbst kommen'), h('p', { class: 'soft', style: 'max-width:48ch' }, 'Zum Beispiel jeden Monat die Stromkosten als PDF oder jedes Jahr die Nebenkosten für jede Wohnung. Du legst fest, wann und für welchen Zeitraum.'), btn('Erste Automatik anlegen', anlegen, { cls: 'main', ic: 'plus' })),
  l.length > 0 && h('p', { class: 'small soft' }, `Alle Berichte liegen im Ordner ${D.ordner}.`), l.length > 0 && btn('Zum Berichtsarchiv', () => gehe('archiv'), { cls: 'small', ic: 'archiv' }));
}
