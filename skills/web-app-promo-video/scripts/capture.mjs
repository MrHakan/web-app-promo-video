// Films one shot of a web app, frame by frame on a virtual clock (promo.py starts it).
//   node capture.mjs <series dir> <video dir> <shot> [--draft] [--still [--at 1,3.5]]
// Writes frames/<shot>/00000.jpg ... with boxes.json (the framing of each frame), or stills/<shot>-<n>.jpg.
//
// The browser's screenshot clip only moves by whole pixels, which makes a slow zoom tremble. So the clip stays
// still here, around everything the move will need and at a high pixel ratio; zoom.py makes the move afterwards.
//
// Two settings keep panels from coming out blank in some of the frames. The ratio is the browser's own
// (--force-device-scale-factor), never the clip's `scale`, which makes the page redraw at a new size for every picture.
// And the browser may use more memory for what it has drawn: at 4x one layer of a page takes 130 MB, and past the
// limit it leaves parts out.
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const die = (m) => { console.error(m); process.exit(1); };
const argv = process.argv.slice(2), flag = (f) => argv.includes(f), value = (f) => argv[argv.indexOf(f) + 1];
const [SERIES, VIDEO, name] = argv;
const draft = flag('--draft'), still = flag('--still');
const read = (f) => JSON.parse(fs.readFileSync(f, 'utf8'));
const { chromium } = createRequire(path.join(process.env.PROMO_HOME, 'package.json'))('playwright');

const series = read(path.join(SERIES, 'series.json'));
const { defaults = {}, shots } = read(path.join(VIDEO, 'shots.json'));
const shot = shots.find((s) => s.name === name) ?? die(`no shot "${name}"; there are: ${shots.map((s) => s.name).join(', ')}`);
const o = { ...series.defaults, ...defaults, ...shot };
const app = series.app ?? {};
const js = (v) => Array.isArray(v) ? v.join('\n') : v;  // a script may be a list of lines

// ---- framing
const OUT_W = 3840, MAX_RATIO = 6;
const [W, H] = o.size ?? [1920, 1080];
const from = o.crop ?? [0, 0, W], to = o.cropTo ?? from;
for (const [x, y, w] of [from, to]) if (x < 0 || y < 0 || x + w > W + 0.01 || y + w * 9 / 16 > H + 0.01) die(`${name}: crop [${x}, ${y}, ${w}] (16:9, so ${(w * 9 / 16).toFixed(0)} high) does not fit in a ${W}x${H} page`);
const tight = Math.min(from[2], to[2]);
const ratio = draft ? 1 : Math.min(o.maxRatio ?? MAX_RATIO, Math.max(1, Math.ceil(OUT_W / tight - 0.02)));
if (!draft && ratio * tight < OUT_W * 0.75) console.log(`${name}: soft: ${tight} px wide at ${ratio}x is ${Math.round(ratio * tight)} px, scaled up to ${OUT_W}. Use a smaller page (size) or a wider crop.`);
const x0 = Math.floor(Math.min(from[0], to[0])), y0 = Math.floor(Math.min(from[1], to[1]));
const x1 = Math.min(W, Math.ceil(Math.max(from[0] + from[2], to[0] + to[2]))), y1 = Math.min(H, Math.ceil(Math.max(from[1] + from[2] * 9 / 16, to[1] + to[2] * 9 / 16)));
const clip = { x: x0, y: y0, width: x1 - x0, height: y1 - y0, scale: 1 };
const ease = (p) => o.linear ? p : p < 0.5 ? 2 * p * p : 1 - (-2 * p + 2) ** 2 / 2;
/** The framing at p, as fractions of the clip: left, top, right, bottom. */
const boxAt = (p) => {
  const [x, y, w] = from.map((a, i) => a + (to[i] - a) * ease(p));
  return [(x - x0) / clip.width, (y - y0) / clip.height, (x + w - x0) / clip.width, (y + w * 9 / 16 - y0) / clip.height];
};

