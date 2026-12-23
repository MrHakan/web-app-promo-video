// Captions, cards and the end title as pictures with a clear background (promo.py starts it).
//   node captions.mjs <series dir> <video dir> <timeline.json> [--draft]
// Only frames that differ from the one before are taken; build/overlay/list.txt gives each its time (ffmpeg concat).
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const [SERIES, VIDEO, timeline] = process.argv.slice(2), draft = process.argv.includes('--draft');
const { chromium } = createRequire(path.join(process.env.PROMO_HOME, 'package.json'))('playwright');
const series = JSON.parse(fs.readFileSync(path.join(SERIES, 'series.json'), 'utf8')), e = JSON.parse(fs.readFileSync(timeline, 'utf8'));
const theme = { ink: '#07111f', text: '#eef3f6', accent: '#f4b63f', second: '#5fb3c4', ...series.theme };
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const font = (w) => `@font-face { font-family: "Barlow Semi Condensed"; font-weight: ${w}; src: url("${pathToFileURL(path.join(HERE, '../assets/fonts', `barlow-semi-condensed-${w}.woff2`))}") format("woff2"); }`;

// Each element is shown from a to b; a tween moves one from a state to rest (or away from it).
const html = [], shown = [], tweens = [];
const come = (sel, at, d, from) => tweens.push({ sel, at, d, from }), go = (sel, at, d) => tweens.push({ sel, at, d, from: { o: 0 }, out: true });
e.cuts.forEach((c, i) => {
  if (c.caption) {
    const id = `cap${i}`, a = c.start + (c.captionFrom ?? 0), b = c.captionTo ? c.start + c.captionTo : c.end;
    html.push(`<div class="cap ${c.captionTop ? 'top' : ''}" id="${id}"><div class="rule"></div><div class="txt">${esc(c.caption)}</div></div>`);
    shown.push([id, a, b]);
    come(`#${id} .rule`, a + 0.3, 0.6, { x: 0 }); come(`#${id} .txt`, a + 0.4, 0.5, { o: 0, y: 16 }); go(`#${id}`, b - 0.35, 0.3);
  }
  if (c.card) {
    const id = `card${i}`;
    html.push(`<div class="card" id="${id}"><div class="rule"></div><div class="name">${esc(c.card.name)}</div><div class="cells">${c.card.rows.map(([k, v]) => `<div class="cell"><span class="k">${esc(k)}</span><span class="v">${esc(v)}</span></div>`).join('')}</div></div>`);
    shown.push([id, c.start, c.end]);
    come(`#${id} .rule`, c.start + 0.08, 0.4, { x: 0 }); come(`#${id} .name`, c.start + 0.1, 0.35, { o: 0, y: 14 }); come(`#${id} .cells`, c.start + 0.2, 0.35, { o: 0, y: 10 });
  }
  if (c.title) {
    const t = c.start + (c.title.at ?? 0), m = e.music;
    const credit = [m && `Music: “${m.title}”${m.artist ? ` by ${m.artist}` : ''}${m.license ? ` (${m.license})` : ''}`, series.credit, e.credit].filter(Boolean).map(esc).join('<br>');
    const T = c.title;
    html.push(`<div id="title"><div id="t1">${esc(T.name ?? series.name)}</div><div id="t2">${esc(T.subject ?? '')}</div><div id="t3">${esc(T.line ?? series.line ?? '')}</div><div id="t4"><span>${esc(T.address ?? series.address ?? '')}</span><div class="ul"></div></div><div id="credit">${credit}</div></div>`);
    shown.push(['title', t, e.length]);
    come('#t1', t + 0.5, 1, { o: 0, y: 24 }); come('#t2', t + 1.1, 0.8, { o: 0, y: 14 }); come('#t3', t + 1.5, 0.8, { o: 0 }); come('#t4', t + 1.8, 0.8, { o: 0 });
    come('#t4 .ul', t + 2, 0.8, { x: 0 }); come('#credit', t + 2.2, 0.8, { o: 0 }); go('#title', e.length - 1.3, 1.2);
  }
});

