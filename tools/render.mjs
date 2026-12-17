// Turns the two pages into the newsletter pictures and the printable PDF.
//
//   npm install                     (once)
//   npx playwright install chromium (once; or set CHROME_PATH to a Chrome you already have)
//   npm run render
//
// GitHub Actions runs this on every push to main (.github/workflows/pages.yml), then publishes the site.
//
// From index.html (the event page, email layout):
//   newsletter/600/  and  newsletter/400/   cut in rows at the element with id="register-area":
//     top.jpg       everything above the register block       -> click opens the event page
//     register.jpg  the register block, full width            -> click opens register/
//     bottom.jpg    everything below it                       -> click opens the event page
// From flyer.html (the designer's flyer layout):
//   newsletter/960/   the register box sits in the right column, so its row is cut in two:
//     top.jpg       everything above the register box         -> event page
//     middle.jpg    agenda and location, left of the box      -> event page
//     register.jpg  the register box, to the right edge       -> register/
//     bottom.jpg    everything below it                       -> event page
//   newsletter/space-oddity-us-letter.pdf   the flyer on one US Letter page, links kept
// Every size also gets full.jpg (the whole page in one picture, for previews and social posts).
//
// Newsletters already sent ask for these exact file names, and the 960 code (embed/960.html) carries the
// widths of middle.jpg and register.jpg. Never rename the files; the build stops if the 960 cut moves.