// ---- the app: a folder served from here, or an address that is already running
let base = app.url, srv = null;
if (!base) {
  const root = path.resolve(SERIES, app.root ?? die('series.json: app needs a `root` folder or a `url`'));
  if (!fs.existsSync(root)) die(`app.root does not exist: ${root}`);
  const TYPES = { html: 'text/html', js: 'text/javascript', mjs: 'text/javascript', css: 'text/css', json: 'application/json', svg: 'image/svg+xml', png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg', webp: 'image/webp', gif: 'image/gif', ico: 'image/x-icon', woff2: 'font/woff2', wasm: 'application/wasm', mp3: 'audio/mpeg', ogg: 'audio/ogg', glb: 'model/gltf-binary' };
  srv = http.createServer((req, res) => {
    let f = path.join(root, decodeURIComponent(new URL(req.url, 'http://localhost').pathname));
    if (path.relative(root, f).startsWith('..')) { res.writeHead(403); res.end(); return; }
    if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
    if (!fs.existsSync(f)) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { 'Content-Type': TYPES[path.extname(f).slice(1).toLowerCase()] ?? 'application/octet-stream' });
    fs.createReadStream(f).pipe(res);
  });
  await new Promise((r) => srv.listen(0, '127.0.0.1', r));
  base = `http://127.0.0.1:${srv.address().port}/`;
}
const url = new URL(o.path ?? '', base);
for (const [k, v] of Object.entries(o.query ?? {})) url.searchParams.set(k, v);

