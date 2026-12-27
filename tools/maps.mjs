// Writes js/world/versions.js: for every data file of the game the first 16 digits of its SHA-256. The browser keeps a file under this number, so a changed file is loaded again and an unchanged one never.
// tools/pack.sh calls it. node tools/maps.mjs --list prints the packed files with their names on Cloudflare, one per line: file, name.
import { readdirSync, readFileSync, writeFileSync } from 'node:fs'; import { createHash } from 'node:crypto';
const root = new URL('../', import.meta.url), dir = p => readdirSync(new URL(p, root), { withFileTypes: true }).flatMap(e => e.name[0] === '.' ? [] : e.isDirectory() ? dir(`${p}${e.name}/`) : [p + e.name]);
const all = dir('assets/'), packed = new Set(all.filter(f => f.endsWith('.gz')).map(f => f.slice(0, -3)));
// what js/world/files.js loads: not the pictures that the browser loads by itself, and of a packed file only the packed one
const mine = all.filter(f => /\.(gz|json|bin|webp)$/.test(f) && !packed.has(f)).sort(), V = Object.fromEntries(mine.map(f => [f, createHash('sha256').update(readFileSync(new URL(f, root))).digest('hex').slice(0, 16)]));
if (process.argv[2] === '--list') { const { far } = await import('../js/world/cloud.js'); for (const f of mine) if (far(f, V[f])) console.log(f + '\t' + far(f, V[f])); }
else { const out = new URL('js/world/versions.js', root), t = `// Made by tools/maps.mjs (tools/pack.sh). Do not edit.\nexport default ${JSON.stringify(V, null, 0).replace(/,/g, ',\n')};\n`; let old = ''; try { old = readFileSync(out, 'utf8'); } catch { } if (old !== t) { writeFileSync(out, t); console.log('new versions of the data files written'); } }
