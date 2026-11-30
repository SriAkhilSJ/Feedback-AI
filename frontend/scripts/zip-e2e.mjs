import { chromium, devices } from 'playwright/test';
import fs from 'node:fs';

const base = 'https://feedback-ai-omega.vercel.app';
const out = '../proof/prod';
fs.mkdirSync(out, { recursive: true });

const browser = await chromium.launch();
const context = await browser.newContext({ ...devices['iPhone 13'] });
const page = await context.newPage();
const errors = [];
page.on('pageerror', (e) => errors.push(e.message.slice(0, 140)));

await page.goto(`${base}/signin`, { waitUntil: 'networkidle' });
await page.getByLabel(/email/i).fill(process.env.E2E_EMAIL);
await page.getByLabel(/password/i).fill(process.env.E2E_PASSWORD);
await page.getByRole('button', { name: /sign in/i }).tap();
await page.waitForURL(/dashboard/, { timeout: 90000 });

await page.goto(`${base}/dashboard/upload`, { waitUntil: 'networkidle' });
const fileInput = page.locator('input[type="file"]').first();
console.log('accept attribute:', await fileInput.getAttribute('accept'));

await fileInput.setInputFiles('../samples/feedback-sample.zip');
await page.getByText(/archive\(s\) ready/i).waitFor({ timeout: 15000 });
console.log('selection message:', await page.getByText(/archive\(s\) ready/i).innerText());
await page.screenshot({ path: `${out}/10-phone-zip-selected.png` });

await page.getByRole('button', { name: /run analysis/i }).last().tap();

// The run is done when the dashboard shows figures; the free API sleeps first.
await page.waitForURL(/dashboard/, { timeout: 60000 });
await page.getByText(/satisfaction/i).first().waitFor({ timeout: 240000 });
await page.waitForTimeout(2000);

const main = await page.locator('main').innerText();
const lines = main.split('\n').filter(Boolean).slice(0, 12);
console.log('dashboard:', lines.join(' | '));
console.log('page errors:', errors.length ? errors : 'none');
await page.screenshot({ path: `${out}/11-phone-zip-analysed.png` });

await page.goto(`${base}/dashboard/analysis`, { waitUntil: 'networkidle' });
await page.waitForTimeout(2500);
const rows = await page.locator('tbody tr').count();
console.log('analysis rows shown:', rows);
await browser.close();