const gpu = { darwin: ['--use-angle=metal'], win32: ['--use-angle=d3d11'] }[process.platform] ?? [];
const executablePath = process.env.BROWSER_EXECUTABLE_PATH || undefined;
const browser = await chromium.launch({ executablePath, channel: executablePath ? undefined : 'chromium', args: [...gpu, `--force-device-scale-factor=${ratio}`, `--force-gpu-mem-available-mb=${Math.min(8192, Math.round(os.totalmem() / 2 ** 21))}`, '--ignore-gpu-blocklist', '--enable-gpu-rasterization', '--mute-audio', '--autoplay-policy=no-user-gesture-required'] });
let failed = null;
try {
  const ctx = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: ratio, ...(o.context ?? {}) });
  // Text replacements in the app's scripts, e.g. its own limit on the pixel ratio of a canvas.
  const patches = (series.patches ?? []).map(([a, b]) => [new RegExp(a, 'g'), b]);
  if (patches.length) await ctx.route((u) => u.origin === url.origin, async (route) => {
    if (!['script', 'document'].includes(route.request().resourceType())) return route.continue();
    const response = await route.fetch();
    await route.fulfill({ response, body: patches.reduce((s, [a, b]) => s.replace(a, b), await response.text()) });
  });
  await ctx.addInitScript(`window.__filmOptions = ${JSON.stringify({ date: o.date, seed: o.seed, timers: o.timers })};`);
  await ctx.addInitScript({ path: path.join(HERE, 'page.js') });
  if (series.helpers) await ctx.addInitScript({ path: path.resolve(SERIES, series.helpers) });
  if (o.storage) await ctx.addInitScript(`for (const [k, v] of Object.entries(${JSON.stringify(o.storage)})) localStorage.setItem(k, v);`);
  const page = await ctx.newPage();
  page.on('pageerror', (e) => console.log(`${name}: page error: ${e.message}`));
  page.on('console', (m) => { if (m.type() === 'error') console.log(`${name}: console: ${m.text().slice(0, 200)}`); });
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const step = 1000 / (draft ? 15 : o.fps ?? 30);
  const run = async (seconds) => { for (let i = 0, n = Math.round(seconds * 1000 / step); i < n; i++) { await page.evaluate(`__film.step(${step})`); if (i % 30 === 0) await sleep(5); } };
  /** Runs a shot's script; time goes on while it waits for something. */
  const script = async (what, code) => {
    if (!code) return;
    let done = false;
    const p = page.evaluate(`(async () => { ${js(code)} })()`).finally(() => { done = true; });
    p.catch(() => {});
    for (const t0 = Date.now(); !done;) {
      await Promise.race([p.catch(() => {}), sleep(30)]);
      if (Date.now() - t0 > 60000) throw new Error(`${what} did not finish in 60 s`);
      if (!done) await page.evaluate(`__film.step(${step})`);
    }
    const r = await p;
    if (r != null) console.log(`${name}: ${what}: ${JSON.stringify(r).slice(0, 600)}`);
  };

  await page.goto(url.href, { waitUntil: 'domcontentloaded' });
  const ready = js(o.ready ?? series.ready ?? 'true');
  for (const t0 = Date.now(); ;) {
    if (await page.evaluate(`(() => { __film.step(${step}); try { return document.readyState === 'complete' && document.fonts.status === 'loaded' && !!(${ready}); } catch { return false; } })()`)) break;
    if (Date.now() - t0 > (o.timeout ?? 120) * 1000) {
      const seen = path.join(VIDEO, `${name}-not-ready.png`);
      await page.screenshot({ path: seen });
      throw new Error(`not ready after ${o.timeout ?? 120} s: ${ready}\n  what the page looked like: ${seen}`);
    }
    await sleep(15);
  }
  await run(o.preroll ?? 1);
  const css = [...(o.hide ?? []).map((s) => `${s} { display: none !important; }`), js(o.css) ?? ''];
  if (o.only) css.push(`${o.only} { position: fixed !important; inset: 0 !important; width: 100% !important; height: 100% !important; z-index: 2147483000 !important; margin: 0 !important; border: 0 !important; border-radius: 0 !important; }`);
  if (css.some(Boolean)) await page.addStyleTag({ content: css.join('\n') });
  await page.evaluate("window.dispatchEvent(new Event('resize'))");
  await script('setup', o.setup);
  await run(o.warmup ?? 1);
  await script('afterWarmup', o.afterWarmup);
  if (o.probe) console.log(`${name}: probe: ${JSON.stringify(await page.evaluate(js(o.probe)))}`);
  if (o.perFrame) await page.evaluate(`__film.perFrame = (t, p) => { ${js(o.perFrame)} }; 0`);

  const dir = still ? path.join(VIDEO, 'stills') : path.join(VIDEO, 'frames', name);
  if (!still) fs.rmSync(dir, { recursive: true, force: true });
  fs.mkdirSync(dir, { recursive: true });
  const cdp = await ctx.newCDPSession(page);
  const picture = async (quality) => Buffer.from((await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality, clip })).data, 'base64');
  // Three throwaway pictures: a resize still under way clears a canvas, and frame 0 would be black.
  for (let i = 0; i < 3; i++) { await picture(20); await page.evaluate(`__film.step(${step})`); }

  const n = Math.round(o.seconds * 1000 / step), boxes = [], t0 = Date.now();
  const at = still ? (flag('--at') ? value('--at').split(',').map((s) => Math.min(n - 1, Math.round(s * 1000 / step))) : [0, Math.floor(n / 2), n - 1]) : null;
  for (let f = 0; f < n; f++) {
    await page.evaluate(`__film.frame(${f * step / 1000}, ${f / Math.max(1, n - 1)}, ${step})`);
    if (at && !at.includes(f)) continue;
    boxes.push(boxAt(f / Math.max(1, n - 1)));
    fs.writeFileSync(path.join(dir, at ? `${name}-${at.indexOf(f)}.jpg` : `${String(f).padStart(5, '0')}.jpg`), await picture(95));
  }
  // For stills the framing goes to one file per shot, so that shots filmed side by side don't overwrite it.
  fs.writeFileSync(path.join(dir, at ? `${name}.json` : 'boxes.json'), JSON.stringify(boxes));
  console.log(`${name}: ${boxes.length} ${still ? 'stills' : 'frames'} at ${ratio}x in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
} catch (e) { failed = e; }
await browser.close();
srv?.close();
if (failed) die(`${name}: ${failed.message}`);
