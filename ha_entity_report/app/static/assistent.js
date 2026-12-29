// Einrichtung und „Neue Auswertung“: Schritt für Schritt bis zum fertigen Bericht, jederzeit abbrechbar
import { lies as liesZahl } from './sprache.js';
import { passende } from './passend.js';
import { KOMMA, api, btn, de, fill, h, icon, iconBtn, schalter, sheet, toast, tu } from './teile.js';
import { wertSheet } from './abrechnung.js';
import { holeGrunddaten, kontaktSheet } from './grunddaten.js';
import { ableseSheet, zaehlerSheet } from './zaehler.js';
import { stelleSheet } from './kosten.js';
import { raeumeSheet } from './klima.js';

import { gewaehlt, hat, HEIZ, heizt, mitThema, nachfragen, speichereThemen, THEMEN, themenKarten, vorgabeNachfragen } from './themen.js';
import { anlageFelder, dcFragen, geraeteWahl, heizGruppen, mitVorschlag, PLAETZE, PREISFELDER, ratDc } from './anlagen.js';

const feld = (t, el, z) => h('label', { class: 'f' }, t, z && h('small', {}, z), el);
const ARTEN = {
  strom: ['Strom', 'Verbrauch, Kosten, Abschlag', 'bolt', 'strom'], pv: ['Solaranlage', 'Autarkie, Speicher, Amortisation', 'sonne', 'pv'], heizung: ['Heizung', 'Kosten, Effizienz, Wettervergleich', 'waerme', 'gas'], gas: ['Gasabrechnung', 'Zählerstand, Kosten, Abschlag', 'gas', 'gas'], wasser: ['Wasser', 'Frischwasser und Abwasser', 'wasser', 'wasser'],
  wagen: ['Firmenwagen laden', 'Abrechnung für den Arbeitgeber', 'auto', 'pkw'], mieter: ['Nebenkosten für Mieter', 'Kosten auf Wohnungen verteilen', 'home', 'aw'], klima: ['Lüften und Raumklima', 'Fenster, Feuchte, Temperatur', 'fenster', 'fw'],
  maschine: ['Maschine oder Betrieb', 'Kosten je Maschine und Stunde', 'werkzeug', 'aw'], zaehler: ['Anderer Zähler', 'Wärme, Heizöl, Betriebsstunden …', 'zaehler', 'waerme'],
};
const PASST = { strom: 'energie', gas: 'volumen', wasser: 'volumen', wagen: 'energie' }, QUELLE = { strom: 'strom', gas: 'gas', wasser: 'wasser', wagen: 'pkw' }, ZART = { strom: 'strom', gas: 'gas', wasser: 'wasser', wagen: 'wallbox' };
/** Worauf ein Sensor für den Hauptzähler hindeutet */
const GUT = { strom: /haupt|netz|bezug|grid|zähler|zaehler|smartmeter|stromz|3em|total|gesamt/i, gas: /gas/i, wasser: /wasser|water/i, wagen: /wallbox|auto|pkw|lade|charger|ev\b/i };
/** Antworten bleiben erhalten, wenn man zwischendurch Grunddaten oder Kosten einträgt */
let A = null;

