// Reads the game's data files. The big ones (.bin, .bc1) also exist packed (.gz, made by tools/pack.sh), about half the size: the public page takes those, localhost takes the plain ones that the tools write.
import { ROAD, own, CLIFF } from './place.js';
const LOCAL = globalThis.location?.hostname === 'localhost', early = new Map(), open = new Map(), redo = new Set(), wait = ms => new Promise(r => setTimeout(r, ms));
export const bytes = { got: 0, need: 0, get again() { return redo.size; } }; // for the loading bar: bytes of the big files, and files that are being asked for again
export const loading = () => open.size; // files under way
export const at = u => new URL('../../' + u, import.meta.url); // path from the folder of the game, wherever it is served

// Now and then a request never gets an answer, and the browser would wait for ever. When nothing at all arrives for 6 seconds, every open file is asked for again.
// All files share one watch, because a slow connection sends them one after the other. It counts ticks and not time, because a busy computer is not a silent connection.
let quiet = 0, clock = 0; const tick = () => { if (!open.size) { clearInterval(clock); clock = quiet = 0; } else if (++quiet > 24) { quiet = 0; for (const stop of open.values()) stop.abort(); } };
const spare = u => u.replace(/^https:\/\/([^./]+)\.github\.io\/([^/]+)\//, 'https://raw.githubusercontent.com/$1/$2/main/'); // the same file from the repository, if the page's own server stays silent

/** One file as an ArrayBuffer, unpacked. With several addresses the first one that exists counts. Gives up after five tries. */
export async function get(...urls) {
  const key = {}, name = String(urls[0]).split('/').pop();
  try {
    for (let n = 1; ; n++) {
      const stop = new AbortController(); let got = 0, need = 0; open.set(key, stop); clock ||= setInterval(tick, 250);
      try {
        // without credentials the browser takes another connection: that helps when the first one is dead
        let r; for (const u of urls) { r = await fetch(n === 3 || n === 5 ? spare(String(u)) : u, { signal: stop.signal, ...(n > 1 && { credentials: 'omit', cache: 'no-store' }) }); quiet = 0; if (r.status !== 404) break; } if (!r.ok) throw Error(r.status);
        bytes.need += need = r.headers.get('content-encoding') ? 0 : +r.headers.get('content-length') || 0; const parts = [], from = r.body.getReader(); let size = 0;
        for (let q; !(q = await from.read()).done;) { quiet = 0; parts.push(q.value); size += q.value.length; if (need) { got += q.value.length; bytes.got += q.value.length; } }
        const b = new Uint8Array(size); size = 0; for (const p of parts) { b.set(p, size); size += p.length; } open.delete(key); redo.delete(key);
        return b[0] === 31 && b[1] === 139 ? await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : b.buffer;
      } catch (e) {
        bytes.got -= got; bytes.need -= need; if (n > 4 || n === 1 && e.message === '404') throw Error(`the file ${name} does not arrive (${stop.signal.aborted ? 'no answer' : e.message}). Please reload the page.`);
        console.warn(`${name}: ${stop.signal.aborted ? 'no answer' : e.message}, asking again (${n})`); redo.add(key); if (!stop.signal.aborted) await wait(500 * n);
      }
    }
  } finally { open.delete(key); redo.delete(key); }
}
const names = u => { const a = at(own(u)).href; return !/\.(bin|bc1)$/.test(u) ? [a] : LOCAL ? [a, a + '.gz'] : [a + '.gz', a]; };
/** Starts all big downloads together: the bar knows the whole size, and the later ones arrive while the first are being built. */
const BIG = ['ground_albedo.bc1', 'ground_class.bin', 'city.bin', 'terrain.bin', 'track.bin', 'line.bin', 'retain.bin', 'trees.bin', 'people.bin', 'water.bin', ...ROAD ? ['mid.bin', 'mid.bc1', 'mid_photo.bc1', 'mid_n.bin', 'vines.bin', ...CLIFF ? [] : ['landmarks.bin']] : ['far0.bin', 'far0.bc1', 'far0_n.bin'], 'far1.bin', 'far1.bc1', 'far1_n.bin', 'acoustic.bin'];
export function loadEarly(rival) { for (const u of [...BIG.map(f => 'assets/' + f), rival]) { const p = get(...names(u)); p.catch(() => { }); early.set(u, p); } }
export const load = (u, k = 'json') => { const p = early.get(u) || get(...names(u)); early.delete(u); return k === 'json' ? p.then(b => JSON.parse(new TextDecoder().decode(b))) : p; };
