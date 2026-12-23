// HTML pages to 1280x720 JPEGs: thumbs.mjs '[["page.html", "out.jpg"], ...]' (youtube.py starts it). Prints a line for text that runs off.
import path from 'node:path';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';

const { chromium } = createRequire(path.join(process.env.PROMO_HOME, 'package.json'))('playwright');
const executablePath = process.env.BROWSER_EXECUTABLE_PATH || undefined;
const browser = await chromium.launch({ executablePath, channel: executablePath ? undefined : 'chromium', args: ['--allow-file-access-from-files'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
for (const [from, to] of JSON.parse(process.argv[2])) {
  await page.goto(pathToFileURL(from).href);
  await page.evaluate(() => document.fonts.ready);
  if (await page.evaluate(() => [...document.querySelectorAll('.head, .pill')].some((x) => { const r = x.getBoundingClientRect(); return r.left < 20 || r.right > 1260 || r.bottom > 700; }))) console.log(`${to}: the text runs off the thumbnail, lower thumbnail.size`);
  await page.screenshot({ path: to, type: 'jpeg', quality: 93 });
}
await browser.close();
