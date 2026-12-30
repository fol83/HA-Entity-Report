// Entitäten aus der Suche in Berichte einfügen oder als Messgerät zuordnen: ziehen oder antippen
import { api, fill, frage, h, icon, iconBtn, sheet, toast, tu } from './teile.js';
import { artPasst, plaetze, zeigePlatz } from './anlagen.js';
import { TYPEN, geraetSheet, schild, wertBaustein } from './entwurf.js';
import { roh } from './suche.js';

/** Gerätebaum und Messgeräte, eine Minute gemerkt */
let merk = null;
function vorrat() {
  if (!merk || Date.now() - merk.am > 6e4) {
    const m = { am: Date.now() }; merk = m;
    m.p = Promise.all([api('GET', 'api/werte'), api('GET', 'api/einstellungen')]).then(([baum, E]) => { const w = new Map(); for (const g of baum) for (const d of g.geraete) for (const x of d.werte) w.set(x.id, { ...x, geraet: d.name }); return { w, q: E.quellen, arten: Object.fromEntries(E.auswahl.map((x) => [x.id, x.art])) }; });
    m.p.catch(() => { if (merk === m) merk = null; });
  }
  return merk.p;
}
const wertVon = (V, id) => { const w = V.w.get(id); if (!w) throw new Error('Diese Entität hat keine Langzeitstatistik und passt deshalb in keinen Bericht.'); return w; };
const kopie = (x) => JSON.parse(JSON.stringify(x)), kennung = () => Math.random().toString(36).slice(2, 10);
const DIAGRAMM = ['kennzahl', 'saeulen', 'linie', 'kreis', 'rang', 'tabelle'], GEMISCHT = ['kennzahl', 'tabelle', 'rang'];
const einheit = (b, V) => { const x = b.werte[0]; return x && (x.kosten ? '€' : V.w.get(x.id)?.einheit); };
/** Passt der Wert in diesen Baustein? Diagramme mit einer Achse brauchen dieselbe Einheit */
const passt = (b, id, V) => DIAGRAMM.includes(b.typ) && !b.werte.some((x) => x.id === id) && (['tabelle', 'rang'].includes(b.typ) || b.werte.length < 8) && (GEMISCHT.includes(b.typ) || !b.werte.length || einheit(b, V) === V.w.get(id)?.einheit);
const btitel = (b) => (b.titel ? roh(b.titel) : TYPEN[b.typ][0]), binhalt = (b, V) => (b.werte.length ? roh(b.werte.map((x) => x.name || V?.w.get(x.id)?.name || x.id).join(', ').slice(0, 90)) : 'noch leer');

