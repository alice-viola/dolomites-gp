// What the game does with a server: sends the drives, knows the places in the rankings, and holds the group of a race or a common drive. One object, game.net. Without a server its `on` stays false and it does nothing.
import { Api } from './api.js'; import { Live } from './live.js'; import { Crew } from './crew.js'; import { TRACK } from '../world/place.js'; import { fmt, fmtD, BAD } from '../game/timing.js'; import { KIND } from '../game/vehicles.js';
const $ = s => document.querySelector(s), set = (e, t) => { if (e._t !== t) { e._t = t; e.textContent = t; } };
export const nth = n => n + (n % 100 > 10 && n % 100 < 14 ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] || 'th'), SETS = { all: 'All vehicles', car: 'Race cars', lm: 'Endurance', gt: 'GT', rally: 'Rally', bikes: 'Motorbikes' }, allows = (s, k) => !KIND[k].alone && (s === 'all' || s === k || s === 'rally' && KIND[k].many === 'Rally' || s === 'bikes' && (k === 'bike' || k === 'gp'));
export class Online {
  constructor(game, store, opt) { this.g = game; this.opt = opt; this.api = new Api(store); this.placed = new Map(); this.state = ''; this.last = null; this.crew = new Crew(game); this.e = { sec: $('#sec'), name: $('#sec i'), time: $('#sec b'), delta: $('#sec u'), note: $('#sec small'), order: $('#order') }; }
  get on() { return this.api.on; }
  get me() { return this.api.me; }
  get room() { return this.live?.room ?? null; }
  get alone() { return !!KIND[this.opt.vehicle].alone; } // the simulation: no rankings, no groups, and its drives are not sent
  /** After the game is on screen: is there a server, and did the page open with the link of a group? */
  async start() { if (!await this.api.hello()) return; this.refs(); const g = new URLSearchParams(location.search).get('group'), M = this.g.menu; if (g) { if (this.g.mode !== 'title') this.g.title(); M.open('together'); if (!this.me) M.need(() => this.join({ group: g })); else this.join({ group: g }); } else M.again(); }

  // ---- drives and rankings
  /** The clock of a sector has stopped. */
  sector(e) { const q = e.sector, v = this.api.all[this.opt.vehicle]?.[q.board], us = e.time * 1e6; this.last = { q, time: e.time, delta: q.time.next ? e.time - q.time.next.time : e.delta, who: q.time.next ? q.who : '', until: performance.now() + 7000, bad: e.bad, best: !e.bad && (!v?.mine || us < v.mine.us) }; this.placed.delete(q.board); const d = this.g.drive; d.due = true; if (this.last.best) this.post(d); }
  lap() { const d = this.g.drive; d.due = true; this.placed.delete(TRACK); this.post(d); }
  /** The drive has ended (another start, another place, the menu). What was not sent yet goes now; a drive of half a minute counts for the list of drives. */
  settle(d) { if (d && d.head.mode !== 'demo' && (d.due || !d.sent && d.n > 1800)) this.post(d); }
  async post(d) { if (!this.on || d.head.mode === 'demo' || KIND[d.head.kind].alone) return; if (!this.me) { this.wait = d; return; } if (d.busy) { d.more = true; return; } d.busy = true; d.due = false; d.sent = true; this.state = 'check'; const kind = d.head.kind; this.fresh(); try { const r = await this.api.send(d); this.state = ''; for (const p of r.places) this.placed.set(p.board, p); if (r.places.some(p => p.best)) { if (kind === this.opt.vehicle) this.refs(); else delete this.api.all[kind]; } } catch (e) { this.state = e.message; } d.busy = false; if (d.more) { d.more = false; this.post(d); } this.fresh(); }
  /** The name is chosen: the drive that waited for it goes to the server. */
  named() { const d = this.wait; this.wait = null; if (d) this.post(d); this.refs(); }
  /** Whom to chase: the player just ahead of you; the first one when you have no time yet; yourself when you lead. */
  async refs() { if (!this.on || this.alone) return; const k = this.opt.vehicle, g = this.g; let all; try { all = await this.api.overview(k); } catch { return; } if (k !== this.opt.vehicle) return; const lead = (M, v, o) => { const t = v && (v.mine ? v.next ?? v.mine : v.first); if (!t) { M.next = null; return; } this.api.ghost(t.ghost).then(G => { if (k !== this.opt.vehicle) return; M.next = G; o.who = t === v.mine ? '' : t.name; }).catch(() => { }); }; for (const q of g.clocks.list) { q.time.chase = 'next'; lead(q.time, all[q.board], q); } const M = g.rides[k].time; lead(M, all[TRACK], M); this.fresh(); }
  /** Another type of vehicle: other rankings. */
  other() { this.last = null; for (const q of this.g.clocks.list) { q.time.best = q.time.next = null; q.who = ''; } this.refs(); this.tell(); }
  fresh() { this.g.menu?.refresh(); }
  /** "3rd of 12", or what is still missing. */
  verdict(board) { const p = this.placed.get(board); if (!this.on) return ''; if (this.alone) return `No ranking for the ${KIND[this.opt.vehicle].many}`; if (p) return `${nth(p.place)} of ${p.of}${p.week < p.place ? `, ${nth(p.week)} this week` : ''}${p.best || p.was == null ? '' : ', your best is ' + fmt(Math.min(p.was, p.us) / 1e6)}`; if (!this.me) return 'Choose a name to enter the ranking'; return this.state === 'check' ? 'Checking your drive …' : this.state || ''; }
  // the small clock of a sector on the display
  clock(c) { const e = this.e, q = this.on ? this.g.clocks.on : null, L = this.last, old = !q && L && performance.now() < L.until; if (e.on !== !!(q || old)) { e.on = !!(q || old); e.sec.hidden = !e.on; } if (!e.on) return; const M = q?.time, d = q ? M.delta(c.s) : L.delta; set(e.name, (q ?? L.q).name); set(e.time, fmt(q ? M.t : L.time, q ? 1 : 3)); set(e.delta, d == null || q && M.t < 1 ? '' : fmtD(d)); if (e.c !== d < 0) { e.c = d < 0; e.delta.className = d < 0 ? 'good' : 'bad'; } set(e.note, (q ? M.bad : L.bad) ? BAD : q ? (M.next && q.who ? 'against ' + q.who : '') : this.verdict(L.q.board)); }

