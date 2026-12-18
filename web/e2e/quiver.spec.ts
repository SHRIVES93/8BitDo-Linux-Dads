import { expect, test, type Page } from '@playwright/test';
import { mockApp, TOKEN } from './fixture.js';

async function setPad(page: Page, signal = -1) {
  await page.evaluate(async (code) => {
    const buttons = Array.from({ length: 17 }, (_, index) => ({
      pressed: index === code && code < 12,
      value: Number(index === code && code < 12),
    }));
    const axes = [0, 0, 0, 0];
    if (code >= 16) axes[code < 18 ? 2 : 3] = code % 2 === 0 ? -1 : 1;
    const pad = {
      id: 'Xbox 360 Controller (STANDARD GAMEPAD Vendor: 045e Product: 028e)',
      mapping: 'standard',
      connected: true,
      index: 0,
      buttons,
      axes,
    };
    Object.defineProperty(navigator, 'getGamepads', { configurable: true, value: () => [pad] });
    await new Promise<void>((done) =>
      requestAnimationFrame(() => requestAnimationFrame(() => done())),
    );
  }, signal);
}

test('direct Bluetooth prepares two flags without learning or changing wake settings', async ({
  page,
}) => {
  const state = await mockApp(page);
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('button', { name: 'Settings', exact: true }).click();
  const panel = page.getByRole('region', { name: 'Quiver layouts' });
  const connection = panel.getByLabel('Controller connection');
  const flags = panel.getByRole('textbox', { name: 'Launch flags' });
  const check = panel.getByRole('button', { name: 'Check Quiver' });
  await expect(connection).toHaveValue('bluetooth');
  await expect(panel).toContainText('Pair the controller directly');
  await check.click();
  await expect(flags).toHaveValue(
    'SDL_JOYSTICK_HIDAPI_NINTENDO_CLASSIC=0 SDL_GAMECONTROLLERCONFIG=zelda64',
  );
  await expect(panel).toContainText('ZR to open the game menu');
  await expect(panel).toContainText('both copied settings');
  await expect(panel.getByRole('button', { name: 'Learn buttons' })).toHaveCount(0);
  await panel.getByLabel('Quiver project').selectOption('banjo');
  await expect(flags).toHaveCount(0);
  await check.click();
  await expect(flags).toHaveValue(
    'SDL_JOYSTICK_HIDAPI_NINTENDO_CLASSIC=0 SDL_GAMECONTROLLERCONFIG=banjo',
  );
  await connection.selectOption('xinput');
  await expect(flags).toHaveCount(0);
  expect(
    state.calls
      .filter((entry) => entry.action === 'quiver_layout')
      .map((entry) => entry.parameters),
  ).toEqual([
    { project: 'zelda64', connection: 'bluetooth' },
    { project: 'banjo', connection: 'bluetooth' },
  ]);
  expect(state.operations.size).toBe(0);
});

test('learn once, check each Quiver project separately and keep gamepad navigation out of capture', async ({
  page,
}) => {
  const state = await mockApp(page);
  const panel = page.getByRole('region', { name: 'Quiver layouts' });
  const check = panel.getByRole('button', { name: 'Check Quiver' });
  const flags = panel.getByRole('textbox', { name: 'Launch flags' });
  const inputs = [0, 1, 6, 4, 5, 9, 18, 19, 16, 17];
  const reads = () => state.calls.filter((entry) => entry.action === 'quiver_layout');
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('button', { name: 'Settings', exact: true }).click();
  await expect(check).toBeVisible();
  expect(reads()).toHaveLength(0);
  const connection = panel.getByLabel('Controller connection');
  await connection.selectOption('xinput');
  await check.click();
  await expect(panel).toContainText('Dual-analog camera');
  await panel.getByRole('button', { name: 'Learn buttons' }).click();
  await expect(panel).toContainText('Press A');
  await setPad(page);
  for (const input of inputs) {
    await setPad(page, input);
    await expect(panel).toContainText('Release to record');
    await setPad(page);
  }
  await expect(flags).toHaveValue('SDL_GAMECONTROLLERCONFIG=zelda64');
  await expect(panel).toContainText('Keep your existing flags');
  await panel.getByLabel('Quiver project').selectOption('banjo');
  await expect(flags).toHaveCount(0);
  await check.click();
  await expect(flags).toHaveValue('SDL_GAMECONTROLLERCONFIG=banjo');
  await connection.selectOption('bluetooth');
  await expect(flags).toHaveCount(0);
  await check.click();
  await expect(flags).toHaveValue(
    'SDL_JOYSTICK_HIDAPI_NINTENDO_CLASSIC=0 SDL_GAMECONTROLLERCONFIG=banjo',
  );
  await connection.selectOption('xinput');
  await check.click();
  await expect(panel.getByRole('button', { name: 'Learn buttons', exact: true })).toBeVisible();
  await expect(flags).toHaveCount(0);
  expect(reads().map((entry) => entry.parameters)).toEqual([
    { project: 'zelda64', connection: 'xinput' },
    { project: 'zelda64', connection: 'xinput', inputs },
    { project: 'banjo', connection: 'xinput', inputs },
    { project: 'banjo', connection: 'bluetooth' },
    { project: 'banjo', connection: 'xinput' },
  ]);
  expect(state.operations.size).toBe(0);
});

test('manual layout remains available without a connected controller in either mode', async ({
  page,
}) => {
  await mockApp(page, { missingDevice: true });
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('button', { name: 'Settings', exact: true }).click();
  const panel = page.getByRole('region', { name: 'Quiver layouts' });
  await panel.getByRole('button', { name: 'Check Quiver' }).click();
  await expect(panel).toContainText('Connect a Bluetooth N64 controller');
  await expect(panel.getByText('Right stick click')).toBeVisible();
  await expect(panel.getByRole('textbox')).toHaveCount(0);
  await panel.getByLabel('Controller connection').selectOption('xinput');
  await panel.getByRole('button', { name: 'Check Quiver' }).click();
  await expect(panel).toContainText('Connect one receiver');
  await expect(panel.getByText('Right stick click')).toBeVisible();
  await expect(panel.getByRole('button', { name: 'Learn buttons' })).toHaveCount(0);
  await expect(panel.getByRole('textbox')).toHaveCount(0);
});
