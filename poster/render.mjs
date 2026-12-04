// Renders poster.html to print and phone files.
//   node poster/render.mjs [scale]      scale 2 (default) = 2480 x 3508 px, A4 at 300 dpi
// Outputs next to this script: Built-Different-Poster.png, Built-Different-Poster-A4.pdf,
// Built-Different-Poster-WhatsApp.jpg (1600 px wide).
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

const dir = path.dirname(fileURLToPath(import.meta.url));
const scale = Number(process.argv[2] || 2);
const out = n => path.join(dir, n);

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1240, height: 1754 }, deviceScaleFactor: scale });
page.on('pageerror', e => { console.error('page error:', e.message); process.exitCode = 1; });
await page.goto(pathToFileURL(path.join(dir, 'poster.html')).href + '?print');
await page.waitForSelector('body[data-ready="1"]', { timeout: 60000 });
const png = out(scale === 2 ? 'Built-Different-Poster.png' : `poster-x${scale}.png`);
await page.locator('#poster').screenshot({ path: png });
console.log('wrote', png);

if (scale === 2) {
  // PDF: the 300 dpi picture on one A4 page, so filters and textures print exactly as on screen
  const b64 = fs.readFileSync(png).toString('base64');
  const pdfPage = await browser.newPage();
  await pdfPage.setContent(`<!DOCTYPE html><style>@page{size:210mm 297mm;margin:0}html,body{margin:0}img{display:block;width:210mm;height:297mm}</style><img src="data:image/png;base64,${b64}">`);
  await pdfPage.waitForFunction(() => document.images[0].complete);
  await pdfPage.pdf({ path: out('Built-Different-Poster-A4.pdf'), width: '210mm', height: '297mm', printBackground: true, margin: { top: 0, right: 0, bottom: 0, left: 0 } });
  console.log('wrote', out('Built-Different-Poster-A4.pdf'));

  // phone copy: 1600 px wide JPEG, small enough that WhatsApp does not crush it
  const jpgPage = await browser.newPage({ viewport: { width: 1600, height: 2263 } });
  await jpgPage.setContent(`<!DOCTYPE html><style>html,body{margin:0}img{display:block;width:1600px;height:2263px}</style><img src="data:image/png;base64,${b64}">`);
  await jpgPage.waitForFunction(() => document.images[0].complete);
  await jpgPage.screenshot({ path: out('Built-Different-Poster-WhatsApp.jpg'), type: 'jpeg', quality: 90 });
  console.log('wrote', out('Built-Different-Poster-WhatsApp.jpg'));
}
await browser.close();
