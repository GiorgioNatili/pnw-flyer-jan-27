// Turns index.html into the newsletter pictures.
//
//   npm install                     (once)
//   npx playwright install chromium (once; or set CHROME_PATH to a Chrome you already have)
//   npm run render                  -> newsletter/600/*.jpg and newsletter/400/*.jpg
//
// GitHub Actions runs this on every push to main (.github/workflows/pages.yml), then publishes the site.
//
// Each size gives four pictures, cut from the page at the element with id="register-area":
//   top.jpg       everything above the register block       -> click opens the event page
//   register.jpg  the register block                        -> click opens register/
//   bottom.jpg    everything below it (sponsors, footer)    -> click opens the event page
//   full.jpg      the whole page in one picture (for previews and social posts)
// It also saves newsletter/space-oddity-us-letter.pdf: the whole page, US Letter, for printing.
// Newsletters already sent ask for these exact file names, so never rename or remove them.

import { chromium } from 'playwright';
import { mkdir, readFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SITE = 'https://giorgionatili.github.io/pnw-flyer-jan-27/'; // the page's own links point here
const AREA = '#register-area';
const SCALE = 2;     // pictures are saved at twice the size, so they stay sharp on high-resolution screens
const QUALITY = 85;  // JPEG quality

// name = folder and the width the newsletter shows; viewport = the browser width used to draw it;
// zoom = how much larger than the page's own 600 px layout the picture is drawn.
// 600 and 960 are drawn in a 700 px window because the page switches to its stacked phone layout below 620 px.
// 960 is the 600 layout drawn 1.6 times larger (600 x 1.6 = 960), saved just as sharp.
const SIZES = [
  { name: '600', viewport: 700, zoom: 1 },
  { name: '400', viewport: 400, zoom: 1 },
  { name: '960', viewport: 700, zoom: 1.6 },
];

const TYPES = { '.html': 'text/html', '.jpg': 'image/jpeg', '.png': 'image/png', '.pdf': 'application/pdf', '.ics': 'text/calendar' };

const PDF_NAME = 'space-oddity-us-letter.pdf';
const PDF_SCALE = 1.15; // 1.15 fills the Letter width with the 600 px layout (text about 15 px)

// Serve the site's own addresses from this folder, so new or changed images show before they are published.
async function serveLocal(route) {
  let rel = decodeURIComponent(new URL(route.request().url()).pathname).replace('/pnw-flyer-jan-27/', '');
  if (rel === '' || rel.endsWith('/')) rel += 'index.html';
  try {
    const body = await readFile(path.join(ROOT, rel));
    await route.fulfill({ body, contentType: TYPES[path.extname(rel)] || 'application/octet-stream' });
  } catch {
    await route.fulfill({ status: 404, body: `not found in the repository: ${rel}` });
  }
}

const browser = await chromium.launch(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {});
try {
  for (const size of SIZES) {
    const page = await browser.newPage({ viewport: { width: size.viewport, height: 1000 }, deviceScaleFactor: SCALE * size.zoom });

    await page.route(`${SITE}**`, (route) => serveLocal(route));

    await page.goto(SITE, { waitUntil: 'networkidle' });
    await page.evaluate(() => document.fonts.ready);

    // Make the window as tall as the page, so every coordinate below is a page coordinate.
    const height = await page.evaluate(() => document.documentElement.scrollHeight);
    await page.setViewportSize({ width: size.viewport, height });

    const card = await page.locator('table.container').first().boundingBox();
    const area = await page.locator(AREA).boundingBox();
    if (!card || !area) throw new Error(`index.html needs a table with class="container" and an element with id="${AREA.slice(1)}"`);

    const x = Math.round(card.x), width = Math.round(card.width);
    const y0 = Math.round(card.y), y1 = Math.round(area.y), y2 = Math.round(area.y + area.height), y3 = Math.round(card.y + card.height);
    const parts = { full: [y0, y3], top: [y0, y1], register: [y1, y2], bottom: [y2, y3] };

    const dir = path.join(ROOT, 'newsletter', size.name);
    await mkdir(dir, { recursive: true });
    for (const [name, [from, to]] of Object.entries(parts)) {
      if (to - from < 1) throw new Error(`${size.name}/${name}.jpg would be empty: check where id="${AREA.slice(1)}" sits`);
      await page.screenshot({ path: path.join(dir, `${name}.jpg`), type: 'jpeg', quality: QUALITY, clip: { x, y: from, width, height: to - from } });
      console.log(`newsletter/${size.name}/${name}.jpg  shown at ${Math.round(width * size.zoom)}x${Math.round((to - from) * size.zoom)} px, saved at ${SCALE}x`);
    }
    await page.close();
  }

  // The printable version: the whole page as a US Letter PDF, links kept. Print rules live in index.html (@media print).
  const pdf = await browser.newPage();
  await pdf.route(`${SITE}**`, (route) => serveLocal(route));
  await pdf.goto(SITE, { waitUntil: 'networkidle' });
  await pdf.evaluate(() => document.fonts.ready);
  await pdf.pdf({
    path: path.join(ROOT, 'newsletter', PDF_NAME),
    format: 'Letter',
    printBackground: true,
    scale: PDF_SCALE,
    margin: { top: '0.5in', right: '0.5in', bottom: '0.5in', left: '0.5in' },
  });
  console.log(`newsletter/${PDF_NAME}  US Letter, scale ${PDF_SCALE}`);
} finally {
  await browser.close();
}
