// The menu: start page, free drive, time attack, garage, settings, pause and finish.
// A screen is built once, when it opens. live() keeps its texts and states true: update() runs all of them after every action.
// Mouse, arrow keys and gamepad reach everything. A screen is a list of rows: up and down go from row to row, left and right move inside one.
// In a row of choices the cursor chooses as it moves, and Enter is the yellow button.
import { fmt } from './timing.js'; import { RACES, RACE, TRACK } from '../world/place.js'; import { KIND, VEHICLES } from './vehicles.js'; import { at } from '../world/files.js';
const $ = s => document.querySelector(s), clamp = (v, a, b) => v < a ? a : v > b ? b : v, root = document.documentElement;
const el = (tag, cls, ...kids) => { const e = document.createElement(tag); if (cls) e.className = cls; e.append(...kids); return e; };
const set = (e, t) => { if (e.textContent !== t) e.textContent = t; };

// where a free drive can start: name, what is there, race and metre, place on assets/menu/map.svg (990 × 1071), 1 = its name stands to the left
const PLACES = [
  ['Trento', [['Piazza Duomo', 'Old town', 'lap', 40, 782.4, 64.8, 1], ['Povo', 'On the hill', 'lap', 4560, 847.3, 75.7], ['Mattarello', 'Fast road to Trento', 'rovereto', 15400, 789.5, 305.4]]],
  ['Adige valley', [['Murazzi tunnel', 'Flat out', 'rovereto', 10520, 764.9, 445.7], ['Castel Beseno', 'Under the castle', 'rovereto', 7180, 728.7, 534], ['Rovereto', 'Corso Bettini', 'rovereto', 143, 616.6, 651.5]]],
  ['Lake Garda', [['Torbole', 'From the Sarca bridge', 'garda', 9220, 219.2, 720.5], ['Riva del Garda', 'Along the lake', 'garda', 5640, 138.4, 690.6, 1], ['Galleria dei Titani', 'Cliff road', 'garda', 1500, 124.6, 810.4]]],
  ['Monte Baldo', [['Chizzola', 'At the foot of the climb', 'polsa', 170, 536.9, 931], ['Saccone', 'Halfway up', 'polsa', 6040, 459, 978.6], ['Polsa', 'Last corners, 1,300 m up', 'polsa', 14700, 400.7, 1017, 1]]]], FLAT = PLACES.flatMap(a => a[1]);
