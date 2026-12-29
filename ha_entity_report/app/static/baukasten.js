// Bericht aus fertigen Kapiteln zusammenstellen: auswählen, ordnen, Aufbau für PDF und Excel, Vorschau
import { api, btn, fill, h, icon, iconBtn, toast, tu } from './teile.js';
import { rubrikwahl } from './entwurf.js';
import { passende } from './passend.js';
import { wertSheet } from './abrechnung.js';

const FARBE = ['Ohne', 'Blau', 'Orange', 'Türkis', 'Gelb', 'Rosa', 'Grün', 'Violett', 'Rot'];
/** Auswahl bleibt erhalten, wenn man zwischendurch eine andere Seite öffnet */
let W = null;

export async function baukastenSeite(main, { noch, gehe, rubriken, neuGeladen, passt, spanne, zeitname }) {
  const D = await api('GET', 'api/baukasten'); if (!noch()) return;
  W = W || { kapitel: [], pdf: 'kapitel', excel: 'kapitel', akzent: 1, name: '', rubrik: 'Eigene Berichte', zu: {} };
  const K = Object.fromEntries(D.kapitel.map((k) => [k.id, k])); W.kapitel = W.kapitel.filter((i) => K[i]); const auf = new Set(); let alle = false, uhr = 0, folge = 0, baum = null;
  const wahl = h('section', { class: 'panel stack' }), ordnung = h('section', { class: 'panel liste' }), form = h('section', { class: 'panel stack' }), blick = h('section', { class: 'panel stack' }), schluss = h('section', { class: 'panel stack' });
  const daten = () => ({ kapitel: W.kapitel, pdf: W.pdf, excel: W.excel, akzent: W.akzent, name: W.name || 'Mein Bericht', rubrik: W.rubrik, zu: W.zu });
  const neu = () => { male(); clearTimeout(uhr); uhr = setTimeout(vorschau, 500); };
  const kippe = (i) => { if (W.kapitel.includes(i)) W.kapitel = W.kapitel.filter((x) => x !== i); else W.kapitel.push(i); neu(); };
  const karte = (k) => h('button', { type: 'button', class: 'awahl', 'aria-pressed': String(W.kapitel.includes(k.id)), onclick: () => kippe(k.id) }, h('span', { class: 'grow' }, h('b', {}, k.name), h('small', {}, k.fehlt.length ? `Es fehlt: ${k.fehlt.join(', ')}` : k.was)), h('span', { class: `thaken ${W.kapitel.includes(k.id) ? 'an' : ''}` }, icon('haken')));
  const art = (l, k) => h('div', { class: 'layouts' }, l.map((x) => h('button', { type: 'button', class: 'layout', 'aria-pressed': String(W[k] === x.id), onclick: () => { W[k] = x.id; neu(); } }, h('i', { class: `bild ${k} ${x.id}`, 'aria-hidden': 'true' }, h('i'), h('i'), h('i')), h('b', {}, x.name), h('small', {}, x.was))));
  function male() {
    const l = D.kapitel.filter((k) => alle || W.kapitel.includes(k.id) || (passt(k) && !k.fehlt.length));
    fill(wahl, h('h2', {}, 'Was soll hinein?'), D.pakete.length > 0 && [h('p', { class: 'soft small' }, 'Fang mit einer fertigen Mischung an oder wähl die Kapitel einzeln.'), h('div', { class: 'row' }, D.pakete.map((p) => btn(p.name, () => { Object.assign(W, { kapitel: [...p.kapitel], pdf: p.pdf, excel: p.excel, akzent: p.akzent, name: p.name }); schluss.querySelector('input').value = p.name; neu(); toast(p.was); }, { cls: 'small' })))],
      [...new Set(l.map((k) => k.gruppe))].map((g) => { const x = l.filter((k) => k.gruppe === g), n = x.filter((k) => W.kapitel.includes(k.id)).length; return h('details', { class: 'kgruppe', open: auf.has(g), ontoggle: (e) => { if (e.target.open) auf.add(g); else auf.delete(g); } }, h('summary', {}, h('b', {}, g), h('small', { class: 'soft' }, n ? `${n} von ${x.length} gewählt` : String(x.length))), h('div', { class: 'aliste kapitel' }, x.map(karte))); }), l.length < D.kapitel.length && btn('Alle Kapitel anzeigen', () => { alle = true; male(); }, { cls: 'small' }));
    const da = W.kapitel.length > 0; for (const x of [ordnung, form, blick, schluss]) x.hidden = !da; if (!da) return;
    const schieb = (i, n) => { const [x] = W.kapitel.splice(i, 1); W.kapitel.splice(i + n, 0, x); neu(); };
    fill(ordnung, h('header', {}, h('h2', {}, 'Reihenfolge')), W.kapitel.map((i, n) => h('div', { class: 'step kfolge' }, h('span', { class: 'mark' }, String(n + 1)), h('b', { class: 'grow' }, K[i].name), iconBtn('hoch', `${K[i].name} nach oben`, () => schieb(n, -1), { disabled: !n }), iconBtn('runter', `${K[i].name} nach unten`, () => schieb(n, 1), { disabled: n === W.kapitel.length - 1 }), iconBtn('close', `${K[i].name} entfernen`, () => kippe(i)))));
    fill(form, h('h2', {}, 'Aufbau'), h('h3', {}, 'PDF'), art(D.pdf, 'pdf'), h('h3', {}, 'Excel'), art(D.excel, 'excel'), h('h3', {}, 'Farbe'), h('div', { class: 'row farbwahl', role: 'group', 'aria-label': 'Farbe' }, FARBE.map((n, i) => h('button', { type: 'button', class: `fpunkt f${i}`, title: n, 'aria-label': n, 'aria-pressed': String(W.akzent === i), onclick: () => { W.akzent = i; neu(); } }))));
  }
  async function vorschau() {
    if (!W.kapitel.length || !noch()) return; const n = ++folge, bild = h('div', { class: 'vschau' }, h('p', { class: 'liest' }, 'Vorschau wird erstellt')), offen = h('div', { class: 'stack' });
    fill(blick, h('h2', {}, `Vorschau ${zeitname}`), offen, bild);
    try {
      const r = await api('POST', 'api/baukasten', daten()); if (n !== folge) return;
      if (r.offen.length) {
        baum = baum || await api('GET', 'api/werte'); let geraten = false;
        for (const p of r.offen) if (!(p.id in W.zu)) { const x = (await passende(p.id.startsWith('platz:') ? p.id : '', p.name)).find((y) => y.sicher && (!p.einheit || y.einheit === p.einheit)); W.zu[p.id] = x?.id || ''; geraten = geraten || Boolean(x); }
        if (n !== folge) return; if (geraten) { toast('Passende Geräte eingesetzt, bitte prüfen'); return vorschau(); }
        fill(offen, h('p', { class: 'note' }, 'Für diese Werte fehlt noch ein Gerät. Du kannst sie auch offen lassen.'), r.offen.map((p) => btn(p.name, () => wertSheet(baum, p.name, (w) => { W.zu[p.id] = w.id; vorschau(); }, (w) => !p.einheit || w.einheit === p.einheit, { platz: p.id.startsWith('platz:') ? p.id : '', name: p.name }), { cls: 'small', ic: 'geraet' })));
      }
      const s = await api('POST', 'api/vorschau', { entwurf: r.entwurf, von: spanne[0], bis: spanne[1] }); if (n !== folge) return;
      fill(bild, s.seiten.slice(0, 6).map((x, i) => h('img', { src: `data:image/png;base64,${x}`, alt: `Seite ${i + 1}` })), s.anzahl > 6 && h('p', { class: 'soft small' }, `Insgesamt ${s.anzahl} Seiten.`));
    } catch (e) { if (n === folge) fill(bild, h('p', { class: 'note' }, e.message)); }
  }
  fill(schluss, h('h2', {}, 'Speichern'), h('label', { class: 'f' }, 'Name', h('input', { value: W.name, maxlength: 60, placeholder: 'Mein Bericht', oninput: (e) => { W.name = e.target.value; } })), rubrikwahl(W.rubrik, rubriken, (w) => { W.rubrik = w; }), h('p', { class: 'small soft' }, 'Der Bericht steht danach im Menü. Im Designer änderst du jede Einzelheit, auch getrennt für PDF und Excel.'),
    btn('Bericht anlegen', tu(async () => { W.name = schluss.querySelector('input').value; const r = await api('POST', 'api/baukasten', daten()), x = await api('POST', 'api/entwurf', { ...r.entwurf, eindeutig: true }); neuGeladen(x.entwuerfe, x.seiten); W = null; toast('Bericht angelegt'); gehe(`e:${x.entwurf.id}`); }), { cls: 'main wide' }));
  fill(main, wahl, ordnung, form, blick, schluss); male(); vorschau();
}
