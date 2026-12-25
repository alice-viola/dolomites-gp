// Landmarks of the historic centre of Trento (set "centro"): Piazza Duomo, Via Belenzani and the towers and churches along the race line.
import { Arch } from './centro_kit.js';
import { duomo } from './centro_duomo.js';
import { pretorio, civica, cazuffi } from './centro_piazza.js';
import { fontana, FOUNTAIN } from './centro_fontana.js';
import { annunziata, geremia, thun, saverio } from './centro_vie.js';
import { santamaria, vanga, lorenzo, tromba, mirana } from './centro_torri.js';
import { atlasMesh } from './centro_fresco.js';
const PARTS = [['Case Cazuffi e Rella', [72832332], cazuffi], ['Cattedrale di San Vigilio', [30791982, 1173236061, 1173236062, 1173236063], duomo], ['Palazzo Pretorio', [24785843], pretorio], ['Torre Civica', [67214964], civica], ['Fontana del Nettuno', [24573531], fontana],
  ['Santissima Annunziata', [86060260, 1173238394], annunziata], ['Palazzo Geremia', [72832406], geremia], ['Palazzo Thun', [-1159024], thun], ['San Francesco Saverio', [74502618], saverio],
  ['Santa Maria Maggiore', [37458925], santamaria], ['Torre Vanga', [73917492], vanga], ['Abbazia di San Lorenzo', [71520356], lorenzo], ['Torre della Tromba', [74199061], tromba], ['Torre Mirana', [80767268], mirana]];
export { FOUNTAIN };
// The first landmark carries the only `extra` mesh: every painted facade and the clock dials share one 2048 px atlas.
export function build({ lod = 0, only = null } = {}) {
  const X = new Arch(lod), out = PARTS.filter(p => !only || only.toLowerCase().split('|').some(o => p[0].toLowerCase().includes(o))).map(([name, replaces, fn]) => { const t = performance.now(), geometry = fn(lod, X).build(); return { name, geometry, replaces, extra: null, ms: performance.now() - t }; });
  if (X.i.length && out.length) { const t = performance.now(); out[0].extra = atlasMesh(X); out[0].msAtlas = performance.now() - t; } return out;
}