  // ---- the group
  /** make: { mode, race, kinds, rounds, public } or group: its code. Who comes with the simulation gets the own race car: it is loaded only then, so the others see "loading" first. */
  async join(o) { const g = this.g, M = g.menu, alone = this.alone, v = alone ? this.fits('car') : M.vehicle; this.live ??= new Live(this.api, g.T, { room: r => this.seen(r), go: m => this.go(m), end: t => this.end(t) }); this.note = 'Connecting …'; M.refresh(); try { await this.live.join({ ...o, ...(o.make && { make: { weather: this.opt.weather, sky: this.opt.sky, ...o.make } }), me: { kind: v.kind, vehicle: v.id, loaded: alone ? '' : TRACK } }); this.note = ''; } catch (e) { this.note = e.message; this.link(null); } M.again(); }
  link(code) { const q = new URLSearchParams(location.search); if (code) q.set('group', code); else q.delete('group'); history.replaceState(null, '', location.pathname + (String(q) && '?' + q)); }
  /** The state of the group has changed. */
  seen(r) { const g = this.g, was = this.old; this.old = r; if (r.race !== TRACK) { this.move(r); return; } this.link(r.code); if (!was || was.code !== r.code || was.weather !== r.weather || was.sky !== r.sky) { this.own ??= [this.opt.weather, this.opt.sky]; if (this.opt.weather !== r.weather || this.opt.sky !== r.sky) { this.opt.weather = r.weather; this.opt.sky = r.sky; g.sky(); } }
    const me = this.live.mine; if (me && !me.loaded && !this.alone) this.live.say({ t: 'me', loaded: TRACK }); if (!allows(r.kinds, this.opt.vehicle) && g.mode !== 'race' && !g.busy) g.choose(this.fits(r.kinds)); this.crew.sync(r.members, this.live.seat);
    const shape = JSON.stringify([r.code, r.host, r.mode, r.kinds, r.rounds, r.public, r.phase, r.members.map(m => [m.seat, m.name, m.ready])]); if (shape !== this.shape) { this.shape = shape; g.menu.again(['together', 'result']); } else this.fresh(); }
  // the first vehicle that a group allows; of the race cars the one chosen last
  fits(kinds) { return this.g.menu.all.find(v => allows(kinds, v.kind) && (v.kind !== 'car' || v.id === this.opt.car)); }
  // the group goes to another road: its world is another page
  move(r) { const g = this.g; if (g.gone) return; g.gone = r.race; const q = new URLSearchParams(location.search); for (const k of ['track', 'vehicle', 'car', 'weather', 'sky', 's', 'mode']) q.delete(k); if (r.race !== 'lap') q.set('track', r.race); q.set('group', r.code); location.search = q; }
  tell() { if (!this.room || this.alone) return; const v = this.g.menu.vehicle, me = this.live.mine; if (me?.kind !== v.kind || me.vehicle !== v.id || !me.loaded) this.live.say({ t: 'me', kind: v.kind, vehicle: v.id, loaded: TRACK }); }
  go(m) { const i = m.grid.indexOf(this.live.seat); this.signal = m; if (i >= 0) this.g.begin('race', i); else { this.note = 'The race runs. You are in for the next one.'; this.fresh(); } }
  arrived(us) { this.live.say({ t: 'done', us }); }
  end(t) { this.back(); this.old = null; this.shape = ''; this.crew.clear(); this.link(null); this.note = t; const g = this.g; if (['race', 'meet'].includes(g.mode)) { g.title(); g.menu.open('together'); } else g.menu.again(['together', 'result']); }
  /** The host has changed the weather or the hour: it changes for everybody. A guest changes only the own picture. */
  sky() { if (this.room && this.live.host) this.live.say({ t: 'set', weather: this.opt.weather, sky: this.opt.sky }); }
  // the weather from before the group
  back() { const o = this.own; this.own = null; if (o && (o[0] !== this.opt.weather || o[1] !== this.opt.sky)) { [this.opt.weather, this.opt.sky] = o; this.g.sky(); } }
  leave() { this.live?.leave(); this.back(); this.old = null; this.shape = ''; this.note = ''; this.crew.clear(); this.link(null); }

