// node tools/seams.cjs  -> checks that every beat opens on exactly the frame the previous one ended on (PowerPoint joins)
const path = require('path'), fs = require('fs');
const { chromium } = (() => { try { return require('playwright'); } catch (e) { return require('/opt/node22/lib/node_modules/playwright'); } })();
(async () => {
  const src = fs.readFileSync(path.join(__dirname, '..', 'audio.js'), 'utf8');
  const LEN = JSON.parse(src.slice(src.indexOf('{'), src.lastIndexOf('}') + 1)).beats.map(b => b.loopStart);
  const b = await chromium.launch({ args: ['--force-color-profile=srgb'] });
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  p.on('pageerror', e => console.log('[err]', e.message));
  await p.goto('file://' + path.resolve(__dirname, '..', 'thought-of-the-day.html') + '?render=1');
  await p.waitForFunction('window.__ready === true', null, { timeout: 120000 });
  { const d = await p.evaluate(() => [document.getElementById('c').width, document.getElementById('c').height]); if (d[0] !== 1920 || d[1] !== 1080) throw new Error('canvas is ' + d.join('x') + ', expected 1920x1080: the renderer is not drawing at full size'); }
  let A = 0, bad = 0;
  for (let k = 0; k < 3; k++) {
    A += LEN[k];
    // same ambient clock both sides (grain frame included): only the beat logic may differ
    const d = await p.evaluate(([k, tEnd, A]) => {
      const c = document.getElementById('c'), g = c.getContext('2d', { willReadFrequently: true });
      window.__frame(k, tEnd, A); const a = g.getImageData(0, 0, c.width, c.height).data;
      window.__frame(k + 1, 0, A); const bb = g.getImageData(0, 0, c.width, c.height).data;
      let s = 0, m = 0, n = 0; for (let i = 0; i < a.length; i += 4) for (let j = 0; j < 3; j++) { const v = Math.abs(a[i + j] - bb[i + j]); s += v; if (v > m) m = v; if (v > 12) n++; }
      return { mean: s / (a.length * .75), max: m, over12: n / (a.length * .75) };
    }, [k, LEN[k] - 1 / 30, A]);          // the video's last frame (at LS itself the live hold's beat has already begun)
    const ok = d.mean < 1 && d.over12 < .002;
    if (!ok) bad++;
    console.log(`beat ${k + 1} -> ${k + 2}: mean |diff| ${d.mean.toFixed(3)}, max ${d.max}, pixels off by >12: ${(d.over12 * 100).toFixed(3)}%  ${ok ? 'OK' : 'JUMP'}`);
  }
  await b.close(); process.exit(bad ? 1 : 0);
})();
