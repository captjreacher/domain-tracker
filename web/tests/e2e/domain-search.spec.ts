import { test, expect } from '@playwright/test';

test.describe('Domain tracker', () => {
  test('loads the authentication screen', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByText('Welcome to DotcomSeekr Web')).toBeVisible();
  });
});
