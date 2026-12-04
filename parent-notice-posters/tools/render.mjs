// Render posters: node tools/render.mjs [ids...] [--full] [--review-scale=0.56]
// src/NN-name.html -> review/NN-name.jpg (small, for checking)
//                  -> renders/NN-name.png (2x = 2480x3508, A4 @ 300 dpi) with --full
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const args = process.argv.slice(2);
const full = args.includes('--full');
const rs = parseFloat((args.find(a => a.startsWith('--review-scale=')) || '=0.56').split('=')[1]);
const ids = args.filter(a => !a.startsWith('--'));
let files = fs.readdirSync(path.join(ROOT, 'src')).filter(f => f.endsWith('.html')).sort();
if (ids.length) files = files.filter(f => ids.some(id => f.startsWith(id)));

const browser = await chromium.launch();
async function shoot(file, dsf, out, type) {
  const ctx = await browser.newContext({ viewport: { width: 1240, height: 1754 }, deviceScaleFactor: dsf });
  const page = await ctx.newPage();
  await page.goto('file://' + path.join(ROOT, 'src', file), { waitUntil: 'networkidle' });
  await page.evaluate(async () => {
    await document.fonts.ready;
    await Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; })));
  });
  await page.waitForTimeout(250);
  const el = await page.$('#poster');
  await el.screenshot({ path: out, type, ...(type === 'jpeg' ? { quality: 88 } : {}) });
  await ctx.close();
}
for (const f of files) {
  const stem = f.replace(/\.html$/, '');
  await shoot(f, rs, path.join(ROOT, 'review', stem + '.jpg'), 'jpeg');
  if (full) await shoot(f, 2, path.join(ROOT, 'renders', stem + '.png'), 'png');
  console.log('rendered', stem, full ? '(+full)' : '');
}
await browser.close();
