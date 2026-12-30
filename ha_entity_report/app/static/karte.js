// Berichte auf dem Dashboard: schlanke Ansicht für die Karte und die Seite zum Freigeben
import { api, fill, h, icon, schalter, toast } from './teile.js';
import { ansehen } from './entwurf.js';
import { hausTeile } from './zuhause.js';

const Q = new URLSearchParams(location.search), ABSENDER = 'ha-entity-report', HAUS = 'std-zuhause';
/** Läuft die App gerade in der Karte? */
export const KARTE = Q.get('karte');
const PROJEKT = 'https://github.com/fol83/HA-Entity-Report-Card';

const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
/** Name eines Zeitraums, zum Beispiel „monat“, wird zur Angabe, wie sie auch in der Adresse steht */
export function zeitraum(name, heute) {
  const d = new Date(`${heute}T12:00`), vor = (n) => { const x = new Date(d); x.setDate(x.getDate() - n); return iso(x); };
  if (name === 'vormonat') return iso(new Date(d.getFullYear(), d.getMonth() - 1, 1, 12)).slice(0, 7);
  if (name === 'jahr') return heute.slice(0, 4);
  if (name === 'vorjahr') return String(d.getFullYear() - 1);
  const t = { heute: 1, gestern: 0, '7tage': 7, '30tage': 30, '365tage': 365 }[name];
  return t === undefined ? heute.slice(0, 7) : t ? `${vor(t - 1)}_${heute}` : `${vor(1)}_${vor(1)}`;
}

export function karte(app, { ordne, setz, noch, spanne, zname, gueltig, leiste, fest }) {
  const wurzel = document.documentElement, an = (m) => parent.postMessage({ von: ABSENDER, karte: KARTE, ...m }, location.origin), id = Q.get('bericht') || '', wahl = Q.get('zeitwahl') === '1', nur = (Q.get('nur') || '').split(',').filter(Boolean);
  wurzel.classList.add('karte'); let selbst = null, basis = null;
  const kopf = h('div', { class: 'kzeit' }), main = h('main', {}); app.replaceChildren(kopf, main);
  new ResizeObserver(() => an({ hoehe: Math.ceil(app.getBoundingClientRect().height) })).observe(app);
  // Farben und Hell oder Dunkel kommen vom Design in Home Assistant
  addEventListener('message', (e) => {
    if (e.source !== parent || e.origin !== location.origin || e.data?.an !== ABSENDER) return;
    if (e.data.neu) return void zeig();
    for (const s of document.styleSheets) for (const r of s.cssRules) if (r.media && (r.dunkel || r.media.mediaText.includes('prefers-color-scheme: dark'))) { r.dunkel = true; r.media.mediaText = e.data.dunkel ? 'all' : 'not all'; }
    wurzel.style.colorScheme = e.data.dunkel ? 'dark' : 'light';
    for (const [k, v] of Object.entries(e.data.farben || {})) if (/^[a-z-]+$/.test(k) && v) wurzel.style.setProperty(`--${k}`, v);
    if (e.data.schrift) document.body.style.fontFamily = e.data.schrift;
  });
  async function zeig() {
    try {
      basis = await api('GET', 'api/karte'); ordne(basis);
      const b = basis.berichte.find((x) => x.id === id); if (!b) throw new Error(basis.admin ? 'Diesen Bericht gibt es nicht mehr.' : 'Dieser Bericht ist für dich nicht freigegeben.');
      const z = selbst || zeitraum(Q.get('zeitraum'), basis.heute), n = setz(z, id);
      if (wahl) fill(kopf, leiste());
      main.classList.add('laedt'); if (id === HAUS) await hausansicht(main, { id, nur, spanne: spanne(z), noch: () => noch(n) }); else await ansehen(main, { id, karte: true, nur, fest: fest(), spanne: spanne(z), noch: () => noch(n), oeffnen: wahl ? (k) => { location.hash = `#/karte/${k}`; } : null });
      if (noch(n)) { main.classList.remove('laedt'); an({ titel: b.name, zeitraum: zname(z), fertig: true }); }
    } catch (e) { main.classList.remove('laedt'); fill(main, h('p', { class: 'kfehler' }, e.message)); an({ fertig: true, fehler: true }); }
  }
  addEventListener('hashchange', () => { const z = location.hash.split('/')[2]; if (gueltig(z)) { selbst = z; zeig(); } });
  an({ bereit: true }); zeig();
}

/** „Mein Zuhause“ auf dem Dashboard: das Haus mit Zahlen und Diagrammen, ohne alles, was etwas ändert */
async function hausansicht(main, { id, nur, spanne, noch }) {
  const D = await api('GET', `api/karte/${id}?von=${spanne[0]}&bis=${spanne[1]}`); if (!noch()) return;
  const T = hausTeile(D.profil, D.bild), da = D.bausteine.map((b) => b.id), l = da.filter((k) => nur.includes(k)), zeig = (k) => (l.length ? l : da).includes(k) && T[k];
  const paar = [zeig('anteile'), zeig('monate')].filter(Boolean);
  fill(main, h('div', { class: 'khaus' }, zeig('haus'), zeig('werte'), zeig('zahlen'), paar.length > 1 ? h('div', { class: 'cols' }, paar) : paar, zeig('solar')));
}

/* ---------- Seite in der App ---------- */
export async function dashboardSeite(main, { noch }) {
  const D = await api('GET', 'api/karte'); if (!noch()) return;
  const frei = new Set(D.berichte.filter((x) => x.frei).map((x) => x.id));
  const setz = (x) => async (ja) => { if (ja) frei.add(x.id); else frei.delete(x.id); try { await api('PUT', 'api/karte', { frei: [...frei] }); toast(ja ? 'Für alle Benutzer freigegeben' : 'Nur noch für Administratoren'); } catch (e) { toast(e.message, true); } };
  fill(main, h('section', { class: 'panel stack' }, h('h2', {}, 'So kommt ein Bericht aufs Dashboard'), h('ol', { class: 'kweg' }, ['Installiere einmalig die Karte „HA Entity Report Card“.', 'Öffne dein Dashboard, tippe auf Bearbeiten und füge die Karte hinzu.', 'Wähl in der Karte den Bericht und den Zeitraum aus.'].map((t) => h('li', {}, t))), h('div', { class: 'row' }, h('a', { class: 'btn', href: PROJEKT, target: '_blank', rel: 'noopener' }, icon('download'), h('span', {}, 'Karte auf GitHub')))),
    h('section', { class: 'panel stack' }, h('h2', {}, 'Wer darf was sehen?'), h('p', { class: 'soft' }, 'Administratoren sehen in der Karte alle Berichte. Für andere Benutzer, zum Beispiel ein Tablet an der Wand, gibst du sie hier einzeln frei. Sie können nur ansehen, nichts ändern. Briefköpfe und Zählerfotos bleiben für sie verborgen.'), D.berichte.length ? D.berichte.map((x) => schalter(x.name, x.std ? 'Standardseite' : 'Eigener Bericht', x.frei, setz(x))) : h('p', { class: 'soft' }, 'Noch keine Berichte.')));
}
