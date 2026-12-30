// Grunddaten: Absender, Kontakte, Objekt und Wohnungen. Dazu die Auswahl der Textbausteine
import { KOMMA, api, btn, fill, frage, h, icon, iconBtn, seg, sheet, toast, tu } from './teile.js';

const feld = (t, el, z) => h('label', { class: 'f' }, t, z && h('small', {}, z), el);
const komma = (v) => (v === null || v === undefined ? '' : String(v).replace('.', KOMMA));
let G = null;
/** Einmal geladen, von allen Seiten benutzt */
export const holeGrunddaten = async (neu) => { if (!G || neu) G = await api('GET', 'api/grunddaten'); return G; };
const sichere = async (teil) => { G = { ...G, ...(await api('PUT', 'api/grunddaten', teil)) }; return G; };
const id = () => Math.random().toString(36).slice(2, 10);

/** Kontakt anlegen oder ändern. fertig(kontakt) */
/** Eigene Adresse für den Briefkopf, ohne die Seite zu verlassen */
export function absenderSheet(D, fertig) {
  const a = { ...D.absender }, t = (k, n, platz, mehr = {}) => h('label', { class: 'f' }, n, h('input', { value: a[k], placeholder: platz, maxlength: 80, oninput: (e) => { a[k] = e.target.value; }, ...mehr }));
  const d = sheet('Meine Adresse', h('p', { class: 'soft' }, 'Sie steht im Briefkopf und im Sichtfenster des Umschlags.'), t('name', 'Name oder Firma', 'Erika Mustermann', { autocomplete: 'name' }), t('strasse', 'Straße und Hausnummer', 'Musterstraße 12', { autocomplete: 'street-address' }), h('div', { class: 'two plz' }, t('plz', 'PLZ', '12345', { inputmode: 'numeric', autocomplete: 'postal-code' }), t('ort', 'Ort', 'Musterstadt', { autocomplete: 'address-level2' })), h('div', { class: 'two' }, t('telefon', 'Telefon', 'freiwillig', { autocomplete: 'tel' }), t('email', 'E-Mail', 'freiwillig', { autocomplete: 'email' })),
    btn('Speichern', tu(async () => { if (!a.name.trim()) throw new Error('Bitte trag einen Namen ein.'); G = await api('PUT', 'api/grunddaten', { absender: a }); d.close(); toast('Gespeichert, gilt ab jetzt in allen Berichten'); await fertig(); }), { cls: 'main wide' }));
}
export async function kontaktSheet(alt, fertig) {
  await holeGrunddaten(); const k = { id: id(), rolle: 'arbeitgeber', anrede: '', ...alt };
  const t = (f, n, platz, mehr = {}) => h('input', { value: k[f] || '', maxlength: n, placeholder: platz, oninput: (e) => { k[f] = e.target.value; }, ...mehr });
  const d = sheet(alt ? 'Kontakt bearbeiten' : 'Neuer Kontakt', feld('Art', h('select', { onchange: (e) => { k.rolle = e.target.value; } }, Object.entries(G.rollen).map(([r, n]) => h('option', { value: r, selected: r === k.rolle }, n)))),
    feld('Name oder Firma', t('name', 80, 'Musterfirma GmbH')), feld('Zusatz', t('zusatz', 80, 'z. Hd. Lohnbuchhaltung')), feld('Straße und Hausnummer', t('strasse', 80, '')), h('div', { class: 'two plz' }, feld('PLZ', t('plz', 12, '', { inputmode: 'numeric' })), feld('Ort', t('ort', 60, ''))),
    feld('Anrede im Brief', t('anrede', 120, 'Sehr geehrte Damen und Herren,')), feld('Kunden- oder Personalnummer', t('nummer', 60, 'freiwillig')), feld('E-Mail', t('email', 80, 'freiwillig', { type: 'email' })),
    btn('Speichern', tu(async () => { if (!k.name?.trim()) throw new Error('Bitte gib einen Namen ein.'); await sichere({ kontakte: alt ? G.kontakte.map((x) => (x.id === k.id ? k : x)) : [...G.kontakte, k] }); d.close(); fertig?.(k); }), { cls: 'main wide' }));
}

