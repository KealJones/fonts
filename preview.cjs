// Screenshots each font's preview.html into preview.png, and each favicon.svg into icon.png for phones. Needs Playwright and Chrome: npm i playwright && node preview.cjs
const fs = require('fs');
const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch({ channel: 'chrome' });
  for (const name of ['skate', 'spiffy']) {
    const page = await browser.newPage({ viewport: { width: 1400, height: 600 } });
    await page.goto(`file://${__dirname}/${name}/preview.html`);
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: `${__dirname}/${name}/preview.png`, fullPage: true });
  }
  for (const folder of ['.', 'skate', 'spiffy']) {
    const page = await browser.newPage({ viewport: { width: 180, height: 180 } });
    // Phones round the corners themselves, so the square goes to the edges.
    await page.setContent(`<body style="margin:0">${fs.readFileSync(`${__dirname}/${folder}/favicon.svg`, 'utf8').replace('rx="18"', '')}`);
    await page.screenshot({ path: `${__dirname}/${folder}/icon.png` });
  }
  await browser.close();
})();
