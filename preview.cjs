// Screenshots each font's preview.html into preview.png. Needs Playwright and Chrome: npm i playwright && node preview.cjs
const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch({ channel: 'chrome' });
  for (const name of ['skate', 'spiffy']) {
    const page = await browser.newPage({ viewport: { width: 1400, height: 600 } });
    await page.goto(`file://${__dirname}/${name}/preview.html`);
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: `${__dirname}/${name}/preview.png`, fullPage: true });
  }
  await browser.close();
})();
