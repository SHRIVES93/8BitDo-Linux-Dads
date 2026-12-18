import { expect, test } from '@playwright/test';
import { mockApp, pro3Reviews, pro3Target, sharedHubKey, TOKEN } from './fixture.js';

test('Pro 3 layouts require review for the selected receiver and can be removed', async ({
  page,
}) => {
  const state = await mockApp(page, { empty: true, pro3: true, secondDevice: true });
  const button = (name: string) => page.getByRole('button', { name, exact: true });
  const dialog = page.getByRole('dialog');
  const changes = () => state.calls.filter(({ action }) => action === 'pro3_apply');

  await page.goto('/#token=' + TOKEN);
  await button('Set up a controller').first().click();
  await page.getByRole('button', { name: /Pro 3 Bluetooth Gamepad/ }).click();
  await button('Save & connect').click();
  await expect(page.getByText(/S\/X/).first()).toBeVisible();
  await page.getByRole('button', { name: /8BitDo Pro 3 Receiver/ }).click();
  await expect(button('Review button test')).toHaveCount(0);
  await button('XInput').click();
  await expect(dialog).toContainText('1-2');
  await expect(dialog).toContainText('Home + B');
  await expect(dialog).toContainText('Home + X');
  await dialog.getByRole('button', { name: 'Cancel', exact: true }).click();
  expect(changes()).toHaveLength(0);
  await expect(button('Turn off layout')).toHaveCount(0);

  for (const [name, layout] of [
    ['XInput', 'xinput'],
    ['Nintendo Switch Pro', 'switch'],
    ['Turn off layout', 'off'],
  ] as const) {
    await button(name).click();
    await dialog
      .getByRole('button', { name: layout === 'off' ? name : 'Apply layout', exact: true })
      .click();
    await expect.poll(() => state.layout).toBe(layout);
    expect(changes().at(-1)?.parameters).toMatchObject({
      target: pro3Target,
      layout,
      review: pro3Reviews[layout],
      confirm: true,
    });
    if (layout === 'xinput') {
      await button('Use this connection').click();
      await expect(page.getByRole('heading', { name: 'Wake up, ready to play.' })).toBeVisible();
      await button('Continue to TV & Steam').click();
      await expect(page.getByText(/Your saved Pro 3 layout handles/)).toBeVisible();
      await expect(page.locator('.shortcut-section')).toHaveCount(0);
      await page.locator('.wizard-top').getByRole('button', { name: 'Back' }).click();
      await page.locator('.wizard-top').getByRole('button', { name: 'Back' }).click();
      await expect(button('Turn off layout')).toBeEnabled();
    }
  }
  await expect(button('Turn off layout')).toHaveCount(0);
  await expect(button('Review button test')).toHaveCount(0);
  await button('Use this connection').click();
  await button('Continue to TV & Steam').click();
  await expect(page.locator('.shortcut-section')).toBeVisible();
  expect(changes()).toHaveLength(3);
  expect(state.calls.some(({ action }) => action === 'wake_apply' || action === 'suspend')).toBe(
    false,
  );
});

for (const layout of ['xinput', 'switch'] as const) {
  test(`Home button test requires review and a live ${layout} session`, async ({ page }) => {
    const state = await mockApp(page, { empty: true, pro3: true });
    state.layout = layout;
    const button = (name: string) => page.getByRole('button', { name, exact: true });
    const panel = page.getByRole('region', { name: 'Pro 3 button test' });
    const dialog = page.getByRole('dialog');
    const starts = () => state.calls.filter(({ action }) => action === 'pro3_test');
    await page.goto('/#token=' + TOKEN);
    await button('Set up a controller').first().click();
    await page.getByRole('button', { name: /Pro 3 Bluetooth Gamepad/ }).click();
    await button('Save & connect').click();
    await page.getByRole('button', { name: /8BitDo Pro 3 Receiver/ }).click();
    await button('Review button test').click();
    await expect(dialog).toContainText('Close games');
    await expect(dialog).toContainText('Wait for Ready');
    await expect(dialog).toContainText('Home + B can put the PC to sleep');
    await button('Cancel').click();
    expect(starts()).toHaveLength(0);
    await expect(panel).not.toContainText('Tap Home');
    await button('Review button test').click();
    await button('Start 20-second test').click();
    await expect(panel).toContainText('Ready ·');
    expect(starts()[0]?.parameters).toEqual({
      target: pro3Target,
      review: 'c'.repeat(64),
      confirm: true,
      operation_id: expect.any(String),
    });
    await expect(button('Turn off layout')).toBeDisabled();
    await expect(panel).toContainText(layout === 'xinput' ? '♥ + X (left)' : '♥ + X (top)');
    await expect(panel).toContainText(layout === 'xinput' ? '♥ + B (right)' : '♥ + B (bottom)');
    Object.assign(state.buttonTest, { home: true, refresh: true });
    await expect(panel.getByText('Detected', { exact: true })).toHaveCount(2);
    state.buttonTest.remaining = 4;
    await expect(panel).toContainText('Release all buttons now');
    await expect(panel).not.toContainText('Tap Home');
    Object.assign(state.buttonTest, { ready: false, remaining: 0, suspend: true });
    await expect(panel).toContainText('Test ended');
    await expect(panel.getByText('Detected', { exact: true })).toHaveCount(3);
    await expect(button('Turn off layout')).toBeEnabled();
    expect(starts()).toHaveLength(1);
    expect(state.calls.filter(({ parameters }) => parameters.operation_id).map(({ action }) => action))
      .toEqual(['profile_save', 'pro3_test']);
  });
}

