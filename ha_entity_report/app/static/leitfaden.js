// Ausfüllhilfe: Aus dem, was jemand an Unterlagen hat, werden die Angaben für die COP-Schätzung
import { KOMMA, LANG, btn, fill, h, icon, toast, tu } from './teile.js';

// Untergrenze der Energieklasse, Verordnung (EU) Nr. 626/2011: SEER, SCOP
const KLASSE = { 'A+++': [8.5, 5.1], 'A++': [6.1, 4.6], 'A+': [5.6, 4], A: [5.1, 3.4], B: [4.6, 3.1], C: [4.1, 2.8], D: [3.6, 2.5] };
const CC = 2.5; // so rechnet die EU Strom in Primärenergie um, daraus wird aus der Effizienz in % wieder eine Leistungszahl
const zahl = (t, was, lo, hi, muss = true) => {
  const s = String(t ?? '').trim().replace(',', '.');
  if (!s) { if (muss) throw new Error(`Trag noch ein: ${was}`); return null; }
  const x = Number(s); if (!(x >= lo && x <= hi)) throw new Error(`${was}: Dieser Wert passt hier nicht. Bitte prüf die Zahl.`);
  return x;
};
const rund = (x) => Math.round(x * 100) / 100;

/** g wird direkt gefüllt, danach läuft fertig(). zuFeldern() springt zu den Herstellerangaben. */
export function leitfaden(g, { fertig, zuFeldern }) {
  const wasser = g.art === 'wasser', heizt = wasser ? g.nutzung !== 'warmwasser' : g.zweck !== 'kuehlen', kuehlt = !wasser && g.zweck !== 'heizen', warm = wasser && g.nutzung !== 'heizung';
  const W = {}, box = h('div', { class: 'stack' });
  const num = (k, t, platz, u) => h('label', { class: 'f' }, t, u && h('small', {}, u), h('input', { inputmode: 'decimal', value: W[k] ?? '', placeholder: `${LANG === 'de' ? 'z. B.' : 'e.g.'} ${platz.replace(',', KOMMA)}`, oninput: (e) => { W[k] = e.target.value; } }));
  const wahl = (k, t, l) => { W[k] ??= l[0][0]; return h('label', { class: 'f' }, t, h('select', { onchange: (e) => { W[k] = e.target.value; } }, l.map(([w, n]) => h('option', { value: w, selected: w === W[k] }, n)))); };
  const zwei = (...x) => h('div', { class: 'two' }, x), text = (t) => h('p', { class: 'small' }, t), leise = (t) => h('p', { class: 'small soft' }, t);
  const nimm = (fn, t = 'Werte übernehmen') => btn(t, tu(() => { fn(); toast('Übernommen, die Felder sind ausgefüllt'); fertig(); }), { cls: 'main' });
  const setz = (quelle, punkte) => { g.quelle = quelle; if (punkte) { g.modell = ''; g.punkte = punkte; } };
  const cop = (kw, w, was) => { const c = rund(kw * 1000 / w); if (!(c >= 1.2 && c <= 8)) throw new Error(`${was}: Aus kW und Watt ergibt sich ${String(c).replace('.', KOMMA)}. Das kann nicht stimmen, bitte prüf beide Zahlen.`); return c; };

  const split = {
    label: ['Energielabel oder kurzes Datenblatt', 'mit SEER, SCOP und kW', () => [
      text('Auf dem Label steht links das Kühlen (SEER) und rechts das Heizen (SCOP). Im Datenblatt heißen die kW „Auslegungslast“, Pdesignc oder Pdesignh.'),
      heizt && text('Beim Heizen gibt es bis zu drei Spalten. Nimm „Mittel“ oder „Average“, auf dem Label die grüne Zone. „Wärmer“ gilt für Südeuropa und wäre zu gut.'),
      heizt && zwei(num('scop', 'SCOP (Mittel)', '4,0'), num('ph', 'kW beim Heizen', '4,2')), kuehlt && zwei(num('seer', 'SEER', '7,0'), num('pc', 'kW beim Kühlen', '5,3')),
      nimm(() => { const s = heizt && zahl(W.scop, 'SCOP', 1, 15), p = heizt && zahl(W.ph, 'kW beim Heizen', 0.3, 60, false), c = kuehlt && zahl(W.seer, 'SEER', 1, 40), q = kuehlt && zahl(W.pc, 'kW beim Kühlen', 0.3, 60, false); if (heizt) Object.assign(g.heiz, { saison: s, last: p }); if (kuehlt) Object.assign(g.kuehl, { saison: c, last: q }); setz(''); })]],
    blatt: ['Ausführliches Datenblatt', 'mit COPd und EERd je Außentemperatur', () => [
      text('Das ist die genaueste Grundlage. Such die Tabelle „Angaben nach Verordnung (EU) Nr. 206/2012“, oft auf der letzten Seite der Anleitung oder unter „Ökodesign“ auf der Herstellerseite.'),
      h('ul', { class: 'small', style: 'display:grid;gap:6px;padding-left:20px' }, ['COPd: Leistungszahl beim Heizen, bei −7, 2, 7 und 12 °C außen', 'Pdh: Heizleistung in kW, an denselben vier Punkten', 'EERd: Leistungszahl beim Kühlen, bei 35, 30, 25 und 20 °C außen', 'Pdc: Kühlleistung in kW, an denselben vier Punkten'].map((t) => h('li', {}, t))),
      text('Beim Heizen gilt wieder die Spalte „Mittel“. Fehlen einzelne Werte, lass sie leer. Ab zwei Punkten rechnet die App damit.'),
      btn('Zu den Feldern', () => { fertig(); zuFeldern(); }, { cls: 'main' })]],
    schild: ['Typenschild oder Shopseite', 'mit Leistung in kW und Stromaufnahme in Watt', () => [
      text('Nimm die Nennwerte, nicht die Höchstwerte. Steht dort eine Spanne wie 5275 (1934 bis 6271), gilt die Zahl vor der Klammer.'),
      heizt && zwei(num('hk', 'Heizleistung in kW', '5,58'), num('hw', 'Stromaufnahme beim Heizen in Watt', '1630')), kuehlt && zwei(num('kk', 'Kühlleistung in kW', '5,28'), num('kw', 'Stromaufnahme beim Kühlen in Watt', '1550')),
      leise('Die App rechnet daraus den COP und nimmt die übliche Prüfung an: 7 °C außen beim Heizen, 35 °C beim Kühlen.'),
      nimm(() => { const a = heizt && zahl(W.hk, 'Heizleistung in kW', 0.3, 60), b = heizt && zahl(W.hw, 'Stromaufnahme beim Heizen in Watt', 50, 20000), c = kuehlt && zahl(W.kk, 'Kühlleistung in kW', 0.3, 60), d = kuehlt && zahl(W.kw, 'Stromaufnahme beim Kühlen in Watt', 50, 20000), x = heizt && cop(a, b, 'Heizen'), y = kuehlt && cop(c, d, 'Kühlen'); if (heizt) Object.assign(g.heiz, { nenn: x, nennkw: a }); if (kuehlt) Object.assign(g.kuehl, { nenn: y, nennkw: c }); setz(g.quelle === 'annahme' || g.quelle === 'klasse' ? '' : g.quelle); if (heizt && alt.heiz) g.heiz.saison = null; if (kuehlt && alt.kuehl) g.kuehl.saison = null; })]],
    klasse: ['Nur die Energieklasse', 'zum Beispiel A++', () => { const K = Object.keys(KLASSE).map((k) => [k, k]); W.kh ??= 'A+'; W.kc ??= 'A++'; return [
      text('Die App nimmt den schlechtesten Wert, der für die Klasse noch reicht. So wird nichts schöngerechnet.'),
      zwei(heizt && wahl('kh', 'Klasse beim Heizen', K), kuehlt && wahl('kc', 'Klasse beim Kühlen', K)), zwei(heizt && num('ph', 'kW beim Heizen', '4,2', 'falls bekannt'), kuehlt && num('pc', 'kW beim Kühlen', '5,3', 'falls bekannt')),
      nimm(() => { const p = zahl(W.ph, 'kW beim Heizen', 0.3, 60, false), q = zahl(W.pc, 'kW beim Kühlen', 0.3, 60, false); if (heizt) Object.assign(g.heiz, { saison: KLASSE[W.kh][1], last: p }); if (kuehlt) Object.assign(g.kuehl, { saison: KLASSE[W.kc][0], last: q }); setz('klasse'); })]; }],
    nichts: ['Gar nichts davon', 'die App nimmt vorsichtige Werte an', () => [
      text('Such zuerst auf der Seite des Außengeräts nach der Modellnummer und gib sie mit „Datenblatt“ in eine Suchmaschine ein. Meist findest du SEER und SCOP in wenigen Minuten.'),
      text('Klappt das nicht, rechnet die App mit dem Mindestwert, den die EU beim Verkauf verlangt hat. Dein Gerät ist wahrscheinlich besser.'),
      wahl('bj', 'Wann wurde es gekauft?', [['neu', '2014 oder später'], ['alt', '2013'], ['uralt', 'Vor 2013']]), zwei(heizt && num('ph', 'kW beim Heizen', '4,2', 'falls bekannt'), kuehlt && num('pc', 'kW beim Kühlen', '5,3', 'falls bekannt')),
      leise('Vor 2013 gab es keine EU-Mindestwerte. Dafür nimmt die App SCOP und SEER 3,0 an.'),
      nimm(() => { const p = zahl(W.ph, 'kW beim Heizen', 0.3, 60, false), q = zahl(W.pc, 'kW beim Kühlen', 0.3, 60, false), [k, s] = { neu: [q > 6 ? 4.3 : 4.6, 3.8], alt: [3.6, 3.4], uralt: [3, 3] }[W.bj]; if (heizt) Object.assign(g.heiz, { saison: s, last: p }); if (kuehlt) Object.assign(g.kuehl, { saison: k, last: q }); setz('annahme'); }, 'Mit Mindestwerten rechnen')]],
  };
  const alt = { heiz: ['klasse', 'annahme'].includes(g.quelle), kuehl: ['klasse', 'annahme'].includes(g.quelle) };
  const wasserwege = {
    tabelle: ['Leistungstabelle', 'viele Werte je Luft- und Wassertemperatur', () => [
      text('Steht dein Gerät bei „Leistungstabelle“ zur Auswahl, tipp oben auf „Selbst ausfüllen“ und wähl es dort. Dann musst du nichts abtippen.'),
      text('Sonst reichen wenige Werte. Nimm die Zeilen für die größte Leistung (MAX) und trag COP und Heizleistung ein. Die App legt dir die passenden Zeilen an:'),
      leise(warm && heizt ? 'Luft −7, 7 und 20 °C, jeweils mit Wasser 35 und 55 °C' : warm ? 'Luft −7, 7 und 20 °C, jeweils mit Wasser 45 und 55 °C' : 'Luft −7, 2 und 12 °C, jeweils mit Wasser 35 und 45 °C'),
      btn('Zeilen anlegen', () => { const w = warm && heizt ? [35, 55] : warm ? [45, 55] : [35, 45]; setz('', (warm ? [-7, 7, 20] : [-7, 2, 12]).flatMap((luft) => w.map((x) => ({ luft, wasser: x })))); fertig(); zuFeldern(); toast('Jetzt nur noch COP und kW eintragen'); }, { cls: 'main' })]],
    blatt: ['Datenblatt mit Prüfpunkten', 'zum Beispiel A7/W35 oder A2/W35', () => [
      text('A steht für Luft, W für Wasser. A7/W35 heißt: 7 °C Luft, 35 °C Wasser. Bei W30/35 oder W47/55 zählt die zweite Zahl, also 35 oder 55.'),
      warm && text('Beim Warmwasser steht oft „COP nach EN 16147“ mit A7/W10-55 oder A15/W10-55. Trag dann 55 °C beim Wasser ein. Verluste des Speichers sind in diesem Wert schon enthalten.'),
      text('Trag jeden Punkt in eine eigene Zeile ein. kW ist die Heizleistung an diesem Punkt, nicht die Stromaufnahme.'), btn('Zu den Feldern', () => { if (g.modell) { g.modell = ''; } fertig(); zuFeldern(); }, { cls: 'main' })]],
    label: ['Energielabel', 'mit der Effizienz in Prozent', () => [
      text('Die Prozentzahl steht im Produktdatenblatt zum Label. Teilt man sie durch 40, kommt ungefähr die Leistungszahl heraus, so ist sie in der EU festgelegt.'),
      warm && zwei(num('ew', 'Warmwasser-Effizienz in %', '130', 'ηwh, bei mittlerem Klima'), wahl('lw', 'Welche Luft saugt das Gerät an?', [['7', 'Außenluft'], ['20', 'Raumluft']])),
      heizt && zwei(num('e35', 'Raumheizung bei 35 °C in %', '180', 'ηs, für Fußbodenheizung'), num('e55', 'Raumheizung bei 55 °C in %', '135', 'ηs, für Heizkörper')), heizt && leise('Eins von beiden reicht. Steht dort ein SCOP statt Prozent, rechne SCOP mal 40 minus 3.'),
      nimm(() => { const P = []; if (warm) P.push({ luft: Number(W.lw), wasser: 55, cop: rund(zahl(W.ew, 'Warmwasser-Effizienz in %', 40, 300) * CC / 100) }); if (heizt) { const a = zahl(W.e35, 'Raumheizung bei 35 °C in %', 60, 350, false), b = zahl(W.e55, 'Raumheizung bei 55 °C in %', 60, 300, false); if (!a && !b) throw new Error('Trag bei der Raumheizung mindestens einen Wert ein.'); /* im Winterschnitt rund 3 °C draußen, die Heizkurve fährt dann mit 30 oder 41 °C */ if (a) P.push({ luft: 3, wasser: 30, cop: rund((a + 3) * CC / 100) }); if (b) P.push({ luft: 3, wasser: 41, cop: rund((b + 3) * CC / 100) }); } setz('label', P); })]],
    schild: ['Typenschild oder Shopseite', 'mit Heizleistung und Stromaufnahme', () => { W.l ??= '7'; W.w ??= warm ? '55' : '35'; return [
      text('Nimm die Nennwerte, nicht die Höchstwerte. Die Heizleistung ist die große Zahl in kW. Leistung eines Heizstabs zählt nicht mit.'),
      zwei(num('hk', 'Heizleistung in kW', '1,8'), num('hw', 'Stromaufnahme in Watt', '500')), zwei(num('l', 'Lufttemperatur bei der Prüfung', '7'), num('w', 'Wassertemperatur bei der Prüfung', '55')), leise('Steht keine Temperatur dabei, lass die Vorgaben stehen. Sie sind dann eine Annahme.'),
      nimm(() => { const a = zahl(W.hk, 'Heizleistung in kW', 0.1, 100), b = zahl(W.hw, 'Stromaufnahme in Watt', 50, 40000), l = zahl(W.l, 'Lufttemperatur bei der Prüfung', -30, 45), w = zahl(W.w, 'Wassertemperatur bei der Prüfung', 20, 80); setz('schild', [{ luft: l, wasser: w, cop: cop(a, b, 'Heizen'), kw: a }]); })]; }],
    nichts: ['Gar nichts davon', 'die App nimmt vorsichtige Werte an', () => [
      text('Such zuerst nach der Modellnummer auf dem Typenschild, zusammen mit „Datenblatt“ oder „COP A7“. Hersteller müssen diese Angaben veröffentlichen.'),
      text(warm && heizt ? 'Klappt das nicht, nimmt die App COP 2,5 beim Warmwasser und 3,2 beim Heizen an, jeweils bei 7 °C Luft.' : warm ? 'Klappt das nicht, nimmt die App COP 2,5 bei 7 °C Luft und 55 °C Wasser an.' : 'Klappt das nicht, nimmt die App COP 3,2 bei 7 °C Luft und 35 °C Wasser an.'), leise('Das ist eine Annahme und kein Wert deines Geräts.'),
      nimm(() => setz('annahme', [...(warm ? [{ luft: 7, wasser: 55, cop: 2.5 }] : []), ...(heizt ? [{ luft: 7, wasser: 35, cop: 3.2 }] : [])]), 'Mit dieser Annahme rechnen')]],
  };
  const wege = wasser ? wasserwege : split;
  const fehlt = () => h('details', {}, h('summary', {}, 'Mir fehlt ein Sensor'), h('div', { class: 'stack', style: 'margin-top:10px;gap:10px' }, [['Strom:', wasser ? 'Bei einem Gerät mit Stecker reicht eine messende Steckdose, die genug Leistung verträgt. Ist es fest angeschlossen, setzt eine Elektrofachkraft einen Zwischenzähler.' : 'Split-Geräte sind meist fest angeschlossen. Dann setzt eine Elektrofachkraft einen Zwischenzähler in den Verteiler. Ohne Strommessung geht es nicht.'], ['Außentemperatur:', 'Ein Funkthermometer im Schatten ist am besten. Zur Not geht die Temperatur aus einem Wetterdienst, wenn sie in Home Assistant ein eigener Sensor ist.'], [wasser ? 'Wassertemperatur:' : 'Raumtemperatur:', wasser ? 'Lass das Feld leer und trag die Temperatur ein, auf die das Gerät eingestellt ist.' : 'Lass das Feld leer. Die App nimmt dann 20 °C beim Heizen und 25 °C beim Kühlen an.']].map(([a, b]) => h('p', { class: 'small' }, h('b', {}, a), ' ', h('span', {}, b)))));
  const start = () => fill(box, h('div', { class: 'aliste' }, Object.entries(wege).map(([k, [t, u]]) => h('button', { type: 'button', class: 'awahl', 'data-weg': k, onclick: () => zeig(k) }, h('span', { class: 'grow' }, h('b', {}, t), h('small', {}, u)), h('span', { style: 'transform:rotate(180deg);display:grid;opacity:.5' }, icon('back'))))), fehlt());
  const zeig = (k) => { const [t, , inhalt] = wege[k]; fill(box, h('div', { class: 'row' }, h('h3', { class: 'grow' }, t), btn('Andere Unterlagen', start, { cls: 'small' })), inhalt()); };
  start(); return box;
}
