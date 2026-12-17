import { expect, test, type Page } from '@playwright/test';
import { mockApp, TOKEN } from './fixture.js';

const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true });
const confirm = (page: Page, name: string) =>
  page.getByRole('dialog').getByRole('button', { name, exact: true });

test('first setup can skip console settings without even reading them', async ({ page }) => {
  const state = await mockApp(page, { empty: true });
  await page.goto('/#token=' + TOKEN);
  await button(page, 'Set up a controller').first().click();
  await page.getByRole('button', { name: /Ultimate 3-mode Controller/ }).click();
  await button(page, 'Save & connect').click();
  await page.getByRole('button', { name: /8BitDo Receiver/ }).click();
  await button(page, 'Use this connection').click();
  await button(page, 'Skip USB wake').click();
  await expect(button(page, 'Review console options')).toHaveAttribute('aria-expanded', 'false');
  await expect(button(page, 'Review Plex HTPC')).toHaveAttribute('aria-expanded', 'false');
  await button(page, 'Skip for now').click();
  await expect(page.getByRole('region', { name: 'Console setup' })).toContainText('Skipped');
  await button(page, 'Apply reviewed setup').click();
  await confirm(page, 'Apply reviewed setup').click();
  await button(page, 'Continue to testing').click();
  expect(state.calls.filter(({ action }) => /^(console|plex)_/.test(action))).toEqual([]);
});

test('each access change requires its own acknowledgment and a fresh review', async ({ page }) => {
  const state = await mockApp(page, { empty: true });
  const panel = page.getByRole('region', { name: 'Console setup' });
  const dialog = page.getByRole('dialog');
  const acknowledgment = dialog.getByRole('checkbox');
  const mutations = () => state.calls.filter(({ action }) => action === 'console_apply');
  const lock = 'Turn off automatic locking';
  const restore = 'Restore screen locking';
  const login = 'Open KDE Login Screen';
  await page.goto('/#token=' + TOKEN);
  await button(page, 'Settings').click();
  await button(page, 'Review console options').click();
  await expect(panel).toContainText('read your files');
  await expect(panel).toContainText('make purchases');
  await button(page, lock).click();
  await expect(confirm(page, lock)).toBeDisabled();
  await acknowledgment.check();
  await button(page, 'Cancel').click();
  expect(mutations()).toHaveLength(0);
  await button(page, lock).click();
  await expect(acknowledgment).not.toBeChecked();
  await acknowledgment.check();
  await confirm(page, lock).click();
  await button(page, restore).click();
  await expect(acknowledgment).toHaveCount(0);
  await confirm(page, restore).click();
  await button(page, login).click();
  await expect(dialog).toContainText('approve the change there');
  await expect(confirm(page, login)).toBeDisabled();
  await acknowledgment.check();
  await confirm(page, login).click();
  await expect(page.getByText(/Requested KDE Login Screen/)).toBeVisible();
  await expect(panel).toContainText('Finish in KDE');
  expect(mutations().map(({ parameters }) => parameters)).toEqual([
    {
      feature: 'lock',
      review: '3'.repeat(64),
      undo: false,
      confirm: true,
      accept_risk: true,
      operation_id: expect.any(String),
    },
    {
      feature: 'lock',
      review: '5'.repeat(64),
      undo: true,
      confirm: true,
      operation_id: expect.any(String),
    },
    {
      feature: 'login',
      review: '4'.repeat(64),
      undo: false,
      confirm: true,
      accept_risk: true,
      operation_id: expect.any(String),
    },
  ]);
});

test('Big Picture and pointer changes are independent of login and screen locking', async ({
  page,
}) => {
  const state = await mockApp(page);
  await page.goto('/#token=' + TOKEN);
  await page.locator('.profile-main').click();
  await button(page, 'Use this connection').click();
  await button(page, 'Skip USB wake').click();
  await button(page, 'Review console options').click();
  for (const action of ['Start Big Picture at login', 'Hide the pointer after 5 seconds']) {
    await button(page, action).click();
    await expect(page.getByRole('dialog').getByRole('checkbox')).toHaveCount(0);
    await confirm(page, action).click();
  }
  await button(page, 'Close console options').click();
  await button(page, 'Settings').click();
  await button(page, 'Review console options').click();
  await expect(button(page, 'Restore pointer settings')).toBeEnabled();
  await expect(button(page, 'Remove Big Picture startup')).toBeEnabled();
  const changes = state.calls.filter(({ action }) => action === 'console_apply');
  expect(changes.map(({ parameters }) => parameters.feature)).toEqual(['steam', 'cursor']);
  expect(changes.every(({ parameters }) => !('accept_risk' in parameters))).toBe(true);
});

test('unavailable and existing settings are preserved, and unresolved work blocks changes', async ({
  page,
}) => {
  const state = await mockApp(page, { remoteUnknown: true });
  state.consoleOptions[1]!.state = 'already';
  state.consoleOptions[2]!.state = 'unavailable';
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/#token=' + TOKEN);
  await button(page, 'Settings').click();
  await button(page, 'Review console options').click();
  await expect(button(page, 'Start Big Picture at login')).toBeDisabled();
  await expect(button(page, 'Open KDE Login Screen')).toBeDisabled();
  await expect(button(page, 'Turn off automatic locking')).toHaveCount(0);
  await expect(button(page, 'Hide the pointer after 5 seconds')).toHaveCount(0);
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1),
  ).toBe(true);
  expect(state.calls.filter(({ parameters }) => parameters.operation_id)).toEqual([]);
});