test('a stale button test receipt cannot invite presses after a reconnect', async ({ page }) => {
  const state = await mockApp(page, { empty: true, pro3: true });
  state.layout = 'xinput';
  state.testUnavailable = true;
  const button = (name: string) => page.getByRole('button', { name, exact: true });
  const controls = page.getByRole('region', { name: 'Pro 3 controls' });
  await page.goto('/#token=' + TOKEN);
  await button('Set up a controller').first().click();
  await page.getByRole('button', { name: /Pro 3 Bluetooth Gamepad/ }).click();
  await button('Save & connect').click();
  await page.getByRole('button', { name: /8BitDo Pro 3 Receiver/ }).click();
  await expect(controls).toContainText('sign out of your desktop');
  await expect(button('Review button test')).toHaveCount(0);
  state.testUnavailable = false;
  state.testInterrupted = true;
  await controls.getByRole('button', { name: 'Check again' }).click();
  await button('Review button test').click();
  await button('Start 20-second test').click();
  await expect(controls).toContainText('Test unconfirmed');
  await expect(controls).not.toContainText('Ready ·');
  await expect(controls).not.toContainText('Tap Home');
  state.receiverId = '2dc8:3109';
  await button('Look again').click();
  await expect(page.getByText(/The USB ID changed/)).toBeVisible();
  await expect(button('Review button test')).toHaveCount(0);
});

test('a receiver name alone does not opt the Rare controller into Pro 3 controls', async ({
  page,
}) => {
  const state = await mockApp(page, { empty: true, pro3: true });
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('button', { name: 'Set up a controller', exact: true }).first().click();
  await page.getByRole('button', { name: /Ultimate 3-mode Controller/ }).click();
  await page.getByRole('button', { name: 'Save & connect' }).click();
  await page.getByRole('button', { name: /8BitDo Pro 3 Receiver/ }).click();
  await expect(page.getByRole('button', { name: 'XInput', exact: true })).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Review shared hub wake' })).toHaveCount(0);
  await page.getByRole('button', { name: 'Use this connection' }).click();
  await expect(page.getByRole('heading', { name: 'Wake up, ready to play.' })).toBeVisible();
  await page.getByRole('button', { name: 'Continue to TV & Steam' }).click();
  await expect(page.locator('.setup-plan')).toBeVisible();
  await expect(page.locator('.shortcut-section')).toBeVisible();
  expect(state.calls.filter(({ action }) => action.startsWith('pro3_'))).toHaveLength(0);
});

