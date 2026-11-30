import { expect, test } from 'playwright/test';

/**
 * The two defects the person found in the browser, reproduced in a browser.
 *
 * Both are stubbed at the network boundary: the point is what the SPA does with an
 * answer, not whether the API is up.
 */
const DASHBOARD = {
  runId: 'run-1a2b3c4d',
  startedAt: '2026-01-01T00:00:00+00:00',
  finishedAt: '2026-01-01T00:05:00+00:00',
  previousRunId: null,
  metrics: { csat: 32.1, nps: -32.1, sentiment: -0.157, records: 28, positive: 9, negative: 18, neutral: 1, csatIsProxy: true, npsIsProxy: true },
  loved: [{ themeId: 't1', title: 'Fast support', category: 'Support', mentionCount: 2, meanIntensity: 0.85 }],
  complained: [{ themeId: 't2', title: 'Checkout crash', category: 'Checkout', mentionCount: 3, meanIntensity: 0.8 }],
  recommendations: [{ recommendationId: 'r1', themeId: 't2', action: 'Address "Checkout crash"', evidence: '3 mentions' }],
  trends: [],
  counts: { filesRead: 1, rowsImported: 28, rowsSkipped: 0, duplicatesSkipped: 0 },
  files: [],
  empty: false,
  message: null,
};

async function stubSignedIn(page, { runStatus } = {}) {
  await page.addInitScript(() => {
    const session = {
      access_token: 'test-token',
      token_type: 'bearer',
      expires_in: 3600,
      expires_at: Math.floor(Date.now() / 1000) + 3600,
      refresh_token: 'test-refresh',
      user: { id: 'u1', email: 'owner@alpha.test', user_metadata: { full_name: 'Owner' } },
    };
    // supabase-js reads its own storage key: sb-<project-ref>-auth-token.
    localStorage.setItem('sb-xqvyonmuzodxxktsrplx-auth-token', JSON.stringify(session));
    localStorage.setItem('active_workspace_id', 'ws-a');
    localStorage.setItem('active_run_id', 'run-stale-9999');
  });

  // supabase-js validates the session against the auth endpoint; answer it.
  await page.route('**/auth/v1/**', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        id: 'u1',
        email: 'owner@alpha.test',
        user_metadata: { full_name: 'Owner' },
        aud: 'authenticated',
        role: 'authenticated',
      }),
    }),
  );

  await page.route('**/api/auth/me', (route) =>
    route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ id: 'u1', email: 'owner@alpha.test' }) }),
  );
  await page.route('**/api/workspaces', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify([
        { workspaceId: 'ws-a', id: 'ws-a', workspaceName: 'Alpha Coffee', workspaceSlug: 'alpha-coffee', name: 'Alpha Coffee', slug: 'alpha-coffee', role: 'owner' },
      ]),
    }),
  );
  await page.route('**/api/dashboard', (route) =>
    route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(DASHBOARD) }),
  );
  await page.route('**/api/feedback/runs/**', (route) =>
    route.fulfill({
      status: runStatus ?? 404,
      contentType: 'application/json',
      body: JSON.stringify({ detail: { code: 'not_found', message: 'That run does not exist.' } }),
    }),
  );
}

test('a run id left behind does not leave the dashboard saying "Analysing"', async ({ page }) => {
  await stubSignedIn(page, { runStatus: 404 });
  await page.goto('/dashboard');

  await expect(page.getByText('Satisfaction')).toBeVisible({ timeout: 15000 });
  await expect(page.getByText('Fast support')).toBeVisible();
  await expect(page.getByText(/Analysing/)).toHaveCount(0);
});

test('a finished run stops the wait and shows its figures', async ({ page }) => {
  await stubSignedIn(page, { runStatus: 200 });
  await page.route('**/api/feedback/runs/**', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ id: 'run-stale-9999', state: 'completed', stage: 'done' }),
    }),
  );

  await page.goto('/dashboard');

  await expect(page.getByText('Satisfaction')).toBeVisible({ timeout: 15000 });
  await expect(page.getByText(/Analysing/)).toHaveCount(0);
});

test('the report download uses the filename the server sent', async ({ page }) => {
  await stubSignedIn(page, { runStatus: 404 });
  await page.route('**/api/reports/**', (route) =>
    route.fulfill({
      status: 200,
      headers: {
        'Content-Type': 'application/pdf',
        'Content-Disposition': 'attachment; filename="alpha-coffee-report-1a2b3c4d-2026-01-02.pdf"',
        'Access-Control-Expose-Headers': 'Content-Disposition',
      },
      body: '%PDF-1.4 test',
    }),
  );

  await page.goto('/dashboard/reports');

  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Download PDF' }).click();
  const file = await download;

  expect(file.suggestedFilename()).toBe('alpha-coffee-report-1a2b3c4d-2026-01-02.pdf');
  await expect(page.getByText(/Saved alpha-coffee-report/)).toBeVisible();
});
