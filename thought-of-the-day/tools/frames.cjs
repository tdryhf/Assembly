// node tools/frames.cjs out_dir "beat:t[:A]" ...   -> PNG stills from the deterministic renderer (for review)
const path = require('path'), fs = require('fs');
const { chromium } = (() => { try { return require('playwright'); } catch (e) { return require('/opt/node22/lib/node_modules/playwright'); } })();
(async () => {
  const [, , outDir, ...specs] = process.argv; fs.mkdirSync(outDir, { recursive: true });
  const b = await chromium.launch({ args: ['--force-color-profile=srgb'] });
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  p.on('console', m => console.log('[page]', m.text())); p.on('pageerror', e => console.log('[err]', e.message));
  const t0 = Date.now();
  await p.goto('file://' + path.resolve(__dirname, '..', 'thought-of-the-day.html') + '?render=1');
  await p.waitForFunction('window.__ready === true', null, { timeout: 120000 });
  { const d = await p.evaluate(() => [document.getElementById('c').width, document.getElementById('c').height]); if (d[0] !== 1920 || d[1] !== 1080) throw new Error('canvas is ' + d.join('x') + ', expected 1920x1080: the renderer is not drawing at full size'); }
  console.log('ready in', Date.now() - t0, 'ms');
  for (const s of specs) {
    const [beat, t, A] = s.split(':').map(Number);
    const ft = Date.now();
    await p.evaluate(([b, t, A]) => window.__frame(b, t, A), [beat, t, isNaN(A) ? t : A]);
    const f = path.join(outDir, `b${beat}_${t.toFixed(2)}.png`);
    await p.screenshot({ path: f });
    console.log(f, Date.now() - ft, 'ms');
  }
  await b.close();
})();
