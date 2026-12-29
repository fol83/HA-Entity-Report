import { api, fill, h, icon, iconBtn, sheet, toast } from './teile.js';
import { zeig } from './entwurf.js';

/* ---------- Messgeräte per Ziehen zuordnen ---------- */
/** plaetze: [[Überschrift, [[Schlüssel, Name, Art, Hinweis]]]]; q wird direkt geändert */
import { artPasst, zeigePlatz } from './anlagen.js';
import { passendBox } from './passend.js';
export function zuordnen(main, { plaetze, q, arten, geaendert, heute }) {
  const EINHEIT = { energie: 'kWh', volumen: 'm³', strecke: 'km', temperatur: '°C', menge: 'Liter oder kg' }; let baum = null, such = '', aktiv = null; const auf = new Set(), stand = {};
  const info = (i) => { for (const g of baum || []) for (const d of g.geraete) for (const w of d.werte) if (w.id === i) return { ...w, geraet: d.name.trim(), bereich: g.name }; return null; }, passt = (a, i) => artPasst(a, arten[i]);
  const box = h('div', { class: 'stack', style: 'gap:16px' }), liste = h('div', { class: 'ebaum' }), alle = plaetze.flatMap(([, l]) => l);
  const setz = (k, i) => { q[k] = i; aktiv = null; geaendert(); male(); malBaum(); messe(); };
  /** Verbrauch der letzten 30 Tage: so sieht man sofort, ob es der richtige Sensor ist */
  async function messe() { const l = [...new Set(Object.values(q).filter((i) => i && !(i in stand)))]; if (!l.length) return; const von = new Date(`${heute}T12:00`); von.setDate(von.getDate() - 30); try { const r = await api('POST', 'api/entwurfsdaten', { werte: l.map((id) => ({ id })), von: von.toISOString().slice(0, 10), bis: heute }); for (const i of l) stand[i] = r.werte[i]; male(); } catch { /* nur Zusatzangabe */ } }
  function platz([k, name, a, z]) {
    const x = q[k] && info(q[k]), st = stand[q[k]], doppelt = q[k] && alle.some(([o]) => o !== k && q[o] === q[k]);
    const el = h('div', { class: `eplatz ${aktiv === k ? 'aktiv' : ''} ${q[k] ? '' : 'leer'}`, 'data-platz': k },
      h('button', { type: 'button', class: 'grow', onclick: () => (matchMedia('(min-width:1000px)').matches ? (aktiv = aktiv === k ? null : k, male(), malBaum()) : waehle([k, name, a, z])) }, h('small', {}, name), h('b', {}, q[k] ? (x ? `${x.geraet === 'Ohne Gerät' ? '' : x.geraet} ${x.name}`.replace(/\s+/g, ' ').trim() : q[k]) : matchMedia('(min-width:1000px)').matches ? 'Wert hierher ziehen' : 'Antippen zum Auswählen'), h('small', {}, !q[k] ? z || `braucht ${EINHEIT[a]}` : !st ? q[k] : st.fehlt ? 'Keine Langzeitstatistik gefunden' : `${zeig(st.art === 'summe' ? st.summe : st.mittel, st.einheit)} ${st.art === 'summe' ? 'in 30 Tagen' : 'im Mittel der letzten 30 Tage'}`), doppelt && h('small', { class: 'warn' }, 'Dieser Wert ist zweimal zugeordnet')), q[k] && iconBtn('close', `${name} entfernen`, () => setz(k, '')));
    return el;
  }
  const male = () => fill(box, plaetze.map(([t, l]) => h('section', { class: 'panel' }, h('h2', {}, t), h('div', { class: 'eplaetze' }, l.filter(([k]) => zeigePlatz(k, q)).map(platz)))));
  const treffer = (a) => { const w = such.trim().toLowerCase().split(/\s+/).filter(Boolean); return (baum || []).filter((g) => g.name !== 'Auswertung').map((g) => ({ ...g, geraete: g.geraete.map((d) => ({ ...d, werte: d.werte.filter((x) => (a ? passt(a, x.id) : arten[x.id]) && w.every((y) => `${g.name} ${d.name} ${x.name} ${x.id}`.toLowerCase().includes(y))) })).filter((d) => d.werte.length) })).filter((g) => g.geraete.length); };
  function zeichneBaum(ziel, a, nimm, ziehbar, p = null) {
    const g = treffer(a), offen = such.trim() !== '' || g.length < 4;
    fill(ziel, baum && p && !such.trim() && passendBox({ platz: p[0], name: p[1] }, (x) => passt(a, x.id), nimm), !baum ? h('p', { class: 'liest' }, 'Geräte werden geladen') : g.map((b) => { const o = offen || auf.has(b.name), kinder = h('div', { class: 'ekinder', hidden: !o }, o && b.geraete.map((d) => d.werte.map((x) => h('button', { type: 'button', class: `ewert ${Object.values(q).includes(x.id) ? 'drin' : ''}`, title: x.id, onpointerdown: ziehbar ? (e) => ziehe(e, x, d.name) : null, onclick: () => nimm(x) }, h('span', {}, d.name.trim(), h('small', { style: 'display:block' }, x.name)), h('small', {}, x.einheit))))); return [h('button', { type: 'button', class: 'ebereich', 'aria-expanded': String(o), onclick: () => { if (auf.has(b.name)) auf.delete(b.name); else auf.add(b.name); zeichneBaum(ziel, a, nimm, ziehbar); } }, icon('next'), h('span', {}, b.name), h('small', {}, b.geraete.length)), kinder]; }), baum && !g.length && h('p', { class: 'soft small' }, 'Nichts Passendes gefunden.'));
  }
  const aktArt = () => alle.find(([k]) => k === aktiv)?.[2], malBaum = () => zeichneBaum(liste, aktArt(), (x) => (aktiv ? setz(aktiv, x.id) : toast('Tippe zuerst links auf einen Platz oder zieh den Wert dorthin.')), true, aktiv && alle.find(([k]) => k === aktiv));
  const suchfeld = (mal) => h('div', { class: 'esuche' }, icon('suche'), h('input', { type: 'search', placeholder: 'Gerät suchen', 'aria-label': 'Gerät suchen', value: such, oninput: (e) => { such = e.target.value; mal(); } }));
  /** Am Handy: Platz antippen, passenden Wert auswählen */
  function waehle([k, name, a]) { such = ''; const l = h('div', { class: 'ebaum' }), mal = () => zeichneBaum(l, a, (x) => { d.close(); such = ''; setz(k, x.id); }, false, [k, name]), d = sheet(name, h('p', { class: 'small soft' }, `Aufgeführt sind alle Werte in ${EINHEIT[a]}.`), suchfeld(mal), l); mal(); }
  function ziehe(e, x, geraet) {
    if (e.button || e.pointerType === 'touch') return; const x0 = e.clientX, y0 = e.clientY; let geist = null, ziel = null;
    const beweg = (p) => { if (!geist) { if (Math.hypot(p.clientX - x0, p.clientY - y0) < 5) return; geist = h('div', { class: 'egeist' }, icon('geraet'), `${geraet} ${x.name}`.replace(/\s+/g, ' ')); document.body.append(geist); document.body.classList.add('zieht'); } geist.style.translate = `${p.clientX + 12}px ${p.clientY + 12}px`; ziel?.classList.remove('ziel', 'nein'); ziel = document.elementFromPoint(p.clientX, p.clientY)?.closest('[data-platz]') || null; ziel?.classList.add(passt(alle.find(([k]) => k === ziel.dataset.platz)[2], x.id) ? 'ziel' : 'nein'); if (p.clientY < 90) scrollBy(0, -10); else if (p.clientY > innerHeight - 60) scrollBy(0, 10); };
    const weg = () => { document.removeEventListener('pointermove', beweg); document.removeEventListener('pointerup', los); document.removeEventListener('pointercancel', weg); geist?.remove(); document.body.classList.remove('zieht'); ziel?.classList.remove('ziel', 'nein'); };
    const los = () => { const z = ziel, war = geist; weg(); if (!war) return; const kl = (t) => { t.stopImmediatePropagation(); t.preventDefault(); }; document.addEventListener('click', kl, true); setTimeout(() => document.removeEventListener('click', kl, true), 60); if (!z) return; const p = alle.find(([k]) => k === z.dataset.platz); if (passt(p[2], x.id)) setz(p[0], x.id); else toast(`${p[1]} braucht einen Wert in ${EINHEIT[p[2]]}, dieser misst ${x.einheit || 'etwas anderes'}.`, true); };
    document.addEventListener('pointermove', beweg); document.addEventListener('pointerup', los); document.addEventListener('pointercancel', weg);
  }
  male(); malBaum(); messe(); api('GET', 'api/werte').then((b) => { baum = b; male(); malBaum(); }).catch((e) => fill(liste, h('p', { class: 'note' }, e.message)));
  fill(main, h('div', { class: 'ezuordnen' }, box, h('aside', { class: 'panel' }, h('h2', {}, 'Geräte'), suchfeld(malBaum), liste)));
}