/** Unterschrift mit Finger oder Maus zeichnen */
function zeichenSheet(fertig) {
  const c = h('canvas', { width: 900, height: 340, class: 'zeichnen', 'aria-label': 'Feld für die Unterschrift' }), x = c.getContext('2d'); let an = false, leer = true, letzte = null;
  Object.assign(x, { lineWidth: 6, lineCap: 'round', lineJoin: 'round', strokeStyle: '#14213d' });
  const ort = (e) => { const r = c.getBoundingClientRect(); return [(e.clientX - r.left) / r.width * 900, (e.clientY - r.top) / r.height * 340]; };
  c.onpointerdown = (e) => { e.preventDefault(); an = true; letzte = ort(e); c.setPointerCapture(e.pointerId); };
  c.onpointermove = (e) => { if (!an) return; const p = ort(e); x.beginPath(); x.moveTo(...letzte); x.lineTo(...p); x.stroke(); letzte = p; leer = false; };
  c.onpointerup = c.onpointercancel = () => { an = false; };
  const d = sheet('Unterschrift zeichnen', h('p', { class: 'soft' }, 'Unterschreib mit dem Finger oder der Maus.'), c, h('div', { class: 'two' }, btn('Noch einmal', () => { x.clearRect(0, 0, 900, 340); leer = true; }), btn('Übernehmen', tu(async () => {
    if (leer) throw new Error('Das Feld ist noch leer.');
    // Leeren Rand abschneiden
    const b = x.getImageData(0, 0, 900, 340).data; let l = 900, r = 0, o = 340, u = 0; for (let j = 0; j < 340; j += 1) for (let i = 0; i < 900; i += 1) if (b[(j * 900 + i) * 4 + 3] > 20) { l = Math.min(l, i); r = Math.max(r, i); o = Math.min(o, j); u = Math.max(u, j); }
    const z = h('canvas', { width: r - l + 13, height: u - o + 13 }); z.getContext('2d').drawImage(c, l - 6, o - 6, z.width, z.height, 0, 0, z.width, z.height); await fertig(z.toDataURL('image/png')); d.close();
  }), { cls: 'main' })));
}
/** Bilddatei auf höchstens 700 Bildpunkte verkleinern */
export async function bildLesen(f) { const b = await createImageBitmap(f), m = Math.min(1, 700 / Math.max(b.width, b.height)), c = h('canvas', { width: Math.round(b.width * m), height: Math.round(b.height * m) }); c.getContext('2d').drawImage(b, 0, 0, c.width, c.height); const u = c.toDataURL('image/png'); if (u.length > 390000) throw new Error('Das Bild ist zu groß. Nimm ein einfacheres.'); return u; }

