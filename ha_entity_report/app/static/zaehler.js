// Zähler ohne Sensor: anlegen, ablesen (Hand oder Foto), Verlauf ansehen
import { LANG, LOCALE, lies as liesZahl } from './sprache.js';
import { mitThema } from './themen.js';
import { KOMMA, $, api, btn, de, eur, fill, frage, h, icon, iconBtn, kurztag, mit, schalter, sheet, tag, toast, tu } from './teile.js';
import { diagramm } from './diagramm.js';

const zahlt = (x) => (x === null || x === undefined ? '–' : x.toLocaleString(LOCALE, { maximumFractionDigits: 3 }));
const wann = (s) => `${tag(s.slice(0, 10))}, ${s.slice(11, 16)} Uhr`;
const pfad = (z, r = '') => `api/zaehler/${encodeURIComponent(z.id)}${r}`;
/** Zeitpunkt für das Eingabefeld, in der Zeit dieses Geräts */
const feldzeit = (d) => new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 16);

/** Preise wie auf der Rechnung: Öl und Flüssiggas je 100 Liter, Pellets je Tonne */
const jeMenge = (x) => (x.einheit === 'kg' ? [1000, 'je Tonne'] : x.einheit === 'Rm' ? [1, 'je Raummeter'] : [100, 'je 100 L']);
const preisText = (x, v) => (v === null || v === undefined ? '–' : eur(v * jeMenge(x)[0]));

/** Foto verkleinern, damit es auch unterwegs schnell hochgeladen ist */
async function verkleinern(datei) {
  const url = URL.createObjectURL(datei);
  try {
    const b = new Image(); b.src = url;
    try { await b.decode(); } catch { throw new Error('Dieses Bildformat kann dein Browser nicht lesen.'); }
    const f = Math.min(1, 1800 / Math.max(b.naturalWidth, b.naturalHeight)), c = document.createElement('canvas');
    c.width = Math.round(b.naturalWidth * f); c.height = Math.round(b.naturalHeight * f); c.getContext('2d').drawImage(b, 0, 0, c.width, c.height);
    return await new Promise((ok, no) => { c.toBlob((x) => (x ? ok(x) : no(new Error('Das Foto konnte nicht verarbeitet werden.'))), 'image/jpeg', 0.88); });
  } finally { URL.revokeObjectURL(url); }
}

