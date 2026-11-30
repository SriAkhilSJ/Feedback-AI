import { chromium } from 'playwright/test';

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 320, height: 640 } });
await page.goto('https://feedback-ai-omega.vercel.app', { waitUntil: 'networkidle', timeout: 60000 });
await page.waitForTimeout(1500);

const wide = await page.evaluate(() => {
  const out = [];
  for (const el of document.querySelectorAll('*')) {
    const r = el.getBoundingClientRect();
    if (r.width > window.innerWidth + 1 || r.right > window.innerWidth + 1) {
      out.push({
        tag: el.tagName.toLowerCase(),
        cls: (el.getAttribute('class') || '').slice(0, 70),
        w: Math.round(r.width),
        right: Math.round(r.right),
      });
    }
  }
  return out.slice(0, 12);
});
console.log(JSON.stringify(wide, null, 1));
await browser.close();
