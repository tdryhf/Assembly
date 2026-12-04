// node tools/render.cjs [--fps 30] [--workers 4] [--only 0,1,2,3,hold] [--draft] [--keep] [--reuse]
//
// Renders THOUGHT OF THE DAY from the slide itself (thought-of-the-day.html?render=1, deterministic: frame = f(beat, t, A)):
//   video/totd-beat1..4.mp4   one per clicker beat, for PowerPoint (plays once, freezes on its last frame;
//                             the next beat's first frame is exactly that frame, so the slides join invisibly)
//   video/totd-full.mp4       everything in one, with the closing hold: the no-clicker backup
//   video/sheet-*.jpg         contact sheets for review
// Motion blur: every frame averages n sub-frames over a 180-degree shutter (more where the motion is fast).
// Sound: audio/beatN.wav (made by audio/score.py), trimmed to each beat's one-shot.
const path = require('path'), fs = require('fs'), { spawn, execFileSync } = require('child_process');
const { chromium } = (() => { try { return require('playwright'); } catch (e) { return require('/opt/node22/lib/node_modules/playwright'); } })();

const ROOT = path.resolve(__dirname, '..');
const OUT = path.join(ROOT, 'video'), TMP = path.join(OUT, '.chunks');
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i < 0 ? d : (process.argv[i + 1] && !process.argv[i + 1].startsWith('--') ? process.argv[i + 1] : true); };
const FPS = +arg('fps', 30), WORKERS = +arg('workers', 4), DRAFT = !!arg('draft', false);
const ONLY = String(arg('only', '0,1,2,3,hold')).split(',');
const CHUNK = 2 * FPS;
const HOLD = 8.0, FADE = 1.6;                     // the full video's closing hold on the last beat, and its fade to black

// the audio decides each beat's length: the one-shot runs to loopStart (after that it is only the hold bed)
const AUD = (() => { const src = fs.readFileSync(path.join(ROOT, 'audio.js'), 'utf8'); const j = JSON.parse(src.slice(src.indexOf('{'), src.lastIndexOf('}') + 1)); return j.beats.map(b => ({ ls: b.loopStart, le: b.loopEnd })); })();
const LEN = AUD.map(a => a.ls);
const A0 = LEN.map((_, k) => LEN.slice(0, k).reduce((a, b) => a + b, 0));   // ambient clock runs straight through all beats

// sub-frames per frame: where things move fast, more of them (a smooth streak instead of stepped ghosts).
// Measured, not guessed: every 0.25 s was rendered at n and at 3n and compared (the copier's first flying copy,
// the spray into line and the burst stepped visibly at 6-14 sub-frames; at these counts they do not)
const SUBFRAMES = {
  0: [[0, 1.5, 8]],
  1: [[0, 1.8, 6], [4.3, 4.6, 8]],
  2: [[1.3, 2.3, 24], [2.3, 6.9, 12], [6.9, 8.15, 40], [8.6, 10.1, 10]],
  3: [[.55, 1.2, 6], [1.25, 2.25, 40], [2.25, 3.95, 8], [3.95, 5.0, 6]],
};
function subframes(beat, t) {
  if (DRAFT) return 1;
  let n = 4; for (const [a, b, m] of SUBFRAMES[beat] || []) if (t >= a && t < b) n = Math.max(n, m); return n;
}

// segments: [name, beat, t-start, frames, ambient start]
const SEG = [];
for (let k = 0; k < 4; k++) if (ONLY.includes(String(k))) SEG.push({ name: 'beat' + (k + 1), beat: k, t0: 0, n: Math.round(LEN[k] * FPS), a0: A0[k] });
if (ONLY.includes('hold')) SEG.push({ name: 'hold', beat: 3, t0: LEN[3], n: Math.round(HOLD * FPS), a0: A0[3] + LEN[3] });