for (const evdev of ['missing', 'denied', 'unavailable', 'incomplete'] as const) {
  test(`Pro 3 input tools show the local result when evdev is ${evdev}`, async ({ page }) => {
    const state = await mockApp(page, { empty: true, pro3: true, evdev });
    const button = (name: string) => page.getByRole('button', { name, exact: true });
    const panel = page.getByRole('region', { name: 'Pro 3 controls' });
    const dialog = page.getByRole('dialog');
    const installs = () => state.calls.filter(({ action }) => action === 'dependencies_install');

    await page.goto('/#token=' + TOKEN);
    await button('Set up a controller').first().click();
    await page.getByRole('button', { name: /Pro 3 Bluetooth Gamepad/ }).click();
    await button('Save & connect').click();
    await page.getByRole('button', { name: /8BitDo Pro 3 Receiver/ }).click();
    await button('Review input tools').click();

    if (evdev === 'unavailable') {
      await expect(panel.getByRole('alert')).toContainText('Graphical authorization is unavailable');
      await expect(dialog).toHaveCount(0);
      expect(installs()).toHaveLength(0);
      return;
    }
    await expect(dialog).toContainText('python-evdev');
    await button('Cancel').click();
    expect(installs()).toHaveLength(0);
    await button('Review input tools').click();
    await button('Install tools').click();
    await expect(dialog).toHaveCount(0);
    expect(installs()).toHaveLength(1);
    expect(installs()[0]?.parameters).toMatchObject({
      features: ['pro3'],
      review: 'b'.repeat(64),
      confirm: true,
    });
    if (evdev !== 'missing') {
      const reason = evdev === 'denied' ? 'Administrator approval was cancelled' : 'Missing Python evdev';
      await expect(panel.getByRole('alert')).toContainText(reason);
      await expect(button('XInput')).toHaveCount(0);
      await panel.getByRole('button', { name: 'Check again' }).click();
      await expect(button('Review input tools')).toBeEnabled();
      await expect(panel.getByRole('alert')).toContainText(reason);
      // A separate package install should be detected without resubmitting the mutation.
      state.evdev = undefined;
      await panel.getByRole('button', { name: 'Check again' }).click();
    }
    await expect(button('XInput')).toBeEnabled();
    await expect(button('Nintendo Switch Pro')).toBeEnabled();
    await expect(panel.getByRole('alert')).toHaveCount(0);
    await expect(button('Review input tools')).toHaveCount(0);
    expect(installs()).toHaveLength(1);
    expect(state.calls.some(({ action }) => action === 'pro3_apply')).toBe(false);
  });
}

test('receiver check follows the port without saving the idle ID or offering a missing switch', async ({
  page,
}) => {
  const state = await mockApp(page, { empty: true, pro3: true });
  state.noWakeSwitch = true;
  const button = (name: string) => page.getByRole('button', { name, exact: true });
  const panel = page.getByRole('region', { name: 'Receiver wake' });
  await page.goto('/#token=' + TOKEN);
  await button('Set up a controller').first().click();
  await page.getByRole('button', { name: /Pro 3 Bluetooth Gamepad/ }).click();
  await button('Save & connect').click();
  await page.getByRole('button', { name: /8BitDo Pro 3 Receiver/ }).click();
  await expect(panel).toContainText('Direct USB connection');
  await expect(panel).toContainText('Shared root hub usb1');
  await expect(panel).toContainText('no wake switch');
  await expect(panel).toContainText('Results depend on your PC');
  await expect(panel).not.toContainText('Try a direct USB port');
  await expect(button('Review receiver-only test')).toHaveCount(0);
  state.receiverId = '2dc8:3109';
  await button('Check receiver wake').click();
  await expect(panel).toContainText('The USB ID changed');
  await expect(button('Review shared hub wake')).toHaveCount(0);
  await expect(panel).toContainText('2dc8:3109');
  await page.getByRole('button', { name: /8BitDo Pro 3 Receiver/ }).click();
  await expect(button('Use this connection')).toBeDisabled();
  state.receiverId = pro3Target.id;
  await button('Check receiver wake').click();
  await expect(panel).toContainText(pro3Target.id);
  await page.getByRole('button', { name: /8BitDo Pro 3 Receiver/ }).click();
  await button('Use this connection').click();
  await expect(page.getByRole('heading', { name: 'Receiver wake unavailable' })).toBeVisible();
  await expect(button('Review wake settings')).toHaveCount(0);
  await expect(button('Review disable wake')).toHaveCount(0);
  await expect(button('Skip USB wake')).toBeEnabled();
  expect(state.calls.filter(({ action }) => action.startsWith('wake_'))).toHaveLength(0);
  expect(state.profiles[0]?.binding).toEqual(pro3Target);
});

