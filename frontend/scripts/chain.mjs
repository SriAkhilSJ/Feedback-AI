import { chromium } from 'playwright/test';

const targets = [
  { url: 'http://localhost:5173/', wait: 'h1' },
  { url: 'http://localhost:5173/dashboard/analysis', wait: 'table', authed: true },
];

const session = {
  access_token: 'x',
  token_type: 'bearer',
  expires_in: 3600,
  expires_at: Math.floor(Date.now() / 1000) + 3600,
  refresh_token: 'r',
  user: { id: 'u1', email: 'o@c.ai', user_metadata: {}, app_metadata: {} },
};

const browser = await chromium.launch();

for (const target of targets) {
  const page = await browser.newPage({ viewport: { width: 320, height: 640 } });
  if (target.authed) {
    await page.addInitScript((s) => localStorage.setItem('sb-xqvyonmuzodxxktsrplx-auth-token', JSON.stringify(s)), session);
    await page.route('**/auth/v1/**', (r) => r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(session.user) }));
    await page.route('**/api/workspaces', (r) => r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify([{ workspaceId: 'ws-a', id: 'ws-a', name: 'Alpha', slug: 'alpha', role: 'owner' }]) }));
    await page.route('**/api/feedback**', (r) => r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ records: [], total: 0 }) }));
    await page.route('**/api/**', (r) => r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify([]) }));
  }
  await page.goto(target.url, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1200);

  const info = await page.evaluate(() => {
    let worst = null;
    for (const el of document.querySelectorAll('body *')) {
      const r = el.getBoundingClientRect();
      if (!worst || r.right > worst.right) worst = { el, right: r.right };
    }
    const chain = [];
    let node = worst.el;
    while (node && node !== document.body) {
      const r = node.getBoundingClientRect();
      chain.push(
        `${node.tagName.toLowerCase()}.${(node.getAttribute('class') || '').slice(0, 55)} w=${Math.round(r.width)} right=${Math.round(r.right)}`,
      );
      node = node.parentElement;
    }
    return chain;
  });
  console.log('=== ' + target.url);
  info.slice(0, 6).forEach((line) => console.log('  ' + line));
  await page.close();
}

await browser.close();
