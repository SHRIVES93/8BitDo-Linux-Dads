import { expect, test } from '@playwright/test';
import { mockApp, target, TOKEN } from './fixture.js';

test('review NSO wake, shortcuts and helper separately before testing the idle adapter', async ({ page }) => {
  const state = await mockApp(page, { empty: true, nso: true });
  const button = (name: string) => page.getByRole('button', { name, exact: true });
  const launch = page.getByLabel('Automatically launch on controller wake');
  const dialog = page.getByRole('dialog');
  await page.goto('/#token=' + TOKEN);
  await button('Set up a controller').first().click();
  await page.getByRole('searchbox').fill('NSO SNES');
  const photo = page.locator('.model-card').getByRole('img', { name: /SNES/ });
  await expect(photo).toHaveAttribute('src', '/assets/controllers/nso-snes.png');
  await photo.scrollIntoViewIfNeeded();
  await expect(photo).toHaveJSProperty('naturalWidth', 220);
  await page.locator('.model-card').click();
  await button('Save & connect').click();
  await page.getByLabel('Connection method').selectOption('adapter2');
  await expect(page.locator('.connection-method')).toContainText('Try Start');
  await page.getByRole('button', { name: /8BitDo Receiver/ }).click();
  await button('Use this connection').click();
  await expect(button('Review shared hub wake')).toBeVisible();
  await button('Skip USB wake').click();
  await expect(launch).not.toBeChecked();
  await expect(button('Apply reviewed setup')).toHaveCount(0);
  await launch.check();
  await page.getByText('Button shortcuts while awake').click();
  await page.getByRole('combobox', { name: 'Steam Big Picture' }).selectOption('start-select');
  const refresh = page.getByRole('combobox', { name: 'Refresh all screens' });
  await expect(refresh.locator('option[value="start-select"]')).toBeDisabled();
  await refresh.selectOption('select-b');
  await page.getByLabel(/Sleep with Start/).check();
  await button('Review wake options').click();
  await expect(dialog).toContainText('without another prompt');
  await expect(dialog).toContainText('USB 1-2');
  await button('Cancel').click();
  expect(state.profiles[0]?.wake_launch).toBeFalsy();
  await button('Review wake options').click();
  await button('Save wake options').click();
  await expect(button('Enable resume helper')).toBeEnabled();
  expect(state.profiles[0]).toMatchObject({
    model_id: 'nso-snes', binding: target, connection_type: 'adapter2', wake_launch: true,
    shortcuts: { steam: 'start-select', refresh: 'select-b', sleep: 'start-select-b' },
  });
  expect(state.calls.filter((call) => call.action === 'profile_save').at(-1)?.parameters.confirm).toBe(true);
  expect(state.calls.some(({ action }) =>
    ['suspend', 'listener', 'setup_apply', 'pro3_apply', 'wake_apply', 'steam_launch'].includes(action),
  )).toBe(false);
  await button('Enable resume helper').click();
  await dialog.getByRole('button', { name: 'Enable resume helper' }).click();
  await expect(page.locator('.wake-options')).toContainText('Resume helper · Running');
  await button('Continue to testing').click();
  await expect(page.getByText(/Tap SYNC once on the controller/)).toBeVisible();
  await expect(page.getByText(/tap Start/)).toBeVisible();
  state.receiverId = '2dc8:3107';
  await button('Test sleep & wake').click();
  await expect(dialog).toContainText('2dc8:3107');
  await expect(dialog).toContainText('controller is off before confirming');
  await expect(dialog).toContainText('asleep for 15 seconds, tap Start');
  await button('Save work done — sleep now').click();
  await expect.poll(() => state.calls.find(({ action }) => action === 'suspend')?.parameters)
    .toMatchObject({ target, idle_adapter_profile: state.profiles[0]?.id, confirm: true });
  expect(state.profiles[0]?.binding).toEqual(target);
});

