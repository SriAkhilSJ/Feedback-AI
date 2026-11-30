import { expect, test } from 'playwright/test';

/**
 * The audit's Criticals and the Majors that were cheap to prove, checked in a browser.
 * Every one of these failed before the fixes in this pass.
 */
const session = {
  access_token: 'audit-token',
  token_type: 'bearer',
  expires_in: 3600,
  expires_at: Math.floor(Date.now() / 1000) + 3600,
  refresh_token: 'audit-refresh',
  user: { id: 'u1', email: 'owner@crusor.ai', user_metadata: { full_name: 'Owner' } },
};

const dashboard = {
  runId: 'run-1a2b3c4d',
  startedAt: null,
  finishedAt: null,
  previousRunId: null,
  metrics: { csat: 32.1, nps: -32.1, sentiment: -0.157, records: 28, positive: 9, negative: 18, neutral: 1, csatIsProxy: true, npsIsProxy: true },
  loved: [{ themeId: 't1', title: 'Fast support', category: 'Support', mentionCount: 2, meanIntensity: 0.85 }],
  complained: [{ themeId: 't2', title: 'Checkout crash', category: 'Checkout', mentionCount: 3, meanIntensity: 0.8 }],
  recommendations: [],
  trends: [],
  counts: { filesRead: 1, rowsImported: 28, rowsSkipped: 0, duplicatesSkipped: 0 },
  files: [],
  empty: false,
  message: null,
};

const workspaces = [
  { workspaceId: 'ws-a', id: 'ws-a', name: 'Alpha Coffee', slug: 'alpha-coffee', role: 'owner' },
  { workspaceId: 'ws-b', id: 'ws-b', name: 'Beta Bakery', slug: 'beta-bakery', role: 'owner' },
];

async function signIn(page, { role = 'owner' } = {}) {
  await page.addInitScript((payload) => {
    localStorage.setItem('sb-xqvyonmuzodxxktsrplx-auth-token', JSON.stringify(payload));
  }, session);
  await page.route('**/auth/v1/**', (route) =>
    route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(session.user) }),
  );
  await page.route('**/api/health', (route) =>
    route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ status: 'healthy', database_connected: true }) }),
  );
  await page.route('**/api/workspaces', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(workspaces.map((w) => ({ ...w, role }))),
    }),
  );
  await page.route('**/api/workspaces/*/members', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify([{ memberId: 'm1', userId: 'u1', role, isYou: true }]),
    }),
  );
  await page.route('**/api/dashboard', (route) =>
    route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(dashboard) }),
  );
  await page.route('**/api/reports/**', (route) =>
    route.fulfill({ status: 409, contentType: 'application/json', body: JSON.stringify({ detail: { code: 'conflict', message: 'no run' } }) }),
  );
  await page.route('**/api/feedback/runs/**', (route) => route.fulfill({ status: 404, body: '{}' }));
}

