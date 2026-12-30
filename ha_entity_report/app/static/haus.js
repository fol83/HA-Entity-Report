// Gezeichnetes Haus, das zeigt, was es wirklich hat: Dach mit Modulen, Wärmepumpe, Kamin, Wallbox, Speicher, Garten
const NS = 'http://www.w3.org/2000/svg';
const s = (t, a = {}, ...k) => { const e = document.createElementNS(NS, t); for (const [n, v] of Object.entries(a)) if (v !== null && v !== undefined && v !== false) e.setAttribute(n, v); e.append(...k.filter(Boolean)); return e; };
const g = (cls, ...k) => s('g', cls ? { class: cls } : {}, ...k), pfad = (d, a) => s('path', { d, ...a }), kasten = (x, y, w, h, a = {}) => s('rect', { x, y, width: w, height: h, ...a });
const fenster = (x, y, w = 34, h = 40, an = true) => g('', kasten(x, y, w, h, { rx: 3, class: an ? 'hglas an' : 'hglas' }), pfad(`M${x + w / 2} ${y}v${h}M${x} ${y + h / 2}h${w}`, { class: 'hsprosse' }));
const fluss = (d, farbe, tempo = 2.2) => g('', pfad(d, { class: 'hrohr' }), pfad(d, { class: 'hstrom', stroke: `var(--${farbe})`, style: `animation-duration:${tempo}s` }));