// the four roads on that map
const ROADS = ['M781.5 65.1L782.4 64.9L781.2 58L778 56.6L783.6 55L789.3 49.5L792.3 50.3L795.2 56.1L798.2 57.4L801.6 64.3L806.6 67.7L812.3 69.9L816.6 67.5L816.3 62.1L818.6 55.6L820.5 58L824 55.8L826.3 59.6L822.8 64.2L826 65.7L827 71.3L836.3 73.5L842.5 67.7L844.8 70.6L844.6 75.1L848.8 76L850.1 82.7L847.3 98.8L845 111.3L837.6 118.9L828.9 141.6L826.3 142.9L824.2 136.1L819.3 126.1L816.2 122.8L816 113.2L814.3 107.9L809.8 105.1L793.6 90.7L789.5 93.9L762.2 100.4L764 75L768.9 58.1L759.4 55.4L769 57L777.2 55.4L774.5 57.4L776.4 61.8L781.5 65Z',
  'M617.1 655.8L615.3 641L607 607.2L612.1 590L620.2 580.1L636 570.7L654.5 570.2L667.9 570.4L687.9 566.2L706.8 561.7L722.7 554.8L728.6 541.7L728.6 519.6L731.3 506L735 505.3L743.2 488.2L757.3 459L764.7 446.5L765.7 420.5L771.3 394.3L772 370.6L775.8 353.3L772.6 340.1L783.5 320.5L790.7 298.7L793.1 265.2L800.8 224.5L800 186.5L786.7 157.9L771.3 135.5L763 126.7L761.9 111.4L763.9 75.2L768.9 58L759.4 55.5',
  'M112.3 851.9L114 842.7L116.1 828L123 819.6L127.7 799.4L131.5 790.3L127.8 777.1L131.8 748.6L133.6 725L139.9 694.6L138.3 682.8L157 686.3L173.8 695.9L188.6 717.2L207.4 712.8L220.4 721.8L230.8 745.7L227 757.5L229.8 764.9L218.2 778.7',
  'M540 933.8L536.8 930.7L535.1 934.9L532.5 934.6L524.9 929.7L521.4 928.8L518.6 930.2L521.7 930.2L508.6 935.9L505.5 934.3L500.8 934.5L488.6 931.3L482.3 926.1L479.5 926.1L474.4 929.8L475.4 930.3L479.4 928.8L476.3 934.6L481.2 932.7L484.1 933.1L481.5 934.3L478.3 939.6L476.6 945.1L473.7 946.1L474.8 951L472.3 956.9L464.8 961.7L463.1 961.8L467 963.6L469.8 963.3L471.7 965.1L470.3 965.1L468.8 967.2L463.7 967.9L461.1 974.2L461.7 976.4L458.8 976.8L457.8 979L455.5 979.3L453.9 980.7L451.2 979.5L449.5 980.2L438.7 978.6L430.3 984.6L428 983.5L426.5 984.5L426.3 980.5L421 976.2L419.6 974L420.9 972.1L421.2 966.9L420 963.9L418 966.2L418 970.7L414 967.7L409.5 967.8L405.7 970.3L404.3 973.3L402.1 974.2L407.4 975.3L407.9 976.1L405.5 976.8L398.8 982.6L391.5 986.7L388.7 983.8L384.6 984.6L381.2 986.8L387.4 985.8L389.2 988.1L391 994L396.3 993.4L406.4 990L411 990.7L414.6 993.9L416.9 994.2L406.9 993.7L402.3 996.8L406.5 995.8L408.6 997.5L411.3 997.5L415.7 1002.2L411.1 1000.1L401.6 1004.8L404.3 1004.3L411.3 1005.8L405.6 1008.5L396 1018.7L403.7 1015.4L407.4 1015.8L400.4 1021.7L399.8 1023.9L396.8 1025.8L392.9 1031L391.5 1035.1L394.1 1032.7L398.3 1031.1'];
const OSM = '<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap contributors</a>', CREDITS = `Map © ${OSM} · Ortofoto Digitale 2015 - PAT and LiDAR PAT 2014, changed for the game: Ufficio Sistemi Informativi – Servizio Geologico, Provincia Autonoma di Trento, <a href="https://creativecommons.org/licenses/by/2.5/it/" target="_blank" rel="noopener">CC BY 2.5 IT</a> · Heights: <a href="https://mapterhorn.com/attribution" target="_blank" rel="noopener">Mapterhorn</a> · Mountains: <a href="https://cloudless.eox.at" target="_blank" rel="noopener">Sentinel-2 cloudless 2016</a> by EOX IT Services GmbH (contains modified Copernicus Sentinel data 2016), <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener">CC BY 4.0</a>`;
const html = (tag, cls, t) => { const e = el(tag, cls); e.innerHTML = t; return e; };
const KEYS = [['Gas, brake, steer or lean', 'Arrows or W A S D', 'Triggers, left stick'], ['Gear up', 'E or . (dot)', 'RB'], ['Gear down', 'Q or , (comma)', 'LB'], ['Change camera', 'C', 'Y'], ['Look back', 'B', 'B'], ['Back on the road', 'R, hold to restart', 'Back'], ['Other places in free drive', '1 to 9', ''], ['Weather, time of day', 'V, L', ''], ['Traction control, gearbox', 'T, G', ''], ['Hide the display, full screen', 'H, F', ''], ['Pause', 'Esc', 'Start']];
const NAME = { home: 'Menu', free: 'Free drive', attack: 'Time attack', garage: 'Garage', settings: 'Settings and controls', pause: 'Pause', finish: 'Result' }, ROOT = ['home', 'pause', 'finish'], MODE = { free: 'Free drive', attack: 'Time attack', demo: 'Autopilot' };