// sizes are budgeted: the repo takes no file over 100 MB and the PowerPoint carries all four beats (plus the 31 MB film),
// so each deliverable is a two-pass encode at an exact bitrate; the workers only write a near-lossless intermediate
const KBPS = { beat: 9000, full: 11000 };
const TAGS = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv'];
const MEZZ = ['-c:v', 'libx264', '-preset', DRAFT ? 'veryfast' : 'fast', '-crf', DRAFT ? '23' : '8', '-pix_fmt', 'yuv420p', '-g', String(FPS), ...TAGS];
// GOP 10 s (scene cuts still get their own keyframes): at this bitrate the film grain cannot be carried in full, so P-frames
// thin it and every keyframe restores it; a keyframe every second made the grain pulse once a second on still shots
const FINAL = (kbps) => ['-c:v', 'libx264', '-preset', 'slow', '-tune', 'grain', '-b:v', kbps + 'k', '-maxrate', Math.round(kbps * 2) + 'k', '-bufsize', Math.round(kbps * 4) + 'k',
  '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-level:v', '4.1', '-g', String(FPS * 10), '-bf', '2', ...TAGS];
const VF = ['-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p'];

function ff(args, opts = {}) { return new Promise((res, rej) => { const p = spawn('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', ...args], { stdio: [opts.stdin ? 'pipe' : 'ignore', 'inherit', 'inherit'] }); if (opts.onSpawn) opts.onSpawn(p); p.on('close', c => c ? rej(new Error('ffmpeg ' + c)) : res()); }); }