test('N64 wake instructions keep the adapter connected and distinguish SYNC from Home', async ({ page }) => {
  const state = await mockApp(page, { empty: true, nso: true });
  state.receiverId = '045e:028e';
  state.viaHub = true;
  const button = (name: string) => page.getByRole('button', { name, exact: true });
  await page.goto('/#token=' + TOKEN);
  await button('Set up a controller').first().click();
  await page.getByRole('button', { name: /NSO Nintendo 64 Controller/ }).click();
  await button('Save & connect').click();
  await page.getByLabel('Connection method').selectOption('adapter2');
  await page.getByRole('button', { name: /8BitDo Receiver/ }).click();
  await button('Use this connection').click();
  await button('Skip USB wake').click();
  await button('Continue to testing').click();
  await expect(page.getByText(/Leave the receiver plugged in/)).toBeVisible();
  const card = page.locator('.trial-card').filter({ hasText: 'Sleep & wake' });
  await expect(card).toContainText('Tap SYNC once on the controller');
  await expect(card).toContainText('Holding it starts pairing');
  await expect(card).toContainText('asleep for 15 seconds, press Home');
  await expect(card).toContainText('use Sleep from the desktop');
  await button('Test sleep & wake').click();
  await expect(page.getByRole('dialog')).toContainText('press Home');
  await button('Cancel').click();
  expect(state.calls.some(({ action }) => action === 'suspend')).toBe(false);
});

test('wired tests leave the cable connected without wireless power instructions', async ({ page }) => {
  await mockApp(page);
  const button = (name: string) => page.getByRole('button', { name, exact: true });
  await page.goto('/#token=' + TOKEN);
  await page.locator('.profile-main').click();
  await page.getByLabel('Connection method').selectOption('wired');
  await button('Use this connection').click();
  await button('Skip USB wake').click();
  await button('Continue to testing').click();
  await expect(page.getByText(/Leave the cable connected/)).toBeVisible();
  await expect(page.getByText(/Turn the controller off before each wake test/)).toHaveCount(0);
  await button('Test sleep & wake').click();
  await expect(page.getByRole('dialog')).not.toContainText('controller is off');
  await button('Cancel').click();
});

test('native Bluetooth stays separate from receiver evidence and edits can disable launch', async ({ page }) => {
  const state = await mockApp(page);
  state.paired = true;
  const button = (name: string) => page.getByRole('button', { name, exact: true });
  const launch = page.getByLabel('Automatically launch on controller wake');
  await page.goto('/#token=' + TOKEN);
  await page.locator('.profile-main').click();
  await page.getByLabel('Connection method').selectOption('bluetooth');
  await expect(button('Use this connection')).toBeDisabled();
  await page.getByRole('button', { name: /8BitDo Pro 2/ }).click();
  await button('Use this connection').click();
  await button('Skip USB wake').click();
  await launch.check();
  await button('Review wake options').click();
  await button('Save wake options').click();
  await expect(button('Enable resume helper')).toBeEnabled();
  await button('Continue to testing').click();
  await expect(page.getByText(/Leave it connected until the PC is asleep/)).toBeVisible();
  await expect(page.getByText(/Turn the controller off before each wake test/)).toHaveCount(0);
  await button('Test sleep & wake').click();
  await expect(page.getByRole('dialog')).toContainText('Stay connected until the PC sleeps');
  await expect(page.getByRole('dialog')).not.toContainText('controller is off before confirming');
  await button('Cancel').click();
  expect(state.calls.some(({ action }) => action === 'suspend')).toBe(false);
  await page.reload();
  await expect(page.locator('.profile-card')).toContainText('PC Bluetooth');
  await expect(page.locator('.profile-card .verified-model')).toHaveCount(0);
  await button('Edit Living room controller').click();
  await page.getByText('Controller wake & shortcuts').click();
  await expect(launch).toBeChecked();
  await launch.uncheck();
  await button('Review wake options').click();
  await button('Save wake options').click();
  await expect.poll(() => state.profiles[0]?.wake_launch).toBe(false);
  expect(state.profiles[0]?.binding).toMatchObject({ kind: 'bluetooth', adapter: 'hci0', address: 'AA:BB:CC:DD:EE:FF' });
  expect(state.calls.some(({ action }) => ['setup_apply', 'listener', 'wake_apply'].includes(action))).toBe(false);
});

test('an unlinked label previews shortcuts without claiming a controller', async ({ page }) => {
  const state = await mockApp(page, { missingDevice: true });
  state.profiles[0]!.binding = null;
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('button', { name: 'Edit Living room controller' }).click();
  await page.getByText('Controller wake & shortcuts').click();
  await expect(page.getByLabel('Automatically launch on controller wake')).toBeDisabled();
  await page.getByText('Button shortcuts while awake').click();
  await expect(page.getByLabel(/Sleep with Start/)).toBeDisabled();
  expect(state.calls.some(({ parameters }) => parameters.operation_id)).toBe(false);
});