test('a temporary receiver-only change needs confirmation and leaves the saved connection alone', async ({
  page,
}) => {
  const state = await mockApp(page, { empty: true, pro3: true });
  const button = (name: string) => page.getByRole('button', { name, exact: true });
  await page.goto('/#token=' + TOKEN);
  await button('Set up a controller').first().click();
  await page.getByRole('button', { name: /Pro 3 Bluetooth Gamepad/ }).click();
  await button('Save & connect').click();
  await page.getByRole('button', { name: /8BitDo Pro 3 Receiver/ }).click();
  await button('Review receiver-only test').click();
  await expect(page.getByRole('dialog')).toContainText(pro3Target.id);
  expect(state.calls.filter(({ action }) => action === 'wake_apply')).toHaveLength(0);
  await button('Apply wake settings').click();
  await button('Review receiver restore').click();
  await button('Restore wake policy').click();
  await expect(button('Review receiver-only test')).toBeEnabled();
  const changes = state.calls.filter(({ action }) => action === 'wake_apply');
  expect(changes).toHaveLength(2);
  expect(changes[0]?.parameters).toMatchObject({
    target: pro3Target, persistent: false, parents: false, receiver_only: true, confirm: true,
  });
  expect(changes[1]?.parameters).toMatchObject({
    target: pro3Target, persistent: false, parents: false, undo: true, confirm: true,
  });
  expect(state.profiles[0]?.binding).toBeNull();
  expect(state.calls.some(({ action }) => action === 'suspend')).toBe(false);
});

test('a hub and a missing Pro 3 wake switch suggest a direct port without moving the layout', async ({
  page,
}) => {
  const state = await mockApp(page, { empty: true, pro3: true });
  state.viaHub = true;
  const button = (name: string) => page.getByRole('button', { name, exact: true });
  const panel = page.getByRole('region', { name: 'Receiver wake' });
  const pick = page.getByRole('button', { name: /8BitDo Pro 3 Receiver/ });
  await page.goto('/#token=' + TOKEN);
  await button('Set up a controller').first().click();
  await page.getByRole('button', { name: /Pro 3 Bluetooth Gamepad/ }).click();
  await button('Save & connect').click();
  await pick.click();
  await expect(panel).toContainText('Via hub 1-11');
  await expect(button('Review shared hub wake')).toHaveCount(0);
  await expect(panel).not.toContainText('Try a direct USB port');
  state.noWakeSwitch = true;
  await button('Check receiver wake').click();
  await expect(panel).toContainText('Try a direct USB port');
  await expect(button('Review shared hub wake')).toHaveCount(0);
  await expect(panel).toContainText('dongle out of the dock');
  await expect(panel).toContainText('PC case or motherboard');
  await button('Use this connection').click();
  await expect(page.getByText('Try a direct USB port', { exact: true })).toBeVisible();
  await page.locator('.wizard-top').getByRole('button', { name: 'Back' }).click();
  state.viaHub = false;
  await button('Look again').click();
  await expect(pick).toContainText(pro3Target.port);
  await pick.click();
  await expect(panel).toContainText('This USB path is direct');
  await expect(panel).not.toContainText('Try a direct USB port');
  expect(state.profiles[0]?.binding).toEqual({ ...pro3Target, port: '1-11.4' });
  expect(state.calls.some(({ action }) => ['pro3_apply', 'wake_apply', 'suspend'].includes(action))).toBe(false);
});

test('shared hub wake warns before saving and can be restored without the receiver', async ({
  page,
}) => {
  const state = await mockApp(page, { empty: true, pro3: true });
  state.noWakeSwitch = true;
  const button = (name: string) => page.getByRole('button', { name, exact: true });
  const panel = page.getByRole('region', { name: 'Shared hub wake · usb1' });
  const dialog = page.getByRole('dialog');
  const changes = () => state.calls.filter(({ action }) => action === 'wake_apply');
  await page.goto('/#token=' + TOKEN);
  await button('Set up a controller').first().click();
  await page.getByRole('button', { name: /Pro 3 Bluetooth Gamepad/ }).click();
  await button('Save & connect').click();
  await page.getByRole('button', { name: /8BitDo Pro 3 Receiver/ }).click();
  await expect(panel).toContainText('Other devices on this hub could wake the PC');
  await expect(panel).toContainText('currently disabled');
  await button('Use this connection').click();
  await expect(page.getByRole('heading', { name: 'Receiver wake unavailable' })).toBeVisible();
  await button('Review shared hub wake').click();
  await expect(dialog).toContainText('Other devices on this hub could wake the PC');
  await expect(dialog).toContainText('persists across reboots');
  await expect(dialog).toContainText('usb1');
  await button('Cancel').click();
  expect(changes()).toHaveLength(0);
  await button('Review shared hub wake').click();
  await button('Enable shared hub wake').click();
  await expect(panel).toContainText('Saved for reboots');
  await expect(panel).toContainText('currently enabled');
  await expect(button('Review shared hub wake')).toHaveCount(0);
  expect(changes()[0]?.parameters).toEqual({
    shared_hub: sharedHubKey,
    target: pro3Target,
    review: 'b'.repeat(64),
    confirm: true,
    operation_id: expect.any(String),
  });

  state.unplugged = true;
  await page.locator('.wizard-top').getByRole('button', { name: 'Back' }).click();
  await expect(panel).toContainText('No receiver selected on this hub');
  await button('Review hub restore').click();
  await expect(dialog).toContainText('disabled');
  await button('Restore hub setting').click();
  await expect(panel).toHaveCount(0);
  expect(changes()).toHaveLength(2);
  expect(changes()[1]?.parameters).toEqual({
    shared_hub: sharedHubKey,
    undo: true,
    review: 'b'.repeat(64),
    confirm: true,
    operation_id: expect.any(String),
  });
  expect(state.hubWake).toBe('disabled');
  expect(state.profiles[0]?.binding).toEqual(pro3Target);
  expect(state.calls.some(({ action }) => ['pro3_apply', 'suspend'].includes(action))).toBe(false);
});