export async function zaehlerSeite(main, { welcher, zeit, noch, anlegen, bekannt, ordne }) {
  const D = await api('GET', 'api/zaehler'); if (!noch()) return; bekannt?.(D.zaehler);
  const neu = () => zaehlerSeite(main, { welcher, zeit, noch, bekannt, ordne }), geh = (id) => { location.hash = `#/zaehler/${zeit}${id ? `/${encodeURIComponent(id)}` : ''}`; };
  const bearbeiten = (x) => zaehlerSheet(D, x, (i) => (x ? neu() : geh(i))), ablesen = (x, a) => ableseSheet(D, x, a, neu);
  const z = welcher && D.zaehler.find((x) => x.id === welcher);
  fill($('#zaktion'), z ? btn('Alle Zähler', () => geh(), { cls: 'small', ic: 'back' }) : btn('Neuer Zähler', () => bearbeiten(), { cls: 'small main', ic: 'plus' }));
  if (anlegen) bearbeiten();
  if (z) return einzeln(z);
  if (!D.zaehler.length) return fill(main, h('section', { class: 'panel empty' }, h('h2', {}, 'Zähler ohne Sensor von Hand ablesen'), h('p', { class: 'soft', style: 'max-width:46ch' }, 'Strom, Gas, Wasser, Wärme, Heizöl, Betriebsstunden und mehr: Für alles gibt es Vorlagen. Danach fotografierst du den Zähler oder tippst den Stand ein. In Home Assistant erscheint er als Gerät mit eigenen Entitäten.'), btn('Ersten Zähler anlegen', () => bearbeiten(), { cls: 'main', ic: 'plus' })), kiFeld());
  const ber = (id) => D.bereiche.find((b) => b.id === id)?.name;
  fill(main, h('div', { class: 'zkarten' }, D.zaehler.map((x) => h('section', { class: 'panel zkarte' }, h('div', { class: 'row', style: 'flex-wrap:nowrap' }, h('span', { class: 'mark', style: `background:var(--${x.farbe})` }, icon(x.zeichen)), h('div', { class: 'grow' }, h('h3', {}, x.name), h('p', { class: 'small soft' }, [x.artname, ber(x.bereich)].filter(Boolean).join(', '))), iconBtn('next', `${x.name} öffnen`, () => geh(x.id))),
    h('div', {}, h('p', { class: 'stand' }, x.stand === null ? 'Noch kein Stand' : `${zahlt(x.stand)} ${x.einheit}`), h('p', { class: 'small soft' }, x.zeit ? `${wann(x.zeit)}${x.je_tag !== null ? `, ${zahlt(x.je_tag)} ${x.einheit} je Tag` : ''}` : 'Trag den ersten Stand ein.')), btn('Ablesen', () => ablesen(x), { cls: 'main', ic: 'kamera' }))), h('button', { type: 'button', class: 'zneu', onclick: () => bearbeiten() }, icon('plus'), 'Neuer Zähler')), kiFeld());

  function kiFeld() {
    const w = D.ki_wahl === 'aus' || D.ki.some((k) => k.id === D.ki_wahl) ? D.ki_wahl : 'lokal', text = { lokal: 'Das Foto bleibt auf deinem Home Assistant und wird dort gelesen, ohne Internet und ohne Kosten.', aus: 'Fotos dienen nur als Nachweis, den Stand tippst du ein.' }[w] || 'Zum Ablesen geht das Foto über deinen Zugang in Home Assistant an diesen Dienst im Internet. Dabei können dort Kosten entstehen.';
    return h('section', { class: 'panel' }, h('h2', {}, 'Fotoerkennung'), h('label', { class: 'f' }, 'Erkennung durch', h('select', { onchange: tu(async (e) => { await api('PUT', 'api/einstellungen', { ki: e.target.value }); toast('Gespeichert'); neu(); }) }, [['lokal', 'Diese App, ohne Internet'], ...D.ki.map((k) => [k.id, k.name]), ['aus', 'Aus, nur von Hand eintragen']].map(([k, t]) => h('option', { value: k, selected: k === w }, t)))), h('p', { class: 'small soft' }, `${text} Gespeichert wird ein Stand erst, wenn du ihn bestätigst.`));
  }

  function einzeln(x) {
    const alle = Object.keys(x.monate), keys = [];
    if (alle.length) { let [j, m] = alle[0].split('-').map(Number); const e = alle.at(-1); for (;;) { const k = `${j}-${String(m).padStart(2, '0')}`; keys.push(k); if (k >= e) break; m += 1; if (m > 12) { m = 1; j += 1; } } }
    const zeig = keys.slice(-24), je = x.je_tag;
    const l = [...x.ablesungen].reverse(), vergleich = h('section', { class: 'panel' }, h('h2', {}, 'Vergleich mit dem Sensor'), h('p', { class: 'soft' }, l.length < 2 ? 'Ab der zweiten Ablesung siehst du hier, wie genau der Sensor misst.' : 'Wird verglichen …'));
    if (x.vergleich && l.length > 1) api('GET', pfad(x, '/abgleich')).then((A) => {
      const ok = A.filter((a) => a.sensor !== null), ha = ok.reduce((s, a) => s + a.hand, 0), se = ok.reduce((s, a) => s + a.sensor, 0), p = ha ? (se - ha) / ha * 100 : null;
      fill(vergleich, h('h2', {}, 'Vergleich mit dem Sensor'), p === null ? h('p', { class: 'soft' }, 'Der Sensor hat für diese Zeiträume noch keine Werte.') : h('p', {}, h('b', {}, Math.abs(p) < 0.05 ? 'Der Sensor stimmt genau. ' : `Der Sensor misst ${de(Math.abs(p), 1)} % ${p > 0 ? 'zu viel' : 'zu wenig'}. `), Math.abs(p) >= 1 ? `Korrekturfaktor: ${de(ha / se, 4)}` : 'Das liegt im Rahmen üblicher Messgeräte.'),
        h('div', { class: 'tab' }, h('table', {}, h('thead', {}, h('tr', {}, ['Zeitraum', 'Abweichung', `Zähler ${x.einheit}`, `Sensor ${x.einheit}`].map((t) => h('th', {}, t)))), h('tbody', {}, [...A].reverse().map((a) => h('tr', {}, h('td', {}, `${kurztag(a.von.slice(0, 10))} bis ${tag(a.bis.slice(0, 10))}`), h('td', {}, a.prozent === null ? '–' : `${a.prozent > 0 ? '+' : ''}${de(a.prozent, 1)} %`), h('td', {}, de(a.hand, 2)), h('td', {}, de(a.sensor, 2))))))), x.korrektur && h('p', { class: 'small' }, 'Der korrigierte Stand steht am Gerät in Home Assistant und wird alle fünf Minuten erneuert.'), A.some((a) => a.luecken > 2) && h('p', { class: 'small soft' }, 'In mindestens einem Zeitraum fehlen dem Sensor Stundenwerte. Die Abweichung kann daher kommen.'));
    }).catch((e) => fill(vergleich, h('h2', {}, 'Vergleich mit dem Sensor'), h('p', { class: 'soft' }, e.message)));
    fill(main, h('div', { class: 'row' }, h('span', { class: 'mark', style: `background:var(--${x.farbe})` }, icon(x.zeichen)), h('div', { class: 'grow' }, h('h2', {}, x.name), h('p', { class: 'small soft' }, [x.artname, D.bereiche.find((b) => b.id === x.bereich)?.name, x.nummer && `Nr. ${x.nummer}`].filter(Boolean).join(', '))), iconBtn('edit', 'Zähler bearbeiten', () => bearbeiten(x)), iconBtn('trash', 'Zähler löschen', tu(async () => { if (await frage('Zähler löschen?', `${x.name} wird mit allen Ablesungen, Nachweisfotos, Entitäten und der Statistik in Home Assistant endgültig gelöscht.`, 'Löschen')) { await api('DELETE', pfad(x)); toast('Gelöscht'); geh(); } }))),
      h('div', { class: 'facts' }, fact('Stand', mit(x.stand, x.einheit, x.stand % 1 ? 1 : 0), x.zeit ? wann(x.zeit) : 'noch nicht abgelesen'), fact('Je Tag', je === null ? '–' : `${zahlt(je)}`, je === null ? 'ab der zweiten Ablesung' : `${x.einheit} seit der vorletzten Ablesung`), fact('Aufs Jahr gerechnet', je === null ? '–' : mit(je * 365, x.einheit), 'beim aktuellen Verbrauch'), fact('Seit Beginn', mit(x.gesamt, x.einheit, 1), `${l.length} ${l.length === 1 ? 'Ablesung' : 'Ablesungen'}`)),
      btn('Ablesen', () => ablesen(x), { cls: 'main', ic: 'kamera' }), x.sinkt && tanken(x),
      l.length > 1 && h('section', { class: 'panel' }, h('h2', {}, 'Verbrauch je Monat'), diagramm({ keys: zeig, reihen: [{ name: x.artname, farbe: x.farbe, werte: zeig.map((k) => x.monate[k] ?? 0) }], einheit: x.einheit, d: 2, name: `Verbrauch ${x.name}` }), h('p', { class: 'small soft' }, 'Zwischen zwei Ablesungen ist der Verbrauch gleichmäßig verteilt.')),
      x.vergleich && vergleich,
      h('section', { class: 'panel liste' }, h('header', {}, h('h2', {}, 'Ablesungen')), l.length ? l.map((a) => h('div', { class: 'step' }, a.foto ? h('button', { type: 'button', class: 'mini', 'aria-label': 'Foto ansehen', onclick: () => sheet(wann(a.zeit), h('img', { class: 'foto', src: `api/foto/${a.foto}`, alt: `Zähler ${x.name}`, style: 'max-height:70dvh' })) }, h('img', { src: `api/foto/${a.foto}`, alt: '', loading: 'lazy' })) : h('span', { class: 'mark' }, icon('edit')),
        h('span', { class: 'grow' }, h('b', {}, `${zahlt(a.stand)} ${x.einheit}`), h('small', {}, `${wann(a.zeit)}${a.start !== null ? x.sinkt ? `, aufgefüllt auf ${zahlt(a.start)} ${x.einheit}` : `, Zählerwechsel, neu ab ${zahlt(a.start)}` : ''}`), x.auffaellig?.[a.id] && h('small', { class: 'warn' }, `Bitte prüfen: ${x.auffaellig[a.id]}`)), iconBtn('edit', 'Ändern', () => ablesen(x, a)), iconBtn('trash', 'Löschen', tu(async () => { if (await frage('Ablesung löschen?', `Der Stand ${zahlt(a.stand)} ${x.einheit} vom ${wann(a.zeit)} wird endgültig gelöscht.`, 'Löschen')) { await api('DELETE', pfad(x, `/ablesung/${a.id}`)); neu(); } })))) : h('p', { class: 'soft' }, 'Noch keine.')),
      h('details', { class: 'panel' }, h('summary', {}, 'In Home Assistant'), h('div', { class: 'stack' }, h('p', {}, h('b', {}, 'Entität: '), x.entitaet || '–'), h('p', {}, h('b', {}, 'Statistik: '), x.statistik), h('p', {}, h('b', {}, 'Fotos: '), `Medien, auswertungen, ${x.ordner.replace('/', ', ')}`), h('p', { class: 'small soft' }, 'Die Statistik kannst du im Energie-Dashboard auswählen und hier unter Einstellungen, Messgeräte. Dort zählt der Verbrauch rückwirkend an den richtigen Tagen.'))));
  }
  /** Lieferungen mit Preis und Mischpreis */
  function tanken(x) {
    const f = [...x.fuellungen].reverse(), erste = x.ablesungen[0], [, je] = jeMenge(x);
    return [h('section', { class: 'panel liste' }, h('header', {}, h('h2', {}, 'Lieferungen und Preis')),
      h('div', { class: 'facts' }, fact('Mischpreis', preisText(x, x.mischpreis), je), fact('Wert des Vorrats', x.mischpreis === null || x.stand === null ? '–' : eur(x.stand * x.mischpreis), x.mischpreis === null ? 'Preis fehlt noch' : 'zum Mischpreis')),
      f.map((a) => h('div', { class: 'step' }, h('span', { class: 'mark' }, icon('euro')), h('span', { class: 'grow' }, h('b', {}, `${zahlt(a.menge)} ${x.einheit}`, a.betrag !== null && h('span', {}, ` für ${eur(a.betrag)}`)), h('small', {}, `${tag(a.zeit.slice(0, 10))}, davor ${zahlt(a.rest)} ${x.einheit}`), h('small', {}, a.preis === null ? 'Preis fehlt, tippe auf den Stift' : `${preisText(x, a.preis)} ${je}, Mischpreis danach ${preisText(x, a.misch)}`)), iconBtn('edit', 'Ändern', () => ablesen(x, x.ablesungen.find((y) => y.id === a.id))))),
      erste && (erste.getankt || erste.vorpreis) && h('p', { class: 'small soft' }, erste.getankt ? `Vor der ersten Ablesung zuletzt getankt am ${tag(erste.getankt)}.` : 'Preis des ersten Vorrats:', erste.vorpreis ? ` ${preisText(x, erste.vorpreis)} ${je}` : ''),
      !f.length && h('p', { class: 'soft' }, 'Nach dem Tanken tippst du auf „Ablesen“ und schaltest „Wurde aufgefüllt“ ein. Dort trägst du Menge und Preis ein.')),
    x.platz && !x.zaehlt && h('section', { class: 'panel' }, h('h2', {}, 'Für die Heizkosten verwenden'), h('p', { class: 'soft' }, 'Dieser Vorrat zählt noch nicht in deine Auswertungen. Danach rechnet die App den Verbrauch mit dem Mischpreis ab.'), btn('In die Auswertung übernehmen', tu(async () => { await api('PUT', 'api/einstellungen', { quellen: { [x.platz]: x.statistik } }); await mitThema(x.platz); await ordne?.(); toast('Zählt jetzt zu den Heizkosten'); neu(); }), { cls: 'main' }))];
  }
  function fact(t, w, u) { return h('div', { class: 'fact' }, t, h('b', {}, w), h('span', {}, u)); }
}