async function neuerBericht(id, c) {
  const w = wertVon(await vorrat(), id), r = await api('POST', 'api/entwurf', { name: schild(w).slice(0, 60), rubrik: 'Eigene Berichte', eindeutig: true, bausteine: [{ ...wertBaustein(w), breite: 12 }] });
  c.neuGeladen(r.entwuerfe, r.seiten); toast(`Bericht „${r.entwurf.name}“ angelegt`); await c.nach?.(r.entwurf.id);
}
/** wo: Kennung eines Bausteins, 'neu' für ein eigenes Diagramm, sonst wird gefragt, falls es etwas Passendes gibt */
async function inBericht(id, ziel, c, wo) {
  const V = await vorrat(), w = wertVon(V, id), E = await api('GET', `api/entwurf/${encodeURIComponent(ziel)}`);
  const sichere = async () => { const r = await api('POST', 'api/entwurf', E); c.neuGeladen(r.entwuerfe, r.seiten); toast(`Eingefügt in „${E.name}“`); await c.nach?.(ziel); };
  const layouts = () => ['pdf', 'excel'].filter((t) => E[t]?.blaetter?.length);
  const eigenes = () => { const b = wertBaustein(w); E.bausteine.push(b); for (const t of layouts()) E[t].blaetter.at(t === 'pdf' ? -1 : 0).bausteine.push({ ...kopie(b), id: kennung(), quelle: b.id, eigen: false }); };
  const dazu = (b) => {
    if (b.typ === 'saeulen' && b.gestapelt && b.werte.length && b.werte.every((x) => x.id.startsWith('app:'))) b.gestapelt = false; // sonst zählt das Gerät doppelt
    b.werte.push({ id, name: schild(w), farbe: [1, 2, 3, 4, 5, 6, 7, 8].find((f) => !b.werte.some((x) => x.farbe === f)) || (b.werte.length % 8) + 1, kosten: false });
    for (const t of layouts()) for (const bl of E[t].blaetter) for (const k of bl.bausteine) if (k.quelle === b.id && !k.eigen) { k.werte = kopie(b.werte); k.gestapelt = b.gestapelt; }
  };
  if (wo && wo !== 'neu') {
    const b = E.bausteine.find((x) => x.id === wo); if (!b) throw new Error('Diesen Teil des Berichts gibt es nicht mehr.');
    if (b.werte.some((x) => x.id === id)) return toast('Dieser Wert ist hier schon enthalten.');
    if (!passt(b, id, V)) return toast('Dieser Wert passt nicht in das Diagramm. Leg ihn auf den Bericht, dann bekommt er ein eigenes.', true);
    dazu(b); return sichere();
  }
  const l = wo ? [] : E.bausteine.filter((b) => passt(b, id, V)); if (!l.length) { eigenes(); return sichere(); }
  return new Promise((ok, nein) => {
    let fertig = false; const nimm = (was) => async () => { fertig = true; d.close(); try { was(); await sichere(); ok(); } catch (e) { nein(e); } };
    const d = sheet('Wohin im Bericht?', h('p', { class: 'soft' }, roh(`${schild(w)} → ${E.name}`)), h('div', { class: 'aliste' }, zeile('plus', 'Als eigenes Diagramm', 'steht dann am Ende des Berichts', nimm(eigenes)), l.map((b) => zeile(TYPEN[b.typ][1], btitel(b), binhalt(b, V), nimm(() => dazu(b))))));
    d.addEventListener('close', () => { if (!fertig) ok(); });
  });
}
async function alsMessgeraet(id, [k, name], c) {
  const V = await vorrat(), alt = V.q[k]; if (alt === id) return toast('Dieses Messgerät ist hier schon zugeordnet.');
  if (alt && !await frage('Messgerät ersetzen?', 'Auf diesem Platz liegt schon ein anderes Gerät. Alle Standardberichte rechnen danach mit dem neuen, auch für die Vergangenheit.', 'Ersetzen')) return undefined;
  await api('PUT', 'api/einstellungen', { quellen: { [k]: id } }); merk = null; await c.ordne(); toast(`Zugeordnet als „${name}“`); return c.nach?.();
}
const zeile = (ic, name, klein, los, mehr = {}, farbe) => h('button', { type: 'button', class: 'awahl', onclick: los, ...mehr }, h('span', { class: 'mark', style: farbe ? `background:var(--${farbe})` : null }, icon(ic)), h('span', { class: 'grow' }, h('b', {}, name), klein && h('small', {}, klein)));

/** Ohne Langzeitstatistik passt eine Entität in keinen Bericht. Meist hat aber dasselbe Gerät einen Wert, der gemeint ist: dann fragen */
export async function mitWert(x, c, los) {
  if (x.wert) return los(x);
  const da = x.geraet ? c.alle().filter((y) => y.wert && y.geraet === x.geraet && y.bereich === x.bereich) : [], V = await vorrat(), l = da.map((y) => V.w.get(y.id)).filter(Boolean);
  if (l.length) return geraetSheet(x.geraet, l, (w) => (async () => { for (const y of w) await los({ ...x, id: y.id, name: schild(y), wert: true }); })().catch((e) => toast(e.message, true)), 'Diese Entität hat keine Langzeitstatistik. Vom selben Gerät passen diese Werte:');
  const d = sheet('Passt noch in keinen Bericht', h('p', {}, 'Home Assistant speichert für diese Entität keine Langzeitstatistik, zum Beispiel weil sie nur an und aus kennt. Berichte brauchen Zahlen über einen längeren Zeitraum.'), h('p', { class: 'small soft' }, 'Bei einem eigenen Sensor hilft die Angabe „state_class“ in Home Assistant. Danach dauert es etwa eine Stunde, bis er hier nutzbar ist.'));
  return d && undefined;
}
/** Alle Ziele für eine Entität: [Überschrift, [{ ic, name, klein, los }]]. Messgeräte kommen nach, sobald sie geladen sind */
function ziele(id, c, V) {
  const l = [['Berichte', [{ ic: 'plus', name: 'Neuer Bericht', klein: 'mit diesem Wert', los: () => neuerBericht(id, c) }, ...c.berichte().map((b) => ({ ic: b.symbol || 'bericht', farbe: c.symbole?.[b.symbol], name: roh(b.name), los: () => inBericht(id, b.id, c) }))]]];
  if (V) for (const [t, , p] of plaetze()) { const x = p.filter(([k, , a]) => artPasst(a, V.arten[id]) && zeigePlatz(k, V.q)); if (x.length) l.push([`Messgerät: ${t}`, x.map((y) => ({ ic: 'geraet', name: y[1], klein: V.q[y[0]] === id ? 'schon zugeordnet' : V.q[y[0]] ? 'belegt' : 'frei', los: () => alsMessgeraet(id, y, c) }))]); }
  return l;
}
/** Ohne Ziehen: Ziel antippen. Ist links ein Bericht aufgeklappt, geht es ohne Umweg dorthin */
export async function einfuegen(x, c) {
  if (c.leiste?.sichtbar() && c.leiste.offen()) return inBericht(x.id, c.leiste.offen(), c, 'neu');
  const V = await vorrat(), d = sheet('Einfügen oder zuordnen', h('p', { class: 'soft' }, roh(x.name)), ziele(x.id, c, V).map(([t, l]) => [h('h3', {}, t), h('div', { class: 'aliste' }, l.map((z) => zeile(z.ic, z.name, z.klein, async () => { d.close(); try { await z.los(); } catch (e) { toast(e.message, true); } })))]));
  return undefined;
}

