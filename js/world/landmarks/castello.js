// Castle, riverside and hill landmarks of Trento. build({ lod }) -> [{ name, geometry, replaces, extra }]
import { aquila } from './castello_aquila.js';
import { vecchio, palazzi } from './castello_rocca.js';
import { mura } from './castello_mura.js';
import { verde, mausoleo, ciminiere, apollinare } from './castello_colle.js';
import { albere, muse, serra, biblioteca } from './castello_albere.js';
import { stadio, fari, funivia, CABLE } from './castello_stadio.js';
import { bernardino, giuseppe } from './castello_chiese.js';
export { CABLE };

const LIST = [
  ['Torre Aquila', aquila, [72225094]],
  ["Castelvecchio and Torre d'Augusto", vecchio, [-15861354, 290532743]],
  ['Giunta Albertina and Magno Palazzo', palazzi, [-15861353, -15861352]],
  ['Walls of the Buonconsiglio', mura, [1150416695, 1173222625, 81993764, 72225076, 72225109, 1150416710, 1150416721]],
  ['Torre Verde', verde, [136026905]],
  ['Mausoleo di Cesare Battisti', mausoleo, [115884849]],
  ['Italcementi chimneys', ciminiere, [640794456, 640794457]],
  ["Sant'Apollinare", apollinare, [71520649, 1211523596]],
  ['Palazzo delle Albere', albere, [24875310]],
  ['MUSE', muse, [213521363]],
  ['Serra tropicale of the MUSE', serra, [231323252]],
  ['Biblioteca universitaria (BUC)', biblioteca, [235635928]],
  ['Stadio Briamasco', stadio, [71520344, 71520460, 118423424]],
  ['Floodlight masts of the stadium', fari, []],
  ['Funivia Trento-Sardagna', funivia, [43956410]],
  ['Convento di San Bernardino', bernardino, [-1155540]],
  ['San Giuseppe', giuseppe, [67027714, 239818713]],
];
export function build({ lod = 0, only = null } = {}) { return LIST.filter(([n]) => !only || n.toLowerCase().includes(only.toLowerCase())).map(([name, fn, replaces]) => { const t = performance.now(), m = fn(lod), geometry = m.build(); return { name, geometry, replaces, extra: null, ms: performance.now() - t }; }); }
