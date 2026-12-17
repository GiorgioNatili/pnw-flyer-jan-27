// Layout and print check for the flyer, the PDF and the two email layouts.
//
//   npm run render   (first: builds the pictures and the PDF that this checks)
//   npm run qa
//
// It opens each layout the way render.mjs draws it and reports:
//   overlap     two things on top of each other (text, pictures, icons, coloured boxes)
//   spill       something sticking out of the box it belongs to, or out of the flyer/card
//   clipped     content cut off by a box with a fixed size
//   tight       two separate blocks closer than the minimum gap
//   sponsors    sponsor logos not the same height or not on one centre line
//   image       a picture printed below 150 ppi, or blown up more than 1.5x in the newsletter pictures
//   text        print text smaller than 7 pt, or too little contrast with its background
//   pdf         page count, fonts (Type 3 fonts are refused by many print shops), links on the right spot
// Exit code 1 when anything fails. Warnings (WARN) do not fail.

import { chromium } from 'playwright';
import { readFile, writeFile, mkdtemp } from 'node:fs/promises';
import { execFileSync } from 'node:child_process';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SITE = 'https://giorgionatili.github.io/pnw-flyer-jan-27/';
const PDF_FILE = process.env.QA_PDF || path.join(ROOT, 'newsletter', 'space-oddity-us-letter.pdf');
const TYPES = { '.html': 'text/html', '.jpg': 'image/jpeg', '.png': 'image/png', '.woff2': 'font/woff2' };

// groups: separate blocks; two things in different groups must keep minGap px apart.
const FLYER_GROUPS = '.logo, h1, .sub, .lead, .art, .fact, .spk .lab, .sp, .bot .lab, .step, .loc .n, .loc p, .park, .loc img, .reg, .spons .lab, .v, .sl img, .cn span, .foot > *';
const TARGETS = [
  { name: 'PDF (flyer.html printed, 768 px = 8 in)', page: 'flyer.html', width: 768, print: true, card: '.f', groups: FLYER_GROUPS, minGap: 8, sponsors: '.spons img' },
  { name: '960 (flyer.html)', page: 'flyer.html', width: 960, card: '.f', groups: FLYER_GROUPS, minGap: 10, sponsors: '.spons img' },
  { name: '600 (index.html)', page: 'index.html', width: 700, card: 'table.container', groups: 'td', minGap: 6, sponsors: 'img[src*="sponsor-"]' },
  { name: '400 (index.html)', page: 'index.html', width: 400, card: 'table.container', groups: 'td', minGap: 6, sponsors: 'img[src*="sponsor-"]' },
];

async function serveLocal(route) {
  let rel = decodeURIComponent(new URL(route.request().url()).pathname).replace('/pnw-flyer-jan-27/', '');
  if (rel === '' || rel.endsWith('/')) rel += 'index.html';
  try { await route.fulfill({ body: await readFile(path.join(ROOT, rel)), contentType: TYPES[path.extname(rel)] || 'application/octet-stream' }); }
  catch { await route.fulfill({ status: 404 }); }
}