test.describe('the audit findings', () => {
  test('settings renders instead of blanking the page', async ({ page }) => {
    await signIn(page);
    await page.goto('/dashboard/settings');

    await expect(page.getByText(/Workspace settings|Invite member|Members/i).first()).toBeVisible({ timeout: 15000 });
    // The root must still be mounted: a crash unmounts it and every later query fails.
    await expect(page.locator('#root')).not.toBeEmpty();
  });

  test('switching workspace refetches under the new tenant', async ({ page }) => {
    await signIn(page);
    const seen = [];
    page.on('request', (request) => {
      if (request.url().includes('/api/dashboard')) {
        seen.push(request.headers()['x-workspace-id']);
      }
    });

    await page.goto('/dashboard');
    await expect(page.getByText('Satisfaction')).toBeVisible({ timeout: 15000 });
    expect(seen.at(-1)).toBe('ws-a');

    await page.getByRole('combobox').first().selectOption('ws-b');
    await expect.poll(() => seen.at(-1), { timeout: 15000 }).toBe('ws-b');
  });

  test('the landing page does not scroll sideways at 320 px', async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 640 });
    await page.goto('/');
    // Wait for the lazy hero, then measure real elements: with overflow-x: hidden
    // the document's scrollWidth hides an overflow the eye still sees.
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible({ timeout: 30000 });
    const widest = await page.evaluate(() => {
      let max = 0;
      let where = '';
      for (const el of document.querySelectorAll('body *')) {
        const r = el.getBoundingClientRect();
        if (r.right > max) {
          max = r.right;
          where = el.tagName.toLowerCase() + '.' + (el.getAttribute('class') || '').slice(0, 60);
        }
      }
      return { max: Math.round(max), where };
    });
    expect(widest.max, `widest element ends at ${widest.max}px: ${widest.where}`).toBeLessThanOrEqual(321);
  });

  for (const route of ['/dashboard', '/dashboard/analysis', '/dashboard/team', '/dashboard/reports']) {
    test(`${route} does not scroll sideways at 320 px`, async ({ page }) => {
      await signIn(page);
      await page.setViewportSize({ width: 320, height: 640 });
      await page.goto(route);
      await expect(page.locator('main').first()).toBeAttached({ timeout: 30000 });
      await page.waitForTimeout(800);
      const widest = await page.evaluate(() => {
        let max = 0;
        let where = '';
        for (const el of document.querySelectorAll('body *')) {
          const r = el.getBoundingClientRect();
          if (r.right > max) {
            max = r.right;
            where = el.tagName.toLowerCase() + '.' + (el.getAttribute('class') || '').slice(0, 60);
          }
        }
        return { max: Math.round(max), where };
      });
      expect(widest.max, `${route}: widest element ends at ${widest.max}px (${widest.where})`).toBeLessThanOrEqual(321);
    });
  }

  test('the team screen is reachable from the navigation', async ({ page }) => {
    await signIn(page);
    await page.goto('/dashboard');
    await page.getByRole('link', { name: 'Team' }).click();
    await expect(page).toHaveURL(/\/dashboard\/team/);
    await expect(page.getByText(/Members/i).first()).toBeVisible({ timeout: 15000 });
  });

  test('the public feedback link is shown, with the real slug', async ({ page }) => {
    await signIn(page);
    await page.goto('/dashboard/reports');
    await expect(page.getByText('/f/alpha-coffee')).toBeVisible({ timeout: 15000 });
  });

  test('a report with no run explains itself instead of looping a Retry', async ({ page }) => {
    await signIn(page);
    await page.goto('/dashboard/reports');
    await page.getByRole('button', { name: 'Download PDF' }).click();

    await expect(page.getByRole('alert')).toContainText(/run an analysis/i, { timeout: 15000 });
    await expect(page.getByRole('button', { name: 'Retry' })).toHaveCount(0);
  });

  test('the sidebar and the content are adjacent at 1280 px', async ({ page }) => {
    await signIn(page);
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto('/dashboard');
    await expect(page.getByText('Satisfaction')).toBeVisible({ timeout: 15000 });

    const gap = await page.evaluate(() => {
      const aside = document.querySelector('aside');
      const main = document.querySelector('main');
      return Math.round(main.getBoundingClientRect().left - aside.getBoundingClientRect().right);
    });
    expect(gap).toBeLessThanOrEqual(1);
  });

  test('/login is a redirect, not a second sign-in screen', async ({ page }) => {
    await page.goto('/login');
    await expect(page).toHaveURL(/\/signin$/);
    await expect(page.getByRole('heading', { name: /sign in/i })).toHaveCount(1);
  });

  for (const route of ['/dashboard', '/dashboard/team', '/dashboard/reports']) {
    test(`${route} has one h1`, async ({ page }) => {
      await signIn(page);
      await page.goto(route);
      await expect(page.locator('h1').first()).toBeVisible({ timeout: 15000 });
      expect(await page.locator('h1').count()).toBe(1);
    });
  }

  test('the folder picker can be reached and opened from the keyboard', async ({ page }) => {
    await signIn(page);
    await page.goto('/dashboard/upload');

    const input = page.locator('input[type="file"]');
    // A display:none input cannot take focus; the picker used to be mouse-only.
    await input.focus();
    const focused = await page.evaluate(() => document.activeElement?.getAttribute('type'));
    expect(focused).toBe('file');
    await expect(input).toHaveAttribute('aria-label', /folder/i);
  });

  test('the sidebar footer repeats what /health answered', async ({ page }) => {
    await signIn(page);
    // Registered after signIn, so it wins: the API cannot be reached. The health
    // probe hits `<api-host>/health`, without the /api prefix.
    await page.route('**/health', (route) => route.abort());
    await page.goto('/dashboard');

    await expect(page.locator('aside').getByText('API unreachable')).toBeVisible({ timeout: 15000 });
    await expect(page.locator('aside').getByText(/^Connected$/)).toHaveCount(0);
  });

  test('a member is not offered the write affordances', async ({ page }) => {
    await signIn(page, { role: 'member' });
    await page.goto('/dashboard');

    await expect(page.getByRole('button', { name: /run analysis/i })).toHaveCount(0);
    await expect(page.getByRole('link', { name: /upload datasets/i })).toHaveCount(0);
    await expect(page.getByRole('button', { name: /^new$/i })).toHaveCount(0);
  });
});

test.describe('on a phone', () => {
  test.use({ viewport: { width: 375, height: 812 }, hasTouch: true, isMobile: true });

  test('the menu button opens the drawer and a destination closes it', async ({ page }) => {
    await signIn(page);
    await page.goto('/dashboard');
    await expect(page.getByText('Satisfaction')).toBeVisible({ timeout: 15000 });

    const aside = page.locator('aside');
    const x = async () => Math.round((await aside.boundingBox()).x);

    // Closed: parked off the left edge.
    expect(await x()).toBeLessThan(0);

    await page.getByRole('button', { name: /open the menu/i }).tap();
    await expect.poll(x, { timeout: 5000 }).toBe(0);

    await aside.getByRole('link', { name: 'Team' }).tap();
    await expect(page).toHaveURL(/\/dashboard\/team/);
    await expect.poll(x, { timeout: 5000 }).toBeLessThan(-100);
  });
});
