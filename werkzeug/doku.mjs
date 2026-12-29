// Erzeugt docs/ aus der Hilfe der App und den Touren: node werkzeug/doku.mjs
import fs from 'node:fs';
import { touren } from '../ha_entity_report/app/static/touren-texte.js';
const ort = (f) => new URL(`../${f}`, import.meta.url), lies = (f) => fs.readFileSync(ort(f), 'utf8'), H = 'ha_entity_report/app/static/hilfe';
const DATEIEN = {
  de: ['handbuch.md', 'Handbuch', 'Dieses Handbuch steht auch in der App unter „Einstellungen, Hilfe“, dort mit Suche, geführten Touren und zum Drucken.', 'Schritt für Schritt erklärt'],
  en: ['manual.md', 'Manual', 'This manual is also in the app under “Settings, Help”, with search, guided tours and printing.', 'Explained step by step'],
};
const VERSION = lies('ha_entity_report/config.yaml').match(/^version: "?([\w.-]+)/m)[1];
const bilder = (t) => t.replace(/^!\[([^\]]*)\]\(([^)]+)\)$/gm, (_, a, f) => `<a href="../${H}/${f}"><img src="../${H}/${f}" alt="${a}" width="640"></a>`);
for (const [sp, [datei, titel, vor, schritte]] of Object.entries(DATEIEN)) {
  const W = sp === 'de' ? {} : JSON.parse(lies(`ha_entity_report/app/sprachen/${sp}.json`));
  const G = lies(`${H}/${sp}.md`).split(/^# /m).slice(1).map((g) => { const [kopf, ...l] = g.split(/^## /m); return [kopf.trim(), l.map((t) => { const i = t.indexOf('\n'), m = t.slice(0, i).match(/^\[([\w-]+)\] (.*)$/); return [m[1], m[2], bilder(t.slice(i + 1).trim())]; })]; });
  G.splice(1, 0, [schritte, Object.entries(touren((s) => W[s] ?? s)).map(([k, t]) => [`tour-${k}`, t.name, t.schritte.map((s, i) => `${i + 1}. ${s.text}`).join('\n')])]);
  fs.writeFileSync(ort(`docs/${datei}`), `# HA Entity Report: ${titel}\n\nVersion ${VERSION}. ${vor}\n\n${G.map(([g, l]) => [`- **${g}**`, ...l.map(([id, n]) => `  - [${n}](#${id})`)].join('\n')).join('\n')}\n\n${G.map(([g, l]) => `## ${g}\n\n${l.map(([id, n, x]) => `<a name="${id}"></a>\n### ${n}\n\n${x}`).join('\n\n')}`).join('\n\n')}\n`);
}
console.log(`${Object.keys(DATEIEN).length} Dokumente`);
