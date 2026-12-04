// node tools/blurscan.cjs [--step 0.25] [--workers 4]
//
// Is the motion blur smooth everywhere? A frame averaged from n sub-frames shows stepped ghosts where things move
// more than a few pixels between sub-frames. For every step of every beat this renders the frame with render.cjs's own
// sub-frame count n and again with 3n, and measures how far they differ (at half resolution, 99th percentile of the
// per-pixel difference). Where n is enough the two agree; a high value means: raise n there (SUBFRAMES in render.cjs).
const path = require('path');
const { chromium } = (() => { try { return require('playwright'); } catch (e) { return require('/opt/node22/lib/node_modules/playwright'); } })();
const { subframes, LEN, A0 } = require('./render.cjs');

const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i < 0 ? d : process.argv[i + 1]; };
const STEP = +arg('step', 0.25), WORKERS = +arg('workers', 4), LIMIT = +arg('limit', 6);   // p99 above LIMIT (0-255) = visible steps
const URL = 'file://' + path.resolve(__dirname, '..', 'thought-of-the-day.html') + '?render=1';

(async () => {
  const jobs = []; for (let b = 0; b < 4; b++) for (let t = 0; t < LEN[b] - 1e-6; t += STEP) jobs.push([b, +t.toFixed(3)]);
  const res = [];
  await Promise.all(Array.from({ length: WORKERS }, async () => {
    const br = await chromium.launch({ args: ['--force-color-profile=srgb'] });
    const p = await br.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
    await p.goto(URL); await p.waitForFunction('window.__ready === true', null, { timeout: 180000 });
    const d = await p.evaluate(() => [document.getElementById('c').width, document.getElementById('c').height]);
    if (d[0] !== 1920 || d[1] !== 1080) throw new Error('canvas is ' + d.join('x') + ', expected 1920x1080');
    for (let jb; (jb = jobs.shift());) {
      const [b, t] = jb, n = subframes(b, t);
      const r = await p.evaluate(([b, t, A, n]) => {
        const c = document.getElementById('c');
        const grab = () => { const o = document.createElement('canvas'); o.width = 960; o.height = 540; const x = o.getContext('2d'); x.drawImage(c, 0, 0, 960, 540); return x.getImageData(0, 0, 960, 540).data; };
        window.__frameMB(b, t, A, 30, n); const a = grab();
        window.__frameMB(b, t, A, 30, n * 3); const z = grab();
        const hist = new Uint32Array(256); let s = 0;
        for (let i = 0; i < a.length; i += 4) { const v = (Math.abs(a[i] - z[i]) + Math.abs(a[i + 1] - z[i + 1]) + Math.abs(a[i + 2] - z[i + 2])) / 3; s += v; hist[Math.min(255, v | 0)]++; }
        const N = a.length / 4; let acc = 0, p99 = 0; for (let k = 255; k >= 0; k--) { acc += hist[k]; if (acc >= N * .01) { p99 = k; break; } }
        return [s / N, p99];
      }, [b, t, A0[b] + t, n]);
      res.push({ b, t, n, mean: r[0], p99: r[1] });
    }
    await br.close();
  }));
  res.sort((x, y) => x.b - y.b || x.t - y.t);
  let bad = 0;
  for (let b = 0; b < 4; b++) {
    const r = res.filter(x => x.b === b), w = r.reduce((m, x) => x.p99 > m.p99 ? x : m, r[0]);
    console.log(`beat ${b + 1}: worst t=${w.t.toFixed(2)} s  n=${w.n}  p99 ${w.p99}  mean ${w.mean.toFixed(2)}`);
    if (arg('all', null)) for (const x of r) if (x.p99 >= 3) console.log(`  t=${x.t.toFixed(2)} n=${x.n} p99 ${x.p99}`);
    for (const x of r) if (x.p99 > LIMIT) { bad++; console.log(`  STEPPED  t=${x.t.toFixed(2)} s  n=${x.n}  p99 ${x.p99}`); }
  }
  console.log(bad ? `${bad} stepped frames: raise SUBFRAMES there` : 'motion blur smooth everywhere');
  process.exit(bad ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