  // ---- while driving
  tick(c) { const g = this.g; if (this.room && (g.mode === 'race' || g.mode === 'meet') && (this.n = (this.n || 0) + 1) & 1) this.live.place(c, { lap: g.turn, over: !!g.home }, g.at); }
  /** k: how far my own vehicle is drawn between its last two ticks. The others are drawn at the same moment, so nothing trembles between us. */
  draw(dt, c, k = 1) { const g = this.g, on = this.room && (g.mode === 'race' || g.mode === 'meet'); if (!on) { if (this.shown) { this.shown = false; this.crew.hide(); this.e.order.hidden = true; } return; } this.shown = true; this.crew.draw(this.live, dt, c, this.live.time(g.since(k < 1 ? 1 - k : 0))); }
  near() { return this.shown ? this.crew.under() : []; }
  after(c) { if (!this.shown) return; this.crew.names(); if ((this.k = (this.k || 0) + 1) % 8 === 1) this.order(c); }
  dots() { return this.shown ? [...this.crew.l.values()].filter(o => o.q).map(o => ({ x: o.q.x, z: o.q.z, mark: o.mark })) : null; }
  // how far somebody has come: turn counts the crossings of the start line
  far(s, turn) { const T = this.g.T; return T.open ? s - T.start : turn ? (turn - 1) * T.len + T.wrap(s - T.start) : T.delta(T.start, s); }
  /** The order on the road, or who is how far away. */
  order(c) { const g = this.g, r = this.room, race = g.mode === 'race', me = this.live.seat, mine = this.far(c.s, g.turn), L = r.members.filter(m => race ? m.racing : m.seat === me || this.crew.l.get(m.seat)?.q).map(m => { const o = this.crew.l.get(m.seat), q = o?.q, p = m.seat === me ? mine : q ? this.far(q.s, q.lap) : -1e6; return { m, me: m.seat === me, p, v: q?.v ?? 0, d: o?.d, us: m.us }; }); if (race) L.sort((a, b) => (a.us ?? 1e15) - (b.us ?? 1e15) || b.p - a.p);
    const row = (x, i) => { const e = document.createElement('div'); if (x.me) e.className = 'me'; const n = document.createElement('i'), b = document.createElement('b'), t = document.createElement('span'); n.textContent = race ? i + 1 : ''; b.textContent = x.m.name; t.textContent = x.us ? fmt(x.us / 1e6) : x.m.lost ? 'out' : x.me ? '' : !x.v && x.p < -1e5 ? '…' : race ? this.gap(x, mine, c) : Math.abs(x.d) > 950 ? (x.d / 1000).toFixed(1) + ' km' : Math.round(x.d / 10) * 10 + ' m'; e.append(n, b, t); return e; }; const el = this.e.order; el.hidden = L.length < 2; if (!el.hidden) el.replaceChildren(...L.map(row)); this.rank = race ? L.findIndex(x => x.me) + 1 : 0; this.of = L.length; }
  gap(x, mine, c) { const d = x.p - mine, v = Math.max(12, d > 0 ? c.vx : x.v), t = Math.min(99, Math.abs(d) / v); return (d > 0 ? '−' : '+') + t.toFixed(1); }
}
