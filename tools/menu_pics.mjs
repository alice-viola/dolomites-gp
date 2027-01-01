// Pictures of the six races for the time attack page, one set per type of vehicle: [RACE=polsa] node tools/menu_pics.mjs lm gp   ->  assets/menu/<race>-<vehicle>.jpg
// The server must be running (GAME=http://localhost:8791/). The autopilot drives past each place in the sun, seen from behind.
import { execFileSync } from 'node:child_process'; import { mkdtempSync } from 'node:fs'; import { tmpdir } from 'node:os'; import { join } from 'node:path'; import { fileURLToPath } from 'node:url';
const U = process.env.GAME || 'http://localhost:8791/', here = fileURLToPath(new URL('.', import.meta.url)), tmp = mkdtempSync(join(tmpdir(), 'menu-'));
const AT = { lap: { lm: 891, gt: 891, gp: 891, bike: 4463, rally: 1090 }, rovereto: { lm: 9011, gt: 9011, gp: 22003, rally: 7180 }, garda: { lm: 408, gt: 408, gp: 408, rally: 1500 }, polsa: { car: 2850, lm: 10350, gt: 10350, bike: 3540, gp: 2850, rally: 6040 }, bondone: { car: 3700, lm: 8800, gt: 16700, bike: 9836, gp: 13150, rally: 5200 }, stua: { car: 4660, lm: 1560, gt: 8740, bike: 6470, gp: 11180, rally: 6900 } }; // metres on the road
for (const kind of process.argv.slice(2)) for (const race of process.env.RACE ? [process.env.RACE] : Object.keys(AT)) {
  const s = AT[race][kind], raw = join(tmp, `${race}-${kind}.png`), out = join(here, `../assets/menu/${race}-${kind}.jpg`); if (!s) throw Error('no place for ' + kind);
  execFileSync('node', [here + 'shot.mjs', `${U}?vehicle=${kind}&manual=1&nohud=1&noprep=1&weather=0${race === 'lap' ? '' : '&track=' + race}`, '--size', '960x720', '--timeout', '120', '--wait', 'window.ready',
    `eval:(()=>{const g=game,c=g.car;g.auto=true;g.begin('free',${s - 60});c.reset(${s - 60},g.T.line.d[${Math.round(s - 60)}],30);g.cams.set('chase');for(let i=0;i<110;i++)g.frame(1/60);return 's '+c.s.toFixed(0)})()`, `shot:${raw}`], { stdio: 'inherit' });
  execFileSync('python3', ['-c', 'import sys; from PIL import Image; Image.open(sys.argv[1]).convert("RGB").save(sys.argv[2], quality=80, optimize=True, progressive=True)', raw, out]); console.log(out);
}
