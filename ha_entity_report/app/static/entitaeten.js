// Entitäten: alles, was Home Assistant kennt, suchen, filtern, ansehen und als Liste ausgeben
import { LOCALE } from './sprache.js';
import { api, btn, de, fill, h, icon, iconBtn, seg, sheet, toast, tu } from './teile.js';
import { diagramm } from './diagramm.js';
import { roh } from './suche.js';
import { einfuegen, mitWert, zielleiste, ziehe } from './ablegen.js';

const PROBLEM = { weg: ['Nicht erreichbar', (x) => x.weg], waise: ['Verwaist', (x) => x.waise], ort: ['Ohne Bereich', (x) => x.ortlos], label: ['Ohne Label', (x) => !x.labels.length && !x.neben && !x.waise], leer: ['Batterie schwach', (x) => x.leer], wert: ['Für Berichte nutzbar', (x) => x.wert] };
const LEER = { q: '', bereich: '', label: '', integration: '', art: '', problem: '' };
const BERICHTE = [['ent_inventur', 'Inventur', 'Geräte und Entitäten je Bereich'], ['ent_ordnung', 'Ordnung', 'Was noch keinen Bereich oder kein Label hat'], ['ent_ausfall', 'Nicht erreichbar', 'Was ausgefallen ist und seit wann'], ['ent_batterie', 'Batterien', 'Stand und wie lange sie noch reichen'], ['ent_laufzeit', 'Laufzeiten', 'Wie lange Licht und Geräte an waren']];
/** Filter bleiben erhalten, wenn man zwischendurch eine andere Seite öffnet */
let F = { ...LEER, problem: 'wert' };
const ZUST = { on: 'an', off: 'aus', open: 'offen', closed: 'geschlossen', home: 'zu Hause', not_home: 'unterwegs', unavailable: 'nicht erreichbar', unknown: 'unbekannt', idle: 'bereit', playing: 'spielt', paused: 'angehalten', heat: 'heizt', locked: 'verriegelt', unlocked: 'entriegelt' };
const stand = (x) => (ZUST[x.zustand] ? ZUST[x.zustand] : roh(`${/^-?\d+(\.\d+)?$/.test(x.zustand) ? Number(x.zustand).toLocaleString(LOCALE, { maximumFractionDigits: 2 }) : x.zustand.slice(0, 40)} ${x.einheit}`.trim()));
const zeitpunkt = (t) => new Date(t * 1000).toLocaleString(LOCALE, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });

