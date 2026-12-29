// Passende Entitäten vorschlagen, überall wo ein Gerät ausgesucht wird
import { api, h, icon } from './teile.js';
import { jetzt } from './suche.js';

const da = new Map();
/** Rangliste vom Server, eine Minute gemerkt: [{ id, name, geraet, einheit, art, gruende, sicher }] */
export function passende(platz, name) {
  const k = `${platz}|${name}`, x = da.get(k); if (x && Date.now() - x.am < 6e4) return x.l;
  const l = api('GET', `api/passend?platz=${encodeURIComponent(platz || '')}&name=${encodeURIComponent(name || '')}`).catch(() => []); da.set(k, { am: Date.now(), l }); return l;
}
/** Kasten „Passt wahrscheinlich“ für die Auswahl; füllt sich, sobald die Antwort da ist */
export function passendBox({ platz, name }, erlaubt, nimm) {
  const box = h('div', { class: 'passend', hidden: true });
  passende(platz, name).then((l) => { const g = l.filter(erlaubt).slice(0, 4); if (!g.length) return; box.hidden = false; box.replaceChildren(h('h3', {}, 'Passt wahrscheinlich'), ...g.map((x) => h('button', { type: 'button', class: 'ewert', title: x.id, onclick: () => nimm(x) }, h('span', {}, `${['Statistiken', 'Ohne Gerät'].includes(x.geraet) ? '' : `${x.geraet.trim()} `}${x.name}`, h('small', { style: 'display:block' }, x.gruende.map((t, i) => [i > 0 && ', ', h('span', {}, t)]))), x.sicher ? icon('haken') : jetzt(x)))); });
  return box;
}
