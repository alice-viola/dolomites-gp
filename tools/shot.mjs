// Headless Chrome with the real GPU: open a page, run JS in it, save screenshots.
// node tools/shot.mjs <url> [--size 1280x720] [--wait "js expression"] [--timeout 60] [--log] step...
//   environment SWAP=js/gfx/pipeline.js=my/copy.js,...  serves a local copy in place of a file: try a change without touching the live game
//   environment OPTS='{"v":3,"vehicle":"car"}'  the options that the game finds saved on its first start
//   step = eval:<js>   (awaited, result printed)   |   shot:<file.png|jpg>   |   sleep:<ms>   |   prof:<ms>   |   key:<code>, down:<code>, up:<code>  (real key presses)   |   click:<start of a button's text>  (real mouse)
import { spawn } from 'node:child_process'; import { mkdtempSync, writeFileSync, rmSync, readFileSync } from 'node:fs'; import { tmpdir } from 'node:os'; import { join } from 'node:path';
const a = process.argv.slice(2), url = a.shift(); let size = [1280, 720], wait = null, timeout = 60, log = false, dpr = 1; const steps = [];
while (a.length) { const k = a.shift(); if (k === '--size') size = a.shift().split('x').map(Number); else if (k === '--wait') wait = a.shift(); else if (k === '--timeout') timeout = +a.shift(); else if (k === '--dpr') dpr = +a.shift(); else if (k === '--log') log = true; else steps.push(k); }
const dir = mkdtempSync(join(tmpdir(), 'shot-')), port = 20000 + Math.floor(Math.random() * 20000);
const ch = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless=new', '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--hide-scrollbars', '--mute-audio', '--no-first-run', '--no-default-browser-check', '--autoplay-policy=no-user-gesture-required', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', `--force-device-scale-factor=${dpr}`, `--remote-debugging-port=${port}`, `--user-data-dir=${dir}`, `--window-size=${size.join(',')}`, 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms)); let code = 0;
const quit = () => { try { ch.kill('SIGKILL'); } catch { } setTimeout(() => { try { rmSync(dir, { recursive: true, force: true }); } catch { } process.exit(code); }, 200); };
const hard = setTimeout(() => { console.error('TIMEOUT'); code = 2; quit(); }, timeout * 1000 + 15000);
try {
  let t; for (let i = 0; i < 80; i++) { try { t = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(x => x.type === 'page'); if (t) break; } catch { } await sleep(100); }
  const swap = (process.env.SWAP || '').split(',').filter(Boolean).map(s => s.split('=')); const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r); let id = 0, bad = 0; const pend = new Map();
  ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id) { pend.get(d.id)?.(d); pend.delete(d.id); return; }
    if (d.method === 'Fetch.requestPaused') { const f = swap.find(([u]) => new URL(d.params.request.url).pathname === '/' + u); cmd(f ? 'Fetch.fulfillRequest' : 'Fetch.continueRequest', f ? { requestId: d.params.requestId, responseCode: 200, responseHeaders: [{ name: 'Content-Type', value: 'text/javascript' }], body: readFileSync(f[1]).toString('base64') } : { requestId: d.params.requestId }); return; }
    if (d.method === 'Runtime.exceptionThrown') { bad++; const e = d.params.exceptionDetails; console.log('EXCEPTION', (e.exception?.description || e.text).slice(0, 1500), e.url || '', e.lineNumber); }
    if (d.method === 'Runtime.consoleAPICalled' && d.params.type === 'error' && /Error/.test(d.params.args.map(x => x.value ?? x.description ?? '').join(' '))) bad++; // a page that failed to load never gets ready: stop waiting
    if (d.method === 'Runtime.consoleAPICalled' && (log || ['error', 'warning'].includes(d.params.type))) console.log('[' + d.params.type + ']', d.params.args.map(x => x.value ?? x.description ?? '').join(' ').slice(0, 2500));
    if (d.method === 'Log.entryAdded' && d.params.entry.level === 'error') console.log('[log]', d.params.entry.text, d.params.entry.url || ''); };
  const cmd = (method, params = {}) => new Promise(r => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  await cmd('Runtime.enable'); await cmd('Page.enable'); await cmd('Log.enable'); await cmd('Emulation.setDeviceMetricsOverride', { width: size[0], height: size[1], deviceScaleFactor: dpr, mobile: false });
  if (swap.length) await cmd('Fetch.enable', { patterns: swap.map(([u]) => ({ urlPattern: '*' + u + '*' })) });
  if (process.env.OPTS) await cmd('Page.addScriptToEvaluateOnNewDocument', { source: `try { localStorage['trento-v10.options'] ??= ${JSON.stringify(process.env.OPTS)}; } catch { }` });
  await cmd('Page.navigate', { url }); await sleep(300);
  const ev = async s => { const r = await cmd('Runtime.evaluate', { expression: s, awaitPromise: true, returnByValue: true, replMode: true, userGesture: true }); if (r.result?.exceptionDetails) { console.log('EVAL ERROR', (r.result.exceptionDetails.exception?.description || r.result.exceptionDetails.text).slice(0, 1200)); code = 1; } return r.result?.result?.value; };
  if (wait) { const t0 = Date.now(); while (!(await ev(`!!(${wait})`))) { if (bad && Date.now() - t0 > 2500) { console.log('PAGE ERROR while waiting'); await sleep(200); clearTimeout(hard); code = 4; ws.close(); quit(); await sleep(1000); } if (Date.now() - t0 > timeout * 1000) { console.log('WAIT TIMEOUT', wait); code = 3; break; } await sleep(150); } }
  for (const s of steps) { const i = s.indexOf(':'), k = s.slice(0, i), v = s.slice(i + 1);
    if (k === 'sleep') await sleep(+v); else if (k === 'eval') { const r = await ev(v); if (r !== undefined) console.log(typeof r === 'string' ? r : JSON.stringify(r)); }
    else if (k === 'key' || k === 'down' || k === 'up') { const e = { code: v, key: v.replace(/^Key|^Digit/, '').replace(/^Arrow(.*)/, 'Arrow$1') }; if (k !== 'up') await cmd('Input.dispatchKeyEvent', { type: 'rawKeyDown', ...e }); if (k === 'key') await sleep(40); if (k !== 'down') await cmd('Input.dispatchKeyEvent', { type: 'keyUp', ...e }); if (k === 'key') await sleep(60); }
    else if (k === 'click') { const p = await ev(`(()=>{const b=[...document.querySelectorAll('button')].find(q=>q.offsetParent&&q.textContent.startsWith(${JSON.stringify(v)}));if(!b)return null;const r=b.getBoundingClientRect(),x=r.left+Math.min(80,r.width/2),y=r.top+r.height/2;return [x,y,document.elementFromPoint(x,y)===b||b.contains(document.elementFromPoint(x,y))]})()`); if (!p) { console.log('no button', v); code = 1; } else { if (!p[2]) console.log('covered:', v); for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) { await cmd('Input.dispatchMouseEvent', { type, x: p[0], y: p[1], button: type === 'mouseMoved' ? 'none' : 'left', clickCount: type === 'mouseMoved' ? 0 : 1 }); await sleep(50); } } }
    else if (k === 'prof') { // prof:<ms> -> JS self time per function, share of the wall clock
      await cmd('Profiler.enable'); await cmd('Profiler.setSamplingInterval', { interval: 250 }); await cmd('Profiler.start'); await new Promise(r => setTimeout(r, +v)); const { result: { profile: P } } = await cmd('Profiler.stop'), self = new Map(), by = new Map(P.nodes.map(n => [n.id, n])), dt = P.timeDeltas; let all = 0;
      P.samples.forEach((id, i) => { const f = by.get(id).callFrame, key = `${f.functionName || '(anonymous)'} ${f.url.split('/').pop()}:${f.lineNumber + 1}`; self.set(key, (self.get(key) || 0) + dt[i]); all += dt[i]; });
      console.log([...self].sort((x, y) => y[1] - x[1]).slice(0, 26).map(([n, us]) => (us / all * 100).toFixed(1).padStart(5) + '% ' + n).join('\n')); }
    else if (k === 'shot') { const jpg = v.endsWith('.jpg'), r = await cmd('Page.captureScreenshot', { format: jpg ? 'jpeg' : 'png', ...(jpg ? { quality: 88 } : {}) }); writeFileSync(v, Buffer.from(r.result.data, 'base64')); console.log('saved', v); } }
  ws.close();
} catch (e) { console.error(e); code = 1; } clearTimeout(hard); quit();