export async function entitaetenSeite(main, { noch, fertig, gehe, neuGeladen, startFilter, berichte, ordne, loesche, symbole }) {
  const D = await api('GET', 'api/entitaeten'); if (!noch()) return;
  if (PROBLEM[startFilter]) F = { ...LEER, problem: startFilter };
  if (startFilter?.startsWith('q=')) F = { ...LEER, q: startFilter.slice(2) };
  let zeigen = 60; const ziel = { alle: () => D.liste, berichte, neuGeladen, ordne, gehe, loesche, symbole };
  const zahlen = h('div', { class: 'facts eproblem' }), liste = h('section', { class: 'panel liste' }), filter = h('div', { class: 'efilter' });
  let worte = [], zuletzt = null;
  for (const x of D.liste) x.such = `${x.name} ${x.id} ${x.geraet} ${x.bereich}`.toLowerCase();
  const passt = (x, ohne) => (F.q === zuletzt || (zuletzt = F.q, worte = F.q.toLowerCase().split(/\s+/)), !F.q || worte.every((w) => x.such.includes(w))) && ['bereich', 'integration', 'art'].every((k) => k === ohne || !F[k] || x[k] === F[k]) && (ohne === 'label' || !F.label || x.labels.includes(F.label)) && (ohne === 'problem' || !F.problem || PROBLEM[F.problem][1](x));
  const auswahl = (k, name, alle, eigen) => {
    const n = {}; for (const x of D.liste) if (passt(x, k)) for (const w of k === 'label' ? x.labels : [x[k]]) if (w) n[w] = (n[w] || 0) + 1;
    if (F[k] && !n[F[k]]) n[F[k]] = 0;
    return h('label', { class: 'f' }, name, h('select', { onchange: (e) => { F[k] = e.target.value; mal(); } }, h('option', { value: '' }, alle), Object.keys(n).sort((a, b) => a.localeCompare(b)).map((w) => { const o = h('option', { value: w, selected: F[k] === w }); if (eigen) o.append(`${h('i', {}, w).textContent} (${n[w]})`); else o.append(roh(`${w} (${n[w]})`)); return o; })));
  };
  function mal() {
    zeigen = 60;
    fill(zahlen, Object.entries(PROBLEM).map(([k, [t]]) => h('button', { type: 'button', class: 'fact', 'aria-pressed': String(F.problem === k), onclick: () => { F.problem = F.problem === k ? '' : k; mal(); } }, t, h('b', {}, de(D.liste.filter((x) => passt(x, 'problem') && PROBLEM[k][1](x)).length, 0)))));
    fill(filter, auswahl('bereich', 'Bereich', 'Alle'), D.labels.length > 0 && auswahl('label', 'Label', 'Alle'), auswahl('art', 'Art', 'Alle', true), auswahl('integration', 'Integration', 'Alle'));
    reihen();
  }
  function reihen() {
    const l = D.liste.filter((x) => passt(x)), offen = Object.values(F).some(Boolean);
    fill(liste, F.problem === 'waise' && h('p', { class: 'note' }, 'Verwaiste Entitäten liefert ihre Integration nicht mehr. Du kannst sie in Home Assistant löschen, wenn das Gerät weg ist.'), h('header', {}, h('h2', {}, `${de(l.length, 0)} Entitäten`), h('div', { class: 'row' }, offen && btn('Filter löschen', () => { F = { ...LEER }; suche.value = ''; mal(); }, { cls: 'small' }), l.length > 0 && btn('Liste ausgeben', () => ausgeben(l), { cls: 'small', ic: 'download' }))),
      l.slice(0, zeigen).map((x) => h('div', { class: 'step ezeile ziehbar', onpointerdown: (e) => ziehe(e, x, ziel) }, h('span', { class: 'griff', 'aria-hidden': 'true' }, icon('griff')),
        h('button', { type: 'button', class: 'grow blank ename', onclick: tu(() => zeig(x)) }, h('span', { class: 'grow' }, h('b', {}, roh(x.name)), h('small', {}, x.bereich ? roh(x.bereich) : x.ortlos ? 'Ohne Bereich' : x.art, roh(x.geraet && x.geraet !== x.name ? `, ${x.geraet}` : ''))), h('span', { class: `wert ${x.weg || x.waise || x.leer ? 'schlecht' : ''}` }, stand(x))), iconBtn('plus', 'Einfügen', tu(() => mitWert(x, ziel, (y) => einfuegen(y, ziel)))))),
      !l.length && h('p', { class: 'soft' }, 'Dazu passt keine Entität. Nimm einen Filter weg.'), l.length > zeigen && btn(`Weitere ${de(Math.min(100, l.length - zeigen), 0)} zeigen`, () => { zeigen += 100; reihen(); }, { cls: 'small' }));
  }
  function ausgeben(l) {
    const fo = new Set(['xlsx']), t = h('input', { maxlength: 80, placeholder: 'Entitäten in Home Assistant' });
    const d = sheet('Liste ausgeben', h('p', { class: 'soft' }, `${de(l.length, 0)} Entitäten mit Bereich, Gerät, Labels, Integration und Zustand.`), h('label', { class: 'f' }, 'Überschrift', h('small', {}, 'freiwillig'), t), h('div', { class: 'wahl' }, [['xlsx', 'Excel', 'zum Filtern und Weiterarbeiten'], ['pdf', 'PDF', 'zum Ausdrucken']].map(([k, n, z]) => h('label', {}, h('input', { type: 'checkbox', checked: fo.has(k), onchange: (e) => (e.target.checked ? fo.add(k) : fo.delete(k)) }), h('span', {}, n, h('small', {}, z))))),
      btn('Liste erstellen', tu(async () => { if (!fo.size) throw new Error('Wähle PDF, Excel oder beides.'); const r = await api('POST', 'api/entitaeten/liste', { ids: l.map((x) => x.id), titel: t.value, formate: [...fo] }); d.close(); fertig(r.dateien); }), { cls: 'main wide', ic: 'download' }));
  }
  const zeile = (t, w) => h('div', { class: 'row', style: 'justify-content:space-between;flex-wrap:nowrap;gap:16px' }, h('span', { class: 'soft' }, t), h('span', { style: 'text-align:right;overflow-wrap:anywhere' }, w));
  async function zeig(x) {
    const bild = h('div', { class: 'stack' }), kopf = h('div', {}); let tage = '30';
    const lade = async () => {
      fill(kopf, seg([['7', 'Woche'], ['30', 'Monat'], ['365', 'Jahr']], tage, (k) => { tage = k; lade(); }, 'Zeitraum')); fill(bild, h('p', { class: 'soft' }, 'Wird geladen …'));
      const E = await api('GET', `api/entitaeten/${encodeURIComponent(x.id)}?tage=${tage}`);
      if (E.form === 'zahl') {
        const jahr = E.keys.length > 62, k = jahr ? [...new Set(E.keys.map((d) => d.slice(0, 7)))] : E.keys, w = !jahr ? E.werte : k.map((m) => { const l = E.werte.filter((v, i) => v !== null && E.keys[i].startsWith(m)); return l.length ? l.reduce((a, b) => a + b, 0) / (E.summe ? 1 : l.length) : null; }), wert = (v) => (v === null ? '–' : roh(`${de(v, Math.abs(v) < 100 ? 1 : 0)} ${E.einheit}`));
        fill(bild, !w.some((v) => v !== null) ? h('p', { class: 'soft' }, 'Für diesen Zeitraum gibt es keine Messwerte.') : [diagramm({ keys: k, reihen: [{ name: E.name, farbe: 'r1', werte: w }], einheit: E.einheit, d: 1, art: E.summe ? 'saeulen' : 'linie', name: E.name, hoch: 200 }), E.summe && zeile('Im Zeitraum', wert(E.gesamt)), zeile(E.summe ? 'Schnitt je Tag' : 'Im Mittel', wert(E.mittel)), !E.summe && zeile('Kleinster und größter Wert', roh(`${de(E.min, 1)} bis ${de(E.max, 1)} ${E.einheit}`))],
          btn('Bericht daraus machen', tu(async () => { const b = (typ, titel, hoehe, m = {}) => ({ typ, titel, breite: 12, hoehe, werte: [{ id: x.id, farbe: 1 }], ...m }), r = await api('POST', 'api/entwurf', { name: x.name.slice(0, 60), rubrik: 'Eigene Berichte', eindeutig: true, bausteine: [b('kennzahl', '', 1, { vergleich: true }), b(E.summe ? 'saeulen' : 'linie', 'Verlauf', 2, { vergleich: true }), b('tabelle', 'Alle Werte', 2)] }); neuGeladen(r.entwuerfe, r.seiten); toast('Bericht angelegt'); d.close(); gehe(`e:${r.entwurf.id}`); }), { cls: 'main', ic: 'bericht' }), x.wert && btn('Einfügen oder zuordnen', tu(async () => { d.close(); await einfuegen(x, ziel); }), { ic: 'plus' }));
      } else {
        fill(kopf);
        fill(bild, !E.dauer.length ? h('p', { class: 'soft' }, 'Home Assistant zeichnet für diese Entität keinen Verlauf auf.') : [h('h3', {}, 'So lange war welcher Zustand'), E.dauer.map((y) => h('div', { class: 'ebalken' }, h('span', {}, ZUST[y.s] || roh(y.s)), h('i', { style: `--b:${Math.max(1, y.teil)}%` }), h('small', {}, y.text))), h('p', { class: 'small soft' }, `${de(E.wechsel, 0)} Wechsel in ${de(E.tage, 1)} Tagen.`), h('h3', {}, 'Zuletzt'), E.letzte.slice(0, 8).map((y) => zeile(roh(zeitpunkt(y.t)), h('span', {}, ZUST[y.s] || roh(y.s), ' (', y.text, ')')))]);
      }
    };
    const d = sheet('Entität', h('h3', {}, roh(x.name)), kopf, bild, h('div', { class: 'stack edaten' }, zeile('Zustand', stand(x)), zeile('Entität', h('code', {}, roh(x.id))), zeile('Bereich', x.bereich ? roh(x.bereich) : 'Ohne Bereich'), x.geraet && zeile('Gerät', roh(x.geraet)), zeile('Labels', x.labels.length ? roh(x.labels.join(', ')) : 'Keine'), x.integration && zeile('Integration', roh(x.integration)), x.seit && zeile('Unverändert seit', roh(zeitpunkt(x.seit)))));
    try { await lade(); } catch (e) { fill(bild, h('p', { class: 'note' }, e.message)); }
  }
  const suche = h('input', { type: 'search', value: F.q, placeholder: 'Name, Gerät oder Entität suchen', 'aria-label': 'Entitäten durchsuchen' }); let uhr;
  suche.addEventListener('input', () => { clearTimeout(uhr); uhr = setTimeout(() => { F.q = suche.value.trim(); mal(); }, 200); });
  const bericht = (k, n) => tu(async () => { const v = await api('POST', `api/vorlagen/fertig-${k}/fuellen`, { zu: {} }), r = await api('POST', 'api/entwurf', { name: n, rubrik: 'Eigene Berichte', ...v, eindeutig: true }); neuGeladen(r.entwuerfe, r.seiten); toast('Der Bericht steht jetzt im Menü unter „Eigene Berichte“'); gehe(`e:${r.entwurf.id}`); });
  fill(main, h('div', { class: 'entraster' }, zielleiste(ziel), h('div', { class: 'stack' }, zahlen, h('section', { class: 'panel stack' }, suche, filter), liste, h('section', { class: 'panel stack' }, h('h2', {}, 'Fertige Berichte dazu'), h('p', { class: 'small soft' }, 'Ein Tipp legt den Bericht an. Mehrere zusammen gibt es unter „Zusammenstellen“.'), h('div', { class: 'aliste' }, BERICHTE.map(([k, n, z]) => h('button', { type: 'button', class: 'awahl', onclick: bericht(k, n) }, h('span', { class: 'mark' }, icon('bericht')), h('span', { class: 'grow' }, h('b', {}, n), h('small', {}, z)))))))));
  mal();
}