/** Feste Leiste neben der Entitätenliste: Berichte mit ihren Bausteinen und die Messgeräte, alles als Ziel zum Ablegen */
export function zielleiste(c) {
  const el = h('aside', { class: 'panel eziele' }); let auf = null, E = null, V = null;
  const als = (e, z) => { e._ziel = z; return e; };
  const oeffne = (id) => tu(async () => { if (auf === id) { auf = null; E = null; } else { E = await api('GET', `api/entwurf/${encodeURIComponent(id)}`); auf = id; } male(); });
  function male() {
    const da = c.berichte(); if (auf && !da.some((b) => b.id === auf)) { auf = null; E = null; }
    fill(el, h('h2', {}, 'Berichte'), h('p', { class: 'small soft' }, auf ? 'Das Plus neben einer Entität fügt sie in den offenen Bericht ein. Oder zieh sie auf ein Diagramm.' : 'Zieh eine Entität auf einen Bericht, oder klapp ihn auf und nimm das Plus.'),
      h('div', { class: 'aliste' }, als(h('div', { class: 'awahl leer' }, h('span', { class: 'mark' }, icon('plus')), h('span', { class: 'grow' }, h('b', {}, 'Neuer Bericht'), h('small', {}, 'Entität hierher ziehen'))), { los: (id) => neuerBericht(id, c) }),
        da.map((b) => { const o = auf === b.id; return h('div', { class: `zbericht ${o ? 'auf' : ''}` }, als(zeile(b.symbol || 'bericht', roh(b.name), null, oeffne(b.id), { 'aria-expanded': String(o) }, c.symbole?.[b.symbol]), { los: (id) => inBericht(id, b.id, c, o ? 'neu' : undefined) }),
          o && h('div', { class: 'zteile' }, E.bausteine.map((t) => { const geht = DIAGRAMM.includes(t.typ), z = h('div', { class: `zteil ${geht ? '' : 'aus'}` }, icon(t.typ === 'fest' ? 'zaehler' : TYPEN[t.typ][1]), h('span', { class: 'grow' }, h('b', {}, t.typ === 'fest' ? 'Fester Teil' : btitel(t)), geht && h('small', {}, binhalt(t, V)))); return geht ? als(z, { geht: (id) => !V || passt(t, id, V), los: (id) => inBericht(id, b.id, c, t.id) }) : z; }), !E.bausteine.length && h('p', { class: 'small soft' }, 'Dieser Bericht ist noch leer'),
            h('div', { class: 'row' }, h('button', { type: 'button', class: 'btn small', onclick: () => c.gehe(`e:${b.id}`) }, 'Ansehen'), h('button', { type: 'button', class: 'btn small', onclick: () => c.gehe('entwurf', b.id) }, 'Bearbeiten'), iconBtn('trash', 'Bericht löschen', tu(async () => { if (await c.loesche(b)) male(); }))))); })),
      h('h2', {}, 'Messgeräte'), !V ? h('p', { class: 'liest' }, 'Geräte werden geladen') : plaetze().map(([t, , p]) => [h('h3', {}, t), h('div', { class: 'zteile' }, p.filter(([k]) => zeigePlatz(k, V.q)).map((y) => { const w = V.q[y[0]] && V.w.get(V.q[y[0]]); return als(h('div', { class: `zteil ${V.q[y[0]] ? '' : 'leer'}` }, icon('geraet'), h('span', { class: 'grow' }, h('small', {}, y[1]), h('b', {}, V.q[y[0]] ? roh(w ? schild(w) : V.q[y[0]]) : 'Entität hierher ziehen'))), { geht: (id) => artPasst(y[2], V.arten[id]), los: (id) => alsMessgeraet(id, y, c) }); }))]));
  }
  const lade = () => vorrat().then((x) => { V = x; male(); }).catch((e) => toast(e.message, true));
  c.nach = async (id) => { if (id) { E = await api('GET', `api/entwurf/${encodeURIComponent(id)}`); auf = id; } male(); if (!merk) await lade(); };
  c.leiste = { el, offen: () => auf, sichtbar: () => el.isConnected && getComputedStyle(el).display !== 'none', zeige: (id) => { for (const e of el.querySelectorAll('*')) if (e._ziel) e.classList.toggle('nein', Boolean(id && e._ziel.geht && !e._ziel.geht(id))); } };
  male(); lade(); return el;
}

