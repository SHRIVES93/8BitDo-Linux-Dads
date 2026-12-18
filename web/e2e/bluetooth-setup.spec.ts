import { expect, test, type Page } from '@playwright/test';
import { mockApp, TOKEN } from './fixture.js';

const pad = { kind: 'bluetooth', adapter: 'hci0', address: 'AA:BB:CC:DD:EE:FF' };
const radio = { kind: 'usb', port: '1-14', id: '8087:0aaa' };

async function startSetup(page: Page) {
  const state = await mockApp(page, { empty: true, pcBluetooth: true });
  const button = (name: string) => page.getByRole('button', { name, exact: true });
  const dialog = page.getByRole('dialog');
  await page.goto('/#token=' + TOKEN);
  await button('Set up a controller').first().click();
  await page.getByRole('searchbox').fill('N64');
  await page.locator('.model-card').click();
  await page.getByLabel('Controller name', { exact: true }).fill('Family N64');
  await button('Save & connect').click();
  await expect(page.getByLabel('Connection method')).toBeVisible();
  return { state, button, dialog };
}

test('pair inside Connect, keep the label and review gamepad and radio wake independently', async ({
  page,
}, info) => {
  const { state, button, dialog } = await startSetup(page);
  const pairing = page.getByRole('region', { name: 'Bluetooth pairing' });
  const permission = page.getByRole('region', { name: 'Controller wake', exact: true });
  const changes = () =>
    state.calls.filter(({ action }) => ['bluetooth_wake', 'wake_apply'].includes(action));
  await button('Pair a Bluetooth controller').click();
  await expect(page.getByLabel('Connection method')).toHaveValue('bluetooth');
  await expect(pairing).toContainText('Hold SYNC');
  await expect(pairing).toContainText('USB 1-14 · 8087:0aaa');
  await expect(page.getByText('8BitDo Receiver', { exact: true })).toHaveCount(0);
  await expect(button('Use this connection')).toBeDisabled();
  expect(state.calls.some(({ action }) => action === 'bluetooth_scan')).toBe(false);
  await button('Look for controllers').click();
  await expect(pairing.getByText('N64 Controller', { exact: true })).toBeVisible();
  await page.screenshot({ path: info.outputPath('pairing.png'), fullPage: true });
  await pairing.getByLabel('Trust the controller I choose').check();
  await button('Pair & connect').click();
  await expect(dialog).toContainText(pad.address);
  await dialog.getByRole('button', { name: 'Pair & connect' }).click();
  await expect(page.locator('.device-select[aria-pressed=true]')).toContainText(pad.address);
  expect(state.calls.find(({ action }) => action === 'bluetooth_scan')?.parameters).toMatchObject({
    adapter: 'hci0',
    seconds: 10,
  });
  expect(
    state.calls.find(({ action }) => action === 'bluetooth_connect')?.parameters,
  ).toMatchObject({
    adapter: 'hci0',
    address: pad.address,
    pair: true,
    trust: true,
    confirm: true,
  });
  expect(state.profiles[0]?.binding).toBeNull();
  await button('Use this connection').click();
  await expect(permission).toContainText('Off');
  expect(state.profiles).toHaveLength(1);
  expect(state.profiles[0]).toMatchObject({
    nickname: 'Family N64',
    model_id: 'nso-n64',
    binding: pad,
    connection_type: 'bluetooth',
  });
  await expect(page.locator('.bluetooth-wake')).toContainText('other paired devices');
  await page.screenshot({ path: info.outputPath('wake.png'), fullPage: true });
  await button('Allow controller wake').click();
  await expect(dialog).toContainText('hci0');
  await expect(dialog).toContainText(pad.address);
  await button('Cancel').click();
  expect(changes()).toHaveLength(0);
  await button('Allow controller wake').click();
  await dialog.getByRole('button', { name: 'Allow controller wake' }).click();
  await expect(permission).toContainText('Allowed');
  expect(changes()[0]?.parameters).toMatchObject({ target: pad, enabled: true, confirm: true });
  expect(state.radioWake).toBe(false);
  await button('Review wake settings').click();
  await expect(dialog).toContainText('USB 1-14 · 8087:0aaa');
  await dialog.getByRole('button', { name: 'Apply wake settings' }).click();
  await expect(page.getByText(/Wake settings were verified/)).toBeVisible();
  expect(changes()[1]?.parameters).toMatchObject({
    target: radio,
    state: 'enabled',
    parents: false,
    confirm: true,
  });
  await button('Turn off controller wake').click();
  await dialog.getByRole('button', { name: 'Turn off controller wake' }).click();
  await expect(permission).toContainText('Off');
  expect(changes()[2]?.parameters).toMatchObject({ target: pad, enabled: false, confirm: true });
  expect(state.radioWake).toBe(true);
  await button('Continue to TV & Steam').click();
  await button('Continue to testing').click();
  await expect(page.getByText(/tap SYNC once/)).toContainText('press Home');
  await button('Test sleep & wake').click();
  await expect(dialog).toContainText('Stay connected until the PC sleeps');
  await button('Cancel').click();
  expect(state.calls.some(({ action }) => action === 'suspend')).toBe(false);
});

test('reject stale radio selections, non-gamepads and missing wake permissions', async ({
  page,
}) => {
  const { state, button, dialog } = await startSetup(page);
  state.radioOn = false;
  await page.getByLabel('Connection method').selectOption('bluetooth');
  await expect(page.getByText('Bluetooth is off')).toBeVisible();
  await expect(button('Look for controllers')).toHaveCount(0);
  await button('Turn on Bluetooth').click();
  await expect(dialog).toContainText('00:00:00:00:00:01');
  await button('Cancel').click();
  expect(state.radioOn).toBe(false);
  await button('Turn on Bluetooth').click();
  await dialog.getByRole('button', { name: 'Turn on Bluetooth' }).click();
  await expect(page.getByText('Bluetooth is on', { exact: true })).toBeVisible();
  expect(
    state.calls.find(({ action }) => action === 'bluetooth_power_on')?.parameters,
  ).toMatchObject({ adapter: 'hci0', address: '00:00:00:00:00:01', confirm: true });
  state.gamepadDetected = false;
  await button('Pair & connect').click();
  await dialog.getByRole('button', { name: 'Pair & connect' }).click();
  await expect(page.getByText(/hasn’t identified the selected device/)).toBeVisible();
  await expect(button('Use this connection')).toBeDisabled();
  state.gamepadDetected = true;
  state.controllerWake = null;
  await button('Refresh Bluetooth').click();
  await expect(button('Use this connection')).toBeEnabled();
  const adapter = page.getByLabel('Bluetooth adapter');
  await adapter.selectOption('hci1');
  await expect(button('Look for controllers')).toBeDisabled();
  await expect(page.locator('.device-select')).toHaveCount(0);
  await expect(button('Use this connection')).toBeDisabled();
  await adapter.selectOption('hci0');
  await expect(button('Use this connection')).toBeDisabled();
  await page.locator('.device-select').click();
  await button('Use this connection').click();
  await expect(page.getByText(/didn’t report a wake permission/)).toBeVisible();
  await expect(button('Allow controller wake')).toHaveCount(0);
  await button('Skip USB wake').click();
  expect(state.calls.some(({ action }) => ['wake_apply', 'bluetooth_wake'].includes(action))).toBe(
    false,
  );
});
