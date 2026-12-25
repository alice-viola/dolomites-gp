// Which ordinary buildings the hand-made landmarks replace -> data/replaces.json (read by build_city.py, build_street.py, build_trees.py)
import { registerHooks } from 'node:module'; import { pathToFileURL } from 'node:url'; import { writeFileSync } from 'node:fs';
const root = new URL('..', import.meta.url); registerHooks({ resolve(s, c, n) { return s === 'three' ? { url: new URL('vendor/three.module.js', root).href, shortCircuit: true, format: 'module' } : n(s, c); }, load(u, c, n) { return u.startsWith('file:') && u.endsWith('.js') ? n(u, { ...c, format: 'module' }) : n(u, c); } });
const ids = new Set(); for (const s of ['centro', 'castello']) for (const l of (await import(new URL(`js/world/landmarks/${s}.js`, root).href)).build({ lod: 1 })) for (const i of l.replaces || []) ids.add(i);
writeFileSync(new URL('data/replaces.json', root), JSON.stringify([...ids])); console.log(ids.size, 'buildings replaced by landmarks');
