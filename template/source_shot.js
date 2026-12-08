// Real screenshot of a figure/element from the source page (LinkedIn image: never a generated graphic).
// Usage: node source_shot.js <url> <css selector> <out.png> [index]
// Lists the first matching elements with their text, then saves element [index] (default 0).
// Example: node source_shot.js https://almanac.httparchive.org/en/2025/page-weight figure out/li.png 0
const { chromium } = require('playwright');
(async () => {
  const [url, sel, out, idx = '0'] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1200, height: 1500 }, deviceScaleFactor: 2 });
  await p.goto(url, { waitUntil: 'networkidle', timeout: 60000 });
  const els = await p.$$(sel);
  for (let i = 0; i < els.length && i < 15; i++) {
    console.log(i, (await els[i].innerText().catch(() => '')).slice(0, 120).replace(/\n/g, ' | '));
  }
  await els[+idx].screenshot({ path: out });
  console.log('saved', out);
  await b.close();
})();