// Runs inside the page: measures everything and returns the findings.
function measure({ card: cardSel, groups: groupSel, minGap, print, sponsors }) {
  const out = [];
  const add = (level, check, msg) => out.push({ level, check, msg });
  const card = document.querySelector(cardSel);
  const C = card.getBoundingClientRect();
  const label = (el) => { let s = el.tagName.toLowerCase(); if (el.id) s += '#' + el.id; if (el.classList.length) s += '.' + [...el.classList].join('.'); return s; };
  const where = (l) => `${l.kind} "${l.label}" (${label(l.el)} at ${Math.round(l.r.left - C.left)},${Math.round(l.r.top - C.top)})`;
  const alpha = (c) => (c.startsWith('rgba') ? parseFloat(c.split(',')[3]) : c === 'transparent' ? 0 : 1);
  const painted = (cs) => alpha(cs.backgroundColor) > 0.05 || cs.backgroundImage !== 'none' ||
    ['Top', 'Right', 'Bottom', 'Left'].some((s) => parseFloat(cs[`border${s}Width`]) > 0 && cs[`border${s}Style`] !== 'none');

  // 1. collect what is drawn: text lines, pictures, icons, coloured boxes
  const leaves = [];
  for (const el of [card, ...card.querySelectorAll('*')]) {
    if (el.closest('svg') && el.tagName.toLowerCase() !== 'svg') continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none') continue;
    for (const n of el.childNodes) {
      if (n.nodeType !== 3 || !n.textContent.trim()) continue;
      const rg = document.createRange(); rg.selectNodeContents(n);
      // a text line is measured on its line box (font-size x line-height), where the letters sit;
      // the browser's text box is the font's full height and pokes out of tight line-heights without any ink there
      const lh = cs.lineHeight === 'normal' ? parseFloat(cs.fontSize) * 1.2 : parseFloat(cs.lineHeight);
      for (const q of rg.getClientRects()) if (q.width > 0.5 && q.height > 0.5) {
        const cut = Math.max(0, (q.height - lh) / 2);
        const r = new DOMRect(q.x, q.y + cut, q.width, q.height - 2 * cut);
        leaves.push({ el, kind: 'text', r, label: n.textContent.trim().replace(/\s+/g, ' ').slice(0, 32), cs });
      }
    }
    const r = el.getBoundingClientRect();
    if (r.width < 0.5 || r.height < 0.5 || el === card) continue;
    const tag = el.tagName.toLowerCase();
    if (tag === 'img') leaves.push({ el, kind: 'img', r, label: (el.getAttribute('alt') || '').slice(0, 24) || el.src.split('/').pop(), cs });
    else if (tag === 'svg') leaves.push({ el, kind: 'icon', r, label: 'svg', cs });
    else if (painted(cs)) leaves.push({ el, kind: 'box', r, label: label(el), cs });
  }
  const related = (a, b) => a.el === b.el || a.el.contains(b.el) || b.el.contains(a.el);

  // 2. overlaps
  for (let i = 0; i < leaves.length; i++) for (let j = i + 1; j < leaves.length; j++) {
    const a = leaves[i], b = leaves[j];
    if (related(a, b)) continue;
    const ix = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left);
    const iy = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top);
    if (ix > 1 && iy > 1) add('FAIL', 'overlap', `${where(a)} overlaps ${where(b)} by ${ix.toFixed(1)} x ${iy.toFixed(1)} px`);
  }

  // 3. spills: out of the card, or out of the coloured box that contains it
  for (const l of leaves) {
    if (l.r.left < C.left - 0.5 || l.r.right > C.right + 0.5 || l.r.top < C.top - 0.5 || l.r.bottom > C.bottom + 0.5)
      add('FAIL', 'spill', `${where(l)} sticks out of the ${cardSel}`);
    for (const box of leaves) {
      if (box.kind !== 'box' || box === l || !box.el.contains(l.el) || box.el === l.el) continue;
      if (box.cs.overflow !== 'visible') continue; // a clipping box: see 4
      const o = Math.max(box.r.left - l.r.left, l.r.right - box.r.right, box.r.top - l.r.top, l.r.bottom - box.r.bottom);
      if (o > (l.kind === 'text' ? 1.5 : 0.5)) add('FAIL', 'spill', `${where(l)} sticks out of ${label(box.el)} by ${o.toFixed(1)} px`); // text: browsers round line boxes by ~1 px
    }
  }

  // 4. clipped content
  for (const el of [card, ...card.querySelectorAll('*')]) {
    const cs = getComputedStyle(el);
    if (cs.overflowX === 'visible' && cs.overflowY === 'visible') continue;
    if (el.scrollHeight > el.clientHeight + 1 || el.scrollWidth > el.clientWidth + 1)
      add('FAIL', 'clipped', `${label(el)} cuts off its content (${el.scrollWidth}x${el.scrollHeight} inside ${el.clientWidth}x${el.clientHeight})`);
  }

  // 5. tight: separate blocks closer than minGap (side by side or one above the other)
  const groupOf = (el) => { const g = el.closest(groupSel); return g && card.contains(g) ? g : null; };
  const tight = new Map();
  for (let i = 0; i < leaves.length; i++) for (let j = i + 1; j < leaves.length; j++) {
    const a = leaves[i], b = leaves[j];
    if (a.kind === 'box' || b.kind === 'box') continue;
    const ga = groupOf(a.el), gb = groupOf(b.el);
    if (!ga || !gb || ga === gb || ga.contains(gb) || gb.contains(ga)) continue;
    const dx = Math.max(0, Math.max(a.r.left, b.r.left) - Math.min(a.r.right, b.r.right));
    const dy = Math.max(0, Math.max(a.r.top, b.r.top) - Math.min(a.r.bottom, b.r.bottom));
    if ((dx > 0 && dy > 0) || (dx === 0 && dy === 0)) continue; // diagonal, or an overlap (reported above)
    const gap = dx || dy;
    if (gap >= minGap) continue;
    const key = label(ga) + ' | ' + label(gb);
    if (!tight.has(key) || tight.get(key).gap > gap) tight.set(key, { gap, msg: `${where(a)} and ${where(b)}: ${gap.toFixed(1)} px apart (min ${minGap})` });
  }
  for (const t of tight.values()) add('FAIL', 'tight', t.msg);

  // 6. sponsors: same height, one centre line
  const sp = [...card.querySelectorAll(sponsors)].map((el) => ({ el, r: el.getBoundingClientRect() })).filter((s) => s.r.width > 0);
  if (sp.length) {
    const rows = []; // logos that wrap onto separate rows are checked row by row
    for (const s of sp) { const row = rows.find((rw) => Math.abs(rw[0].r.top + rw[0].r.height / 2 - (s.r.top + s.r.height / 2)) < s.r.height); row ? row.push(s) : rows.push([s]); }
    for (const row of rows) {
      const hs = row.map((s) => s.r.height), cs = row.map((s) => s.r.top + s.r.height / 2);
      const info = row.map((s) => `${s.el.src.split('/').pop()} ${s.r.width.toFixed(0)}x${s.r.height.toFixed(1)} centre ${(s.r.top + s.r.height / 2 - C.top).toFixed(1)}`).join('; ');
      if (Math.max(...hs) - Math.min(...hs) > 1) add('FAIL', 'sponsors', `logos in one row have different heights: ${info}`);
      if (Math.max(...cs) - Math.min(...cs) > 1) add('FAIL', 'sponsors', `logos in one row are not on one centre line: ${info}`);
      add('INFO', 'sponsors', info);
    }
  }

  // 7. pictures: printed resolution (print) or how much the 2x newsletter picture blows them up (screen)
  for (const l of leaves) {
    if (l.kind !== 'img' || !l.el.naturalWidth) continue;
    const s = l.cs.objectFit === 'cover' ? Math.max(l.r.width / l.el.naturalWidth, l.r.height / l.el.naturalHeight) : l.r.width / l.el.naturalWidth;
    if (print) { const ppi = 96 / s; add(ppi < 150 ? 'WARN' : 'INFO', 'image', `${l.el.src.split('/').pop()} prints at ${ppi.toFixed(0)} ppi`); }
    else if (s * 2 > 1.5) add('WARN', 'image', `${l.el.src.split('/').pop()} is blown up ${(s * 2).toFixed(1)}x in the 2x picture (soft)`);
  }

  // 8. text: smallest print size, contrast
  const lum = (rgb) => { const [r, g, b] = rgb.map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const rgbOf = (c) => (c.match(/[\d.]+/g) || []).slice(0, 3).map(Number);
  const bgOf = (el) => {
    for (let e = el; e; e = e.parentElement) {
      const cs = getComputedStyle(e);
      if (cs.backgroundImage.includes('gradient')) return (cs.backgroundImage.match(/rgba?\([^)]+\)/g) || []).map(rgbOf);
      if (cs.backgroundImage !== 'none') return null; // a picture behind the text: not measured
      if (alpha(cs.backgroundColor) > 0.5) return [rgbOf(cs.backgroundColor)];
    }
    return [[255, 255, 255]];
  };
  let smallest = null;
  for (const l of leaves) {
    if (l.kind !== 'text' || alpha(l.cs.color) < 0.05) continue;
    const px = parseFloat(l.cs.fontSize);
    if (!smallest || px < smallest.px) smallest = { px, l };
    const bgs = bgOf(l.el);
    if (!bgs) continue;
    const fg = lum(rgbOf(l.cs.color));
    const ratio = Math.min(...bgs.map((b) => { const L = lum(b); return (Math.max(L, fg) + 0.05) / (Math.min(L, fg) + 0.05); }));
    const large = px >= 24 || (px >= 18.66 && +l.cs.fontWeight >= 700);
    if (ratio < (large ? 3 : 4.5)) add(ratio < 3 ? 'FAIL' : 'WARN', 'text', `${where(l)} contrast ${ratio.toFixed(2)}:1 (${large ? 'large' : 'small'} text needs ${large ? 3 : 4.5}:1)`);
  }
  if (print && smallest) add(smallest.px * 0.75 < 7 ? 'FAIL' : 'INFO', 'text', `smallest text ${(smallest.px * 0.75).toFixed(1)} pt: ${where(smallest.l)}`);

  // links, for the PDF check
  const links = [...card.querySelectorAll('a[href]')].map((a) => ({ href: a.href, r: a.getBoundingClientRect().toJSON() }));
  // widely letter-spaced labels (SPEAKERS, LOCATION…) come out of PDF text extraction in pieces: list them
  const tracked = [...card.querySelectorAll('*')].filter((e) => { const cs = getComputedStyle(e); return parseFloat(cs.letterSpacing) > 0.1 * parseFloat(cs.fontSize); }).map((e) => e.innerText).join(' ');
  return { findings: out, links, card: C.toJSON(), text: card.innerText, tracked };
}

