// Render PNG previews of the logo SVGs into assets/branding/previews/.
// Needs Node and Playwright (Chromium). Run build_logo.py first.
//   node tools/branding/render_previews.cjs
const { chromium } = require('playwright');
const { readFileSync, writeFileSync, mkdirSync } = require('node:fs');
const { join, resolve } = require('node:path');
const { pathToFileURL } = require('node:url');

const here = __dirname;
const root = resolve(here, '..', '..');
const branding = join(root, 'assets', 'branding');
const previews = join(branding, 'previews');
const build = join(here, 'build');

const INK = '#0F1317';
const LIGHT = '#ECEEF0';

// [svg file, background, output png, width in CSS px]
const sheets = [
  ['nullfront-logo.svg', INK, 'nullfront-logo.png', 1200],
  ['nullfront-logo-glow.svg', INK, 'nullfront-logo-glow.png', 1200],
  ['nullfront-logo-mono-white.svg', INK, 'nullfront-logo-mono-white.png', 1200],
  ['nullfront-logo-mono-dark.svg', LIGHT, 'nullfront-logo-mono-dark.png', 1200],
  ['nullfront-mark.svg', INK, 'nullfront-mark.png', 400],
  ['nullfront-mark-glow.svg', INK, 'nullfront-mark-glow.png', 400],
  ['nullfront-mark-mono-white.svg', INK, 'nullfront-mark-mono-white.png', 400],
  ['nullfront-mark-mono-dark.svg', LIGHT, 'nullfront-mark-mono-dark.png', 400],
];

(async () => {
const browser = await chromium.launch();
const page = await browser.newPage({ deviceScaleFactor: 1 });

async function shot(html, out, width, height) {
  await page.setViewportSize({ width, height });
  // Load from a file:// page so the local images are allowed.
  mkdirSync(build, { recursive: true });
  const file = join(build, '_preview.html');
  writeFileSync(file, html);
  await page.goto(pathToFileURL(file).href, { waitUntil: 'load' });
  await page.screenshot({ path: out, clip: { x: 0, y: 0, width, height } });
  console.log('wrote', out.slice(root.length + 1));
}

for (const [svg, bg, png, width] of sheets) {
  const src = readFileSync(join(branding, svg), 'utf8');
  const [, w, h] = src.match(/viewBox="0 0 ([\d.]+) ([\d.]+)"/);
  const pad = Math.round(width * 0.08);
  const imgH = Math.round((width * h) / w);
  const html = `<body style="margin:0;background:${bg}">
    <img src="${pathToFileURL(join(branding, svg))}" style="display:block;margin:${pad}px;width:${width}px;height:${imgH}px"></body>`;
  await shot(html, join(previews, png), width + 2 * pad, imgH + 2 * pad);
}

// Side-by-side fidelity sheet: draft | vector (same coordinates) | overlay.
const draft = pathToFileURL(join(previews, 'original-draft.png'));
const vector = pathToFileURL(join(build, 'draft-coords-glow.svg'));
const overlay = pathToFileURL(join(build, 'overlay.svg'));
// Crop to the logo area of the 1344x756 draft.
const crop = { x: 150, y: 170, w: 1010, h: 345 };
const layer = (url) => `<img src="${url}" style="position:absolute;left:${-crop.x}px;top:${-crop.y}px;width:1344px;height:756px">`;
const cell = (urls, label) => `
  <figure style="margin:0 0 12px">
    <figcaption style="font:600 18px monospace;color:#9fb;padding:6px 0">${label}</figcaption>
    <div style="width:${crop.w}px;height:${crop.h}px;overflow:hidden;position:relative">
      ${urls.map(layer).join('')}
    </div>
  </figure>`;
const html = `<body style="margin:0;padding:16px;background:#22272c">
  ${cell([draft], 'Original draft (raster)')}
  ${cell([vector], 'Vector, glow version, same coordinates')}
  ${cell([draft, overlay], 'Vector edges (red) over the draft')}
</body>`;
await shot(html, join(previews, 'compare-original-vs-vector.png'), crop.w + 32, 3 * (crop.h + 12 + 34) + 32);

await browser.close();
})();
