// Schnellsuche: Seiten, Berichte, Aktionen und Entitäten über ein Feld, Strg+K oder Lupe
import { T, api, fill, h, icon } from './teile.js';
import { roh } from './suche.js';

let zu = null, entitaeten = null;
/** ziele: [{ name, info, ic, farbe, los }], fragt: Funktion für einen Suchbegriff in der Entitätenliste */
export function schnellsuche(ziele, zurEntitaet) {
  if (zu) { zu.close(); return; }
  let treffer = [], hier = 0; const liste = h('div', { class: 'sliste', role: 'listbox', 'aria-label': 'Treffer' });
  const feld = h('input', { type: 'search', placeholder: 'Wohin möchtest du?', 'aria-label': 'Suchen', oninput: () => { hier = 0; mal(); }, onkeydown: (e) => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { hier = Math.max(0, Math.min(treffer.length - 1, hier + (e.key === 'ArrowDown' ? 1 : -1))); mal(); e.preventDefault(); } else if (e.key === 'Enter' && treffer[hier]) { e.preventDefault(); nimm(treffer[hier]); }
  } });
  const d = h('dialog', { class: 'schnell', 'aria-label': 'Schnellsuche' }, h('div', { class: 'sfeld' }, icon('suche'), feld, h('kbd', {}, 'Esc')), liste);
  const nimm = (x) => { d.close(); x.los(); };
  function mal() {
    const w = feld.value.trim().toLowerCase().split(/\s+/).filter(Boolean), passt = (s) => w.every((y) => s.toLowerCase().includes(y));
    treffer = ziele.map((x) => ({ ...x, s: `${T(x.name)} ${T(x.info || '')} ${x.wort ? T(x.wort) : ''}` })).filter((x) => passt(x.s)); if (w.length) treffer.sort((a, b) => T(b.name).toLowerCase().startsWith(w[0]) - T(a.name).toLowerCase().startsWith(w[0]));
    treffer = treffer.slice(0, w.length ? 9 : 14);
    if (w.length && feld.value.trim().length > 1) { if (entitaeten) treffer.push(...entitaeten.filter((x) => passt(`${x.name} ${x.id} ${x.bereich}`)).slice(0, 7).map((x) => ({ name: x.name, info: x.bereich || x.id, ic: 'geraet', fremd: true, los: () => zurEntitaet(x.id) }))); else { entitaeten = []; api('GET', 'api/entitaeten').then((D) => { entitaeten = D.liste; if (d.open) mal(); }).catch(() => { entitaeten = null; }); } }
    fill(liste, treffer.map((x, i) => h('button', { type: 'button', role: 'option', class: 'streffer', 'aria-selected': String(i === hier), onclick: () => nimm(x), onpointermove: () => { if (hier !== i) { hier = i; liste.querySelectorAll('.streffer').forEach((e, n) => e.setAttribute('aria-selected', String(n === i))); } } }, h('span', { class: 'mark', style: x.farbe ? `background:var(--${x.farbe})` : null }, icon(x.ic)), h('span', { class: 'grow' }, h('b', {}, x.fremd ? roh(x.name) : x.name), x.info && h('small', {}, x.fremd ? roh(x.info) : x.info)))), !treffer.length && h('p', { class: 'soft' }, 'Nichts gefunden.'));
    liste.querySelector('[aria-selected=true]')?.scrollIntoView({ block: 'nearest' });
  }
  d.addEventListener('click', (e) => { if (e.target === d) d.close(); }); d.addEventListener('close', () => { d.remove(); zu = null; }); document.body.append(d); d.showModal(); zu = d; mal(); feld.focus();
}
