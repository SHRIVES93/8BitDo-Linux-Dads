import { expect, test } from '@playwright/test';
import { mockApp, pro3Reviews, pro3Target, TOKEN } from './fixture.js';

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
      await page.locator('.wizard-top').getByRole('button', { name: 'Back' }).click();
      await expect(button('Turn off layout')).toBeEnabled();
    }
  }
  await expect(button('Turn off layout')).toHaveCount(0);
  expect(changes()).toHaveLength(3);
  expect(state.calls.some(({ action }) => action === 'wake_apply' || action === 'suspend')).toBe(
    false,
  );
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
  await page.getByRole('button', { name: 'Use this connection' }).click();
  await expect(page.getByRole('heading', { name: 'Wake up, ready to play.' })).toBeVisible();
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
