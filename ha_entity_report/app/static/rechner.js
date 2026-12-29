// Rechner für den Baustein „Rechner“: Formel aus Entitäten, Zahlen, Rechenzeichen und Klammern
import { KOMMA } from './sprache.js';
import { btn, de, fill, h, icon, iconBtn, sheet, toast } from './teile.js';
import { jetzt, neueSuche, roh, sucht, suchkopf, trefferBaum } from './suche.js';

const istId = (v) => /^[a-z0-9_]+[.:][a-z0-9_]+$/.test(v || '') && !/^\d+\.\d*$/.test(v), ZEICHEN = { '+': '+', '-': '−', '*': '×', '/': '÷', '(': '(', ')': ')' };
const istZahl = (t) => !(t in ZEICHEN) && !istId(t), wertig = (t) => t !== undefined && !(t in ZEICHEN);
/** Die ältere Form (zwei Werte, eine Rechenart, Faktor) als Formel */
export function terme(z) {
  if (z.terme?.length || !z.a) return [...(z.terme || [])];
  const l = [z.a, { geteilt: '/', mal: '*', plus: '+', minus: '-' }[z.op], ...(z.b === '' ? [] : [z.b])]; return z.faktor !== 1 && z.b !== '' ? ['(', ...l, ')', '*', String(z.faktor)] : l;
}
export const formeltext = (z, name) => terme(z).map((t) => ZEICHEN[t] || (istId(t) ? name(t) : t.replace('.', KOMMA))).join(' ').replaceAll('( ', '(').replaceAll(' )', ')');
/** Hinweis, was an der Formel noch nicht stimmt, sonst leer */
export function pruefe(l) {
  let soll = true, tief = 0;
  for (let i = 0; i < l.length; i += 1) {
    const t = l[i];
    if (t === '(') { if (!soll) return 'Vor einer Klammer fehlt ein Rechenzeichen.'; tief += 1; } else if (t === ')') { if (soll) return 'Vor der schließenden Klammer fehlt ein Wert.'; tief -= 1; if (tief < 0) return 'Es ist eine Klammer zu viel geschlossen.'; } else if (t in ZEICHEN) { if (soll && !(t === '-' && (i === 0 || l[i - 1] === '('))) return 'Hier fehlt ein Wert zwischen den Rechenzeichen.'; soll = true; } else { if (!soll) return 'Zwischen zwei Werten fehlt ein Rechenzeichen.'; soll = false; }
  }
  return !l.length ? 'Zieh eine Entität hierher oder tipp eine Zahl ein.' : soll ? 'Am Ende fehlt noch ein Wert.' : tief ? 'Es fehlt noch eine schließende Klammer.' : '';
}
/** rechne(zeile): Ergebnis vom Server für den Zeitraum der Vorschau */
export function rechnerSheet(alt, { baum, name, rechne, zeitname, fertig }) {
  const z = { name: '', faktor: 1, einheit: '', stellen: 1, hinweis: '', ...alt }; let T = alt ? terme(alt) : [], hier = T.length, einzeln = {}, uhr, lauf = 0; const S = neueSuche(), auf = new Set();
  const einheiten = () => { const m = new Map(); for (const g of baum() || []) for (const d of g.geraete) for (const x of d.werte) m.set(x.id, x.einheit); return [...new Set(T.filter(istId).map((i) => m.get(i) || ''))]; };
  /** Bei reinem Plus und Minus ist die Einheit klar */
  const einheit = () => { const e = einheiten(); return z.einheit || (e.length === 1 && !T.includes('*') && !T.includes('/') ? e[0] : ''); };
  const zeile = () => ({ name: z.name.trim() || 'Ergebnis', terme: T.map((t) => (istZahl(t) ? String(Number(t)) : t)), a: '', op: 'geteilt', b: '', faktor: 1, einheit: einheit(), stellen: z.stellen, hinweis: z.hinweis });
  const feldF = h('div', { class: 'rformel', tabindex: '0', role: 'textbox', 'aria-label': 'Formel' }), aus = h('div', { class: 'raus' }), liste = h('div', { class: 'ebaum rliste' });

  function male() {
    const strich = h('i', { class: 'rstrich' });
    fill(feldF, T.map((t, i) => [i === hier && strich.cloneNode(), h('button', { type: 'button', tabindex: '-1', class: `rteil ${istId(t) ? 'wert' : t in ZEICHEN ? 'op' : 'zahl'}`, 'data-i': String(i), title: istId(t) ? t : null, onpointerdown: (e) => ziehe(e, { von: i }), onclick: (e) => { const r = e.currentTarget.getBoundingClientRect(); hier = e.clientX && e.clientX < r.left + r.width / 2 ? i : i + 1; male(); feldF.focus(); } }, istId(t) ? [h('b', {}, roh(name(t))), h('small', {}, einzeln[t] === undefined ? '…' : einzeln[t] === null ? 'keine Werte' : roh(de(einzeln[t], Math.abs(einzeln[t]) < 100 ? 2 : 0)))] : ZEICHEN[t] || t.replace('.', KOMMA))]), hier >= T.length && strich, !T.length && h('span', { class: 'soft' }, 'Entitäten hierher ziehen'));
    const f = pruefe(T); clearTimeout(uhr); const n = lauf += 1;
    if (f) { fill(aus, h('span', { class: 'soft' }, f)); return; }
    fill(aus, h('span', { class: 'liest' }, 'Wird gerechnet'));
    uhr = setTimeout(async () => { try { const r = await rechne(zeile()); if (n !== lauf) return; const neu = JSON.stringify(einzeln) !== JSON.stringify(r.einzeln); einzeln = r.einzeln || {}; if (neu) { const l = lauf; male(); if (lauf !== l) clearTimeout(uhr); } fill(aus, h('b', {}, r.wert === null ? '–' : roh(`= ${de(r.wert, z.stellen)} ${einheit()}`.trim())), h('small', {}, r.wert === null ? 'Für diesen Zeitraum fehlt ein Wert, oder es wird durch null geteilt.' : zeitname)); } catch (e) { if (n === lauf) fill(aus, h('span', { class: 'warn' }, e.message)); } }, 350);
  }
  const setz = (t) => { T.splice(hier, 0, t); hier += 1; male(); };
  /** Fehlende Rechenzeichen ergänzen: mehrere Entitäten nacheinander ergeben so eine Summe */
  function wert(id, i = hier) { const neu = [id]; if (wertig(T[i - 1]) || T[i - 1] === ')') neu.unshift('+'); if (wertig(T[i]) || T[i] === '(') neu.push('+'); T.splice(i, 0, ...neu); hier = i + neu.length; male(); }
  function taste(t) {
    if (/^[0-9]$/.test(t) || t === ',') { const v = T[hier - 1]; if (v !== undefined && istZahl(v)) { if (t === ',' && v.includes('.')) return; T[hier - 1] = (v === '0' && t !== ',' ? '' : v) + (t === ',' ? '.' : t); male(); } else setz(t === ',' ? '0.' : t); } else if (t === 'weg') { if (!hier) return; const v = T[hier - 1]; if (istZahl(v) && v.length > 1) T[hier - 1] = v.slice(0, -1); else { T.splice(hier - 1, 1); hier -= 1; } male(); } else if (t === 'leer') { T = []; hier = 0; male(); } else setz(t);
  }
  feldF.addEventListener('keydown', (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return; const k = { ':': '/', x: '*', '×': '*', '÷': '/', '.': ',', '−': '-' }[e.key] || e.key;
    if (/^[0-9,+\-*/()]$/.test(k)) taste(k); else if (k === 'Backspace') taste('weg'); else if (k === 'Delete') { T.splice(hier, 1); male(); } else if (k === 'ArrowLeft') { hier = Math.max(0, hier - 1); male(); } else if (k === 'ArrowRight') { hier = Math.min(T.length, hier + 1); male(); } else if (k === 'Home') { hier = 0; male(); } else if (k === 'End') { hier = T.length; male(); } else return; e.preventDefault();
  });
  feldF.addEventListener('click', (e) => { if (e.target === feldF) { hier = T.length; male(); feldF.focus(); } });

  function maleListe() {
    const offen = sucht(S); let n = 0;
    fill(liste, trefferBaum(baum(), S).map((g) => { const o = offen || auf.has(g.name); return [h('button', { type: 'button', class: 'ebereich', 'aria-expanded': String(o), onclick: () => { if (auf.has(g.name)) auf.delete(g.name); else auf.add(g.name); maleListe(); } }, icon('next'), h('span', {}, g.name), h('small', {}, g.geraete.length)), o && h('div', { class: 'ekinder' }, g.geraete.map((d) => d.werte.map((x) => ((n += 1) > 250 ? null : h('button', { type: 'button', class: 'ewert', title: x.id, onpointerdown: (e) => ziehe(e, { id: x.id, name: x.name }), onclick: () => wert(x.id) }, h('span', {}, d.name.trim(), h('small', { style: 'display:block' }, x.name)), jetzt(x))))))]; }));
    if (!liste.children.length) fill(liste, h('p', { class: 'soft small' }, 'Nichts gefunden.'));
  }
  /** Stelle in der Formel unter dem Zeiger */
  function stelle(x, y) {
    let best = null; for (const el of feldF.querySelectorAll('.rteil')) { const r = el.getBoundingClientRect(), dy = y < r.top ? r.top - y : y > r.bottom ? y - r.bottom : 0, m = Math.abs(x - (r.left + r.width / 2)) + dy * 8; if (!best || m < best.m) best = { m, i: Number(el.dataset.i) + (x > r.left + r.width / 2 ? 1 : 0) }; }
    return best ? best.i : 0;
  }
  function ziehe(e, was) {
    if (e.button) return; const x0 = e.clientX, y0 = e.clientY, q = e.currentTarget, finger = e.pointerType === 'touch'; let an = false, geist, ort = null, uhrZ;
    const start = () => { an = true; geist = h('div', { class: 'egeist' }, icon('formel'), 'id' in was ? roh(was.name) : roh(q.innerText.split('\n')[0])); d.append(geist); d.classList.add('zieht'); navigator.vibrate?.(10); };
    const beweg = (p) => {
      if (!an) { const w = Math.hypot(p.clientX - x0, p.clientY - y0); if (finger) { if (w > 9) stopp(); return; } if (w < 5) return; start(); }
      geist.style.translate = `${Math.min(p.clientX + 12, innerWidth - 150)}px ${p.clientY + (finger ? -56 : 12)}px`; const r = feldF.getBoundingClientRect(), drin = p.clientX > r.left - 10 && p.clientX < r.right + 10 && p.clientY > r.top - 14 && p.clientY < r.bottom + 14; ort = drin ? stelle(p.clientX, p.clientY) : null; feldF.classList.toggle('ziel', drin);
      feldF.querySelectorAll('.vor,.nach').forEach((x) => x.classList.remove('vor', 'nach')); if (drin && T.length) (feldF.querySelector(`[data-i="${ort}"]`) || feldF.querySelector(`[data-i="${ort - 1}"]`))?.classList.add(ort < T.length ? 'vor' : 'nach');
    };
    const kein = (t) => { if (an) t.preventDefault(); }, menue = (t) => { if (finger) t.preventDefault(); };
    const stopp = () => { clearTimeout(uhrZ); document.removeEventListener('pointermove', beweg); document.removeEventListener('pointerup', los); document.removeEventListener('pointercancel', stopp); q.removeEventListener('touchmove', kein); q.removeEventListener('contextmenu', menue); geist?.remove(); d.classList.remove('zieht'); feldF.classList.remove('ziel'); an = false; };
    const los = () => {
      const war = an, i = ort; stopp(); if (!war) return; const kl = (t) => { t.stopImmediatePropagation(); t.preventDefault(); }; document.addEventListener('click', kl, true); setTimeout(() => document.removeEventListener('click', kl, true), 60);
      if ('id' in was) { if (i !== null) wert(was.id, i); return; }
      const [t] = T.splice(was.von, 1); if (i !== null) { const zu = i > was.von ? i - 1 : i; T.splice(zu, 0, t); hier = zu + 1; } else hier = was.von; male(); // aus dem Feld gezogen: entfernen
    };
    document.addEventListener('pointermove', beweg); document.addEventListener('pointerup', los); document.addEventListener('pointercancel', stopp); q.addEventListener('touchmove', kein, { passive: false }); q.addEventListener('contextmenu', menue); if (finger) uhrZ = setTimeout(start, 240);
  }
  const NAMEN = { '(': 'Klammer auf', ')': 'Klammer zu', weg: 'Zurück', leer: 'Alles löschen', '/': 'geteilt durch', '*': 'mal', '-': 'minus', '+': 'plus' };
  const tasten = h('div', { class: 'rtasten' }, ['(', ')', 'leer', 'weg', '7', '8', '9', '/', '4', '5', '6', '*', '1', '2', '3', '-', '0', ',', '+'].map((t) => h('button', { type: 'button', class: /^[0-9,]$/.test(t) ? '' : 'op', 'data-t': t, 'aria-label': NAMEN[t] || (t === ',' ? KOMMA : t), onclick: () => { taste(t); if (matchMedia('(min-width:900px)').matches) feldF.focus(); } }, t === 'weg' ? '⌫' : t === 'leer' ? 'C' : t === ',' ? KOMMA : ZEICHEN[t] || t)));
  const f = (t, el, k) => h('label', { class: 'f' }, t, k && h('small', {}, k), el), ein = (k, n, p) => h('input', { value: z[k] || '', maxlength: n, placeholder: p || '', oninput: (e) => { z[k] = e.target.value; if (k === 'einheit') male(); } });
  const d = sheet(alt ? 'Berechnung bearbeiten' : 'Neue Berechnung', h('div', { class: 'rraster' },
    h('div', { class: 'stack rlinks' }, suchkopf(S, baum, maleListe), liste),
    h('div', { class: 'stack' }, f('Bezeichnung', ein('name', 80, 'Stromkosten ohne Auto')), feldF, aus, tasten,
      h('div', { class: 'two' }, f('Einheit', ein('einheit', 20, 'kWh')), f('Nachkommastellen', h('select', { onchange: (e) => { z.stellen = Number(e.target.value); male(); } }, [0, 1, 2, 3, 4].map((x) => h('option', { value: String(x), selected: x === z.stellen }, String(x)))))), f('Erläuterung', ein('hinweis', 160), 'freiwillig'),
      h('p', { class: 'small soft' }, 'Zähler gehen mit ihrem Verbrauch im Zeitraum in die Rechnung ein, Messwerte wie Temperaturen mit dem Mittelwert. Es gilt Punkt vor Strich.'),
      btn('Übernehmen', () => { const m = pruefe(T); if (m) return toast(m, true); if (!z.name.trim()) return toast('Gib der Berechnung noch einen Namen.', true); d.close(); return fertig(zeile()); }, { cls: 'main wide' }))));
  d.classList.add('rechner'); auf.add('Auswertung'); maleListe(); male(); if (matchMedia('(min-width:900px)').matches) feldF.focus();
}