/** Was sich alles ablesen lässt */
function vorlagen(D, nimm) {
  const d = sheet('Was willst du ablesen?', [...new Set(D.arten.map((a) => a.gruppe))].map((g) => h('div', { class: 'stack', style: 'gap:8px' }, h('h3', {}, g), h('div', { class: 'zvorlagen' }, D.arten.filter((a) => a.gruppe === g).map((a) => h('button', { type: 'button', onclick: () => { d.close(); nimm(a); } }, h('span', { class: 'mark', style: `background:var(--${a.farbe})` }, icon(a.zeichen)), h('span', {}, h('b', {}, a.name), h('small', {}, `${a.was}${a.einheit ? `, ${a.einheit}` : ''}`))))))));
}
/** Zähler anlegen oder ändern. fertig(id) */
export function zaehlerSheet(D, x, fertig, vorgabe) {
  if (!x && !vorgabe) return vorlagen(D, (a) => zaehlerSheet(D, null, fertig, a));
  const w = { id: x?.id, name: x?.name || (vorgabe.id === 'eigen' ? '' : vorgabe.name), einheit: x?.einheit || '', art: x?.art || vorgabe.id, bereich: x?.bereich || '', nummer: x?.nummer || '', nachkomma: x?.nachkomma ?? vorgabe.nachkomma, vergleich: x?.vergleich || '', korrektur: Boolean(x?.korrektur), groesse: x?.groesse ?? null, fuellsensor: x?.fuellsensor || '' }, etagen = [...new Set(D.bereiche.map((b) => b.etage))];
  const eh = h('label', { class: 'f' }, 'Einheit', h('input', { value: w.einheit, maxlength: 12, placeholder: 'Stück, Liter, Fahrten', oninput: (e) => { w.einheit = e.target.value; } })), vgl = h('label', { class: 'f' }), art = () => D.arten.find((q) => q.id === w.art); let sensoren = [];
  const kor = h('div', {}), tankBox = h('div', { class: 'stack' }); let fuell = []; const malTank = () => { const t = ['L', 'kg', 'Rm'].includes(art().einheit); tankBox.hidden = !t; if (t) fill(tankBox, h('label', { class: 'f' }, `So viel passt hinein, in ${art().einheit}`, h('small', {}, 'freiwillig, für den Füllstand in Prozent'), h('input', { inputmode: 'decimal', value: w.groesse === null ? '' : String(w.groesse).replace('.', KOMMA), oninput: (e) => { w.groesse = e.target.value; } })), art().einheit !== 'Rm' && h('label', { class: 'f' }, 'Füllstandsensor', h('small', {}, 'Dann trägt die App den Stand von selbst ein und erkennt, wenn aufgefüllt wurde.'), h('select', { onchange: (e) => { w.fuellsensor = e.target.value; } }, h('option', { value: '' }, 'Keiner, ich lese selbst ab'), fuell.map((s) => h('option', { value: s.id, selected: s.id === w.fuellsensor }, `${s.name} (${s.einheit})`))))); }; api('GET', 'api/fuellsensoren').then((l) => { fuell = l; malTank(); }).catch(() => {}); const malVgl = () => { malTank(); vgl.hidden = !art().messart; fill(kor, w.vergleich && !x?.sinkt && schalter('Korrigierten Sensor anlegen', 'Zählt mit dem Sensor weiter und stimmt nach jeder Ablesung wieder mit dem Zähler überein. Der Sensor selbst bleibt unverändert.', w.korrektur, (y) => { w.korrektur = y; })); eh.hidden = w.art !== 'eigen'; fill(vgl, 'Zum Vergleich mit Sensor', h('small', {}, 'Für Kontrollablesungen: zeigt, wie genau der Sensor misst.'), h('select', { onchange: (e) => { w.vergleich = e.target.value; malVgl(); } }, h('option', { value: '' }, 'Kein Vergleich'), sensoren.filter((s) => art().messart && s.art === art().messart && !s.id.startsWith('auswertungen:')).map((s) => h('option', { value: s.id, selected: s.id === w.vergleich }, s.name ? `${s.name} (${s.id})` : s.id)))); };
  malVgl(); api('GET', 'api/einstellungen').then((E) => { sensoren = E.auswahl; malVgl(); }).catch(() => {});
  const d = sheet(x ? 'Zähler bearbeiten' : 'Neuer Zähler', h('label', { class: 'f' }, 'Name', h('small', {}, 'So heißt auch das Gerät in Home Assistant.'), h('input', { value: w.name, maxlength: 60, placeholder: 'Zähler Gartenwasser', oninput: (e) => { w.name = e.target.value; } })),
    h('label', { class: 'f' }, 'Art', h('select', { disabled: Boolean(x?.ablesungen.length), onchange: (e) => { w.art = e.target.value; w.vergleich = ''; malVgl(); } }, [...new Set(D.arten.map((q) => q.gruppe))].map((g) => h('optgroup', { label: g }, D.arten.filter((q) => q.gruppe === g).map((q) => h('option', { value: q.id, selected: q.id === w.art }, q.einheit ? `${q.name} (${q.einheit})` : q.name)))))), eh,
    h('label', { class: 'f' }, 'Bereich', h('select', { onchange: (e) => { w.bereich = e.target.value; } }, h('option', { value: '' }, 'Kein Bereich'), etagen.map((e) => h('optgroup', { label: e }, D.bereiche.filter((b) => b.etage === e).map((b) => h('option', { value: b.id, selected: b.id === w.bereich }, b.name)))))),
    h('div', { class: 'two' }, h('label', { class: 'f' }, 'Zählernummer', h('input', { value: w.nummer, maxlength: 40, placeholder: 'freiwillig', oninput: (e) => { w.nummer = e.target.value; } })), h('label', { class: 'f' }, 'Nachkommastellen', h('select', { onchange: (e) => { w.nachkomma = e.target.value; } }, [0, 1, 2, 3, 4].map((n) => h('option', { value: n, selected: n === w.nachkomma }, n))))),
    tankBox, vgl, kor, h('p', { class: 'small soft' }, 'Nummer und Nachkommastellen helfen der Fotoerkennung. Am Zähler sind die Nachkommastellen meist rot.'), btn('Speichern', tu(async () => { const r = await api('POST', 'api/zaehler', w); d.close(); toast(x ? 'Gespeichert' : 'Angelegt, auch in Home Assistant'); fertig(r.id); }), { cls: 'main wide' }));
}
/** Stand eintragen, von Hand oder per Foto */
export function ableseSheet(D, x, a, fertig) {
  let foto = null, lauf = 0; const jetzt = feldzeit(new Date());
  const stand = h('input', { class: 'gross', inputmode: 'decimal', autocomplete: 'off', value: a ? String(a.stand).replace('.', KOMMA) : '', placeholder: x.stand === null ? '0' : zahlt(x.stand).replace(/\./g, ''), 'aria-label': `Zählerstand in ${x.einheit}` });
  const zeitp = h('input', { type: 'datetime-local', value: a ? a.zeit.slice(0, 16) : jetzt, max: jetzt }), start = h('input', { inputmode: 'decimal', value: a && a.start !== null ? String(a.start).replace('.', KOMMA) : '0' }), bild = h('div', { class: 'stack' }), sagt = h('div', { class: 'stack', 'aria-live': 'polite' });
  let geprueft = false; const zweifel = h('div', { class: 'stack', role: 'alert' }), neuPruefen = () => { geprueft = false; fill(zweifel); fill(speichern.querySelector('span') || speichern, a ? 'Änderung speichern' : 'Stand speichern'); }; let wechsel = Boolean(a && a.start !== null); const tank = x.sinkt ? tankFelder(x, a, stand, start) : null, wfeld = tank ? tank.feld : h('label', { class: 'f' }, 'Anfangsstand des neuen Zählers', start); wfeld.hidden = !wechsel;
  const titel = h('span', {}), malTitel = () => { fill(titel, `${x.sinkt && wechsel ? 'Stand vor dem Auffüllen' : x.sinkt ? 'Vorrat' : 'Zählerstand'} in ${x.einheit}`); }; malTitel();
  const nimm = async (e) => {
    const f = e.target.files[0], n = ++lauf; e.target.value = ''; if (!f) return;
    try {
      const b = await verkleinern(f); fill(bild, h('img', { class: 'foto', src: URL.createObjectURL(b), alt: 'Aufgenommener Zähler' })); fill(sagt, h('p', { class: 'liest' }, D.ki_wahl === 'aus' ? 'Foto wird gespeichert …' : 'Zählerstand wird gelesen …')); speichern.disabled = true;
      // Ein älteres Bild aus der Mediathek bringt seinen Zeitpunkt mit
      const alt = f.lastModified && Date.now() - f.lastModified > 6e5; if (alt) zeitp.value = feldzeit(new Date(f.lastModified));
      const r = await fetch(pfad(x, '/foto'), { method: 'POST', headers: { 'Content-Type': 'image/jpeg' }, body: b }), j = await r.json().catch(() => null); if (n !== lauf) return;
      if (!r.ok) throw new Error(j?.error || 'Das Foto konnte nicht übertragen werden.');
      foto = j.foto; if (j.stand !== null) stand.value = String(j.stand).replace('.', KOMMA);
      fill(sagt, j.stand !== null && h('p', {}, h('b', {}, `Erkannt: ${zahlt(j.stand)} ${x.einheit}. `), 'Vergleiche den Wert mit dem Foto.'), alt && h('p', { class: 'small soft' }, 'Datum und Uhrzeit stammen vom Foto.'), j.hinweise.map((t) => h('p', { class: 'note' }, t)));
    } catch (er) { if (n === lauf) { fill(sagt, h('p', { class: 'note' }, er.message)); } } finally { if (n === lauf) speichern.disabled = false; }
  };
  const knopf = (t, ic, cap) => h('label', { class: `btn ${cap ? 'main' : ''}` }, icon(ic), h('span', {}, t), h('input', { type: 'file', accept: 'image/*', capture: cap, onchange: nimm }));
  const speichern = btn(a ? 'Änderung speichern' : 'Stand speichern', tu(async () => { const r = await api('POST', pfad(x, '/ablesung'), { geprueft, id: a?.id, stand: stand.value, zeit: new Date(zeitp.value || NaN).getTime() ? zeitp.value : '', wechsel, start: start.value, foto, ...tank?.werte(wechsel) }); if (r.fragen) { geprueft = true; fill(zweifel, h('div', { class: 'note stack' }, h('b', {}, 'Stimmt der Stand?'), r.fragen.map((f) => h('p', {}, f.text)), r.fragen.filter((f) => f.vorschlag !== null).slice(0, 1).map((f) => btn(`Meintest du ${zahlt(f.vorschlag)}?`, () => { stand.value = String(f.vorschlag).replace('.', KOMMA); tank?.neu(); neuPruefen(); }, { cls: 'small', ic: 'edit' })))); fill(speichern.querySelector('span') || speichern, 'Stimmt so, speichern'); zweifel.scrollIntoView({ block: 'nearest' }); return; } d.close(); toast('Gespeichert, auch in Home Assistant'); fertig(); }), { cls: 'main wide' });
  const d = sheet(`${x.name} ${a ? 'ändern' : 'ablesen'}`, h('div', { class: 'two' }, knopf('Foto', 'kamera', 'environment'), knopf('Mediathek', 'bilder')), bild, sagt, h('label', { class: 'f' }, titel, x.stand !== null && !a && h('small', {}, `Zuletzt ${zahlt(x.stand)} am ${tag(x.zeit.slice(0, 10))}`), stand), h('label', { class: 'f' }, 'Abgelesen am', zeitp), schalter(x.sinkt ? 'Wurde aufgefüllt' : 'Zähler wurde gewechselt', x.sinkt ? 'Dann ist oben der Stand vor dem Auffüllen gemeint' : 'Dann ist der Stand oben der letzte des alten Zählers', wechsel, (w) => { wechsel = w; wfeld.hidden = !w; malTitel(); tank?.neu(); }), wfeld, tank?.erste, zweifel, speichern); d.addEventListener('input', () => { if (geprueft) neuPruefen(); });
}
/** Eingaben rund ums Tanken: Menge, Stand danach, Preis oder Rechnungsbetrag. Was sich ausrechnen lässt, füllt sich von selbst. */
function tankFelder(x, a, stand, start) {
  const [f, je] = jeMenge(x), zeig = (v, n = 2) => (v === null || v === undefined || !Number.isFinite(v) ? '' : String(Math.round(v * 10 ** n) / 10 ** n).replace('.', KOMMA)), ein = (v) => h('input', { inputmode: 'decimal', value: v }), z = (e) => (e.value.trim() ? liesZahl(LANG === 'de' && /^\s*\d{1,3}(\.\d{3})+\s*$/.test(e.value) ? e.value.replaceAll('.', '') : e.value) : null); // 3.000 L sind dreitausend
  const menge = ein(zeig(a?.menge)), preis = ein(zeig(a?.preis === undefined || a?.preis === null ? null : a.preis * f)), betrag = ein(zeig(a?.preis && a?.menge ? a.preis * a.menge : null)), sagt = h('p', { class: 'note', 'aria-live': 'polite' });
  let fest = Boolean(a?.start), zuletzt = 'preis'; if (!a?.start) start.value = '';
  const vorher = a ? x.fuellungen.find((y) => y.id === a.id)?.vorher ?? (a.start === null ? x.mischpreis : null) : x.mischpreis;
  const neu = () => {
    const s = z(stand), m = z(menge), alt = istErste && z(vorpreis) ? z(vorpreis) / f : vorher; if (!fest && m !== null) start.value = s === null ? '' : zeig(s + m, 3);
    if (zuletzt === 'preis') betrag.value = m && z(preis) ? zeig(z(preis) / f * m) : ''; else preis.value = m && z(betrag) ? zeig(z(betrag) / m * f) : '';
    const p = zuletzt === 'preis' ? z(preis) / f : m ? z(betrag) / m : 0, r = s || 0; sagt.hidden = !(m && p);
    if (m && p) fill(sagt, alt && r ? `Mischpreis danach: ${eur((r * alt + m * p) / (r + m) * f)} ${je}` : r ? 'Der Preis des Rests ist nicht bekannt. Gerechnet wird mit dem neuen Preis.' : 'Der Tank war leer, es gilt der neue Preis.');
  };
  stand.addEventListener('input', neu); menge.oninput = neu; start.oninput = () => { fest = Boolean(start.value.trim()); }; preis.oninput = () => { zuletzt = 'preis'; neu(); }; betrag.oninput = () => { zuletzt = 'betrag'; neu(); };
  const feld = h('div', { class: 'stack' }, h('div', { class: 'two' }, h('label', { class: 'f' }, `Menge in ${x.einheit}`, menge), h('label', { class: 'f' }, `Stand danach in ${x.einheit}`, start)), h('div', { class: 'two' }, h('label', { class: 'f' }, `€ ${je}`, preis), h('label', { class: 'f' }, 'oder Betrag in €', betrag)), h('p', { class: 'small soft' }, 'Mit Mehrwertsteuer, so wie auf der Rechnung.'), sagt);
  // Nur bei der ältesten Ablesung: Was der Vorrat gekostet hat, der schon da war
  const vorpreis = ein(zeig(a?.vorpreis ? a.vorpreis * f : null)), getankt = h('input', { type: 'date', value: a?.getankt || '', max: feldzeit(new Date()).slice(0, 10) }), istErste = !x.ablesungen.length || x.ablesungen[0].id === a?.id;
  const erste = istErste && h('div', { class: 'two' }, h('label', { class: 'f' }, 'Zuletzt getankt am', h('small', {}, 'freiwillig'), getankt), h('label', { class: 'f' }, `Damals € ${je}`, h('small', {}, 'freiwillig'), vorpreis)); vorpreis.oninput = neu; neu();
  return { feld, erste, neu, werte: (w) => ({ stand: z(stand) ?? stand.value, start: z(start) ?? start.value, ...(w ? { menge: z(menge) ?? menge.value, ...(zuletzt === 'betrag' ? { betrag: z(betrag) ?? betrag.value } : { preis: z(preis) === null ? preis.value : z(preis) / f }) } : {}), ...(istErste ? { getankt: getankt.value, vorpreis: z(vorpreis) === null ? vorpreis.value : z(vorpreis) / f } : {}) }) };
}