/** Ziehen mit Maus oder Finger (kurz gedrückt halten). Ohne feste Leiste erscheinen die Ziele während des Ziehens */
export function ziehe(e, x, c) {
  if (e.button || e.target.closest?.('.ibtn')) return; const x0 = e.clientX, y0 = e.clientY, quelle = e.currentTarget, finger = e.pointerType === 'touch', griff = Boolean(e.target.closest?.('.griff')); let an = false, weit = false, geist, dock, fest = false, ziel = null, uhr, rollen, p1 = e;
  const male = (V) => { fill(dock, h('p', { class: 'small soft' }, 'Hier ablegen, Esc bricht ab'), ziele(x.id, c, V).map(([t, l]) => [h('h3', {}, t), h('div', { class: 'aliste' }, l.map((z) => { const el = zeile(z.ic, z.name, z.klein); el._ziel = z; return el; }))]), !V && h('p', { class: 'liest' }, 'Geräte werden geladen')); if (an) beweg(p1); };
  const start = () => {
    an = true; geist = h('div', { class: 'egeist' }, icon('chart'), roh(x.name)); fest = Boolean(c.leiste?.sichtbar()); document.body.classList.add('zieht'); navigator.vibrate?.(10);
    if (fest) { dock = c.leiste.el; if (x.wert) c.leiste.zeige(x.id); } else { dock = h('div', { class: `edock ${finger || innerWidth < 1000 ? 'unten' : ''}` }); document.body.append(dock); male(null); vorrat().then((V) => { if (an) male(V); }).catch(() => {}); }
    document.body.append(geist); beweg(p1);
  };
  const beweg = (p) => {
    p1 = p; const w = Math.hypot(p.clientX - x0, p.clientY - y0); if (!an) { if (finger && !griff) { if (w > 9) stopp(); return; } if (w > 5) start(); return; }
    weit ||= w > 24; geist.style.translate = `${Math.min(p.clientX + 12, innerWidth - 150)}px ${p.clientY + (finger ? -56 : 12)}px`;
    const r = dock.getBoundingClientRect(), drin = p.clientX >= r.left && p.clientX <= r.right; clearInterval(rollen); const s = !drin || p.clientY < r.top ? 0 : p.clientY < r.top + 44 ? -9 : p.clientY > r.bottom - 44 ? 9 : 0; if (s) rollen = setInterval(() => dock.scrollBy(0, s), 16);
    ziel?.classList.remove('ziel'); ziel = null; if (weit) for (let u = document.elementFromPoint(p.clientX, p.clientY); u; u = u.parentElement) if (u._ziel) { ziel = u; break; } ziel?.classList.add('ziel');
  };
  const kein = (t) => { if (an || griff) t.preventDefault(); }, menue = (t) => { if (finger) t.preventDefault(); }, esc = (t) => { if (t.key === 'Escape') stopp(); };
  const stopp = () => { clearTimeout(uhr); clearInterval(rollen); for (const [n, f] of [['pointermove', beweg], ['pointerup', los], ['pointercancel', stopp], ['keydown', esc]]) document.removeEventListener(n, f); quelle.removeEventListener('touchmove', kein); quelle.removeEventListener('contextmenu', menue); geist?.remove(); ziel?.classList.remove('ziel'); if (fest) c.leiste.zeige(null); else dock?.remove(); document.body.classList.remove('zieht'); an = false; };
  const los = () => {
    const war = an, z = ziel?._ziel; stopp(); if (!war) return;
    const kl = (t) => { t.stopImmediatePropagation(); t.preventDefault(); }; document.addEventListener('click', kl, true); setTimeout(() => document.removeEventListener('click', kl, true), 60);
    if (z) Promise.resolve().then(() => mitWert(x, c, (y) => z.los(y.id))).catch((f) => toast(f.message, true));
  };
  document.addEventListener('pointermove', beweg); document.addEventListener('pointerup', los); document.addEventListener('pointercancel', stopp); document.addEventListener('keydown', esc); quelle.addEventListener('touchmove', kein, { passive: false }); quelle.addEventListener('contextmenu', menue);
  if (finger && !griff) uhr = setTimeout(start, 300);
}
