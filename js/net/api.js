// Names, rankings, ghosts and recorded drives: everything the game asks the server for. Without a server the game is as before, and all this stays hidden.
import { PHYSICS } from '../game/drive.js'; import { unpackGhost } from '../game/clocks.js';
export const SERVER = location.hostname.endsWith('.github.io') ? '' : location.origin; // '' = there is none yet for the public page
const KEY = 'trento-v10.player', pack = b => new Response(new Blob([b]).stream().pipeThrough(new CompressionStream('gzip'))).arrayBuffer(), unpack = b => new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
export class Api {
  constructor(store) { this.store = store; this.on = false; this.info = null; this.all = {}; this.ghosts = new Map(); try { this.me = JSON.parse(store?.getItem(KEY)); } catch { } if (!this.me?.key) this.me = null; }
  /** Is there a server that knows this version of the game? */
  async hello() { if (!SERVER) return false; try { const r = await fetch(SERVER + '/api/hello', { signal: AbortSignal.timeout(5000), cache: 'no-store' }), j = r.ok && await r.json(); this.on = j?.game === 'DolomitesGP' && j.physics === PHYSICS; this.info = j; } catch { this.on = false; } return this.on; }
  async call(path, body, more = {}) { let r; try { r = await fetch(SERVER + '/api/' + path, { method: body === undefined ? 'GET' : 'POST', cache: 'no-store', headers: { ...(this.me && { 'x-key': this.me.key }), ...(body !== undefined && !more.raw && { 'content-type': 'application/json' }), ...more.headers }, body: body === undefined ? undefined : more.raw ? body : JSON.stringify(body), signal: AbortSignal.timeout(more.wait ?? 9000) }); } catch { throw Error('The server does not answer.'); }
    let j = null; try { j = await r.json(); } catch { } if (!r.ok) throw Object.assign(Error(j?.error || 'The server does not answer.'), { status: r.status }); return j; }
  keep(me) { this.me = me; try { me ? this.store?.setItem(KEY, JSON.stringify(me)) : this.store?.removeItem(KEY); } catch { } this.all = {}; }
  // ---- who you are
  async signUp(name) { const j = await this.call('players', { name }); this.keep({ name: j.name, key: j.key }); }
  async rename(name) { const j = await this.call('me', { name }); this.keep({ ...this.me, name: j.name }); }
  /** The code from another computer. */
  async recover(key) { const old = this.me; this.me = { name: '', key: key.trim() }; try { const j = await this.call('me'); this.keep({ name: j.name, key: key.trim().toUpperCase() }); } catch (e) { this.me = old; throw e.status === 401 ? Error('No player has this code.') : e; } }
  page() { return this.call('me'); }
  friend(name, on = true) { return this.call('friends', { name, on }); }
  // ---- rankings
  ranking(board, kind, span) { return this.call(`ranking?board=${encodeURIComponent(board)}&kind=${kind}&span=${span}`); }
  /** Place, first and next of every ranking of a kind of vehicle. all[kind] keeps the last answer for the menu. */
  async overview(kind) { const j = await this.call('overview?kind=' + kind); this.all[kind] = j; return j; }
  /** A recorded run of another player, ready to drive ahead of you. */
  async ghost(id) { if (!this.ghosts.has(id)) { const p = (async () => { const r = await fetch(`${SERVER}/api/ghosts/${id}`); if (!r.ok) throw Error('no ghost'); return unpackGhost(await unpack(await r.arrayBuffer())); })(); this.ghosts.set(id, p); p.catch(() => this.ghosts.delete(id)); if (this.ghosts.size > 60) this.ghosts.delete(this.ghosts.keys().next().value); } return this.ghosts.get(id); }
  /** Sends a recorded drive. The server drives it again and answers with the places of what it found. */
  async send(drive) { drive.tag ??= [...crypto.getRandomValues(new Uint8Array(12))].map(v => v.toString(16).padStart(2, '0')).join(''); const b = await pack(drive.pack()), go = () => this.call('runs', b, { raw: true, wait: 70000, headers: { 'x-tag': drive.tag } }); try { return await go(); } catch (e) { if (e.status && e.status !== 503) throw e; await new Promise(r => setTimeout(r, 4000)); return go(); } }
}