/** Seite „Grunddaten“ */
export async function grunddatenSeite(main, { noch, haus: mitHaus = true, teil = 'ich' }) {
  await holeGrunddaten(true); if (!noch()) return;
  let welcher = teil; const oben = h('div'), box = h('div', { class: 'stack', style: 'gap:16px' });
  const mal = () => { fill(oben, seg([['ich', 'Absender'], ['kontakte', 'Kontakte'], (mitHaus || welcher === 'haus') && ['haus', 'Haus und Wohnungen']].filter(Boolean), welcher, (k) => { welcher = k; mal(); }, 'Grunddaten')); fill(box, { ich, kontakte, haus }[welcher]()); };
  function ich() {
    const a = { ...G.absender }, t = (f, n, platz = '', mehr = {}) => h('input', { value: a[f], maxlength: n, placeholder: platz, oninput: (e) => { a[f] = e.target.value; }, ...mehr });
    const setz = async (f, w) => { G.absender = a; await sichere({ absender: { ...a, [f]: w } }); toast('Gespeichert'); mal(); };
    const datei = h('input', { type: 'file', accept: 'image/png,image/jpeg,image/webp', hidden: true, onchange: tu(async (e) => { if (e.target.files[0]) await setz('logo', await bildLesen(e.target.files[0])); }) });
    return [h('div', { class: 'cols' }, h('section', { class: 'panel' }, h('h2', {}, 'Absender'), feld('Name oder Firma', t('name', 80, '', { autocomplete: 'name' })), feld('Zusatz', t('zusatz', 80, 'freiwillig')), feld('Straße und Hausnummer', t('strasse', 80, '', { autocomplete: 'street-address' })), h('div', { class: 'two plz' }, feld('PLZ', t('plz', 12, '', { inputmode: 'numeric' })), feld('Ort', t('ort', 60))), h('div', { class: 'two' }, feld('Telefon', t('telefon', 40, 'freiwillig', { type: 'tel' })), feld('E-Mail', t('email', 80, 'freiwillig', { type: 'email' })))),
      h('div', { class: 'stack', style: 'gap:16px' }, h('section', { class: 'panel' }, h('h2', {}, 'Für Rechnungen und Nachzahlungen'), feld('IBAN', t('iban', 42, 'freiwillig')), feld('Bank', t('bank', 60, 'freiwillig')), feld('Steuernummer', t('steuernummer', 40, 'freiwillig'))),
        h('section', { class: 'panel' }, h('h2', {}, 'Logo und Unterschrift'), h('div', { class: 'gbild' }, a.logo ? h('img', { src: a.logo, alt: 'Logo' }) : h('span', { class: 'soft' }, 'Kein Logo'), btn(a.logo ? 'Ändern' : 'Logo wählen', () => datei.click(), { cls: 'small' }), a.logo && iconBtn('trash', 'Logo entfernen', tu(() => setz('logo', '')))), datei,
          h('div', { class: 'gbild' }, a.schrift ? h('img', { src: a.schrift, alt: 'Unterschrift', class: 'papier' }) : h('span', { class: 'soft' }, 'Keine Unterschrift'), btn(a.schrift ? 'Neu zeichnen' : 'Zeichnen', () => zeichenSheet((u) => setz('schrift', u)), { cls: 'small', ic: 'edit' }), a.schrift && iconBtn('trash', 'Unterschrift entfernen', tu(() => setz('schrift', '')))), h('p', { class: 'small soft' }, 'Die Unterschrift erscheint nur, wenn du sie im Baustein „Grußformel“ einschaltest. Ob ein Bild statt einer echten Unterschrift genügt, entscheidet der Empfänger.')))),
    h('div', { class: 'savebar' }, btn('Speichern', tu(async () => { await sichere({ absender: a }); toast('Gespeichert, gilt ab jetzt in allen Berichten'); }), { cls: 'main' }))];
  }
  function kontakte() {
    const weg = (k) => iconBtn('trash', 'Löschen', tu(async () => { if (await frage('Kontakt löschen?', `${k.name} wird gelöscht. Berichte an diesen Kontakt haben danach keinen Empfänger.`, 'Löschen')) { await sichere({ kontakte: G.kontakte.filter((x) => x.id !== k.id) }); mal(); } }));
    return h('section', { class: 'panel liste' }, h('header', {}, h('h2', {}, 'Kontakte'), btn('Neuer Kontakt', () => kontaktSheet(null, mal), { cls: 'small main', ic: 'plus' })), G.kontakte.length ? G.kontakte.map((k) => h('div', { class: 'step' }, h('span', { class: 'mark' }, icon('person')), h('button', { type: 'button', class: 'grow blank', onclick: () => kontaktSheet(k, mal) }, h('b', {}, k.name), h('small', {}, [G.rollen[k.rolle], k.ort].filter(Boolean).join(', '))), weg(k))) : h('p', { class: 'soft' }, 'Trag hier Arbeitgeber, Mieter oder Versorger ein. Im Briefkopf wählst du sie dann nur noch aus.'));
  }
  function haus() {
    const o = { ...G.objekt }, S = [['flaeche', 'Wohnfläche', 'm²'], ['personen', 'Personen', ''], ['einheiten', 'Wohneinheiten', ''], ['anteile', 'Miteigentumsanteile', '']], t = (x, f, n, platz = '', num) => h('input', { value: num ? komma(x[f]) : x[f] || '', maxlength: n, placeholder: platz, inputmode: num ? 'decimal' : null, oninput: (e) => { x[f] = e.target.value; } });
    const zeile = (p) => h('div', { class: 'step' }, h('button', { type: 'button', class: 'grow blank', onclick: () => wohnung(p) }, h('b', {}, p.name), h('small', {}, [G.kontakte.find((k) => k.id === p.kontakt)?.name || 'kein Mieter', p.flaeche !== null && `${komma(p.flaeche)} m²`, p.personen !== null && `${komma(p.personen)} ${p.personen === 1 ? 'Person' : 'Personen'}`, p.voraus && `${komma(p.voraus)} € im Monat`].filter(Boolean).join(', '))), iconBtn('trash', 'Löschen', tu(async () => { if (await frage('Wohnung löschen?', `„${p.name}“ fehlt danach in der Verteilung.`, 'Löschen')) { await sichere({ parteien: G.parteien.filter((x) => x.id !== p.id) }); mal(); } })));
    function wohnung(alt) {
      const p = { id: id(), name: '', kontakt: '', flaeche: null, personen: null, einheiten: 1, anteile: null, voraus: null, ...alt };
      const mieter = h('select', { onchange: (e) => { p.kontakt = e.target.value; if (e.target.value === '+') { p.kontakt = ''; e.target.value = ''; kontaktSheet(null, (k) => { p.kontakt = k.id; mieter.append(h('option', { value: k.id }, k.name)); mieter.value = k.id; }); } } }, h('option', { value: '' }, 'Leerstand oder selbst bewohnt'), G.kontakte.map((k) => h('option', { value: k.id, selected: k.id === p.kontakt }, k.name)), h('option', { value: '+' }, 'Neuer Kontakt …'));
      const d = sheet(alt ? 'Wohnung bearbeiten' : 'Neue Wohnung', feld('Bezeichnung', t(p, 'name', 60, 'Erdgeschoss links')), feld('Mieter', mieter), h('div', { class: 'two' }, S.map(([f, n, e]) => feld(e ? `${n} in ${e}` : n, t(p, f, 12, f === 'anteile' ? 'freiwillig' : '', true)))), feld('Vorauszahlung im Monat in €', t(p, 'voraus', 12, '', true)),
        btn('Speichern', tu(async () => { await sichere({ parteien: alt ? G.parteien.map((x) => (x.id === p.id ? p : x)) : [...G.parteien, p] }); d.close(); mal(); }), { cls: 'main wide' }));
    }
    const su = (f) => G.parteien.reduce((x, p) => x + (p[f] || 0), 0);
    return h('div', { class: 'cols' }, h('section', { class: 'panel liste' }, h('header', {}, h('h2', {}, 'Wohnungen'), btn('Neue Wohnung', () => wohnung(), { cls: 'small main', ic: 'plus' })), G.parteien.length ? [G.parteien.map(zeile), h('p', { class: 'small soft' }, `Zusammen ${komma(su('flaeche'))} m², ${komma(su('personen'))} Personen. Leere und selbst bewohnte Wohnungen gehören dazu, damit die Verteilung stimmt.`)] : h('p', { class: 'soft' }, 'Nur nötig, wenn du Kosten auf mehrere Wohnungen verteilst. Dann rechnet die App die Anteile nach Fläche, Personen oder Einheiten aus.')),
      h('section', { class: 'panel' }, h('h2', {}, 'Haus'), feld('Bezeichnung', t(o, 'name', 80, 'freiwillig')), feld('Straße und Hausnummer', t(o, 'strasse', 80, 'wie beim Absender')), h('div', { class: 'two plz' }, feld('PLZ', t(o, 'plz', 12)), feld('Ort', t(o, 'ort', 60))), h('div', { class: 'two' }, feld('Wohnfläche in m²', t(o, 'flaeche', 12, '', true)), feld('Personen', t(o, 'personen', 6, '', true))), btn('Haus speichern', tu(async () => { await sichere({ objekt: o }); toast('Gespeichert'); mal(); }), { cls: 'main' })));
  }
  fill(main, oben, box); mal();
}

