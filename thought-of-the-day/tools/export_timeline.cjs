// node tools/export_timeline.cjs  -> timeline.json (event times read straight from the slide, for the score)
const path = require('path'), fs = require('fs');
const { chromium } = (() => { try { return require('playwright'); } catch (e) { return require('/opt/node22/lib/node_modules/playwright'); } })();
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file://' + path.resolve(__dirname, '..', 'thought-of-the-day.html') + '?render=1');
  await p.waitForFunction('window.__ready === true', null, { timeout: 120000 });
  const info = await p.evaluate('window.__info');
  fs.writeFileSync(path.resolve(__dirname, '..', 'timeline.json'), JSON.stringify(info, null, 1));
  console.log('timeline.json: beats', info.DUR.join(' / '), 's,', info.copies.length, 'copies');
  await b.close();
})();
