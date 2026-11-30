// Usage: node tools/render.mjs slide1-v2.html out-basename [fps=60] [dsf=1] [seconds=10]
// Renders the slide deterministically in headless Chrome and encodes a seamless-loop MP4.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';

const [,, htmlArg, outBase, fpsArg = '60', dsfArg = '1', secArg = '10'] = process.argv;
const FPS = +fpsArg, DSF = +dsfArg, SECS = +secArg, N = Math.round(FPS * SECS);
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '..');
const html = path.resolve(root, htmlArg);
const out = path.resolve(root, outBase);
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const PORT = 9300 + Math.floor(Math.random() * 500);
const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'slide-render-'));

const chrome = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${PORT}`, `--user-data-dir=${prof}`,
  '--window-size=1920,1080', '--hide-scrollbars', '--force-color-profile=srgb', '--disable-background-timer-throttling',
  '--disable-renderer-backgrounding', '--allow-file-access-from-files', 'about:blank'], { stdio: 'ignore' });

const sleep = ms => new Promise(r => setTimeout(r, ms));
let wsUrl;
for (let i = 0; i < 100 && !wsUrl; i++) {
  try { const list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json(); wsUrl = list.find(t => t.type === 'page')?.webSocketDebuggerUrl; } catch {}
  if (!wsUrl) await sleep(150);
}
if (!wsUrl) { console.error('chrome did not start'); process.exit(1); }
const ws = new WebSocket(wsUrl);
await new Promise(r => ws.addEventListener('open', r, { once: true }));
let id = 0; const pending = new Map();
ws.addEventListener('message', e => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.rej(new Error(JSON.stringify(m.error))) : p.res(m.result); } });
const send = (method, params = {}) => new Promise((res, rej) => { const i = ++id; pending.set(i, { res, rej }); ws.send(JSON.stringify({ id: i, method, params })); });
const evaluate = async (expr, awaitPromise = false) => { const r = await send('Runtime.evaluate', { expression: expr, awaitPromise, returnByValue: true }); if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails)); return r.result.value; };

await send('Page.enable'); await send('Runtime.enable');
await send('Emulation.setDeviceMetricsOverride', { width: 1920, height: 1080, deviceScaleFactor: DSF, mobile: false });
await send('Page.navigate', { url: 'file:///' + html.replace(/\\/g, '/') + '?render=1' });
for (let i = 0; i < 200; i++) { try { if (await evaluate('window.__ready === true')) break; } catch {} await sleep(100); }
await sleep(400);

// ---- audio ----
const t0 = Date.now();
const au = await evaluate('window.__renderAudio()', true);
fs.writeFileSync(out + '.wav', Buffer.from(au.b64, 'base64'));
console.log(`audio: peak ${au.peak.toFixed(3)}  seam jump ${au.seamJump.toExponential(2)}  cross@${au.tc.toFixed(3)}s`);

// ---- video ----
const vf = DSF !== 1 ? ['-vf', 'scale=1920:1080:flags=lanczos'] : [];
const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'png', '-framerate', String(FPS), '-i', '-',
  '-i', out + '.wav', ...vf, '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-tune', 'grain', '-x264-params', 'aq-mode=3:aq-strength=1.0:deblock=-1,-1', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
  '-g', String(FPS), '-keyint_min', String(FPS), '-sc_threshold', '0', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
  '-c:a', 'aac', '-b:a', '320k', '-ar', '48000', '-shortest', '-movflags', '+faststart', out + '.mp4'], { stdio: ['pipe', 'inherit', 'inherit'] });
const done = new Promise(r => ff.on('close', r));
// pre-roll one full loop without capturing, so the captured loop starts from the steady state (seamless wrap)
for (let i = 0; i < N; i++) await evaluate(`window.__render(${(i / FPS).toFixed(6)})`);
let slow = 0;
for (let i = 0; i < N; i++) {
  const ft = Date.now();
  await evaluate(`window.__render(${(SECS + i / FPS).toFixed(6)})`);
  const shot = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false, optimizeForSpeed: true });
  const ms = Date.now() - ft; if (ms > 400) slow++;
  if (!ff.stdin.write(Buffer.from(shot.data, 'base64'))) await new Promise(r => ff.stdin.once('drain', r));
  if (i % 60 === 0) process.stdout.write(`frame ${i}/${N}  ${ms}ms\n`);
}
ff.stdin.end(); await done;
console.log(`done in ${((Date.now() - t0) / 1000).toFixed(1)}s  (frames >400ms: ${slow})`);
ws.close(); chrome.kill();
try { fs.rmSync(prof, { recursive: true, force: true }); } catch {}