const page0 = `<!doctype html><meta charset="utf-8"><style>
${font(500)} ${font(600)}
* { margin: 0; padding: 0; box-sizing: border-box; }
html, body { width: 1920px; height: 1080px; overflow: hidden; background: transparent; font-family: "Barlow Semi Condensed", sans-serif; font-weight: 500; color: ${theme.text}; }
.cap, .card, #title { position: absolute; inset: 0; display: flex; flex-direction: column; justify-content: flex-end; align-items: flex-start; visibility: hidden; }
.rule { width: 56px; height: 3px; background: ${theme.accent}; transform-origin: left center; }
.cap { padding: 0 0 132px 112px; gap: 16px; } .cap.top { justify-content: flex-start; padding: 76px 0 0 112px; }
.txt, .name, .cells { background: color-mix(in srgb, ${theme.ink} 82%, transparent); }
.txt { font-size: 56px; letter-spacing: .015em; line-height: 1.1; max-width: 1200px; padding: 10px 22px 12px; margin-left: -22px; border-radius: 4px; }
.card { padding: 0 0 96px 90px; } .card .rule { margin: 0 0 14px 22px; }
.name { font-size: 60px; font-weight: 600; line-height: 1.1; padding: 12px 26px 6px 22px; border-radius: 4px 4px 0 0; }
.cells { display: flex; gap: 38px; padding: 12px 28px 16px 22px; border-radius: 0 4px 4px 4px; }
.cell { display: flex; flex-direction: column; gap: 2px; white-space: nowrap; }
.k { font-size: 23px; letter-spacing: .05em; color: ${theme.second}; } .v { font-size: 36px; font-weight: 600; font-variant-numeric: tabular-nums; }
#title { padding: 0 140px 180px; justify-content: center; align-items: center; gap: 22px; text-align: center; }
#t1 { font-size: 132px; font-weight: 600; letter-spacing: .04em; line-height: 1; } #t2 { font-size: 46px; letter-spacing: .06em; color: ${theme.second}; } #t3 { font-size: 40px; }
#t4 { font-size: 36px; letter-spacing: .04em; display: flex; flex-direction: column; align-items: center; gap: 10px; margin-top: 18px; } .ul { width: 100%; height: 2px; background: ${theme.accent}; }
#credit { position: absolute; left: 0; right: 0; bottom: 48px; font-size: 26px; line-height: 1.45; letter-spacing: .04em; opacity: .62; }
</style><body>${html.join('\n')}</body>`;

const dir = path.join(VIDEO, 'build', 'overlay');
fs.rmSync(dir, { recursive: true, force: true });
fs.mkdirSync(dir, { recursive: true });
fs.writeFileSync(path.join(dir, 'page.html'), page0);
const executablePath = process.env.BROWSER_EXECUTABLE_PATH || undefined;
const browser = await chromium.launch({ executablePath, channel: executablePath ? undefined : 'chromium', args: ['--mute-audio', '--allow-file-access-from-files'] });
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: draft ? 2 / 3 : 2 });
page.on('pageerror', (x) => console.error('captions:', x.message));
await page.goto(pathToFileURL(path.join(dir, 'page.html')).href);
await page.evaluate(async ({ shown, tweens }) => {
  await Promise.all([500, 600].map((w) => document.fonts.load(`${w} 40px "Barlow Semi Condensed"`)));
  const els = tweens.map((t) => { const el = document.querySelector(t.sel); return { ...t, el, rest: +getComputedStyle(el).opacity }; });
  window.at = (t) => {
    let state = '';
    for (const [id, a, b] of shown) { const on = t >= a - 1e-6 && t < b - 1e-6; document.getElementById(id).style.visibility = on ? 'visible' : 'hidden'; if (on) state += id + ' '; }
    for (const w of els) {
      const on = w.el.closest('[id^=cap], [id^=card], #title').style.visibility === 'visible';
      let p = Math.max(0, Math.min(1, (t - w.at) / w.d));
      p = w.out ? 1 - p * p : 1 - (1 - p) ** 3;
      if ('o' in w.from) w.el.style.opacity = (w.rest * p).toFixed(3);
      if ('y' in w.from || 'x' in w.from) w.el.style.transform = 'x' in w.from ? `scaleX(${p.toFixed(4)})` : `translateY(${(w.from.y * (1 - p)).toFixed(2)}px)`;
      if (on) state += p.toFixed(4) + ' ';
    }
    return state;
  };
}, { shown, tweens });

const N = Math.round(e.length * e.fps), list = [];
let was = null;
for (let f = 0; f < N; f++) {
  const now = await page.evaluate((t) => window.at(t), f / e.fps);
  if (now !== was) {
    await page.screenshot({ path: path.join(dir, `${String(f).padStart(5, '0')}.png`), omitBackground: true });
    list.push([f, 0]);
    was = now;
  }
  list[list.length - 1][1]++;
}
const file = ([f]) => `file '${String(f).padStart(5, '0')}.png'`;
fs.writeFileSync(path.join(dir, 'list.txt'), 'ffconcat version 1.0\n' + list.map((x) => `${file(x)}\nduration ${(x[1] / e.fps).toFixed(6)}\n`).join('') + file(list[list.length - 1]) + '\n');
await browser.close();
console.log(`captions: ${list.length} pictures for ${N} frames`);