async function main() {
  fs.mkdirSync(TMP, { recursive: true });
  const jobs = [];
  for (const s of SEG) for (let i = 0; i < s.n; i += CHUNK) jobs.push({ seg: s, i0: i, i1: Math.min(s.n, i + CHUNK), file: path.join(TMP, `${s.name}_${String(i).padStart(5, '0')}.mp4`) });
  // --reuse: keep the chunks a --keep run left behind and only render what is missing (e.g. to re-encode only)
  if (arg('reuse', false)) for (let k = jobs.length - 1; k >= 0; k--) if (fs.existsSync(jobs[k].file)) jobs.splice(k, 1);
  for (const f of fs.readdirSync(TMP)) if (f.endsWith('.video.mp4')) fs.rmSync(path.join(TMP, f));   // joined copies are always rebuilt
  const total = jobs.reduce((a, j) => a + j.i1 - j.i0, 0); let done = 0; const T0 = Date.now();
  console.log(`render ${SEG.map(s => s.name + ':' + s.n).join(' ')}  = ${total} frames @ ${FPS} fps, ${WORKERS} workers${DRAFT ? ' (draft)' : ''}`);
  async function worker(id) {
    // one browser per worker: pages of one browser share a renderer process and would not run in parallel
    const browser = await chromium.launch({ args: ['--force-color-profile=srgb', '--disable-gpu-vsync'] });
    const p = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
    p.on('pageerror', e => console.log(`[w${id} err]`, e.message));
    await p.goto('file://' + path.join(ROOT, 'thought-of-the-day.html') + '?render=1');
    await p.waitForFunction('window.__ready === true', null, { timeout: 180000 });
  { const d = await p.evaluate(() => [document.getElementById('c').width, document.getElementById('c').height]); if (d[0] !== 1920 || d[1] !== 1080) throw new Error('canvas is ' + d.join('x') + ', expected 1920x1080: the renderer is not drawing at full size'); }
    for (let job; (job = jobs.shift());) {
      const { seg, i0, i1, file } = job; let enc;
      const fin = ff(['-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'png', '-i', '-', ...VF, ...MEZZ, '-an', file], { stdin: true, onSpawn: q => enc = q });
      for (let i = i0; i < i1; i++) {
        const t = seg.t0 + i / FPS, A = seg.a0 + i / FPS;
        await p.evaluate(([b, t, A, fps, n]) => window.__frameMB(b, t, A, fps, n), [seg.beat, t, A, FPS, subframes(seg.beat, t)]);
        const png = await p.screenshot({ type: 'png' });
        if (!enc.stdin.write(png)) await new Promise(r => enc.stdin.once('drain', r));
        done++;
      }
      enc.stdin.end(); await fin;
      const el = (Date.now() - T0) / 1000; process.stdout.write(`\r  ${done}/${total} frames  ${el.toFixed(0)} s  eta ${(el / done * (total - done)).toFixed(0)} s   `);
    }
    await browser.close();
  }
  await Promise.all(Array.from({ length: WORKERS }, (_, i) => worker(i)));
  console.log('');

  // join chunks, then add sound
  const join = async (name) => {
    const parts = fs.readdirSync(TMP).filter(f => f.startsWith(name + '_')).sort().map(f => `file '${path.join(TMP, f)}'`);
    const list = path.join(TMP, name + '.txt'); fs.writeFileSync(list, parts.join('\n'));
    const out = path.join(TMP, name + '.video.mp4'); await ff(['-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', out]); return out;
  };
  const AAC = ['-c:a', 'aac', '-b:a', '256k', '-ar', '48000'];
  // two-pass at a fixed bitrate (draft: one quick pass)
  const encode = async (inputs, filter, maps, kbps, out) => {
    if (DRAFT) return ff([...inputs, '-filter_complex', filter, ...maps, ...MEZZ, ...AAC, '-movflags', '+faststart', out]);
    const log = path.join(TMP, path.basename(out) + '.pass');
    await ff([...inputs, '-filter_complex', filter, ...maps, ...FINAL(kbps), '-pass', '1', '-passlogfile', log, '-c:a', 'pcm_s16le', '-f', 'null', '/dev/null']);
    await ff([...inputs, '-filter_complex', filter, ...maps, ...FINAL(kbps), '-pass', '2', '-passlogfile', log, ...AAC, '-movflags', '+faststart', out]);
  };
  for (const s of SEG.filter(s => s.name.startsWith('beat'))) {
    const v = await join(s.name), k = s.beat, L = LEN[k];
    await encode(['-i', v, '-i', path.join(ROOT, 'audio', `beat${k}.wav`)],
      `[0:v]trim=end_frame=${s.n},setpts=PTS-STARTPTS[v];[1:a]atrim=0:${L},afade=t=out:st=${(L - .04).toFixed(3)}:d=0.04,asetpts=N/SR/TB[a]`,
      ['-map', '[v]', '-map', '[a]'], KBPS.beat, path.join(OUT, `totd-${s.name}.mp4`));
    console.log('wrote', `video/totd-${s.name}.mp4`, (fs.statSync(path.join(OUT, `totd-${s.name}.mp4`)).size / 1e6).toFixed(1), 'MB');
  }
  if (SEG.length === 5) {
    const vs = []; for (const s of SEG) vs.push(fs.existsSync(path.join(TMP, s.name + '.video.mp4')) ? path.join(TMP, s.name + '.video.mp4') : await join(s.name));
    const list = path.join(TMP, 'full.txt'); fs.writeFileSync(list, vs.map(f => `file '${f}'`).join('\n'));
    const tot = LEN.reduce((a, b) => a + b, 0) + HOLD;
    const a = [0, 1, 2, 3].map(k => `[${k + 1}:a]atrim=0:${k < 3 ? LEN[k] : LEN[3] + HOLD},asetpts=N/SR/TB${k < 3 ? `,afade=t=out:st=${(LEN[k] - .03).toFixed(3)}:d=0.03` : ''}[a${k}]`).join(';');
    await encode(['-f', 'concat', '-safe', '0', '-i', list, ...[0, 1, 2, 3].flatMap(k => ['-i', path.join(ROOT, 'audio', `beat${k}.wav`)])],
      `${a};[a0][a1][a2][a3]concat=n=4:v=0:a=1,afade=t=out:st=${(tot - FADE).toFixed(3)}:d=${FADE}[a];[0:v]fade=t=out:st=${(tot - FADE).toFixed(3)}:d=${FADE}[v]`,
      ['-map', '[v]', '-map', '[a]'], KBPS.full, path.join(OUT, 'totd-full.mp4'));
    console.log('wrote video/totd-full.mp4', (fs.statSync(path.join(OUT, 'totd-full.mp4')).size / 1e6).toFixed(1), 'MB');
    // contact sheet of the whole piece, one frame every half second
    await ff(['-i', path.join(OUT, 'totd-full.mp4'), '-vf', `fps=2,scale=384:-1,tile=8x${Math.ceil(tot * 2 / 8)}`, '-frames:v', '1', '-q:v', '3', path.join(OUT, 'sheet-full.jpg')]);
  }
  if (!arg('keep', false) && SEG.length === 5) fs.rmSync(TMP, { recursive: true, force: true });
}
if (require.main === module) main().catch(e => { console.error(e); process.exit(1); });
else module.exports = { subframes, LEN, A0 };   // tools/blurscan.cjs measures the blur with the same counts