export function hausbild(p, f = {}) {
  const pv = p.pv?.an, balkon = p.balkon?.an, heiz = new Set(p.heiz || []), auto = (p.auto ? p.auto.an : p.strom?.wallbox) || f.pkw_kwh, akku = p.akku?.an || (p.balkon?.an && p.balkon?.speicher), wohnung = p.art === 'whg', gross = ['mfh', 'whg'].includes(p.art), halle = p.art === 'gewerbe', reihe = ['rh', 'dhh'].includes(p.art);
  const T = gross ? 92 : halle ? 150 : 150, B = 300, L = 210, R = L + B, D = halle ? 118 : gross ? 62 : 74, svg = s('svg', { viewBox: '0 0 720 380', class: 'haus', 'aria-hidden': 'true' });
  svg.append(s('defs', {}, s('linearGradient', { id: 'hhimmel', x1: 0, y1: 0, x2: 0, y2: 1 }, s('stop', { offset: 0, class: 'hh1' }), s('stop', { offset: 1, class: 'hh2' })), s('linearGradient', { id: 'hmodul', x1: 0, y1: 0, x2: 1, y2: 1 }, s('stop', { offset: 0, 'stop-color': '#274b8f' }), s('stop', { offset: 1, 'stop-color': '#13264d' }))),
    kasten(0, 0, 720, 380, { fill: 'url(#hhimmel)' }), g('hsonne', s('circle', { cx: 610, cy: 66, r: 46, class: 'hschein' }), s('circle', { cx: 610, cy: 66, r: 25, class: 'hkern' })),
    g('hwolke', pfad('M70 92a18 18 0 0 1 34-9 14 14 0 0 1 22 10 11 11 0 0 1-3 21H76a13 13 0 0 1-6-22Z')), g('hwolke langsam', pfad('M430 52a13 13 0 0 1 24-6 10 10 0 0 1 16 7 8 8 0 0 1-2 15h-33a9 9 0 0 1-5-16Z')),
    pfad('M0 300c120-34 210-26 330-14s240-22 390-4v98H0Z', { class: 'hhuegel' }), kasten(0, 306, 720, 74, { class: 'hboden' }));
  if (reihe) { const n = (x, w) => g('hnachbar', kasten(x, T, w, 306 - T), pfad(`M${x} ${T}L${x} ${D + 8}h${w}V${T}Z`), kasten(x + w / 2 - 15, T + 40, 30, 36, { class: 'hglas' }), kasten(x + w / 2 - 15, T + 96, 30, 36, { class: 'hglas' })); if (p.art === 'rh') svg.append(n(R, 96)); svg.append(n(L - 96, 96)); }
  // Kamin mit Rauch
  if (['gas', 'oel', 'fluessig', 'pellets', 'kamin'].some((x) => heiz.has(x))) { const x = L + 62, y = D - (halle ? 24 : 2); svg.append(g('hrauch', ...[0, 1, 2].map((i) => s('circle', { cx: x + 10, cy: y - 8, r: 6, style: `animation-delay:${i * 1.3}s` }))), kasten(x, y, 20, halle ? 32 : 62, { class: 'hkamin' }), kasten(x - 3, y - 4, 26, 7, { class: 'hkamin' })); }
  // Baukörper und Dach
  svg.append(kasten(L, T, B, 306 - T, { class: 'hwand' }), kasten(L, 296, B, 10, { class: 'hsockel' }));
  if (gross || halle) { svg.append(kasten(L - 8, T - 12, B + 16, 14, { rx: 3, class: 'hdach' })); if (pv) for (let i = 0; i < 6; i += 1) svg.append(pfad(`M${L + 104 + i * 32} ${T - 13}l12-24h22l-12 24Z`, { fill: 'url(#hmodul)', class: 'hmodul' })); }
  else {
    svg.append(pfad(`M${L - 22} ${T + 4}L${L + 40} ${D}H${R - 40}L${R + 22} ${T + 4}Z`, { class: 'hdach' }));
    if (pv) { const o = D + 9, u = T - 7, xo = (i) => L + 98 + i * 28, xu = (i) => L + 86 + i * 32; for (let r = 0; r < 2; r += 1) for (let i = 0; i < 5; i += 1) { const a = r / 2, b = (r + 1) / 2, x = (j, t) => xo(j) + (xu(j) - xo(j)) * t, y = (t) => o + (u - o) * t; svg.append(pfad(`M${x(i, a) + 1.5} ${y(a) + 1.5}L${x(i + 1, a) - 1.5} ${y(a) + 1.5}L${x(i + 1, b) - 1.5} ${y(b) - 1.5}L${x(i, b) + 1.5} ${y(b) - 1.5}Z`, { fill: 'url(#hmodul)', class: 'hmodul' })); } }
  }
  // Fenster und Tür
  if (gross) for (let e = 0; e < 4; e += 1) for (let i = 0; i < 5; i += 1) { const mein = !wohnung || (e === 1 && i > 1 && i < 4); if (!(e === 3 && i === 2)) svg.append(fenster(L + 20 + i * 56, T + 16 + e * 48, 36, 30, mein && (e + i) % 3 !== 1)); }
  else if (halle) { svg.append(...[0, 1, 2, 3].map((i) => fenster(L + 20 + i * 44, T + 24, 34, 26, i !== 2)), kasten(L + 200, T + 40, 80, 116, { class: 'htor' }), ...[0, 1, 2, 3, 4].map((i) => pfad(`M${L + 200} ${T + 62 + i * 22}h80`, { class: 'hsprosse' }))); }
  else svg.append(fenster(L + 26, T + 22), fenster(L + 86, T + 22, 34, 40, false), fenster(L + 180, T + 22), fenster(L + 240, T + 22), fenster(L + 26, T + 92, 62, 40), fenster(L + 214, T + 92, 60, 40));
  if (wohnung) svg.append(kasten(L + 124, T + 56, 104, 46, { rx: 6, class: 'hmein' }));
  if (!halle) svg.append(kasten(L + 134, 246, 34, 60, { rx: 3, class: 'htuer' }), s('circle', { cx: L + 162, cy: 277, r: 2, class: 'hknauf' }));
  if (balkon) { const x = wohnung ? L + 130 : L + 176, y = wohnung ? T + 98 : T + 66; svg.append(kasten(x - 4, y + 22, 100, 4, { class: 'hsockel' }), ...[0, 1].map((i) => kasten(x + i * 46, y, 42, 22, { rx: 2, fill: 'url(#hmodul)', class: 'hmodul' }))); }
  // Netz, Wasser und Gas kommen von links aus dem Boden
  svg.append(g('hmast', pfad('M64 306V150M44 168h40M50 184h28M64 150l-20 18M64 150l20 18')), fluss(`M64 170C120 200 150 214 ${L} ${halle ? 226 : 232}`, 'strom', 2.4), fluss(`M0 350H${L + 236}V300`, 'wasser', 3.4));
  if (heiz.has('gas') || heiz.has('fern')) svg.append(fluss(`M0 332H${L + 60}V300`, heiz.has('gas') ? 'gas' : 'fw', 3));
  if (pv) svg.append(fluss(`M580 82L${R - 70} ${gross || halle ? T - 24 : D + 22}`, 'strom', 1.5));
  if (akku) svg.append(g('', kasten(L + 188, 250, 30, 48, { rx: 5, class: 'hgeraet' }), ...[0, 1, 2].map((i) => kasten(L + 194, 284 - i * 12, 18, 8, { rx: 2, class: 'hladung', style: `animation-delay:${i * 0.5}s` }))));
  if (heiz.has('wp')) { const x = L - 74; svg.append(kasten(x, 258, 56, 46, { rx: 6, class: 'hgeraet' }), s('circle', { cx: x + 24, cy: 281, r: 17, class: 'hluft' }), g('hrad', pfad(`M${x + 24} 281l-4-14a6 6 0 0 1 9 0ZM${x + 24} 281l14 3a6 6 0 0 1-5 8ZM${x + 24} 281l-10 11a6 6 0 0 1-5-8Z`))); svg.lastChild.style.transformOrigin = `${x + 24}px 281px`; }
  if (p.klima?.an && !(p.klima.geraete.length && p.klima.geraete.every((x) => x.art === 'wasser'))) { const x = R - 4, y = T + 56; svg.append(g('', kasten(x, y + 30, 46, 4, { class: 'hsockel' }), kasten(x + 2, y, 42, 30, { rx: 4, class: 'hgeraet' }), s('circle', { cx: x + 19, cy: y + 15, r: 11, class: 'hluft' }), g('hrad', pfad(`M${x + 19} ${y + 15}l-3-9a4 4 0 0 1 6 0ZM${x + 19} ${y + 15}l9 2a4 4 0 0 1-3 5ZM${x + 19} ${y + 15}l-7 7a4 4 0 0 1-3-5Z`)))); svg.lastChild.lastChild.style.transformOrigin = `${x + 19}px ${y + 15}px`; }
  if (['oel', 'fluessig', 'pellets'].some((x) => heiz.has(x)) && !wohnung) svg.append(g('', kasten(L + 30, 326, 74, 32, { rx: 15, class: 'hgeraet' }), kasten(L + 36, 342, 62, 11, { rx: 5, fill: `var(--${heiz.has('oel') ? 'aw' : heiz.has('fluessig') ? 'gas' : 'waerme'})`, 'fill-opacity': 0.75 }), fluss(`M${L + 67} 326V300`, heiz.has('oel') ? 'aw' : heiz.has('fluessig') ? 'gas' : 'waerme', 2.6)));
  if (heiz.has('kamin')) svg.append(g('hholz', ...[[0, 0], [14, 0], [28, 0], [7, -12], [21, -12], [14, -24]].map(([a, b]) => s('circle', { cx: L - (heiz.has('wp') ? 116 : 52) + a, cy: 299 + b, r: 7 }))));
  if (auto) { const x = R + 58, y = 262; svg.append(kasten(R + 6, 236, 14, 24, { rx: 3, class: 'hgeraet' }), fluss(`M${R + 14} 260C${R + 20} 296 ${x} 292 ${x + 10} ${y + 22}`, 'pkw', 1.7), pfad(`M${x} ${y + 40}v-14c0-6 4-9 10-10l14-15c3-3 6-5 11-5h30c5 0 8 2 11 5l13 14 13 3c6 1 9 5 9 10v12Z`, { class: 'hauto' }), pfad(`M${x + 28} ${y + 16}l10-11c1-1 2-2 4-2h10v13ZM${x + 57} ${y + 16}V3${''}`.replace(/V3$/, `v-13h10c2 0 3 1 4 2l10 11Z`), { class: 'hglas an' }), ...[24, 88].map((a) => g('', s('circle', { cx: x + a, cy: y + 41, r: 10, class: 'hreifen' }), s('circle', { cx: x + a, cy: y + 41, r: 4, class: 'hnabe' })))); }
  if (!wohnung) svg.append(g('hbaum', kasten(118, 268, 8, 38), s('circle', { cx: 122, cy: 250, r: 28 }), s('circle', { cx: 104, cy: 262, r: 18 }), s('circle', { cx: 140, cy: 264, r: 18 })));
  if (p.wasser?.zisterne || p.wasser?.brunnen) svg.append(pfad(`M${R + 20} 336h54v26h-54Z`, { class: 'hgeraet' }), pfad(`M${R + 22} 346q7-5 14 0t14 0 14 0 8 0v14h-50Z`, { fill: 'var(--wasser)', 'fill-opacity': 0.6 }));
  return svg;
}