export class Menu {
  // o: opt (the options), save(), weathers, hours (their names)
  constructor(game, o) { this.g = game; Object.assign(this, o); this.el = $('#menu'); this.screen = 'home'; this.last = 'free'; this.route = TRACK; this.place = FLAT[this.opt.place]?.[2] === TRACK ? this.opt.place : FLAT.findIndex(p => p[2] === TRACK && (TRACK !== 'rovereto' || p[3] < 200)); this.path = []; this.lives = []; this.rows = []; this.r = this.i = 0;
    addEventListener('keydown', e => { if (!this.el.hidden && ['Enter', 'Space'].includes(e.code) && !e.target.closest?.('a')) e.preventDefault(); }, true); // input() presses the button, not the browser as well
    addEventListener('pointermove', () => root.classList.remove('keys')); }
  get solid() { return !this.el.hidden && ['free', 'attack'].includes(this.screen); } // the world behind it cannot be seen
  get vehicle() { return VEHICLES.find(v => v.kind === this.opt.vehicle && (v.kind !== 'car' || v.id === this.opt.car)); }
  get kind() { return KIND[this.opt.vehicle]; }
  auto(id = this.route) { return RACES.find(r => r.id === id).auto[this.opt.vehicle]; }
  // whom the time attack of this race follows: the choice, or what is left of it when there is no time of your own yet
  chase(id = TRACK) { const c = this.opt.chase, mine = this.g.record(id); return c === 'none' || c === 'auto' ? c : mine ? 'me' : 'auto'; }

