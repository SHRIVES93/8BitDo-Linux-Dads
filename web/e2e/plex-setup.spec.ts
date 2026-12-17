import { expect, test, type Page } from '@playwright/test';
import { mockApp, TOKEN } from './fixture.js';

const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true });
const confirm = (page: Page, name: string) =>
  page.getByRole('dialog').getByRole('button', { name, exact: true });

test('wizard confirms Plex changes independently and rechecks the library after each', async ({
  page,
}) => {
  const state = await mockApp(page);
  const changes = () => state.calls.filter(({ action }) => action === 'plex_apply');
  await page.goto('/#token=' + TOKEN);
  await page.locator('.profile-main').click();
  await button(page, 'Use this connection').click();
  await button(page, 'Skip USB wake').click();
  await button(page, 'Review console options').click();
  await expect(button(page, 'Start Big Picture at login')).toBeVisible();
  expect(state.calls.some(({ action }) => action.startsWith('plex_'))).toBe(false);
  await button(page, 'Review Plex HTPC').click();
  const dialog = page.getByRole('dialog');
  await button(page, 'Install Plex HTPC').click();
  await expect(dialog).toContainText('Flathub');
  await button(page, 'Cancel').click();
  expect(changes()).toHaveLength(0);
  await expect(button(page, 'Add Plex to Steam')).toHaveCount(0);
  for (const action of ['Install Plex HTPC', 'Add Plex to Steam', 'Install Plex controls']) {
    await button(page, action).click();
    if (action === 'Add Plex to Steam') await expect(dialog).toContainText('missing artwork');
    if (action === 'Install Plex controls')
      await expect(dialog).toContainText('all Steam accounts');
    await confirm(page, action).click();
  }
  await expect(button(page, 'Remove Plex controls')).toBeEnabled();
  await expect(button(page, 'Remove Plex artwork')).toBeEnabled();
  await button(page, 'Remove Plex shortcut').click();
  await expect(dialog).toContainText('Plex HTPC stays installed');
  await confirm(page, 'Remove Plex shortcut').click();
  await expect(button(page, 'Add Plex to Steam')).toBeEnabled();
  await expect(button(page, 'Install Plex HTPC')).toHaveCount(0);
  expect(changes().map(({ parameters }) => parameters)).toEqual(
    ['install', 'shortcut', 'layout', 'shortcut'].map((feature, i) => ({
      feature,
      account: '',
      undo: i === 3,
      review: 'b'.repeat(64),
      confirm: true,
      operation_id: expect.any(String),
    })),
  );
  expect(state.calls.some(({ action }) => action === 'console_apply')).toBe(false);
});

test('Settings keeps an existing shortcut and waits for Steam to exit before adding artwork', async ({
  page,
}) => {
  const state = await mockApp(page, { empty: true });
  Object.assign(state.plex, {
    installed: true,
    shortcut: 'already',
    running: true,
    accounts: ['1234', '5678'],
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/#token=' + TOKEN);
  await button(page, 'Settings').click();
  await button(page, 'Review Plex HTPC').click();
  const panel = page.getByRole('region', { name: 'Plex HTPC setup' });
  await expect(panel).toContainText('Steam → Exit');
  await button(page, 'Steam account 5678').click();
  await expect(button(page, 'Add Plex artwork')).toBeDisabled();
  await expect(button(page, 'Install Plex controls')).toBeDisabled();
  state.plex.running = false;
  await button(page, 'Recheck Plex').click();
  await expect(button(page, 'Add Plex artwork')).toBeEnabled();
  for (const action of ['Install Plex HTPC', 'Add Plex to Steam', 'Remove Plex shortcut']) {
    await expect(button(page, action)).toHaveCount(0);
  }
  await button(page, 'Add Plex artwork').click();
  await expect(page.getByRole('dialog')).toContainText('Steam account 5678');
  await confirm(page, 'Add Plex artwork').click();
  await expect(button(page, 'Remove Plex artwork')).toBeEnabled();
  await panel.getByText('Plex controller buttons').click();
  await expect(panel.getByText('Hold Select', { exact: true })).toBeVisible();
  await expect(panel).toContainText('Apply Layout');
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1),
  ).toBe(true);
  expect(state.calls.some(({ action }) => action === 'steam_launch')).toBe(false);
  await button(page, 'Open Steam Big Picture').click();
  await expect
    .poll(() => state.calls.filter(({ action }) => action === 'steam_launch').length)
    .toBe(1);
  const changes = state.calls.filter(({ action }) => action === 'plex_apply');
  expect(changes).toHaveLength(1);
  expect(changes[0]?.parameters).toMatchObject({ account: '5678', feature: 'art', undo: false });
});
