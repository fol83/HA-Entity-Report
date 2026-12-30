// Berichtsarchiv: alle fertigen Dateien mit Vorschau
import { LOCALE } from './sprache.js';
import { api, btn, fill, frage, h, icon, iconBtn, seg, sheet, toast, tu } from './teile.js';
import { roh } from './suche.js';

const pfad = (n) => `api/berichte/${encodeURIComponent(n)}`, istPdf = (n) => n.endsWith('.pdf');
const tagText = (s) => new Date(s * 1000).toLocaleDateString(LOCALE, { day: 'numeric', month: 'short', year: 'numeric' });
/** Vorschaubild oder Zeichen vor einem Bericht. am: Zeitstempel, damit eine neue Fassung ein neues Bild bekommt */
export const bildchen = (n, am = 0) => (istPdf(n) ? h('span', { class: 'abild' }, h('img', { src: `${pfad(n)}/seite/0?klein=1&t=${Math.round(am)}`, alt: '', loading: 'lazy', onerror: (e) => e.target.replaceWith(icon('bericht')) })) : h('span', { class: 'abild xls' }, icon('tabelle')));
export async function teile(n) {
  const b = await (await fetch(pfad(n))).blob(), f = new File([b], n, { type: b.type }); if (!navigator.canShare?.({ files: [f] })) throw new Error('Teilen geht auf diesem Gerät nicht. Lade die Datei herunter.');
  try { await navigator.share({ files: [f] }); } catch (e) { if (e.name !== 'AbortError') throw e; }
}
/** Inhalt einer Datei: PDF-Seiten als Bilder, Excel-Blätter als Tabellen */
export function vorschau(x) {
  const box = h('div', { class: 'avor' }, h('p', { class: 'liest' }, 'Vorschau wird geladen'));
  api('GET', `${pfad(x.name)}/vorschau`).then((V) => {
    if (V.art === 'pdf') return fill(box, Array.from({ length: V.seiten }, (_, i) => h('img', { class: 'aseite', src: `${pfad(x.name)}/seite/${i}?t=${Math.round(x.am || 0)}`, alt: `Seite ${i + 1} von ${V.seiten}`, loading: i ? 'lazy' : 'eager' })));
    let b = 0; const mal = () => { const s = V.blaetter[b]; fill(box, V.blaetter.length > 1 && h('div', { class: 'seg ablaetter', role: 'group', 'aria-label': 'Blätter' }, V.blaetter.map((y, i) => h('button', { type: 'button', 'aria-pressed': String(i === b), onclick: () => { b = i; mal(); } }, roh(y.name)))),
      h('div', { class: 'tab axls' }, h('table', {}, h('tbody', {}, s.zeilen.map((z) => h('tr', {}, z.filter(Boolean).length === 1 && z[0] ? h('td', { colspan: String(z.length), class: z[0].f ? 'fett' : '' }, roh(z[0].t)) : z.map((c) => h('td', { class: `${c?.r ? 'r' : ''} ${c?.f ? 'fett' : ''}` }, c && roh(c.t)))))))), !s.zeilen.length && !s.bilder && h('p', { class: 'soft' }, 'Dieses Blatt ist leer.'), s.mehr > 0 && h('p', { class: 'small soft' }, `${s.mehr} weitere Zeilen stehen in der Datei.`), s.bilder && h('p', { class: 'small soft' }, 'Diagramme siehst du nach dem Öffnen in Excel.')); }; return mal();
  }).catch((e) => fill(box, h('p', { class: 'soft' }, e.message)));
  return box;
}
let art = 'alle', q = '';
export async function archivSeite(main, { noch, welcher, bername, gehe }) {
  let L = await api('GET', 'api/berichte'); if (!noch()) return;
  if (!L.length) { fill(main, h('section', { class: 'panel empty' }, h('h2', {}, 'Dein Archiv ist noch leer'), h('p', { class: 'soft', style: 'max-width:46ch' }, 'Jeder erstellte Bericht landet hier, mit Vorschau zum Durchblättern.'), btn('Ersten Bericht erstellen', () => gehe('berichte'), { cls: 'main', ic: 'plus' }))); return; }
  const breit = matchMedia('(min-width:1100px)'), liste = h('div', { class: 'stack aliste2' }), rechts = h('section', { class: 'panel arechts' }), an = new Set(); let wahl = false, offen = L.find((x) => x.name === welcher) || (breit.matches ? L[0] : null);
  const loesche = async (l) => { if (!l.length || !await frage(l.length > 1 ? `${l.length} Dateien löschen?` : 'Datei löschen?', l.length > 1 ? 'Die ausgewählten Dateien werden endgültig gelöscht. Du kannst sie jederzeit neu erstellen.' : `${bername(l[0].name)} wird endgültig gelöscht. Du kannst den Bericht jederzeit neu erstellen.`, 'Löschen')) return false; for (const x of l) await api('DELETE', pfad(x.name)); L = L.filter((x) => !l.includes(x)); if (l.includes(offen)) offen = breit.matches ? sichtbar()[0] : null; toast(l.length > 1 ? `${l.length} Dateien gelöscht` : 'Datei gelöscht'); wahl = false; an.clear(); if (!L.length) await archivSeite(main, { noch, bername, gehe }); else { male(); zeig(); } return true; };
  const sichtbar = () => L.filter((x) => (art === 'alle' || istPdf(x.name) === (art === 'pdf')) && q.toLowerCase().split(/\s+/).every((w) => `${bername(x.name)} ${x.name}`.toLowerCase().includes(w)));
  const knoepfe = (x, zu) => h('div', { class: 'row aknopf' }, h('a', { class: 'btn small main', href: `${pfad(x.name)}?dl=1`, download: x.name }, icon('download'), h('span', {}, 'Herunterladen')), navigator.canShare && btn('Teilen', tu(() => teile(x.name)), { cls: 'small', ic: 'share' }), istPdf(x.name) && h('a', { class: 'btn small', href: pfad(x.name), target: '_blank', rel: 'noopener' }, icon('bericht'), h('span', {}, 'Im Vollbild')), iconBtn('trash', 'Löschen', tu(async () => { if (await loesche([x])) zu?.(); })));
  function zeig() { if (!offen) return fill(rechts, h('p', { class: 'soft' }, 'Wähl links einen Bericht aus.')); return fill(rechts, h('header', {}, h('div', { class: 'grow' }, h('h2', {}, bername(offen.name)), h('p', { class: 'small soft' }, `${istPdf(offen.name) ? 'PDF' : 'Excel'}, erstellt am ${tagText(offen.am)}, ${Math.max(1, Math.round(offen.bytes / 1024))} KB`)), knoepfe(offen)), vorschau(offen)); }
  const oeffne = (x) => { offen = x; if (breit.matches) { male(); zeig(); return; } const d = sheet(bername(x.name), knoepfe(x, () => d.close()), vorschau(x)); d.classList.add('abreit'); };
  function male() {
    const l = sichtbar(), gr = new Map(); for (const x of l) { const k = new Date(x.am * 1000).toLocaleDateString(LOCALE, { month: 'long', year: 'numeric' }); gr.set(k, [...(gr.get(k) || []), x]); }
    fill(liste, h('div', { class: 'row aleiste' }, seg([['alle', 'Alle'], ['pdf', 'PDF'], ['xlsx', 'Excel']], art, (k) => { art = k; male(); }, 'Format'), L.length > 1 && btn(wahl ? 'Abbrechen' : 'Auswählen', () => { wahl = !wahl; an.clear(); male(); }, { cls: 'small' })),
      wahl && h('div', { class: 'two' }, btn(an.size === l.length ? 'Keine auswählen' : 'Alle auswählen', () => { if (an.size === l.length) an.clear(); else l.forEach((x) => an.add(x)); male(); }), btn(an.size ? `${an.size} löschen` : 'Löschen', tu(() => loesche([...an])), { cls: 'danger', ic: 'trash', disabled: !an.size })),
      !l.length && h('p', { class: 'soft' }, 'Nichts gefunden.'),
      [...gr].map(([m, x]) => h('section', { class: 'panel liste agruppe' }, h('h3', {}, roh(m)), x.map((y) => { const kern = [bildchen(y.name, y.am), h('span', { class: 'grow' }, h('b', {}, bername(y.name)), h('small', {}, `${istPdf(y.name) ? 'PDF' : 'Excel'}, ${tagText(y.am)}`))]; return wahl ? h('label', { class: 'step mwahl' }, h('input', { type: 'checkbox', checked: an.has(y), onchange: (e) => { if (e.target.checked) an.add(y); else an.delete(y); male(); } }), kern) : h('button', { type: 'button', class: 'step adatei', 'aria-current': offen === y && breit.matches ? 'true' : null, onclick: () => oeffne(y) }, kern, icon('next')); }))));
  }
  fill(main, h('div', { class: 'araster' }, h('div', { class: 'stack' }, h('div', { class: 'esuche' }, icon('suche'), h('input', { type: 'search', placeholder: 'Bericht suchen', 'aria-label': 'Bericht suchen', value: q, oninput: (e) => { q = e.target.value; male(); } })), liste), rechts)); male(); zeig(); if (offen && !breit.matches) oeffne(offen);
}
