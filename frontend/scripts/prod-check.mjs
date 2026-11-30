import { chromium } from 'playwright/test';

const base = 'https://feedback-ai-omega.vercel.app';
const browser = await chromium.launch();
const page = await browser.newPage();
const errors = [];
page.on('pageerror', (e) => errors.push(e.message.slice(0, 160)));

await page.goto(base, { waitUntil: 'networkidle', timeout: 60000 });
console.log('landing title:', await page.title());
console.log('dead anchors left:', await page.locator('a[href="#preview"], a[href="#integrations"]').count());
console.log('internship line:', await page.getByText(/Internship/i).count());

await page.setViewportSize({ width: 320, height: 640 });
await page.goto(base, { waitUntil: 'networkidle' });
const overflow = await page.evaluate(
  () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
);
console.log('landing overflow @320:', overflow);

await page.setViewportSize({ width: 1280, height: 800 });
await page.goto(`${base}/login`, { waitUntil: 'networkidle' });
console.log('after /login:', page.url());
console.log('signin heading:', await page.locator('h2').first().textContent().catch(() => null));
console.log('page errors:', errors.length ? errors : 'none');

await page.screenshot({ path: '../proof/prod-signin.png' });
await page.setViewportSize({ width: 320, height: 640 });
await page.goto(base, { waitUntil: 'networkidle' });
await page.screenshot({ path: '../proof/prod-landing-320.png', fullPage: false });

await browser.close();