  // ---- screens
  // path: the screens below this one, the last of them is where Esc goes
  open(n, stay) { if (ROOT.includes(n)) this.path = []; else if (!stay) this.path.push(this.screen); this.screen = n; this.built = this.opt.vehicle; this.lives = []; this.rows = []; this.sure = false; this.showing = false; this.el.className = n; this.el.innerHTML = ''; this.el.hidden = false; root.classList.add('menu'); this[n](); this.start(); this.update(); }
  close() { this.last = this.g.mode === 'free' ? 'free' : 'attack'; this.el.hidden = true; root.classList.remove('menu'); document.activeElement?.blur?.(); }
  update() { for (const f of this.lives) f(); const o = this.g.cams?.orb; if (o && this.g.mode === 'title') { o.show = this.screen === 'garage' || this.showing; [o.side, o.lift, o.far] = { home: [.28, .20, 1.15], garage: [.0, .14, 1.28] }[this.screen] ?? [0, 0, 1]; /* where it stands in the picture, and how much further away */ } }
  leave() { this.open(this.path.pop() ?? 'home', true); }
  // the vehicle has changed: its list in the garage is another one
  changed() { if (this.el.hidden) return; if (this.screen !== 'garage' || this.built === this.opt.vehicle) { this.update(); return; } const r = this.r; this.open('garage', true); this.go(this.rows[r].at(), true); }
  home() {
    const best = () => { const t = this.g.record(this.route); return t ? RACES.find(r => r.id === this.route).best + ' ' + fmt(t) : 'Autopilot ' + fmt(this.auto()); };
    const M = [['free', 'Roam the real roads. No clock, no finish.', () => '', ['Start at one of twelve places.', 'Keys 1 to 9 take you along the same road.', 'Arrow keys or gamepad drive, Esc pauses.']], ['attack', 'Four routes, against the clock and a ghost.', best, ['Pick a route: city, valley, lake or mountain.', 'Chase the autopilot or your own best run.', 'Best times for each type of vehicle.']]];
    const about = el('div', 'card about'), tell = m => about.replaceChildren(el('h2', '', NAME[m[0]]), ...m[3].map(t => el('p', '', t)));
    const rows = M.map(m => { const b = this.button('mode', [el('span', '', el('b', '', NAME[m[0]]), el('small', '', m[1])), this.text(m[2], 'em')], () => this.open(m[0])); b.reach = () => { this.last = m[0]; tell(m); }; return this.hover(b); }); tell(M.find(m => m[0] === this.last));
    this.el.append(el('div', 'left', html('h1', '', 'Trentino<span>GP</span>'), el('p', 'tag', 'Race cars and motorbikes on the real roads of Trentino'), el('nav', '', ...rows)), html('p', 'small note', `Map © ${OSM}. All credits in Settings.`), about); this.row(rows, { down: true, at: () => rows[M.findIndex(m => m[0] === this.last)] }); this.strip();
  }
  free() {
    this.top('Choose where to start. The road is yours, there is no clock.'); const pick = i => () => { this.place = i; }, on = i => () => this.place === i, all = []; let k = 0;
    const list = el('div', 'list', ...PLACES.map(([t, l]) => el('section', '', el('h2', '', t), ...l.map(p => { const i = k++, b = this.choice('', [el('b', '', p[0]), el('small', '', p[1])], on(i), pick(i)); all.push(b); return b; }))));
    const map = el('div', 'map', this.image('map.svg', 'Map of the roads between Trento, Rovereto, Lake Garda and Polsa'), html('div', 'roads', `<svg viewBox="0 0 990 1071" aria-hidden="true">${ROADS.map(d => `<path d="${d}"/>`).join('')}</svg>`), ...FLAT.map((p, i) => { const b = this.choice('pin' + (p[6] ? ' west' : ''), [el('i'), p[0]], on(i), pick(i)); b.style.left = p[4] / 9.9 + '%'; b.style.top = p[5] / 10.71 + '%'; b.tabIndex = -1; b.near = all[i]; b.setAttribute('aria-hidden', true); return b; }), html('p', 'small', 'Map © ' + OSM));
    this.el.append(list, map); this.row(all, { down: true }); this.strip('Drive from here', () => { const p = FLAT[this.place]; this.opt.place = this.place; this.save(); this.g.go('free', p[2], p[3]); });
  }
  attack() {
    this.top('', () => `Choose a route and a ghost to chase. These are the times of the ${this.kind.list.length > 1 ? this.kind.many.toLowerCase() : this.vehicle.name}.`); const g = this.g, own = () => g.record(this.route);
    const cards = RACES.map(r => { const pic = this.image(''); this.live(() => { const u = String(at(`assets/menu/${r.id}-${this.opt.vehicle}.jpg`)); if (pic.src !== u) pic.src = u; }); return this.choice('', [pic, el('span', '', el('b', '', r.name), el('small', '', `${r.km}, ${r.about}`), this.text(() => { const t = g.record(r.id); return t ? 'Your best ' + fmt(t) : 'No time yet'; }, 'em'))], () => this.route === r.id, () => { this.route = r.id; }); });
    const G = [['auto', 'The autopilot', () => fmt(this.auto())], ['me', 'Yourself', () => own() ? fmt(own()) : 'No time yet'], ['none', 'Nobody', () => 'Only the clock']], ghosts = G.map(([c, t, d]) => this.choice('', [el('b', '', t), this.text(d, 'small')], () => this.chase(this.route) === c, () => { this.opt.chase = c; this.save(); g.chase(); }, () => c === 'me' && !own()));
    const watch = this.button('link', ['Just watch the autopilot drive it'], () => g.go('demo', this.route)); this.el.append(el('div', 'body', el('div', 'cards', ...cards), el('div', 'head', el('h2', '', 'Race against the ghost of'), watch), el('div', 'ghosts', ...ghosts))); this.row(cards); this.row([watch]); this.row(ghosts); this.strip('Start time attack', () => g.go('attack', this.route));
  }
  garage() {
    this.top('Choose what you drive or ride.'); const g = this.g, same = (v, t = this.kind.many) => KIND[v.kind].many === t, K = [...new Set(Object.values(KIND).map(q => q.many))], tabs = K.map(t => this.choice('', [el('b', '', t), el('small', '', String(VEHICLES.filter(v => same(v, t)).length))], () => this.kind.many === t, () => { if (this.kind.many !== t) g.choose(VEHICLES.find(v => same(v, t) && (v.kind !== 'car' || v.id === this.opt.car))); }));
    const list = VEHICLES.filter(v => same(v)).map(v => { const mark = el('i'); mark.style.background = v.mark; return this.choice('', [mark, el('b', '', v.name), el('small', '', v.hp + ' hp')], () => this.vehicle === v, () => g.choose(v)); });
    const fact = (t, f) => el('span', '', el('small', '', t), this.text(f, 'b')); this.el.append(el('div', 'tabs', ...tabs), el('div', 'list', ...list), el('div', 'card', this.text(() => this.vehicle.name, 'h2'), this.text(() => this.vehicle.text, 'p', 'line'), el('div', 'facts', fact('Power', () => this.vehicle.hp + ' hp'), fact('Weight', () => this.kind.kg + ' kg'), fact('Autopilot, Trento lap', () => fmt(this.auto('lap')))), this.text(() => g.busy === 'lost' ? 'It could not be loaded. Please try again.' : g.busy ? `Loading the ${KIND[g.busy].one} …` : this.kind.about, 'p')));
    this.row(tabs); this.row(list, { down: true }); this.strip('', () => this.leave(), () => 'Use this ' + this.kind.one);
  }
  settings() {
    this.top(''); const o = this.opt, g = this.g, box = el('div', 'opts'), line = (t, d, ...b) => box.append(el('div', 'opt', el('span', '', el('b', '', t), typeof d === 'string' ? el('small', '', d) : this.text(d, 'small')), el('span', 'set', ...b)));
    const pick = (t, d, l) => { const b = l.map(([n, on, f]) => this.choice('', [n], on, () => { f(); g.applyAids(); this.save(); })); line(t, d, ...b); this.row(b); };
    pick('Traction control', () => this.kind.tc, ['Off', 'Light', 'Full'].map((n, i) => [n, () => o.tc === i, () => { o.tc = i; }])); pick('Gearbox', 'Who changes gear', [['Automatic', () => o.auto, () => { o.auto = true; }], ['Manual', () => !o.auto, () => { o.auto = false; }]]);
    pick('Ghost', () => `See-through ${this.kind.one} of the run you chase`, [['On', () => o.chase !== 'none', () => { if (o.chase === 'none') o.chase = null; g.chase(); }], ['Off', () => o.chase === 'none', () => { o.chase = 'none'; g.chase(); }]]);
    const turn = d => { o.volume = clamp(Math.round((o.volume + d * .1) * 10) / 10, 0, 1); g.audio?.setVolume({ master: o.volume }); this.save(); }, [vol, mid] = this.stepper('Volume', () => Math.round(o.volume * 100) + ' %', turn); line('Volume', 'Engine, tyres and rain', vol); this.row([mid], { turn });
    pick('Picture quality', 'Automatic keeps the game smooth', [['Automatic', 'auto'], ['High', 'high'], ['Fast', 'fast']].map(([n, q]) => [n, () => o.quality === q, () => { o.quality = q; g.quality(); }]));
    const clear = this.button('soft', [this.text(() => { const n = g.records().length; return !n ? 'You have no best times yet' : this.sure ? `Sure? Press again to clear ${n > 1 ? 'all ' + n + ' times' : 'it'}` : 'Clear my best times'; })], () => { if (this.sure) g.clearRecords(); this.sure = !this.sure; }, () => !g.records().length); clear.lose = () => { this.sure = false; }; this.row([clear]);
    const tr = (tag, r) => el('tr', '', ...r.map(t => el(tag, '', t))); this.el.append(el('div', 'body', el('div', '', box, clear), el('div', '', el('table', '', el('thead', '', tr('th', ['What it does', 'Keyboard', 'Gamepad'])), el('tbody', '', ...KEYS.map(r => tr('td', r)))), html('p', 'small', CREDITS)))); this.strip('Done', () => this.leave());
  }
  pause() { const g = this.g; this.list('Paused', `${MODE[g.mode]} · ${RACE.name}`, [['Resume', () => g.pause(false)], ['Restart', () => g.restart()], ['Quit to menu', () => g.title()]]); }
  finish() {
    const g = this.g, { time, splits } = g.time.last, old = g.time.best, sp = [splits[0], splits[1] - splits[0], splits[2] - splits[1]], gap = (t, n) => time === t ? '' : `${Math.abs(time - t).toFixed(3)} s ${time < t ? 'ahead of' : 'behind'} ${n}`;
    this.list(fmt(time), old.time === time ? 'Your new best time' : gap(old.time, 'your best time'), [['Race again', () => g.begin('attack')], ['Other route', () => { g.title(); this.open('attack'); }], ['Quit to menu', () => g.title()]], el('div', 'facts', ...sp.map((t, i) => el('span', '', el('small', '', 'Sector ' + (i + 1)), el('b', '', fmt(t, 2)))), el('span', '', el('small', '', 'Autopilot'), el('b', '', fmt(this.auto(TRACK), 2)))));
  }
  list(h, p, L, ...more) { const b = L.map(([t, f]) => { const q = this.button('mode', [el('b', '', t)], f); return this.hover(q); }); this.el.append(el('div', 'left', el('h1', '', h), el('p', 'tag', p), ...more, el('nav', '', ...b))); this.row(b, { down: true }); this.strip(); }

