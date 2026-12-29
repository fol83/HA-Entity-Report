// Vorlagen aussuchen, Geräte zuordnen, eigene Vorlagen verwalten und weitergeben
import { api, btn, fill, frage, h, icon, iconBtn, schalter, sheet, toast, tu } from './teile.js';
import { wertSheet } from './abrechnung.js';
import { passende } from './passend.js';
import { rubrikwahl, TYPEN } from './entwurf.js';

const TEIL = { bericht: 'Bericht', pdf: 'PDF', excel: 'Excel' };
const vkarte = (v, klick) => h('button', { type: 'button', class: 'vkarte', onclick: klick }, h('span', { class: 'vbild' }, v.typen.slice(0, 3).map((t) => icon((TYPEN[t] || TYPEN.kennzahl)[1]))), h('b', {}, v.name), h('small', {}, v.was || v.teile.map((t) => TEIL[t]).join(', ')));
const vgruppen = (l, klick) => [...new Set(l.map((v) => v.gruppe))].map((g) => h('section', { class: 'stack', style: 'gap:10px' }, h('h2', {}, g), h('div', { class: 'vkarten' }, l.filter((v) => v.gruppe === g).map((v) => vkarte(v, () => klick(v))))));
export async function vorlagenWahl(modus, nimm) { try { const l = (await api('GET', 'api/vorlagen')).filter((v) => modus !== 'excel' || v.teile.includes('excel') || v.teile.includes('bericht')); const d = sheet('Vorlage aussuchen', vgruppen(l, async (v) => { d.close(); try { nimm(await api('GET', `api/vorlagen/${v.id}`)); } catch (e) { toast(e.message, true); } })); } catch (e) { toast(e.message, true); } }
/** Geräte zuordnen, dann die gefüllte Vorlage liefern */
export async function zuordnungSheet(v, { baum, teile, modus, vorweg, knopf, fertig }) {
  const zu = Object.fromEntries(v.plaetze.filter((p) => p.da || p.vorschlag).map((p) => [p.id, p.vorschlag || p.id])), da = [v.bausteine.length && 'bericht', (v.pdf || (teile && v.bausteine.length)) && 'pdf', v.excel && 'excel'].filter(Boolean), rate = new Set(), mit = new Set(teile ? (da.includes(modus) ? [modus] : da.slice(0, 1)) : da), box = h('div', { class: 'stack', style: 'gap:8px' });
  if (!baum) try { baum = await api('GET', 'api/werte'); } catch (e) { toast(e.message, true); }
  const name = (i) => { for (const g of baum || []) for (const d of g.geraete) for (const w of d.werte) if (w.id === i) return `${d.name.trim()} ${w.name}`; return i; };
  const mal = () => fill(box, v.plaetze.map((p) => h('div', { class: `eplatz ${zu[p.id] ? '' : 'leer'}` }, h('button', { type: 'button', class: 'grow', onclick: () => wertSheet(baum, p.name, (w) => { zu[p.id] = w.id; mal(); }, (w) => !p.einheit || w.einheit === p.einheit, { platz: p.id.startsWith('platz:') ? p.id : '', name: p.name }) }, h('small', {}, p.name), h('b', {}, zu[p.id] ? name(zu[p.id]) : 'Antippen zum Auswählen'), h('small', {}, zu[p.id] ? (rate.has(p.id) ? 'Vorschlag, bitte prüfen' : '') : `Wert in ${p.einheit || 'beliebiger Einheit'}`)), zu[p.id] && iconBtn('close', 'Entfernen', () => { delete zu[p.id]; mal(); }))));
  mal();
  // Offene Plätze mit der besten passenden Entität vorbelegen
  Promise.all(v.plaetze.filter((p) => !zu[p.id]).map(async (p) => { const x = (await passende(p.id.startsWith('platz:') ? p.id : '', p.name)).find((y) => y.sicher && (!p.einheit || y.einheit === p.einheit)); if (x && !zu[p.id]) { zu[p.id] = x.id; rate.add(p.id); } })).then(() => rate.size && mal());
  const d = sheet(v.name, v.was && h('p', { class: 'soft' }, v.was), vorweg, teile && da.length > 1 && h('div', { class: 'f' }, 'Was übernehmen?', h('div', { class: 'wahl' }, da.map((t) => h('label', {}, h('input', { type: 'checkbox', checked: mit.has(t), onchange: (e) => (e.target.checked ? mit.add(t) : mit.delete(t)) }), TEIL[t])))), v.plaetze.length > 0 && [h('h3', {}, 'Deine Geräte'), box, h('p', { class: 'small soft' }, 'Was du offen lässt, kannst du später im Designer zuordnen.')],
    btn(knopf, tu(async () => { if (!mit.size) throw new Error('Wähl mindestens einen Teil aus.'); const n = await api('POST', `api/vorlagen/${v.id}/fuellen`, { zu }); await fertig(n, mit); d.close(); }), { cls: 'main wide' }));
}
/** Seite „Vorlagen“ */
export async function vorlagenSeite(main, { passt, noch, gehe, rubriken, neuGeladen, spanne }) {
  let l = await api('GET', 'api/vorlagen'); if (!noch()) return;
  const datei = h('input', { type: 'file', accept: '.json,application/json', hidden: true, onchange: tu(async (e) => { const f = e.target.files[0]; if (!f) return; const r = await fetch('api/vorlagen/einlesen', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: await f.text() }), j = await r.json(); e.target.value = ''; if (!r.ok) throw new Error(j.error || 'Die Datei ließ sich nicht lesen.'); l = j.vorlagen; mal(); toast(`„${j.name}“ steht jetzt unter „Eigene Vorlagen“`); }) });
  const laden = (v, privat) => { const a = h('a', { href: `api/vorlagen/${v.id}/datei${privat ? '?privat=1' : ''}`, download: `Vorlage_${v.name}.json` }); document.body.append(a); a.click(); a.remove(); };
  const zeigeV = tu(async (k) => {
    const v = await api('GET', `api/vorlagen/${k.id}`), bild = h('div', { class: 'vschau' }, h('p', { class: 'liest' }, 'Vorschau wird erstellt')), von = v.zeit === 'monat' ? spanne.monat : spanne.jahr; let privat = false;
    api('POST', 'api/vorschau', { entwurf: { ...v, bausteine: v.bausteine.length ? v.bausteine : (v.excel || v.pdf).blaetter[0].bausteine }, von: von[0], bis: von[1] }).then((r) => fill(bild, r.seiten.slice(0, 3).map((x, i) => h('img', { src: `data:image/png;base64,${x}`, alt: `Vorschau Seite ${i + 1}` })))).catch((e) => fill(bild, h('p', { class: 'soft small' }, e.message)));
    const eigen = !v.id.startsWith('fertig-'), d = sheet(v.name, v.was && h('p', { class: 'soft' }, v.was), bild, btn('Bericht daraus erstellen', () => { d.close(); neu(v); }, { cls: 'main wide', ic: 'plus' }),
      h('details', {}, h('summary', {}, 'Als Datei weitergeben'), h('div', { class: 'stack' }, schalter('Mit persönlichen Angaben', 'Absender, Empfänger, Logo, Zählernummern und eingetragene Angaben', false, (w) => { privat = w; }), h('p', { class: 'small soft' }, 'Deine Geräte werden zu Platzhaltern. Wer die Datei einliest, wählt dort die eigenen aus.'), btn('Datei herunterladen', () => laden(v, privat), { ic: 'download' }))),
      eigen && btn('Vorlage löschen', tu(async () => { if (await frage('Vorlage löschen?', `„${v.name}“ wird gelöscht. Berichte, die du daraus erstellt hast, bleiben erhalten.`, 'Löschen')) { l = await api('DELETE', `api/vorlagen/${v.id}`); d.close(); mal(); } }), { cls: 'danger' }));
  });
  function neu(v) {
    let name = v.name, rubrik = 'Eigene Berichte';
    zuordnungSheet(v, { knopf: 'Anlegen und ansehen', vorweg: h('div', { class: 'stack' }, h('label', { class: 'f' }, 'Name', h('input', { value: name, maxlength: 60, oninput: (e) => { name = e.target.value; } })), rubrikwahl(rubrik, rubriken, (w) => { rubrik = w; })), fertig: async (n) => { const b = n.bausteine.length ? n.bausteine : (n.pdf || n.excel).blaetter[0].bausteine, r = await api('POST', 'api/entwurf', { name, rubrik, ...n, bausteine: b }); neuGeladen(r.entwuerfe); gehe('entwurf', r.entwurf.id, v.pdf ? 'pdf' : null); } });
  }
  let alleV = false;
  const mal = () => { const z = (alleV || !passt ? l : l.filter(passt)).map((v) => (v.fehlt?.length ? { ...v, gruppe: 'Dafür fehlt noch etwas', was: `Es fehlt: ${v.fehlt.join(', ')}` } : v)).sort((a, b) => (a.gruppe === 'Dafür fehlt noch etwas') - (b.gruppe === 'Dafür fehlt noch etwas')); return fill(main, h('div', { class: 'row' }, h('p', { class: 'soft grow', style: 'flex-basis:260px' }, 'Such dir eine Vorlage aus und mach daraus deinen Bericht. Eigene speicherst du im Designer.'), btn('Bericht zusammenstellen', () => gehe('baukasten'), { cls: 'small main', ic: 'bericht' }), btn('Vorlage einlesen', () => datei.click(), { cls: 'small', ic: 'plus' }), datei), vgruppen(z, zeigeV), z.length < l.length && btn('Alle Vorlagen anzeigen', () => { alleV = true; mal(); }, { cls: 'small', ic: 'kopie' })); }; mal();
}
