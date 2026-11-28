// Screenshot live pages for checking (run on GitHub). Usage: node tools/site_shot.js <outdir>
const { chromium } = require('playwright');
(async () => {
  const out = process.argv[2] || 'shots'; const b = await chromium.launch();
  for (const [name, w, h] of [['desk', 1280, 900], ['phone', 390, 844]]) {
    const p = await b.newPage({ viewport: { width: w, height: h } });
    p.on('console', m => { if (m.type() === 'error') console.log(name, 'CONSOLE', m.text()); });
    await p.goto('https://zoningtrack.com/dashboard?v=' + Date.now(), { waitUntil: 'networkidle' });
    await p.waitForTimeout(4000);
    const el = await p.$('#activity');
    console.log(name, 'activity visible:', el ? await el.isVisible() : 'missing');
    if (el && await el.isVisible()) await el.screenshot({ path: `${out}/activity-${name}.png` });
    await p.screenshot({ path: `${out}/dash-${name}.png` });
  }
  await b.close();
})();
