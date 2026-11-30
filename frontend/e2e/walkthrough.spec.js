import { expect, test } from 'playwright/test';

/**
 * The walkthrough, end to end, plus the two claims a unit test cannot make:
 * 320 px without horizontal scroll, and a first control reachable by keyboard.
 *
 * The signed-in leg needs a real account (`E2E_EMAIL`, `E2E_PASSWORD`); the two
 * layout checks need only a running SPA (`E2E_BASE_URL`), so they run always.
 */
const hasCredentials = Boolean(process.env.E2E_EMAIL && process.env.E2E_PASSWORD);

test.describe('the walkthrough', () => {
  test('sign in, reach the dashboard, download a report', async ({ page }) => {
    test.skip(!hasCredentials, 'set E2E_EMAIL and E2E_PASSWORD to run the signed-in leg');

    await page.goto('/signin');
    await page.getByLabel(/email/i).fill(process.env.E2E_EMAIL);
    await page.getByLabel(/password/i).fill(process.env.E2E_PASSWORD);
    await page.getByRole('button', { name: /sign in/i }).click();

    await page.waitForURL(/dashboard/, { timeout: 45000 });
    await expect(page.getByRole('heading', { name: /satisfaction/i })).toBeVisible();

    await page.goto('/dashboard/reports');
    const download = page.waitForEvent('download', { timeout: 60000 });
    await page.getByRole('button', { name: 'Download PDF' }).click();
    const file = await download;
    expect(file.suggestedFilename()).toMatch(/-report-[0-9a-f]{8}-\d{4}-\d{2}-\d{2}\.pdf$/);
  });

  test('holds up at 320 px with no horizontal scroll', async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 640 });
    await page.goto('/signin');

    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1,
    );
    expect(overflow).toBe(false);
  });

  test('reaches the first control by keyboard alone', async ({ page }) => {
    await page.goto('/signin');
    await page.keyboard.press('Tab');

    const focused = await page.evaluate(() => document.activeElement?.tagName);
    expect(['INPUT', 'A', 'BUTTON', 'SELECT', 'TEXTAREA']).toContain(focused);
  });

  test('the sign-in form has no unlabelled control', async ({ page }) => {
    await page.goto('/signin');

    const unlabelled = await page.evaluate(() => {
      const fields = Array.from(document.querySelectorAll('input, select, textarea'));
      return fields.filter((field) => {
        const id = field.getAttribute('id');
        const hasLabel = id && document.querySelector(`label[for="${id}"]`);
        return !hasLabel && !field.getAttribute('aria-label') && !field.getAttribute('placeholder');
      }).length;
    });

    expect(unlabelled).toBe(0);
  });
});