test('HDMI inspection is optional and runs without a display or sleep action', async ({ page }) => {
  const state = await mockApp(page, { empty: true, pro3: true });
  const button = (name: string) => page.getByRole('button', { name, exact: true });
  await page.goto('/#token=' + TOKEN);
  await button('Set up a controller').first().click();
  await page.getByRole('button', { name: /Pro 3 Bluetooth Gamepad/ }).click();
  await button('Save & connect').click();
  await page.getByRole('button', { name: /8BitDo Pro 3 Receiver/ }).click();
  await button('Use this connection').click();
  await button('Skip USB wake').click();
  await button('Continue to testing').click();
  await expect(button('Check HDMI and audio')).toBeVisible();
  expect(state.calls.some(({ action }) => action === 'display_diagnose')).toBe(false);
  const before = state.calls.length;
  await button('Check HDMI and audio').click();
  const result = page.getByRole('status', { name: 'HDMI and audio snapshot' });
  await expect(result).toContainText('link connected');
  await expect(result).toContainText('Kernel journal unavailable');
  expect(state.calls.slice(before).filter(({ action }) => action === 'display_diagnose'))
    .toEqual([expect.objectContaining({ parameters: {} })]);
  expect(state.calls.slice(before).some(({ action }) =>
    ['refresh_display', 'resume_test', 'display_cycle', 'settings_save', 'suspend'].includes(action),
  )).toBe(false);
});

test('sleep review follows a docked Pro 3 without saving its idle ID', async ({ page }) => {
  const state = await mockApp(page, { empty: true, pro3: true });
  const button = (name: string) => page.getByRole('button', { name, exact: true });
  const sleep = () => state.calls.filter(({ action }) => action === 'suspend');
  await page.goto('/#token=' + TOKEN);
  await button('Set up a controller').first().click();
  await page.getByRole('button', { name: /Pro 3 Bluetooth Gamepad/ }).click();
  await button('Save & connect').click();
  await page.getByRole('button', { name: /8BitDo Pro 3 Receiver/ }).click();
  await button('Use this connection').click();
  await button('Skip USB wake').click();
  await button('Continue to testing').click();
  await expect(button('Test sleep & wake')).toBeVisible();
  await expect(page.getByText(/Dock the controller for 10 seconds/)).toBeVisible();
  state.receiverId = '2dc8:3109';
  await button('Test sleep & wake').click();
  const dialog = page.getByRole('dialog');
  await expect(dialog).toContainText('2dc8:3109');
  await expect(dialog).toContainText('asleep for 20 seconds');
  await expect(dialog).toContainText('2dc8:310b');
  await button('Cancel').click();
  expect(sleep()).toHaveLength(0);
  await button('Test sleep & wake').click();
  await button('Save work done — sleep now').click();
  await expect.poll(() => sleep().length).toBe(1);
  expect(sleep()[0]?.parameters).toMatchObject({
    target: pro3Target, idle_pro3_profile: state.profiles[0]?.id, confirm: true,
  });
  expect(state.profiles[0]?.binding).toEqual(pro3Target);
  expect(state.calls.some(({ action }) => action === 'wake_apply')).toBe(false);
});