  // ---- parts
  live(f) { this.lives.push(f); f(); }
  text(f, tag = 'span', cls = '') { const e = el(tag, cls); this.live(() => set(e, f())); return e; }
  image(n, alt = '') { const e = el('img'); e.alt = alt; e.decoding = 'sync'; e.draggable = false; if (n) e.src = at('assets/menu/' + n); return e; }
  button(cls, kids, act, off) { const b = el('button', cls, ...kids); b.type = 'button'; b.act = quiet => { if (b.off || this.g.gone) return; if (!quiet) this.g.ev('ui', 1); act(); this.update(); }; b.onclick = () => { this.go(b, true); b.act(); }; if (off) this.live(() => { b.off = off(); b.setAttribute('aria-disabled', b.off); }); return b; }
  choice(cls, kids, on, pick, off) { const b = this.button('pick ' + cls, kids, pick, off); b.on = on; b.pick = true; this.live(() => b.setAttribute('aria-pressed', on())); return b; }
  hover(b) { b.onpointerenter = () => { if (!root.classList.contains('keys')) this.go(b); }; return b; } // the list may appear under a mouse that nobody moves
  // ‹ value ›: the arrows are for the mouse. Keys reach the value, Enter goes one on (or to the garage)
  stepper(name, value, step, open = () => step(1), off) { const mid = this.button('value', [el('small', '', name), this.text(value, 'b')], open, off), a = [['‹', -1, 'Previous '], ['›', 1, 'Next ']].map(([t, d, w]) => { const b = this.button('arrow', [t], () => step(d), off); b.tabIndex = -1; b.setAttribute('aria-label', w + name.toLowerCase()); b.near = mid; return b; }); return [el('span', 'stepper', a[0], mid, a[1]), mid]; }
  row(items, o = {}) { this.rows.push({ items, at: d => items.find(b => b.on?.()) ?? items.at(o.down && d < 0 ? -1 : 0), ...o }); } // at: where the cursor lands, d < 0 when it comes from below
  top(t, f) { const b = this.button('soft', ['← ' + NAME[this.path.at(-1) ?? 'home']], () => this.leave()); this.el.append(el('header', '', b, el('h1', '', NAME[this.screen]), f ? this.text(f, 'p') : el('p', '', t))); this.row([b]); }
  // the bar at the bottom: vehicle, weather, time of day, settings, and the yellow button of the screen
  strip(t = '', act, f) {
    const g = this.g, o = this.opt, title = g.mode === 'title', L = title ? VEHICLES : VEHICLES.filter(v => v.kind === o.vehicle), items = [], out = [], add = ([box, mid], cls) => { box.classList.add(cls); out.push(box); items.push(mid); return mid; }, turn = d => g.choose(L[(L.indexOf(this.vehicle) + d + L.length) % L.length]);
    if (L.length > 1 && this.screen !== 'garage') { const m = add(this.stepper('Vehicle', () => g.busy === 'lost' ? 'Try again' : g.busy ? 'Loading …' : this.vehicle.name, turn, title ? () => this.open('garage') : () => turn(1)), 'wide'); m.reach = () => { this.showing = true; }; m.lose = () => { this.showing = false; }; if (!title) this.live(() => set(m.firstChild, this.vehicle.id === g.car.id ? 'Vehicle' : 'After the restart')); }
    add(this.stepper('Weather', () => this.weathers[o.weather], d => g.weather(d)), 'w'); add(this.stepper('Time of day', () => o.weather === 2 ? 'Night' : this.hours[o.sky], d => g.hour(d), undefined, () => o.weather === 2), 'w'); const gap = el('span', 'gap'); out.push(gap);
    if (this.screen !== 'settings') { const s = this.button('link plain', [NAME.settings], () => this.open('settings')); out.push(s); items.push(s); } let b = null; if (act) { b = this.button('go', [this.text(() => g.gone ? 'Loading …' : f ? f() : t)], act); out.push(b); items.push(b); } this.enter = b; this.el.append(el('footer', '', ...out)); this.row(items, { at: () => b ?? items[0] });
  }

