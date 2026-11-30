import { chromium } from 'playwright/test';
import { mkdirSync } from 'node:fs';

/**
 * Capture the product as it actually renders. The API is stubbed with the shapes the
 * backend returns, so the screens show real layout with realistic data.
 */
const OUT = '../proof';
mkdirSync(OUT, { recursive: true });

const session = {
  access_token: 'proof-token',
  token_type: 'bearer',
  expires_in: 3600,
  expires_at: Math.floor(Date.now() / 1000) + 3600,
  refresh_token: 'proof-refresh',
  user: { id: 'u1', email: 'owner@crusor.ai', user_metadata: { full_name: 'Owner' } },
};

const dashboard = {
  runId: 'run-3deb9f6c194f',
  startedAt: '2026-11-29T08:53:35+00:00',
  finishedAt: '2026-11-29T08:53:44+00:00',
  previousRunId: 'run-af84e336b848',
  metrics: { csat: 32.1, nps: -32.1, sentiment: -0.157, records: 28, positive: 9, negative: 18, neutral: 1, csatIsProxy: true, npsIsProxy: true },
  loved: [
    { themeId: 't1', title: 'Fast support', category: 'Support', mentionCount: 2, meanIntensity: 0.85 },
    { themeId: 't2', title: 'Fast delivery', category: 'Delivery', mentionCount: 2, meanIntensity: 0.75 },
    { themeId: 't3', title: 'Smooth onboarding', category: 'Onboarding', mentionCount: 2, meanIntensity: 0.7 },
  ],
  complained: [
    { themeId: 't4', title: 'Checkout crash', category: 'Checkout', mentionCount: 3, meanIntensity: 0.8 },
    { themeId: 't5', title: 'Late delivery', category: 'Delivery', mentionCount: 2, meanIntensity: 0.7 },
    { themeId: 't6', title: 'Missing refund', category: 'Billing', mentionCount: 2, meanIntensity: 0.7 },
  ],
  recommendations: [
    { recommendationId: 'r1', themeId: 't4', action: 'Address "Checkout crash" in Checkout: 3 customer(s) raised it.', evidence: '3 negative mention(s) in the last run' },
    { recommendationId: 'r2', themeId: 't5', action: 'Address "Late delivery" in Delivery: 2 customer(s) raised it.', evidence: '2 negative mention(s) in the last run' },
  ],
  trends: [
    { themeLabel: 'Checkout crash', direction: 'up', deltaPercent: 12.5, computedAt: '2026-11-29' },
    { themeLabel: 'Fast support', direction: 'down', deltaPercent: -4, computedAt: '2026-11-29' },
  ],
  counts: { filesRead: 2, rowsImported: 28, rowsSkipped: 1, duplicatesSkipped: 0 },
  files: [],
  empty: false,
  message: null,
};

const records = {
  total: 28,
  page: 1,
  size: 50,
  runId: dashboard.runId,
  records: [
    { feedbackId: 'fb-1', text: 'Support was slow to reply', submittedAt: '2026-11-20', rating: 2, customerName: 'Ada', sentiment: 'negative', category: 'Support' },
    { feedbackId: 'fb-2', text: 'I love the new checkout flow', submittedAt: '2026-11-21', rating: 5, customerName: 'Grace', sentiment: 'positive', category: 'Checkout' },
    { feedbackId: 'fb-3', text: 'Delivery arrived broken and late', submittedAt: '2026-11-22', rating: 1, customerName: 'Alan', sentiment: 'negative', category: 'Delivery' },
    { feedbackId: 'fb-4', text: 'It is fine', submittedAt: '2026-11-23', rating: 3, customerName: null, sentiment: 'neutral', category: 'Other' },
  ],
};

const members = [
  { memberId: 'm1', userId: 'u1', role: 'owner', isYou: true },
  { memberId: 'm2', userId: 'u2', role: 'admin', isYou: false },
];

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });

await page.addInitScript((payload) => {
  localStorage.setItem('sb-xqvyonmuzodxxktsrplx-auth-token', JSON.stringify(payload.session));
}, { session });

await page.route('**/auth/v1/**', (route) =>
  route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(session.user) }),
);
await page.route('**/api/health', (route) =>
  route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ status: 'healthy', database_connected: true }) }),
);
await page.route('**/api/workspaces', (route) =>
  route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify([
    { workspaceId: 'ws-a', id: 'ws-a', name: 'Crusor AI', slug: 'crusor-ai-f2f5e8', role: 'owner' },
  ]) }),
);
await page.route('**/api/workspaces/*/members', (route) =>
  route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(members) }),
);
await page.route('**/api/dashboard', (route) =>
  route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(dashboard) }),
);
await page.route('**/api/feedback?**', (route) =>
  route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(records) }),
);
await page.route('**/api/feedback/runs/**', (route) => route.fulfill({ status: 404, body: '{}' }));

async function shot(name) {
  await page.waitForTimeout(400);
  await page.screenshot({ path: `${OUT}/${name}.png`, fullPage: false });
  console.log('captured', name);
}

await page.goto('http://localhost:5173/', { waitUntil: 'networkidle' });
await shot('01-landing');

await page.goto('http://localhost:5173/signin', { waitUntil: 'networkidle' });
await shot('02-signin');

await page.goto('http://localhost:5173/dashboard', { waitUntil: 'networkidle' });
await page.getByText('Satisfaction').waitFor({ timeout: 15000 });
await shot('03-dashboard-top');
await page.mouse.wheel(0, 700);
await shot('04-dashboard-lists');
await page.mouse.wheel(0, 900);
await shot('05-dashboard-recommendations');

await page.goto('http://localhost:5173/dashboard/reports', { waitUntil: 'networkidle' });
await shot('06-reports');

await page.goto('http://localhost:5173/dashboard/team', { waitUntil: 'networkidle' });
await shot('07-team');

await page.goto('http://localhost:5173/dashboard/analysis', { waitUntil: 'networkidle' });
await shot('08-feedback');

await page.goto('http://localhost:5173/f/crusor-ai-f2f5e8', { waitUntil: 'networkidle' });
await shot('09-public-form');

await page.setViewportSize({ width: 375, height: 812 });
await page.goto('http://localhost:5173/dashboard', { waitUntil: 'networkidle' });
await page.getByText('Satisfaction').waitFor({ timeout: 15000 });
await shot('10-dashboard-mobile-375');

await page.setViewportSize({ width: 320, height: 640 });
await page.goto('http://localhost:5173/signin', { waitUntil: 'networkidle' });
await shot('11-signin-320');

await browser.close();
console.log('done');
