// Reads the game's data files. The big ones (.bin, .bc1) also exist packed (.gz, made by tools/pack.sh), about half the size: the public page takes those, localhost takes the plain ones that the tools write.
const LOCAL = globalThis.location?.hostname === 'localhost', early = new Map(), wait = ms => new Promise(r => setTimeout(r, ms));
export const bytes = { got: 0, need: 0 }; // big files only, for the loading bar
export const at = u => new URL('../../' + u, import.meta.url); // path from the folder of the game, wherever it is served
const ok = (r, u) => { if (!r.ok) throw Error(u + ' ' + r.status); return r; };
async function big(u) {
  let r; for (const e of LOCAL ? ['', '.gz'] : ['.gz', '']) { r = await fetch(at(u + e)); if (r.ok) break; } ok(r, u); bytes.need += +r.headers.get('content-length') || 0;
  const count = new TransformStream({ transform(c, q) { bytes.got += c.length; q.enqueue(c); } }), b = await new Response(r.body.pipeThrough(count)).arrayBuffer(), h = new Uint8Array(b, 0, 2);
  return h[0] === 31 && h[1] === 139 ? new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : b;
}
const bigTwice = u => big(u).catch(async e => { if (!(e instanceof TypeError)) throw e; await wait(1000); return big(u); }); // a second try when the connection drops
/** Starts all big downloads together: the bar knows the whole size, and the later ones arrive while the first are being built. */
export function loadEarly() { for (const f of ['ground_albedo.bc1', 'ground_class.bin', 'city.bin', 'terrain.bin', 'track.bin', 'line.bin', 'retain.bin', 'trees.bin', 'people.bin', 'water.bin', 'far0.bin', 'far0.bc1', 'far0_n.bin', 'far1.bin', 'far1.bc1', 'far1_n.bin', 'acoustic.bin', 'rival.bin']) { const p = bigTwice('assets/' + f); p.catch(() => { }); early.set('assets/' + f, p); } }
export const load = (u, k = 'json') => { const p = early.get(u); if (p) { early.delete(u); return p; } return /\.(bin|bc1)$/.test(u) ? bigTwice(u) : fetch(at(u)).then(r => ok(r, u)[k]()); };
