// Reads the game's data files. The big ones (.bin, .bc1) also exist packed (.gz, made by tools/pack.sh), about half the size: the public page takes those, localhost takes the plain ones that the tools write.
import { ROAD, own, CLIFF } from './place.js'; import V from './versions.js'; import { FAR, far } from './cloud.js';
const LOCAL = globalThis.location?.hostname === 'localhost', early = new Map(), open = new Map(), redo = new Set(), wait = ms => new Promise(r => setTimeout(r, ms));
export const bytes = { got: 0, need: 0, get again() { return redo.size; } }; // for the loading bar: bytes of the big files, and files that are being asked for again
export const loading = () => open.size; // files under way
export const at = u => new URL('../../' + u, import.meta.url); // path from the folder of the game, wherever it is served

// Now and then a request never gets an answer, and the browser would wait for ever. When nothing at all arrives for 6 seconds, every open file is asked for again.
// All files share one watch, because a slow connection sends them one after the other. It counts ticks and not time, because a busy computer is not a silent connection.
let quiet = 0, clock = 0; const tick = () => { if (!open.size) { clearInterval(clock); clock = quiet = 0; } else if (++quiet > 24) { quiet = 0; for (const stop of open.values()) stop.abort(); } };
const spare = u => u.replace(/^https:\/\/([^./]+)\.github\.io\/([^/]+)\//, 'https://raw.githubusercontent.com/$1/$2/main/'); // the same file from the repository, if the page's own server stays silent

// The game keeps its data files itself: Safari loads them again at every change of the race. A file is kept under its version (versions.js), and only when its content has that number, so a changed file never meets an old one.
// Not on localhost, where the tools write new files all the time. Without storage (private window, disk full) everything comes over the network as before.
const HOME = String(at('')), store = LOCAL || !globalThis.caches ? Promise.resolve() : caches.open('maps').catch(() => { }), id = p => `${HOME}${p}?v=${V[p]}`;
const pathOf = u => { const p = String(u).startsWith(HOME) ? String(u).slice(HOME.length) : ''; return Object.hasOwn(V, p) ? p : ''; };
const kept = async p => { try { return await Promise.race([store.then(c => c?.match(id(p))).then(r => r?.arrayBuffer()), wait(3000)]); } catch { } };
const keep = (p, b) => { if (!globalThis.crypto?.subtle) return; const r = new Response(b), h = crypto.subtle.digest('SHA-256', b); store.then(async c => { if (c && V[p] === [...new Uint8Array(await h)].map(x => x.toString(16).padStart(2, '0')).join('').slice(0, 16)) await c.put(id(p), r); }).catch(() => { }); };
const drop = p => store.then(c => c?.delete(id(p))).catch(() => { });
store.then(async c => { const now = new Set(Object.keys(V).map(id)); for (const q of await c?.keys() || []) if (!now.has(q.url)) await c.delete(q); }).catch(() => { }); // old versions go
const unpack = async b => b[0] === 31 && b[1] === 139 ? await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : b.buffer;
let away = !!FAR && !LOCAL; // the maps come from Cloudflare; after the first failure all others come from the own server

/** One file as an ArrayBuffer, unpacked. With several addresses the first one that exists counts. First the browser's own storage, then Cloudflare (try 0), then the own server: gives up after five tries. */
export async function get(...urls) {
  const key = {}, name = String(urls[0]).split('/').pop(), path = urls.map(pathOf).find(p => p) || '';
  if (path) { const b = await kept(path); if (b) try { const q = await unpack(new Uint8Array(b)); bytes.need += b.byteLength; bytes.got += b.byteLength; return q; } catch { drop(path); } }
  try {
    for (let n = away && far(path, V[path]) ? 0 : 1; ; n++) {
      const stop = new AbortController(); let got = 0, need = 0; open.set(key, stop); clock ||= setInterval(tick, 250);
      try {
        // without credentials the browser takes another connection: that helps when the first one is dead
        let r; for (const u of n ? urls : [FAR + far(path, V[path])]) { r = await fetch(n === 3 || n === 5 ? spare(String(u)) : u, { signal: stop.signal, ...(n !== 1 && { credentials: 'omit' }), ...(n > 1 && { cache: 'no-store' }) }); quiet = 0; if (r.status !== 404) break; } if (!r.ok) throw Error(r.status);
        bytes.need += need = r.headers.get('content-encoding') ? 0 : +r.headers.get('content-length') || 0; const parts = [], from = r.body.getReader(); let size = 0;
        for (let q; !(q = await from.read()).done;) { quiet = 0; parts.push(q.value); size += q.value.length; if (need) { got += q.value.length; bytes.got += q.value.length; } }
        const b = new Uint8Array(size); size = 0; for (const p of parts) { b.set(p, size); size += p.length; } open.delete(key); redo.delete(key);
        if (path) keep(path, b);
        return await unpack(b);
      } catch (e) {
        bytes.got -= got; bytes.need -= need; if (n > 4 || n === 1 && e.message === '404') throw Error(`the file ${name} does not arrive (${stop.signal.aborted ? 'no answer' : e.message}). Please reload the page.`);
        console.warn(`${name}: ${stop.signal.aborted ? 'no answer' : e.message}, ${n ? `asking again (${n})` : 'the own server gives it'}`); if (n) redo.add(key); else away = false; if (!stop.signal.aborted) await wait(500 * n);
      }
    }
  } finally { open.delete(key); redo.delete(key); }
}
const names = u => { const a = at(own(u)).href; return !/\.(bin|bc1)$/.test(u) ? [a] : LOCAL ? [a, a + '.gz'] : [a + '.gz', a]; };
/** Starts all big downloads together: the bar knows the whole size, and the later ones arrive while the first are being built. */
const BIG = ['ground_albedo.bc1', 'ground_class.bin', 'city.bin', 'terrain.bin', 'track.bin', 'line.bin', 'retain.bin', 'trees.bin', 'people.bin', 'water.bin', ...ROAD ? ['mid.bin', 'mid.bc1', 'mid_photo.bc1', 'mid_n.bin', 'vines.bin', ...CLIFF ? [] : ['landmarks.bin']] : ['far0.bin', 'far0.bc1', 'far0_n.bin'], 'far1.bin', 'far1.bc1', 'far1_n.bin', 'acoustic.bin'];
export function loadEarly(rival) { for (const u of [...BIG.map(f => 'assets/' + f), rival]) { const p = get(...names(u)); p.catch(() => { }); early.set(u, p); } }
export const load = (u, k = 'json') => { const p = early.get(u) || get(...names(u)); early.delete(u); return k === 'json' ? p.then(b => JSON.parse(new TextDecoder().decode(b))) : p; };