import { chromium } from 'playwright';
import { mkdir, readFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SITE = 'https://giorgionatili.github.io/pnw-flyer-jan-27/'; // the pages' own links point here
const AREA = '#register-area';
const SCALE = 2;     // pictures are saved at twice the size, so they stay sharp on high-resolution screens
const QUALITY = 85;  // JPEG quality

// name = folder and the width the newsletter shows. viewport = the browser width used to draw it.
// page = which HTML file; card = the element that is the newsletter; cut = 'rows' or 'columns' (see above).
// 600 is drawn in a 700 px window because index.html switches to its stacked phone layout below 620 px.
const SIZES = [
  { name: '600', page: 'index.html', card: 'table.container', viewport: 700, cut: 'rows' },
  { name: '400', page: 'index.html', card: 'table.container', viewport: 400, cut: 'rows' },
  { name: '960', page: 'flyer.html', card: '.f', viewport: 960, cut: 'columns' },
];

// The printable flyer: flyer.html on US Letter with 0.25 in margins = 768 x 1008 CSS px of printable area.
const PDF = { page: 'flyer.html', name: 'space-oddity-us-letter.pdf', width: 768, height: 1008, margin: '0.25in' };

const TYPES = { '.html': 'text/html', '.jpg': 'image/jpeg', '.png': 'image/png', '.pdf': 'application/pdf', '.ics': 'text/calendar', '.woff2': 'font/woff2' };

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

async function open(browser, page, viewport, scale) {
  const tab = await browser.newPage({ viewport: { width: viewport, height: 1000 }, deviceScaleFactor: scale });
  await tab.route(`${SITE}**`, serveLocal);
  await tab.goto(SITE + page, { waitUntil: 'networkidle' });
  await tab.evaluate(() => document.fonts.ready);
  return tab;
}

// embed/960.html was pasted into newsletters with fixed widths for middle.jpg and register.jpg.
// If the register box moves sideways in flyer.html, those widths no longer match: stop the build.
async function checkColumnCut(size, left, right) {
  let code;
  try { code = await readFile(path.join(ROOT, 'embed', `${size.name}.html`), 'utf8'); } catch { return; }
  const want = (file) => Number((code.match(new RegExp(`newsletter/${size.name}/${file}\\.jpg" width="(\\d+)"`)) || [])[1]);
  const [l, r] = [want('middle'), want('register')];
  if (!l || !r) return;
  if (Math.abs(l - left) > 2 || Math.abs(r - right) > 2) {
    throw new Error(`The ${size.name} cut moved: embed/${size.name}.html expects ${l} + ${r} px, ${size.page} now gives ${left} + ${right} px. ` +
      'Put the register box back where it was, or add a new versioned size (CONTRIBUTING.md, section 6).');
  }
}

// --font-render-hinting=none: Playwright's Chromium on Linux otherwise rounds letter widths to whole pixels
// (hinting); with the static fonts in fonts/ that spreads letters apart in the PDF ("Registrat ion").
const LAUNCH = { args: ['--font-render-hinting=none'], ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}) };
const browser = await chromium.launch(LAUNCH);
try {
  for (const size of SIZES) {
    const tab = await open(browser, size.page, size.viewport, SCALE);
    // Make the window as tall as the page, so every coordinate below is a page coordinate.
    const height = await tab.evaluate(() => document.documentElement.scrollHeight);
    await tab.setViewportSize({ width: size.viewport, height });

    const card = await tab.locator(size.card).first().boundingBox();
    const area = await tab.locator(AREA).boundingBox();
    if (!card || !area) throw new Error(`${size.page} needs an element matching "${size.card}" and one with id="${AREA.slice(1)}"`);

    const r = Math.round;
    const x0 = r(card.x), x1 = r(card.x + card.width), y0 = r(card.y), y3 = r(card.y + card.height);
    const y1 = r(area.y), y2 = r(area.y + area.height), xr = r(area.x);
    const parts = { full: [x0, y0, x1, y3], top: [x0, y0, x1, y1], bottom: [x0, y2, x1, y3] };
    if (size.cut === 'rows') {
      parts.register = [x0, y1, x1, y2];
    } else {
      parts.middle = [x0, y1, xr, y2];
      parts.register = [xr, y1, x1, y2];
      await checkColumnCut(size, xr - x0, x1 - xr);
    }

    const dir = path.join(ROOT, 'newsletter', size.name);
    await mkdir(dir, { recursive: true });
    for (const [name, [ax, ay, bx, by]] of Object.entries(parts)) {
      if (bx - ax < 1 || by - ay < 1) throw new Error(`${size.name}/${name}.jpg would be empty: check where id="${AREA.slice(1)}" sits`);
      await tab.screenshot({ path: path.join(dir, `${name}.jpg`), type: 'jpeg', quality: QUALITY, clip: { x: ax, y: ay, width: bx - ax, height: by - ay } });
      console.log(`newsletter/${size.name}/${name}.jpg  ${bx - ax}x${by - ay} px, saved at ${SCALE}x`);
    }
    await tab.close();
  }

  // The printable flyer: one US Letter page. If the content has grown taller than the page,
  // the flyer is drawn narrower (it scales as one piece), so it always fits on one page.
  const tab = await open(browser, PDF.page, PDF.width, 1);
  await tab.emulateMedia({ media: 'print' });
  let h = await tab.evaluate(() => document.querySelector('.f').getBoundingClientRect().height);
  if (h > PDF.height) {
    const width = Math.floor(PDF.width * PDF.height / h);
    await tab.addStyleTag({ content: `.stage{width:${width}px!important;max-width:${width}px!important;margin:0 auto!important}` });
    console.log(`flyer taller than a Letter page (${Math.round(h)} px): printed ${width} px wide instead of ${PDF.width}`);
    h = PDF.height;
  }
  // centre the flyer from top to bottom: split the spare height between the top and bottom margins
  const spare = Math.max(0, PDF.height - h - 6) / 2 / 96; // inches; 6 px of slack, or Chrome adds a blank 2nd page
  const m = parseFloat(PDF.margin);
  const top = `${(m + spare).toFixed(3)}in`;
  // flyer.html's own @page margin wins over pdf() margins in Chrome, so set the page margins in CSS
  await tab.addStyleTag({ content: `@page{margin:${top} ${PDF.margin}}` });
  await tab.pdf({
    path: path.join(ROOT, 'newsletter', PDF.name),
    format: 'Letter',
    printBackground: true,
    margin: { top, right: PDF.margin, bottom: top, left: PDF.margin },
  });
  console.log(`newsletter/${PDF.name}  US Letter, one page (flyer ${Math.round(h)} of ${PDF.height} px tall)`);
  await tab.close();
} finally {
  await browser.close();
}
