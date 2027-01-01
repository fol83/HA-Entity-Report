// Interaktive Diagramme ohne fremde Bibliothek: Säulen (gestapelt, mit Vorjahr) und aufsummierter Verlauf
import { T, btn, de, fill, h, kurz, marke } from './teile.js';

const NS = 'http://www.w3.org/2000/svg';
const s = (t, a = {}, ...k) => { const e = document.createElementNS(NS, t); for (const [n, v] of Object.entries(a)) if (v !== null && v !== undefined) e.setAttribute(n, n === 'aria-label' ? T(v) : v); e.append(...k.map((x) => (typeof x === 'string' ? T(x) : x))); return e; };
function achse(m) { const roh = Math.max(m, 1e-6) / 4, g = 10 ** Math.floor(Math.log10(roh)), f = roh / g, st = (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * g; return [st, Math.ceil(m / st - 1e-9) * st]; }
const stellen = (st) => (Math.abs(st - Math.round(st)) < 1e-9 ? 0 : Math.abs(st * 10 - Math.round(st * 10)) < 1e-9 ? 1 : 2);

/**
 * keys: Monate oder Tage, reihen: [{ name, farbe, werte }], vorjahr: [Summe je Schlüssel oder null], einheit, d: Nachkommastellen,
 * art: 'saeulen' (gestapelt), 'gruppe' (nebeneinander), 'linie' (eine Linie je Reihe) oder 'verlauf' (aufsummiert), oeffnen(key): Monat antippen und Tage zeigen, name: Beschreibung für Vorleseprogramme
 */
export function diagramm({ keys, reihen, vorjahrReihen, einheit, d = 2, art = 'saeulen', oeffnen, name, aus = new Set(), hoch, fuellen }) {
  const box = h('div', { class: 'diagramm' }), tipp = h('div', { class: 'tipp', hidden: true }), leg = h('div', { class: 'legende' }), wahl = h('div', { class: 'auswahl' }), el = h('div', { class: 'stack' }, leg, box, wahl);
  let sel = -1, breite = 0, geo;
  const einzeln = art === 'linie' || art === 'gruppe', an = () => reihen.filter((r) => !aus.has(r.name));
  const vj = () => (aus.has('Vorjahr') || !vorjahrReihen ? null : keys.map((_, i) => { const l = vorjahrReihen.filter((_, j) => !aus.has(reihen[j].name)).map((w) => w[i]); return l.length && l.every((x) => x !== null) ? l.reduce((a, b) => a + b, 0) : null; }));
  const summe = (i) => { const l = an().map((r) => r.werte[i]).filter((x) => x !== null); return l.length ? l.reduce((a, b) => a + b, 0) : null; };
  const hatVj = vorjahrReihen?.some((w) => w.some((x) => x !== null));
  const auf = (l) => { let a = 0; return l.map((x) => (x === null ? null : (a += x))); };

  function legende() {
    const p = (n, i) => h('button', { type: 'button', 'aria-pressed': String(!aus.has(n)), onclick: () => { if (aus.has(n)) aus.delete(n); else if (n === 'Vorjahr' || an().length > 1) aus.add(n); legende(); nimm(sel); } }, i, n);
    fill(leg, art !== 'verlauf' && reihen.length > 1 && reihen.map((r) => p(r.name, h('i', { style: `--c:var(--${r.farbe})` }))), hatVj && p('Vorjahr', h('i', { class: 'strich', style: '--c:var(--ink)' })));
    leg.hidden = !leg.firstChild;
  }
  function male() {
    const B = breite, H = hoch || (B < 520 ? 230 : 290), l = 46, o = 14, u = 26; if (!B) return;
    if (einzeln) return maleEinzeln(B, H, l, o, u);
    let v = vj(), g = keys.map((_, i) => summe(i));
    if (art === 'verlauf') { g = auf(g); v = v?.some((x) => x === null) ? null : v && auf(v); }
    const [st, top] = achse(Math.max(1e-6, ...g.map((x) => x || 0), ...(v || []).map((x) => x || 0))), y = (x) => o + (H - o - u) * (1 - x / top), w = (B - l) / keys.length, bb = Math.min(w * 0.68, 46), x0 = (i) => l + i * w + (w - bb) / 2;
    geo = { l, w, g, v, y };
    const svg = s('svg', { viewBox: `0 0 ${B} ${H}`, height: H, role: 'img', tabindex: 0, 'aria-label': `${name}. Mit den Pfeiltasten durch die Werte gehen.` });
    for (let z = 0; z <= top + 1e-9; z += st) { svg.append(s('line', { class: z ? 'gitter' : 'gitter null', x1: l, x2: B, y1: y(z), y2: y(z) }), s('text', { x: l - 8, y: y(z) + 4, 'text-anchor': 'end' }, de(z, stellen(st)))); }
    if (sel >= 0) svg.prepend(s('rect', { class: 'sel', x: l + sel * w, y: o - 8, width: w, height: H - o - u + 8, rx: 8 }));
    const eng = Math.ceil((keys[0].length === 7 ? 30 : 20) / w);
    keys.forEach((k, i) => { if (i % eng === 0) svg.append(s('text', { x: l + (i + 0.5) * w, y: H - 6, 'text-anchor': 'middle' }, kurz(k))); });
    if (art === 'verlauf') {
      const pfad = (w2) => { let auf2 = false; return w2.map((x, i) => { if (x === null) { auf2 = false; return ''; } const t = `${auf2 ? 'L' : 'M'}${l + (i + 0.5) * w} ${y(x)}`; auf2 = true; return t; }).join(''); };
      if (v) svg.append(s('path', { class: 'linie alt', d: pfad(v) }));
      svg.append(s('path', { class: 'linie', style: `stroke:var(--${reihen.length > 1 ? 'ink' : reihen[0].farbe})`, d: pfad(g) }));
      const e = g.findLastIndex((x) => x !== null), p = sel >= 0 && g[sel] !== null ? sel : e;
      if (p >= 0) svg.append(s('circle', { cx: l + (p + 0.5) * w, cy: y(g[p]), r: 5, style: `fill:var(--${reihen.length > 1 ? 'ink' : reihen[0].farbe});stroke:var(--card);stroke-width:2` }));
    } else {
      keys.forEach((_, i) => {
        let a = 0; const teile = an().filter((r) => r.werte[i] > 0);
        teile.forEach((r, j) => { const y1 = y(a + r.werte[i]), hh = Math.max(1, y(a) - y1 - (j ? 0 : 0) - (j < teile.length - 1 ? 2 : 0)), yy = y1 + (j < teile.length - 1 ? 2 : 0), oben = j === teile.length - 1, q = oben ? Math.min(4, bb / 2, hh) : 0; svg.append(s('path', { class: sel >= 0 && sel !== i ? 'matt' : '', style: `fill:var(--${r.farbe})`, d: `M${x0(i)} ${yy + hh}V${yy + q}q0 ${-q} ${q} ${-q}h${bb - 2 * q}q${q} 0 ${q} ${q}V${yy + hh}Z` })); a += r.werte[i]; });
        if (v && v[i] !== null) svg.append(s('line', { class: 'vj', x1: x0(i) - 1, x2: x0(i) + bb + 1, y1: y(v[i]), y2: y(v[i]) }));
      });
    }
    fertig(svg);
  }
  /** Mehrere Linien oder Säulen nebeneinander, auch mit negativen Werten */
  function maleEinzeln(B, H, l, o, u) {
    const R = an(), vor = (r) => (aus.has('Vorjahr') || !vorjahrReihen ? null : vorjahrReihen[reihen.indexOf(r)]), alle = R.flatMap((r) => [...r.werte, ...(vor(r) || [])]).filter((x) => x !== null), linie = art === 'linie';
    let lo = alle.length ? Math.min(...alle) : 0, hi = alle.length ? Math.max(...alle) : 1;
    if (!linie || (lo >= 0 && (lo < hi * 0.6 || fuellen))) lo = Math.min(0, lo); if (!linie) hi = Math.max(0, hi);
    const [st] = achse(hi - lo || Math.abs(hi) || 1); lo = Math.floor(lo / st + 1e-9) * st; hi = Math.ceil(hi / st - 1e-9) * st; if (hi <= lo) hi = lo + st;
    const y = (x) => o + (H - o - u) * (1 - (x - lo) / (hi - lo)), w = (B - l) / keys.length;
    geo = { l, w, y, g: keys.map((_, i) => { const e = R.map((r) => r.werte[i]).filter((x) => x !== null); return e.length ? e[0] : null; }), v: null };
    const svg = s('svg', { viewBox: `0 0 ${B} ${H}`, height: H, role: 'img', tabindex: 0, 'aria-label': `${name}. Mit den Pfeiltasten durch die Werte gehen.` });
    for (let z = lo; z <= hi + st * 1e-6; z += st) svg.append(s('line', { class: Math.abs(z) < st * 1e-6 ? 'gitter null' : 'gitter', x1: l, x2: B, y1: y(z), y2: y(z) }), s('text', { x: l - 8, y: y(z) + 4, 'text-anchor': 'end' }, de(z, stellen(st))));
    if (sel >= 0) svg.prepend(s('rect', { class: 'sel', x: l + sel * w, y: o - 8, width: w, height: H - o - u + 8, rx: 8 }));
    const eng = Math.ceil((keys[0].length === 7 ? 30 : 20) / w); keys.forEach((k, i) => { if (i % eng === 0) svg.append(s('text', { x: l + (i + 0.5) * w, y: H - 6, 'text-anchor': 'middle' }, kurz(k))); });
    const x = (i) => l + (i + 0.5) * w;
    const zuege = (r) => r.reduce((a, z, i) => { if (z === null) a.push([]); else a.at(-1).push([x(i), y(z)]); return a; }, [[]]).filter((a) => a.length), pfad = (a) => a.map((q, i) => `${i ? 'L' : 'M'}${q[0]} ${q[1]}`).join('');
    const bb = Math.min((w * 0.8) / R.length, 34);
    R.forEach((r, j) => {
      const v = vor(r);
      if (linie) {
        if (v) zuege(v).forEach((a) => svg.append(s('path', { class: 'linie alt', style: `stroke:var(--${r.farbe});opacity:.6`, d: pfad(a) })));
        zuege(r.werte).forEach((a) => { if (fuellen && a.length > 1) svg.append(s('path', { style: `fill:var(--${r.farbe});opacity:.16`, d: `${pfad(a)}L${a.at(-1)[0]} ${y(Math.max(lo, 0))}L${a[0][0]} ${y(Math.max(lo, 0))}Z` })); svg.append(s('path', { class: 'linie', style: `stroke:var(--${r.farbe})`, d: pfad(a) })); if (a.length === 1) svg.append(s('circle', { cx: a[0][0], cy: a[0][1], r: 4, style: `fill:var(--${r.farbe})` })); });
        if (sel >= 0 && r.werte[sel] !== null) svg.append(s('circle', { cx: x(sel), cy: y(r.werte[sel]), r: 5, style: `fill:var(--${r.farbe});stroke:var(--card);stroke-width:2` }));
      } else keys.forEach((_, i) => {
        const x1 = x(i) + (j - R.length / 2) * bb, z = r.werte[i];
        if (z !== null) svg.append(s('rect', { class: sel >= 0 && sel !== i ? 'matt' : '', style: `fill:var(--${r.farbe})`, x: x1 + 0.7, width: Math.max(1, bb - 1.4), y: Math.min(y(0), y(z)), height: Math.max(1, Math.abs(y(z) - y(0))), rx: Math.min(3, bb / 4) }));
        if (v && v[i] !== null) svg.append(s('line', { class: 'vj', x1, x2: x1 + bb, y1: y(v[i]), y2: y(v[i]) }));
      });
    });
    fertig(svg);
  }
  function fertig(svg) {
    svg.addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse') zeige(wo(e)); });
    svg.addEventListener('pointerleave', (e) => { if (e.pointerType === 'mouse') sel >= 0 ? zeige(sel) : (tipp.hidden = true); });
    svg.addEventListener('click', (e) => { const i = wo(e); nimm(i === sel ? -1 : i); });
    svg.addEventListener('keydown', (e) => {
      const n = { ArrowRight: sel + 1, ArrowLeft: sel < 0 ? keys.length - 1 : sel - 1, Home: 0, End: keys.length - 1 }[e.key];
      if (n !== undefined) { e.preventDefault(); nimm(Math.max(0, Math.min(keys.length - 1, n)), true); } else if (e.key === 'Escape') nimm(-1, true); else if (e.key === 'Enter' && sel >= 0 && oeffnen && geo.g[sel] !== null) oeffnen(keys[sel]);
    });
    fill(box, svg, tipp);
  }
  const wo = (e) => { const r = box.getBoundingClientRect(); return Math.max(0, Math.min(keys.length - 1, Math.floor((e.clientX - r.left - geo.l) / geo.w))); };
  function nimm(i, tasten) {
    sel = i; male(); if (tasten) box.querySelector('svg').focus();
    if (i < 0) tipp.hidden = true; else zeige(i);
    const g = i >= 0 && geo.g[i] !== null;
    if (einzeln && an().length > 1) return fill(wahl, h('p', { class: 'small soft' }, i < 0 ? 'Tippe auf eine Stelle für Einzelheiten.' : marke(keys[i])), g && oeffnen && btn('Tage ansehen', () => oeffnen(keys[i]), { cls: 'small main', ic: 'chart' }));
    fill(wahl, h('p', { class: 'small soft', 'aria-live': 'polite' }, i < 0 ? (keys[0][0] === 'h' ? 'Tippe auf eine Stunde für Einzelheiten.' : keys[0].length === 4 ? 'Tippe auf ein Jahr für Einzelheiten.' : keys[0].length === 7 ? 'Tippe auf einen Monat für Einzelheiten.' : 'Tippe auf einen Tag für Einzelheiten.') : `${marke(keys[i])}: ${g ? `${de(geo.g[i], d)} ${einheit}` : 'kein Wert'}${art === 'verlauf' && g ? ' seit Beginn' : ''}`), g && oeffnen && btn('Tage ansehen', () => oeffnen(keys[i]), { cls: 'small main', ic: 'chart' }));
  }
  function zeige(i) {
    const { g, v, l, w } = geo; if (i < 0) return;
    const zeile = (n, x, f, c) => h('div', { class: c }, f && h('i', { style: `--c:var(--${f})` }), h('span', {}, n), h('b', {}, x === null ? '–' : `${de(x, d)} ${einheit}`));
    if (einzeln) { const vr = aus.has('Vorjahr') ? null : vorjahrReihen; fill(tipp, h('b', {}, marke(keys[i])), an().map((r) => [zeile(r.name, r.werte[i], r.farbe), vr && vr[reihen.indexOf(r)] && zeile('Vorjahr', vr[reihen.indexOf(r)][i], null, 'soft')])); } else {
    const pz = v && v[i] && g[i] !== null ? (g[i] - v[i]) / v[i] * 100 : null;
    fill(tipp, h('b', {}, marke(keys[i])), art !== 'verlauf' && an().map((r) => zeile(r.name, r.werte[i], r.farbe)), (art === 'verlauf' || an().length > 1) && zeile(art === 'verlauf' ? 'Aufsummiert' : 'Gesamt', g[i], null, 'ges'), v && zeile('Vorjahr', v[i], null, an().length > 1 || art === 'verlauf' ? '' : 'ges'), pz !== null && h('div', {}, h('span', {}, 'Änderung'), h('b', {}, `${pz > 0 ? '+' : ''}${de(pz, 1)} %`))); }
    tipp.hidden = false; const m = l + (i + 0.5) * w, tw = tipp.offsetWidth; tipp.style.translate = `${Math.max(0, Math.min(breite - tw, m + w / 2 + 8 + tw > breite ? m - w / 2 - tw - 8 : m + w / 2 + 8))}px 0`;
  }
  new ResizeObserver(([e]) => { const b = Math.round(e.contentRect.width); if (b && b !== breite) { breite = b; male(); if (sel < 0) nimm(-1); else zeige(sel); } }).observe(box);
  legende();
  return el;
}
export function rang(l, einheit = 'kWh') {
  const m = Math.max(...l.map((x) => Math.abs(x.kwh))) || 1, g = h('div', { class: 'rang' });
  const zeig = (n) => fill(g, l.slice(0, n).map((x) => h('div', {}, h('span', {}, x.name, x.in && h('small', {}, ` in ${x.in}`)), h('b', {}, `${de(x.kwh, x.d ?? (x.kwh < 10 ? 1 : 0))} ${x.einheit ?? einheit}`, x.eur !== undefined && h('small', {}, `  ${de(x.eur, 2)} €`)), h('div', { class: 'spur' }, h('i', { style: `width:${Math.max(0.5, Math.abs(x.kwh) / m * 100)}%${x.farbe ? `;background:var(--${x.farbe})` : ''}` })))), n < l.length && btn(`Alle ${l.length} zeigen`, () => zeig(l.length), { cls: 'small' }));
  zeig(8); return g;
}

/** Ring mit Anteilen: teile [{ name, farbe, wert }] */
export function ring(teile, einheit, d = 1) {
  const t = teile.filter((x) => x.wert > 0), su = t.reduce((a, x) => a + x.wert, 0); if (!su) return h('p', { class: 'soft' }, 'Keine Werte im Zeitraum.');
  let sel = -1, w = 0; const U = 2 * Math.PI * 40, mitte = h('div', { class: 'ringmitte' }), liste = h('div', { class: 'ringliste' });
  const svg = s('svg', { viewBox: '0 0 100 100', role: 'img', 'aria-label': t.map((x) => `${x.name} ${de(x.wert / su * 100, 0)} Prozent`).join(', ') }), bogen = t.map((x, i) => { const a = x.wert / su, l = t.length > 1 ? Math.max(0.5, a * U - 1.2) : U, c = s('circle', { cx: 50, cy: 50, r: 40, style: `stroke:var(--${x.farbe})`, 'stroke-dasharray': `${l} ${U - l}`, 'stroke-dashoffset': -w * U, transform: 'rotate(-90 50 50)' }); w += a; c.addEventListener('click', () => nimm(i === sel ? -1 : i)); c.addEventListener('pointerenter', (e) => e.pointerType === 'mouse' && nimm(i)); return c; });
  svg.append(...bogen); svg.addEventListener('pointerleave', (e) => e.pointerType === 'mouse' && nimm(-1));
  const zeilen = t.map((x, i) => h('button', { type: 'button', onclick: () => nimm(i === sel ? -1 : i) }, h('i', { style: `--c:var(--${x.farbe})` }), h('span', {}, x.name), h('b', {}, `${de(x.wert / su * 100, 0)} %`)));
  function nimm(i) { sel = i; const x = t[i]; fill(mitte, h('b', {}, de(x ? x.wert : su, d)), h('small', {}, einheit)); bogen.forEach((c, j) => c.classList.toggle('matt', i >= 0 && j !== i)); zeilen.forEach((z, j) => z.setAttribute('aria-pressed', String(j === i))); }
  fill(liste, zeilen); nimm(-1); return h('div', { class: 'ring' }, h('div', { class: 'ringbild' }, svg, mitte), liste);
}