  // ---- cursor
  start() { const r = ROOT.includes(this.screen) ? 0 : this.screen === 'garage' ? 2 : 1; this.r = r; this.go(this.rows[r].at(), true); }
  go(b, quiet) { b = b.near ?? b; if (b.tabIndex < 0) return; const r = this.rows.findIndex(q => q.items.includes(b)); if (r < 0) return; const was = this.cur; if (was !== b) { was?.classList.remove('at'); was?.lose?.(); } this.r = r; this.i = this.rows[r].items.indexOf(b); this.cur = b; b.classList.add('at'); b.focus({ preventScroll: true }); b.reach?.(); if (was !== b && !quiet) this.g.ev('ui', .5); this.update(); }
  move(d, side) { const q = this.rows[this.r]; root.classList.add('keys'); if (side && q.turn) { this.g.ev('ui', .5); q.turn(d); this.update(); return; } if (side ? !q.down : q.down) { let i = this.i + d; while (q.items[i]?.off) i += d; const b = q.items[i]; if (b) { this.go(b); if (b.pick) b.act(true); return; } } if (!side) { const n = this.rows.length; this.go(this.rows[(this.r + d + n) % n].at(d)); } }
  press() { const b = this.cur; if (b.pick && b.on() && this.enter) this.enter.act(); else b.act(); }
  input(I) { for (let k = Math.abs(I.nav); k > 0; k--) this.move(Math.sign(I.nav), false); if (I.navx) this.move(I.navx, true); if (I.enter) this.press(); else if (I.pause || I.cancel) { if (this.screen === 'pause') this.g.pause(false); else if (this.path.length) this.leave(); } }
}