export async function assistentSeite(main, { noch, art, erst, themen, ordne, gehe, neuGeladen, fertigeBasis, spanne, rubriken, laden }) {
  if (!A || (art && ARTEN[art] && A.art !== art)) A = { art: ARTEN[art] ? art : '', schritt: ARTEN[art] ? 1 : 0, teile: new Set(['kosten', 'verlauf', 'zaehler']), brief: false, an: '', preis: 's_eff', schluessel: 'flaeche' };
  const [E, T, G, K] = await Promise.all([api('GET', 'api/einstellungen'), api('GET', 'api/tarife'), holeGrunddaten(true), api('GET', `api/kosten?von=${spanne[0]}&bis=${spanne[1]}`)]); if (!noch()) return;
  let Z = null, baum = null; const zaehlerDaten = async () => (Z = Z || await api('GET', 'api/zaehler'));
  // Beim ersten Start zuerst fragen, was überhaupt ausgewertet werden soll
  if (erst && !themen && !A.art) { A.frage = A.frage || new Set(); A.nach = A.nach || vorgabeNachfragen(); }
  const PASSEND = { pv: 'pv', heizung: 'heizung', strom: 'strom', gas: 'gas', wasser: 'wasser', wagen: 'pkw', mieter: 'mieter', klima: 'klima', maschine: 'betrieb', zaehler: 'zaehler' };
  const schritte = () => (A.frage ? (A.frage.has('heizung') || A.frage.has('pv') ? ['themen', 'nachfrage'] : ['themen']) : !A.art ? ['wahl'] : ['wahl', ...{ pv: ['speicher', 'pvgeraete', 'pvgeld'], heizung: [...(heizt().length ? [] : ['heizart']), 'heizgeraete', 'heizpreise'], klima: ['raeume'], maschine: ['stelle'], mieter: ['wohnungen', 'kosten'], zaehler: ['zaehler'], wagen: ['zaehler', 'wagen'] }[A.art] || ['zaehler', 'preise'], ['pv', 'heizung'].includes(A.art) ? 'auswahl' : 'bericht']);
  const box = h('section', { class: 'panel assistent' }); let weiter = null;
  const mal = () => { const S = schritte(); A.schritt = Math.min(A.schritt, S.length - 1); const n = S[A.schritt]; weiter = null; const inhalt = TEIL[n]();
    fill(box, h('div', { class: 'afort' }, h('span', { class: 'small soft' }, A.schritt && A.art ? `${ARTEN[A.art][0]}, Schritt ${A.schritt} von ${S.length - 1}` : erst ? 'Einrichtung' : 'Neue Auswertung'), h('i', { style: `--w:${A.schritt / Math.max(1, S.length - 1) * 100}%` })), inhalt,
      h('div', { class: 'row', style: 'justify-content:space-between' }, h('div', { class: 'row' }, A.schritt > 0 && btn('Zurück', () => { A.schritt -= 1; mal(); }, { ic: 'back' }), btn('Abbrechen', abbrechen, { cls: 'leise' })), weiter && btn(weiter[0], tu(async () => { if ((await weiter[1]()) === false) return; if (!['bericht', 'auswahl'].includes(n)) { A.schritt += 1; mal(); } }), { cls: 'main' })));
    scrollTo(0, 0); };
  const abbrechen = tu(async () => { A = null; fertigeBasis((await api('PUT', 'api/eingerichtet', { ja: true })).einrichtung); toast('Du kannst jederzeit über „Neue Auswertung“ weitermachen.'); gehe('uebersicht'); });
  const karte = (an, ic, t, u, klick, farbe) => h('button', { type: 'button', class: 'awahl', 'aria-pressed': String(an), onclick: klick }, h('span', { class: 'mark', style: farbe && `background:var(--${farbe})` }, icon(ic)), h('span', { class: 'grow' }, h('b', {}, t), u && h('small', {}, u)), an && icon('haken'));
  /** Was man einrichtet, soll danach auch im Menü stehen */
  const themaDazu = async () => { if (await mitThema(PASSEND[A.art])) await ordne(); };
  const warum = (t) => h('p', { class: 'small soft' }, t);

  async function themenFertig() { await speichereThemen(A.frage, A.nach); await ordne(); A = null; gehe('einrichtung', 'plan'); }
  async function sichereGeraete(G2) { const q = {}; for (const [, , l] of G2) for (const [k] of l) if ((A.q[k] || '') !== (E.quellen[k] || '')) q[k] = A.q[k] || ''; await api('PUT', 'api/einstellungen', { quellen: q, anlage: A.anlage || {} }); Object.assign(E.quellen, q); await ordne(); }
  /** Preisfelder in gewohnten Einheiten (Cent statt Euro) */
  function preisFelder(arten) {
    const neu = {}, l = arten.flatMap((x) => PREISFELDER[x] || []), P = Object.fromEntries(T.preise.map((p) => [p.feld, p])), zeig = (x) => (x ? String(Math.round(x * 1e6) / 1e6).replace('.', KOMMA) : '');
    return { felder: l.map(([k, t, f]) => feld(t, h('input', { inputmode: 'decimal', value: zeig(P[k].wert * f), oninput: (e) => { neu[k] = e.target.value; } }))), sichern: async () => { const preise = Object.fromEntries(Object.entries(neu).map(([k, v]) => { const x = v === '' ? 0 : liesZahl(v); if (x === null) throw new Error(`„${v}“ ist keine Zahl.`); return [k, x / l.find((y) => y[0] === k)[2]]; })); if (Object.keys(preise).length) await api('PUT', 'api/tarife', { preise }); for (const [k, v] of Object.entries(preise)) P[k].wert = v; } };
  }

  const TEIL = {
    themen() {
      weiter = ['Weiter', async () => { if (!A.frage.size) throw new Error('Wähl mindestens einen Punkt aus.'); if (schritte().length === 1) { await themenFertig(); return false; } return true; }];
      return [h('h2', {}, 'Was willst du auswerten?'), h('p', { class: 'soft' }, 'Wähl alles aus, was dich interessiert. Die App zeigt dann nur, was du dafür brauchst. Du kannst die Auswahl jederzeit ändern.'), themenKarten(A.frage)];
    },
    nachfrage() {
      weiter = ['Weiter', async () => { await themenFertig(); return false; }];
      return [h('h2', {}, 'Noch kurz nachgefragt'), nachfragen(A.frage, A.nach)];
    },
    heizart() {
      const d = vorgabeNachfragen(), l = new Set([...(gewaehlt() || Object.keys(THEMEN)), 'heizung']);
      weiter = ['Weiter', async () => { if (l.has('pv') && d.akku === null) d.akku = true; await speichereThemen(l, d); await ordne(); A.schritt -= 1; }];
      return [h('h2', {}, 'Womit heizt du?'), themenKarten(d.heiz, null, HEIZ)];
    },
    speicher() {
      if (A.akku === undefined) A.akku = hat('akku') || Object.keys(E.vorschlag).some((k) => k.startsWith('akku'));
      weiter = ['Weiter', async () => { if (gewaehlt()) { const l = new Set([...gewaehlt(), 'pv']); await speichereThemen(l, { heiz: new Set(heizt()), akku: A.akku }); await ordne(); } A.q = null; }];
      return [h('h2', {}, 'Hast du einen Speicher?'), h('div', { class: 'aliste' }, karte(A.akku, 'bolt', 'Ja', 'dann mit Wirkungsgrad und Vollzyklen', () => { A.akku = true; mal(); }, 'pv'), karte(!A.akku, 'sonne', 'Nein', 'dann rechnet die App aus, ob sich einer lohnt', () => { A.akku = false; mal(); }, 'strom'))];
    },
    pvgeraete() {
      const G2 = PLAETZE.filter(([t]) => ['Strom', 'Solaranlage'].includes(t) || (t === 'Speicher' && (hat('akku')))); if (!A.q) { A.q = mitVorschlag(E, G2); A.anlage = { ...E.anlage }; ratDc(A.q, A.anlage, E); }
      const dc = h('div', { class: 'stack' }), malDc = () => dc.replaceChildren(...(hat('akku') ? dcFragen(A.q, A.anlage) : []));
      const wahl = geraeteWahl(G2, A.q, E, malDc); malDc();
      weiter = ['Weiter', async () => { if (!A.q.pv) throw new Error('Wähl aus, was den Ertrag deiner Solaranlage misst.'); await sichereGeraete(G2); }];
      return [h('h2', {}, 'Welche Geräte messen mit?'), h('p', { class: 'soft' }, 'Was dein Energie-Dashboard schon kennt, ist eingetragen. Prüfe es kurz. Die Einspeisung brauchst du für Autarkie und Amortisation.'), wahl, dc];
    },
    pvgeld() {
      A.anlage = A.anlage || { ...E.anlage }; const pr = preisFelder(['pv']);
      weiter = ['Weiter', async () => { await pr.sichern(); await api('PUT', 'api/einstellungen', { anlage: A.anlage }); }];
      return [h('h2', {}, 'Was hat sie gekostet, was bringt sie ein?'), h('p', { class: 'soft' }, 'Alles freiwillig. Ohne Kosten gibt es keine Amortisation, ohne Leistung keinen Vergleich des Ertrags.'), anlageFelder(A.anlage), h('div', { class: 'cols' }, pr.felder), warum('Ohne Einspeisevergütung, etwa beim Balkonkraftwerk, lässt du das Feld leer. Den Strompreis nimmt die App aus Einstellungen, Preise.')];
    },
    heizgeraete() {
      const G2 = heizGruppen(); if (!A.q) A.q = mitVorschlag(E, G2);
      weiter = ['Weiter', async () => { if (!G2.some(([t, , l]) => t !== 'Außentemperatur' && l.some(([k]) => A.q[k]))) throw new Error('Wähl mindestens ein Gerät deiner Heizung aus.'); await sichereGeraete(G2); }];
      return [h('h2', {}, 'Was misst deine Heizung?'), geraeteWahl(G2, A.q, E), h('div', { class: 'row' }, btn('Zähler oder Vorrat von Hand anlegen', () => gehe('zaehler'), { cls: 'small', ic: 'plus' })), warum('Tankstand und Pelletvorrat legst du als Zähler von Hand an. Danach kannst du sie hier auswählen. Mit der Außentemperatur vergleicht die App deinen Verbrauch bei gleichem Wetter.')];
    },
    heizpreise() {
      const pr = preisFelder(heizt()); weiter = ['Weiter', pr.sichern];
      return [h('h2', {}, 'Was kostet die Energie?'), pr.felder.length ? h('div', { class: 'cols' }, pr.felder) : h('p', {}, 'Für Elektroheizungen gilt dein Strompreis aus Einstellungen, Preise. Hier ist nichts weiter einzutragen.'), hat('wp') && warum('Den Wärmepumpentarif trägst du nur ein, wenn sie einen eigenen Zähler und Vertrag hat. Sonst rechnet die App mit deinem normalen Strompreis.'), warum('Für den Verbrauch je m² brauchst du die Wohnfläche. Sie steht unter Einstellungen, Grunddaten.')];
    },
    auswahl() {
      const ort = h('div', { class: 'stack' }, h('p', { class: 'liest' }, 'Passende Berichte werden gesucht')); let wahl = null;
      weiter = ['Berichte anlegen', async () => { if (!wahl) throw new Error('Einen Moment noch.'); if (!wahl.size) throw new Error('Wähl mindestens einen Bericht aus.'); let r = null;
        for (const v of wahl) { const n = await api('POST', `api/vorlagen/${v.id}/fuellen`, { zu: {} }); r = await api('POST', 'api/entwurf', { name: v.name, rubrik: 'Eigene Berichte', ...n, eindeutig: true }); }
        neuGeladen(r.entwuerfe, r.seiten); const e = (await api('PUT', 'api/eingerichtet', { ja: true })).einrichtung; fertigeBasis(e); const art = A.art, anzahl = wahl.size; A = null; fertigSeite(r.entwurf, naechster(e.schritte), anzahl, art); }];
      api('GET', 'api/vorlagen').then((l) => {
        const th = A.art === 'pv' ? ['pv', 'akku'] : heizt(), alle = l.filter((v) => v.id.startsWith('fertig-') && !v.id.startsWith('fertig-seite-') && v.themen.some((t) => th.includes(t)) && v.themen.some((t) => hat(t)) && !v.id.endsWith('heizstrom') && !v.id.endsWith('grundlast')), da = alle.filter((v) => !v.fehlt.length); wahl = new Set(da.filter((v) => !/waermepumpe$/.test(v.id)).slice(0, 3));
        ort.replaceChildren(...[h('div', { class: 'aliste' }, da.map((v) => { const b = karte(wahl.has(v), 'bericht', v.name, v.was, () => { if (wahl.has(v)) wahl.delete(v); else wahl.add(v); b.setAttribute('aria-pressed', String(wahl.has(v))); b.lastChild.classList.toggle('an', wahl.has(v)); }); b.querySelector(':scope > .icon')?.remove(); b.append(h('span', { class: `thaken ${wahl.has(v) ? 'an' : ''}` }, icon('haken'))); return b; })),
          alle.length > da.length && h('div', { class: 'stack' }, h('h3', {}, 'Dafür fehlt noch etwas'), alle.filter((v) => v.fehlt.length).map((v) => h('p', { class: 'small fehltnoch' }, h('b', {}, v.name), h('span', {}, ': '), v.fehlt.map((x) => h('span', {}, x)).reduce((a, x) => (a.length ? [...a, ', ', x] : [x]), []))))].filter(Boolean));
      }).catch((e) => toast(e.message, true));
      return [h('h2', {}, 'Welche Berichte möchtest du?'), h('p', { class: 'soft' }, 'Diese passen zu deinen Geräten. Alle lassen sich danach im Designer ändern.'), ort];
    },
    wahl() {
      const g = gewaehlt(), alleArten = Object.entries(ARTEN), passend = g ? alleArten.filter(([k]) => g.includes(PASSEND[k])) : alleArten, mehr = alleArten.filter((x) => !passend.includes(x));
      const karten = (l) => l.map(([k, [t, u, ic, f]]) => karte(A.art === k, ic, t, u, () => { A = { ...A, art: k, schritt: 1, wert: '', name: '', q: null, anlage: null, akku: undefined, gut: null }; mal(); }, f));
      const liste = karten(passend.length ? passend : alleArten), weitere = passend.length > 0 && mehr.length > 0 && h('details', {}, h('summary', {}, 'Weitere Auswertungen'), h('div', { class: 'aliste' }, karten(mehr)));
      return [h('h2', {}, 'Was willst du auswerten?'), h('div', { class: 'aliste' }, liste), weitere, h('div', { class: 'row' }, btn('Fertige Vorlagen ansehen', () => gehe('vorlagen'), { cls: 'small', ic: 'kopie' }), btn('Leeren Bericht entwerfen', () => gehe('entwerfen'), { cls: 'small', ic: 'edit' }))];
    },
    zaehler() {
      const q = QUELLE[A.art], jetzt = q && E.quellen[q], da = q ? E.auswahl.filter((x) => x.art === PASST[A.art]) : [], name = (i) => E.auswahl.find((x) => x.id === i)?.name || i, liste = h('div', { class: 'aliste' });
      if (!A.wert && jetzt && da.some((x) => x.id === jetzt)) A.wert = jetzt;
      if (q && !A.gut) { A.gut = []; const art = A.art; passende(q, { strom: 'Hauptzähler Strom', gas: 'Gaszähler', wasser: 'Wasserzähler', wagen: 'Ladestrom Wallbox' }[art]).then((l) => { if (A?.art !== art || !l.length) return; A.gut = l.filter((x) => da.some((y) => y.id === x.id)); if (schritte()[A.schritt] === 'zaehler') mal(); }); }
      const grund = (i) => A.gut?.find((x) => x.id === i)?.gruende.join(', ');
      const rang = (x) => (A.gut?.some((y) => y.id === x.id) ? A.gut.findIndex((y) => y.id === x.id) - 100 : 0) + (x.id === E.vorschlag[q] ? 0 : x.id.startsWith('auswertungen:') ? 1 : /heute|gestern|t[aä]g|woche|monat|jahr|daily|today|week|month|year/i.test(`${x.name} ${x.id}`) ? 3 : 2); // Zählerstände vor Tageswerten
      const gute = da.filter((x) => x.id !== A.wert && x.id !== jetzt && (A.gut?.length ? A.gut.some((y) => y.id === x.id) : GUT[A.art]?.test(`${x.name} ${x.id}`))).sort((a, b) => rang(a) - rang(b)).slice(0, 4), zeigen = [...new Set([jetzt && da.some((x) => x.id === jetzt) && jetzt, A.wert, ...gute.map((x) => x.id)].filter(Boolean))];
      const alle = tu(async () => { baum = baum || await api('GET', 'api/werte'); wertSheet(baum, 'Zähler wählen', (w) => { A.wert = w.id; A.name = A.art === 'zaehler' ? w.name : A.name; E.auswahl.push({ id: w.id, name: `${['Statistiken', 'Ohne Gerät'].includes(w.geraet) ? '' : `${w.geraet} `}${w.name}`, art: PASST[A.art] }); mal(); }, (w) => !w.id.startsWith('app:') && w.art === 'summe' && (!q || (PASST[A.art] === 'energie' ? w.einheit === 'kWh' : w.einheit === 'm³'))); });
      const hand = tu(async () => { const D = await zaehlerDaten(), a = D.arten.find((x) => x.id === ZART[A.art]); zaehlerSheet(D, null, async (i) => { Z = null; const z = (await zaehlerDaten()).zaehler.find((x) => x.id === i); ableseSheet(Z, z, null, () => { A.wert = z.statistik; A.name = A.art === 'zaehler' ? z.name : A.name; E.auswahl.push({ id: z.statistik, name: z.name, art: PASST[A.art] }); mal(); }); }, a); });
      fill(liste, zeigen.map((i) => karte(A.wert === i, 'geraet', name(i), i === jetzt ? 'bisher ausgewählt' : grund(i) || (i.startsWith('auswertungen:') ? 'von Hand abgelesen' : 'misst selbst'), () => { A.wert = i; mal(); })), karte(false, 'suche', 'Anderes Gerät suchen', 'aus allen Messwerten in Home Assistant', alle), karte(false, 'kamera', 'Ich lese selbst ab', 'Stand eintippen oder fotografieren', hand));
      weiter = A.wert && ['Weiter', async () => { await themaDazu(); if (q && A.wert !== jetzt && (!jetzt || !da.some((x) => x.id === jetzt))) { await api('PUT', 'api/einstellungen', { quellen: { [q]: A.wert } }); E.quellen[q] = A.wert; fertigeBasis(null); } }];
      return [h('h2', {}, { strom: 'Welcher Zähler misst deinen Strom?', gas: 'Welcher Zähler misst dein Gas?', wasser: 'Welcher Zähler misst dein Wasser?', wagen: 'Was misst den Ladestrom?', zaehler: 'Welchen Zähler willst du auswerten?' }[A.art]), liste, warum(A.art === 'wagen' ? 'Verlangt wird ein eigener Zähler für das Auto, zum Beispiel in der Wallbox. Der Hauszähler reicht nicht.' : 'Misst dein Zähler nicht selbst, tippst du ab und zu den Stand ein. Die App verteilt den Verbrauch dann auf die Tage dazwischen.')];
    },
    preise() {
      const P = Object.fromEntries(T.preise.map((p) => [p.feld, p])), F = { strom: [['s_ap', 'Arbeitspreis in ct/kWh', 100], ['s_gp', 'Grundpreis in €/Monat', 1]], gas: [['g_ap', 'Arbeitspreis in ct/kWh', 100], ['g_gp', 'Grundpreis in €/Monat', 1], ['g_bw', 'Brennwert', 1], ['g_zz', 'Zustandszahl', 1]], wasser: [['w_ap', 'Frischwasser in €/m³', 1], ['w_gp', 'Grundpreis in €/Monat', 1], ['a_ap', 'Abwasser in €/m³', 1]] }[A.art], neu = {}, zeig = (x) => (x ? String(Math.round(x * 1e6) / 1e6).replace('.', KOMMA) : ''); let ab = zeig(T.abschlag[A.art]);
      const lies = (v) => { const x = v === '' ? 0 : liesZahl(v); if (x === null) throw new Error(`„${v}“ ist keine Zahl.`); return x; };
      weiter = ['Weiter', async () => { const preise = Object.fromEntries(Object.entries(neu).map(([k, v]) => [k, lies(v) / F.find((f) => f[0] === k)[2]])); if (!(preise[F[0][0]] ?? P[F[0][0]].wert)) throw new Error('Trag mindestens den Arbeitspreis ein. Er steht auf deiner Rechnung.'); await api('PUT', 'api/tarife', { preise, abschlag: { [A.art]: lies(ab || 0) } }); for (const [k, v] of Object.entries(preise)) P[k].wert = v; T.abschlag[A.art] = lies(ab || 0); }];
      return [h('h2', {}, 'Was kostet es?'), h('p', { class: 'soft' }, 'Die Preise stehen auf deiner letzten Rechnung. Trag sie mit Mehrwertsteuer ein.'), h('div', { class: 'cols' }, F.map(([k, t, f]) => feld(t, h('input', { inputmode: 'decimal', value: neu[k] ?? zeig(P[k].wert * f), oninput: (e) => { neu[k] = e.target.value; } }))), feld('Abschlag in €/Monat', h('input', { inputmode: 'decimal', value: ab, placeholder: 'freiwillig', oninput: (e) => { ab = e.target.value; } }))), warum('Mit dem Abschlag siehst du, ob eine Nachzahlung droht. Preisänderungen trägst du später unter Einstellungen, Preise ein.')];
    },
    wagen() {
      const t = { kennzeichen: T.texte.kennzeichen, ladepunkt_strasse: T.texte.ladepunkt_strasse, ladepunkt_ort: T.texte.ladepunkt_ort }, f = (k, n, p) => feld(n, h('input', { value: t[k], maxlength: 80, placeholder: p, oninput: (e) => { t[k] = e.target.value; } }));
      weiter = ['Weiter', async () => { await api('PUT', 'api/tarife', { texte: t }); Object.assign(T.texte, t); A.brief = true; }];
      return [h('h2', {}, 'Wie wird erstattet?'), h('div', { class: 'aliste' }, [['s_eff', 'Mein Stromtarif mit Grundpreis', 'Preis aus dem Vertrag, Nachweis durch Vertrag oder Rechnung'], ['pauschale', 'Strompreispauschale', '2026: 34 Cent je kWh, kein Preisnachweis nötig'], ['p_ap', 'Vereinbarter Preis', 'Erstattungspreis aus Einstellungen, Preise']].map(([k, n, u]) => karte(A.preis === k, 'euro', n, u, () => { A.preis = k; mal(); }))), h('div', { class: 'cols' }, f('kennzeichen', 'Kennzeichen', ''), f('ladepunkt_strasse', 'Ladepunkt, Straße', ''), f('ladepunkt_ort', 'Ladepunkt, Ort', '')), warum('Tarif oder Pauschale wählst du immer für ein ganzes Kalenderjahr und für alle Firmenwagen. Sprich das vorher mit deinem Arbeitgeber ab.')];
    },
    wohnungen() {
      weiter = G.parteien.length > 0 && ['Weiter', () => {}];
      return [h('h2', {}, 'Auf welche Wohnungen verteilst du?'), G.parteien.length ? h('div', { class: 'liste' }, G.parteien.map((p) => h('div', { class: 'step' }, h('span', { class: 'mark' }, icon('home')), h('span', { class: 'grow' }, h('b', {}, p.name), h('small', {}, [G.kontakte.find((k) => k.id === p.kontakt)?.name || 'kein Mieter', p.flaeche && `${de(p.flaeche, 0)} m²`].filter(Boolean).join(', ')))))) : h('p', { class: 'soft' }, 'Trag zuerst alle Wohnungen im Haus ein, auch leere und selbst bewohnte.'), btn(G.parteien.length ? 'Wohnungen ändern' : 'Wohnungen eintragen', () => gehe('grunddaten', 'haus'), { cls: G.parteien.length ? 'small' : 'main', ic: 'home' }), G.parteien.length > 0 && feld('Kosten verteilen nach', h('select', { onchange: (e) => { A.schluessel = e.target.value; } }, Object.entries(G.schluessel).map(([k, n]) => h('option', { value: k, selected: k === A.schluessel }, n))), 'Maßgeblich ist, was im Mietvertrag steht. Einzelne Kosten kannst du später anders verteilen.'), warum('Danach kommst du über „Neue Auswertung“ genau hierher zurück.')];
    },
    kosten() {
      const l = K.buchungen.filter((b) => !b.stelle || K.stellen.find((s) => s.id === b.stelle)?.art === 'gebaeude'); weiter = ['Weiter', () => {}];
      return [h('h2', {}, 'Welche Kosten gibt es?'), l.length ? h('p', {}, `Eingetragen sind: ${[...new Set(l.map((b) => b.kategorie))].join(', ')}.`) : h('p', { class: 'soft' }, 'Noch nichts eingetragen. Trag Grundsteuer, Versicherung, Müllabfuhr und so weiter ein, dann übernimmt der Bericht die Beträge von selbst. Du kannst auch weitergehen und die Beträge später direkt in die Abrechnung schreiben.'), btn('Kosten eintragen', () => gehe('kosten'), { cls: l.length ? 'small' : 'main', ic: 'plus' }), warum('Heizung und Warmwasser rechnest du nach der Heizkostenverordnung getrennt ab, meist über einen Messdienst.')];
    },
    raeume() { weiter = A.raeume !== 0 && ['Weiter', () => {}]; const los = (n) => { A.raeume = n; mal(); }; if (A.raeume === undefined) { A.raeume = 0; api('GET', 'api/klima/raeume').then((R) => los(R.raeume.length)).catch((e) => toast(e.message, true)); }
      return [h('h2', {}, 'Welche Räume?'), h('p', {}, A.raeume ? `${A.raeume} ${A.raeume === 1 ? 'Raum ist' : 'Räume sind'} ausgewählt.` : 'Die App schlägt dir Räume mit Feuchtesensor und Fensterkontakt vor.'), btn(A.raeume ? 'Räume ändern' : 'Räume auswählen', tu(() => raeumeSheet(los)), { cls: A.raeume ? 'small' : 'main', ic: 'fenster' }), warum('Fensterkontakte zählt die App ab jetzt jeden Tag mit. Luftfeuchte und Temperatur gibt es oft schon rückwirkend.')]; },
    stelle() {
      weiter = A.stelle && ['Weiter', () => {}];
      return [h('h2', {}, 'Um welche Maschine geht es?'), h('div', { class: 'aliste' }, K.stellen.map((s) => karte(A.stelle === s.id, 'werkzeug', s.name, K.arten[s.art], () => { A.stelle = s.id; A.name = s.name; mal(); })), karte(false, 'plus', 'Neue Maschine oder Kostenstelle', 'Name, Stromzähler, Betriebsstunden', () => stelleSheet(K, null, tu(async (i) => { Object.assign(K, await api('GET', `api/kosten?von=${spanne[0]}&bis=${spanne[1]}`)); A.stelle = i; A.name = K.stellen.find((s) => s.id === i)?.name; mal(); })))), warum('Wartung, Reparaturen und Material trägst du unter Kosten ein. Sie erscheinen dann von selbst im Bericht.')];
    },
    bericht() {
      const name = A.name || { strom: 'Mein Strom', gas: 'Mein Gas', wasser: 'Mein Wasser', wagen: 'Ladestrom Firmenwagen', mieter: 'Nebenkosten Mieter', klima: 'Lüften und Raumklima' }[A.art] || 'Mein Bericht'; A.name = name;
      const haken = (k, t) => h('label', {}, h('input', { type: 'checkbox', checked: A.teile.has(k), onchange: (e) => (e.target.checked ? A.teile.add(k) : A.teile.delete(k)) }), t);
      const an = h('select', { onchange: (e) => { if (e.target.value === '+') { e.target.value = A.an; kontaktSheet(null, (k) => { G.kontakte.push(k); A.an = k.id; mal(); }); } else A.an = e.target.value; } }, h('option', { value: '' }, 'Später auswählen'), G.kontakte.map((k) => h('option', { value: k.id, selected: k.id === A.an }, k.name)), h('option', { value: '+' }, 'Neuer Kontakt …'));
      weiter = ['Bericht erstellen', async () => { await themaDazu(); const r = await api('POST', 'api/assistent', { art: A.art, wert: A.wert, teile: [...A.teile], name: A.name, brief: A.brief, an: A.an, preis: A.preis, schluessel: A.schluessel, stelle: A.stelle }); neuGeladen(r.entwuerfe, r.seiten); const e = (await api('PUT', 'api/eingerichtet', { ja: true })).einrichtung; fertigeBasis(e); A = null; fertigSeite(r.entwurf, naechster(e.schritte)); }];
      return [h('h2', {}, 'Was soll in den Bericht?'), feld('Name', h('input', { value: name, maxlength: 60, oninput: (e) => { A.name = e.target.value; } }), 'So steht er danach im Menü.'), ['strom', 'gas', 'wasser'].includes(A.art) && h('div', { class: 'wahl' }, haken('kosten', 'Kosten und Abschlag'), haken('zaehler', 'Zählerstände'), haken('verlauf', 'Verlauf mit Vorjahr'), haken('tabelle', 'Tabelle aller Werte')),
        schalter('Mit Anschreiben', 'Seite 1 mit Briefkopf, Text und Grußformel, ab Seite 2 der Bericht', A.brief, (w) => { A.brief = w; mal(); }), A.brief && [A.art !== 'mieter' && feld('Empfänger', an), !G.absender.name && h('p', { class: 'note' }, 'Dein Absender fehlt noch. Du trägst ihn unter Einstellungen, Grunddaten ein, der Brief übernimmt ihn dann von selbst.')], warum('Alles lässt sich danach im Designer ändern.')];
    },
  };
  function fertigSeite(e, offen, anzahl = 1) {
    const bild = h('div', { class: 'vschau' }, h('p', { class: 'liest' }, 'Vorschau wird erstellt'));
    api('GET', `api/entwurf/${e.id}`).then((x) => api('POST', 'api/vorschau', { entwurf: x, von: spanne[0], bis: spanne[1] })).then((r) => fill(bild, r.seiten.slice(0, 2).map((x, i) => h('img', { src: `data:image/png;base64,${x}`, alt: `Seite ${i + 1}` })))).catch((x) => fill(bild, h('p', { class: 'soft' }, x.message)));
    const pdf = tu(async () => { const r = await api('POST', 'api/berichte', { art: 'eigen', entwurf: e.id, von: spanne[0], bis: spanne[1], formate: ['pdf'] }); await laden(r.dateien[0]); });
    fill(box, h('h2', {}, erst ? 'Dein erster Bericht ist fertig' : 'Dein Bericht ist fertig'), anzahl > 1 ? h('p', {}, `${anzahl} Berichte stehen jetzt im Menü unter „Eigene Berichte“. Hier siehst du den letzten.`) : h('p', {}, `„${e.name}“ steht jetzt im Menü unter „Eigene Berichte“. Den Zeitraum wählst du dort oben auf der Seite.`), bild, h('div', { class: 'row' }, btn('Ansehen', () => gehe(`e:${e.id}`), { cls: 'main', ic: 'chart' }), btn('Als PDF', pdf, { ic: 'download' }), btn('Anpassen', () => gehe('entwurf', e.id), { ic: 'edit' }), offen ? btn('Weiter einrichten', () => gehe('einrichtung'), { ic: 'next' }) : btn('Noch eine Auswertung', () => gehe('neu'), { ic: 'plus' })));
    scrollTo(0, 0);
  }
  fill(main, box); mal();
}

/** Einrichtung: je ausgewähltem Thema ein Schritt, dazu was für Berichte noch fehlt */
const WEITERE = { abschlag: ['Abschläge eintragen', 'Zeigt, ob eine Nachzahlung droht', ['preise']], grunddaten: ['Absender eintragen', 'Für Briefkopf und Abrechnungen', ['grunddaten']], bericht: ['Ersten Bericht erstellen', 'Der Assistent führt dich durch', ['neu']] };
export const schrittliste = (s, gehe) => Object.entries(s).map(([k, ok]) => { const x = THEMEN[k] ? [THEMEN[k][4], THEMEN[k][1], THEMEN[k][5]] : WEITERE[k]; return h('button', { type: 'button', class: 'step', onclick: () => gehe(...x[2]) }, h('span', { class: `mark ${ok ? 'ok' : ''}` }, icon(ok ? 'haken' : 'next')), h('span', { class: 'grow' }, h('b', {}, x[0]), h('small', {}, ok ? 'erledigt' : x[1])), icon('next')); });
/** Der nächste offene Schritt */
export const naechster = (s) => { const k = Object.keys(s).find((x) => !s[x] && THEMEN[x]); return k && THEMEN[k][5]; };