function have(cmd) { try { execFileSync('which', [cmd], { stdio: 'ignore' }); return true; } catch { return false; } }

async function checkPdf(links, pageText, tracked) {
  const out = [];
  const add = (level, check, msg) => out.push({ level, check, msg });
  let pdf;
  try { pdf = await readFile(PDF_FILE); } catch { add('FAIL', 'pdf', 'newsletter/space-oddity-us-letter.pdf is missing: run npm run render first'); return out; }
  if (!have('qpdf') || !have('pdffonts')) { add('WARN', 'pdf', 'qpdf and pdffonts (poppler) not installed: PDF not checked'); return out; }
  const pages = Number(execFileSync('qpdf', ['--show-npages', PDF_FILE]).toString().trim());
  add(pages === 1 ? 'INFO' : 'FAIL', 'pdf', `${pages} page(s)`);
  const fonts = execFileSync('pdffonts', [PDF_FILE]).toString().split('\n').slice(2).filter(Boolean);
  const t3 = fonts.filter((f) => /Type 3/.test(f)).length;
  const notEmb = fonts.filter((f) => / no +(yes|no) +(yes|no) +\d/.test(f)).length;
  add(t3 ? 'FAIL' : 'INFO', 'pdf', `${fonts.length} fonts, ${t3} Type 3 (print shops often refuse Type 3), ${notEmb} not embedded`);
  if (notEmb) add('FAIL', 'pdf', `${notEmb} fonts are not embedded`);
  // every word in the PDF must be a word on the page: catches letters spread apart ("Registrat ion")
  const words = (t) => t.normalize('NFKC').toLowerCase().split(/[^\p{L}\p{N}]+/u).filter((w) => w.length > 1);
  const known = new Set(words(pageText));
  const spaced = words(tracked);
  const odd = [...new Set(words(execFileSync('pdftotext', [PDF_FILE, '-']).toString()))].filter((w) => !known.has(w) && !spaced.some((t) => t.includes(w)));
  add(odd.length ? 'FAIL' : 'INFO', 'pdf', odd.length ? `words in the PDF that are not on the page (letters spread apart?): ${odd.slice(0, 12).join(', ')}` : 'PDF text matches the page word for word');
  const smask = (pdf.toString('latin1').match(/\/SMask/g) || []).length;
  if (smask) add('WARN', 'pdf', `${smask} soft-masked images (shadows/transparency): some viewers draw them as hard boxes`);
  // link rectangles: each must sit on its element (same offset for all links)
  const dir = await mkdtemp(path.join(os.tmpdir(), 'qa-'));
  const q = path.join(dir, 'q.pdf');
  execFileSync('qpdf', ['--qdf', '--object-streams=disable', PDF_FILE, q]);
  const txt = (await readFile(q)).toString('latin1');
  const annots = [];
  for (const obj of txt.split(/\nendobj/)) {
    if (!obj.includes('/Subtype /Link')) continue;
    const uri = (obj.match(/\/URI \((.*?)\)\n/) || [])[1];
    const rect = (obj.match(/\/Rect \[([\s\d.\-]+)\]/) || [])[1];
    if (uri && rect) annots.push({ uri, rect: rect.trim().split(/\s+/).map(Number) });
  }
  const offs = [];
  for (const l of links) {
    const a = annots.filter((x) => x.uri === l.href);
    if (!a.length) { add('FAIL', 'pdf', `no clickable area in the PDF for ${l.href}`); continue; }
    // biggest rectangle for this link, in CSS px from the page's top-left (792 pt page height, 0.75 pt per px)
    const big = a.map((x) => x.rect).sort((p, q2) => (q2[2] - q2[0]) * (q2[3] - q2[1]) - (p[2] - p[0]) * (p[3] - p[1]))[0];
    const [x0, y0, x1, y1] = big;
    const box = { x: x0 / 0.75, y: (792 - y1) / 0.75, w: (x1 - x0) / 0.75, h: (y1 - y0) / 0.75 };
    // the clickable area may be a little taller than an inline link (it covers the letters), never smaller
    const tooSmall = box.w < l.r.width - 2 || box.h < l.r.height - 2, tooBig = box.w > l.r.width + 4 || box.h > l.r.height + 6;
    if (tooSmall || tooBig)
      add('FAIL', 'pdf', `link ${l.href.slice(0, 50)}: clickable area ${box.w.toFixed(0)}x${box.h.toFixed(0)} px, element ${l.r.width.toFixed(0)}x${l.r.height.toFixed(0)} px`);
    // compare centres: the same offset for every link means every clickable area sits on its element
    offs.push({ href: l.href, dx: box.x + box.w / 2 - (l.r.x + l.r.width / 2), dy: box.y + box.h / 2 - (l.r.y + l.r.height / 2) });
  }
  if (offs.length > 1) {
    const spread = (k) => Math.max(...offs.map((o) => o[k])) - Math.min(...offs.map((o) => o[k]));
    if (spread('dx') > 2 || spread('dy') > 2) add('FAIL', 'pdf', `clickable areas are shifted from their elements by different amounts: ${JSON.stringify(offs.map((o) => [o.dx.toFixed(1), o.dy.toFixed(1)]))}`);
    else add('INFO', 'pdf', `${offs.length} links, each clickable area on its element (page offset ${offs[0].dx.toFixed(1)}, ${offs[0].dy.toFixed(1)} px)`);
  }
  return out;
}

