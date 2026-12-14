import { test, expect } from '@playwright/test';

// Opt-in integration against tests/browser_server.py: production Waitress,
// authentication, exact-origin checks, queue and real harmless backend reads.
// Hardware mutations are refused by that fixture; these are not wake tests.
test('real local service authenticates and serves the bundled browser application', async ({
  page,
}, info) => {
  const nickname = `Browser integration ${info.project.name} ${info.retry}`;
  const server = process.env.BUTTON_BUDDY_REAL_SERVER;
  const token = process.env.BUTTON_BUDDY_TEST_TOKEN;
  test.skip(
    !server || !token,
    'Start tests/browser_server.py and provide the service URL/token for integration.',
  );
  await page.goto(`${server}/#token=${encodeURIComponent(token!)}`);
  await expect(page.getByText('Connected to this PC', { exact: true })).toBeVisible();
  await expect(
    page.getByRole('button', { name: 'Set up a controller', exact: true }).first(),
  ).toBeEnabled();
  expect(page.url()).not.toContain(token!);
  await page.getByRole('button', { name: 'Set up a controller', exact: true }).first().click();
  await expect(page.getByRole('heading', { name: 'Which controller is yours?' })).toBeVisible();
  await expect(page.getByRole('img', { name: /Rare 40th Anniversary Edition/ })).toBeVisible();
  await page.getByLabel('Search controller models').fill('Rare');
  await page.getByRole('button', { name: /Ultimate 3-mode Controller/ }).click();
  await page.getByLabel('Controller name', { exact: true }).fill(nickname);
  await page.getByRole('button', { name: 'Save & connect' }).click();
  await expect(page.getByRole('heading', { name: 'Connect your controller.' })).toBeVisible();
  await page.getByRole('button', { name: 'My controllers', exact: true }).click();
  await expect(page.getByText(nickname, { exact: true })).toBeVisible();
  await page.reload();
  await expect(page.getByText('Connected to this PC', { exact: true })).toBeVisible();
  await expect(page.getByText(nickname, { exact: true })).toBeVisible();
});