/** Textbaustein aussuchen. nimm(text) */
export async function textSheet(nimm, jetzt = '') {
  let l = await api('GET', 'api/texte'), such = ''; const box = h('div', { class: 'stack' }), offen = new Set(l[0]?.eigen ? ['Eigene Texte', 'Laden am Wohnort'] : ['Laden am Wohnort']);
  const mal = () => {
    const w = such.toLowerCase().split(/\s+/).filter(Boolean), t = l.filter((x) => w.every((s) => `${x.gruppe} ${x.name} ${x.text}`.toLowerCase().includes(s)));
    fill(box, [...new Set(t.map((x) => x.gruppe))].map((g) => { const auf = w.length > 0 || offen.has(g); return h('div', { class: 'stack', style: 'gap:8px' }, h('button', { type: 'button', class: 'ebereich', 'aria-expanded': String(auf), onclick: () => { if (offen.has(g)) offen.delete(g); else offen.add(g); mal(); } }, icon('next'), h('span', {}, g), h('small', {}, t.filter((x) => x.gruppe === g).length)),
      auf && t.filter((x) => x.gruppe === g).map((x) => h('div', { class: 'tbaustein' }, h('button', { type: 'button', class: 'blank grow', onclick: () => { d.close(); nimm(x.text); } }, h('b', {}, x.name), h('span', {}, x.text), x.hinweis && h('small', {}, x.hinweis)), x.eigen && iconBtn('trash', 'Löschen', tu(async () => { await holeGrunddaten(); await sichere({ texte: G.texte.filter((y) => y.id !== x.id) }); l = await api('GET', 'api/texte'); mal(); }))))); }), !t.length && h('p', { class: 'soft' }, 'Dazu gibt es keinen Text.'));
  };
  const d = sheet('Textbaustein einfügen', h('div', { class: 'esuche' }, icon('suche'), h('input', { type: 'search', placeholder: 'Suchen', 'aria-label': 'Textbaustein suchen', oninput: (e) => { such = e.target.value; mal(); } })), box, h('p', { class: 'small soft' }, 'Wörter in geschweiften Klammern füllt die App aus. Die Texte zum Laden richten sich nach dem BMF-Schreiben vom 11.11.2025. Sie sind keine Steuer- oder Rechtsberatung. Ob dein Fall passt, klärst du mit Arbeitgeber, Finanzamt oder Steuerberater.'),
    jetzt.trim() && btn('Aktuellen Text als Baustein speichern', () => { let n = ''; const s = sheet('Eigener Textbaustein', feld('Name', h('input', { maxlength: 80, oninput: (e) => { n = e.target.value; } })), btn('Speichern', tu(async () => { if (!n.trim()) throw new Error('Bitte gib einen Namen ein.'); await holeGrunddaten(); await sichere({ texte: [...G.texte, { id: id(), name: n, text: jetzt }] }); l = await api('GET', 'api/texte'); offen.add('Eigene Texte'); s.close(); mal(); toast('Gespeichert'); }), { cls: 'main wide' })); }, { cls: 'small', ic: 'plus' }));
  mal();
}