// --font-render-hinting=none: Playwright's Chromium on Linux otherwise rounds letter widths to whole pixels
// (hinting); with the static fonts in fonts/ that spreads letters apart in the PDF ("Registrat ion").
const LAUNCH = { args: ['--font-render-hinting=none'], ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}) };
const browser = await chromium.launch(LAUNCH);
const lines = [];
let fails = 0;
try {
  for (const t of TARGETS) {
    const tab = await browser.newPage({ viewport: { width: t.width, height: 1000 } });
    await tab.route(`${SITE}**`, serveLocal);
    await tab.goto(SITE + t.page, { waitUntil: 'networkidle' });
    await tab.evaluate(() => document.fonts.ready);
    if (t.print) await tab.emulateMedia({ media: 'print' });
    const res = await tab.evaluate(measure, t);
    let findings = res.findings;
    if (t.print) findings = findings.concat(await checkPdf(res.links, res.text, res.tracked));
    lines.push(`== ${t.name}`);
    for (const f of findings) { lines.push(`${f.level.padEnd(4)} ${f.check.padEnd(8)} ${f.msg}`); if (f.level === 'FAIL') fails++; }
    if (!findings.some((f) => f.level !== 'INFO')) lines.push('PASS     no layout or print problems found');
    await tab.close();
  }
} finally { await browser.close(); }
lines.push(fails ? `\n${fails} problem(s) found` : '\nAll checks passed');
console.log(lines.join('\n'));
if (process.env.QA_OUT) await writeFile(process.env.QA_OUT, lines.join('\n') + '\n');
process.exit(fails ? 1 : 0);
