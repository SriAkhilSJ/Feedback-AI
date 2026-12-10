import { chromium } from 'playwright/test';

const base = 'https://feedback-ai-omega.vercel.app';
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1366, height: 800 } });
const errors = [];
page.on('pageerror', (e) => errors.push(e.message.slice(0, 120)));

await page.goto(`${base}/signin`, { waitUntil: 'networkidle' });
await page.getByLabel(/email/i).fill(process.env.E2E_EMAIL);
await page.getByLabel(/password/i).fill(process.env.E2E_PASSWORD);
await page.getByRole('button', { name: /sign in/i }).click();
await page.waitForURL(/dashboard/, { timeout: 90000 });
await page.getByText(/satisfaction/i).first().waitFor({ timeout: 120000 });

const pill = await page.locator('header').getByRole('status').innerText().catch(() => 'missing');
console.log('health pill after load:', pill.replace(/\n/g, ' '));

// Reproduce the screenshot: a finished run id left in storage, then reload.
await page.evaluate(() => {
  localStorage.setItem('active_run_id', 'run-d1649c61b335');
  localStorage.setItem('active_workspace_id', 'ws-1a14c18f9b02');
});
await page.reload({ waitUntil: 'networkidle' });
await page.getByText(/satisfaction/i).first().waitFor({ timeout: 120000 });
await page.waitForTimeout(2500);

const body = await page.locator('main').innerText();
console.log('running banner present:', /A new analysis is running/.test(body));
console.log('analysing text present:', /Analysing/.test(body));
console.log('stored run id after load:', await page.evaluate(() => localStorage.getItem('active_run_id')));
console.log('first lines:', body.split('\n').filter(Boolean).slice(0, 6).join(' | '));
console.log('page errors:', errors.length ? errors : 'none');

await page.screenshot({ path: '../proof/prod/12-stale-run-healed.png' });
await browser.close();
