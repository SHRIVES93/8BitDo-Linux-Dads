import { expect, test } from '@playwright/test';
import { mockApp, pro3Target, TOKEN } from './fixture.js';

test('checking a receiver is on demand, read only and separate from controller firmware', async ({ page }) => {
  const state = await mockApp(page, { pro3: true });
  Object.assign(state.profiles[0]!, { model_id: 'pro-3', colorway: null, binding: pro3Target, connection_type: 'receiver' });
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('button', { name: 'Edit Living room controller' }).click();
  await page.getByText('Firmware & updates', { exact: true }).click();
  const panel = page.locator('.firmware');
  const link = panel.getByRole('link', { name: /Open 8BitDo web updater/ });
  await expect(link).toHaveAttribute('href', 'https://web.8bitdo.com/');
  await expect(link).toHaveAttribute('rel', 'noopener noreferrer');
  await expect(link).toHaveAttribute('target', '_blank');
  expect(state.calls.some((item) => item.action === 'firmware_check')).toBe(false);
  state.firmware = { status: 'reported', version: '1.04', source: 'fwupd' };
  const button = panel.getByRole('button', { name: 'Check firmware version' });
  await button.click();
  await expect(panel).toContainText('2.4 GHz receiver firmware 1.04');
  const check = state.calls.find((item) => item.action === 'firmware_check');
  expect(check?.parameters).toEqual({ id: state.profiles[0]!.id, revision: 'a'.repeat(64) });
  state.firmware = { status: 'disconnected', version: null, source: null };
  await button.click();
  await expect(panel).toContainText('Reconnect the saved USB device');
  await expect(panel).not.toContainText('1.04');
  expect(state.calls.some((item) => item.parameters.operation_id)).toBe(false);
});

test('an unlinked Rare edition retains official instructions without a probe', async ({ page }) => {
  const state = await mockApp(page);
  state.profiles[0]!.binding = null;
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('button', { name: 'Edit Living room controller' }).click();
  await page.getByText('Firmware & updates', { exact: true }).click();
  const panel = page.locator('.firmware');
  await expect(panel).toContainText('Rare 40th Anniversary');
  await expect(panel.getByRole('link', { name: /Ultimate Software X/ })).toHaveAttribute('href', 'https://app.8bitdo.com/');
  await expect(panel.getByRole('button')).toHaveCount(0);
  expect(state.calls.some((item) => item.action === 'firmware_check')).toBe(false);
});

test('NSO with adapter 2 opens the 8BitDo tool for the adapter only', async ({ page }) => {
  const state = await mockApp(page, { nso: true });
  Object.assign(state.profiles[0]!, { model_id: 'nso-snes', colorway: null, connection_type: 'adapter2' });
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('button', { name: 'Edit Living room controller' }).click();
  await page.getByText('Firmware & updates', { exact: true }).click();
  const panel = page.locator('.firmware');
  await panel.getByRole('button', { name: 'Check firmware version' }).click();
  await expect(panel).toContainText('Version unavailable');
  await expect(panel).toContainText('8BitDo USB Wireless Adapter 2');
  await expect(panel).toContainText('Nintendo console');
  await expect(panel.getByRole('link', { name: /Upgrade Tool/ })).toHaveAttribute('href', 'https://support.8bitdo.com/firmware-updater.html');
  await expect(panel.getByRole('link', { name: /web updater/ })).toHaveCount(0);
});
