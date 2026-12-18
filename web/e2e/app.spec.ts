import { test, expect, type Page } from '@playwright/test';
import { defaultProfile, mockApp, model, target, TOKEN } from './fixture.js';

async function expectReadableNavigation(page: Page): Promise<void> {
  const labels = page.locator('.sidebar .nav-item > span:not(.nav-count)');
  await expect(labels).toHaveCount(6);
  const problems = await labels.evaluateAll((elements) =>
    elements.flatMap((label) => {
      const button = label.parentElement!;
      const box = button.getBoundingClientRect();
      const style = getComputedStyle(button);
      const left = box.left + parseFloat(style.borderLeftWidth) + parseFloat(style.paddingLeft);
      const right = box.right - parseFloat(style.borderRightWidth) - parseFloat(style.paddingRight);
      const failures: string[] = [];
      const nodes = document.createTreeWalker(label, NodeFilter.SHOW_TEXT);
      let node: Node | null;
      while ((node = nodes.nextNode())) {
        for (const word of (node.textContent || '').matchAll(/\S+/g)) {
          const range = document.createRange();
          range.setStart(node, word.index);
          range.setEnd(node, word.index + word[0].length);
          const rects = [...range.getClientRects()].filter((rect) => rect.width && rect.height);
          if (
            rects.length !== 1 ||
            rects.some((rect) => rect.left < left - 1 || rect.right > right + 1)
          )
            failures.push(`${label.textContent}: “${word[0]}” wraps, overflows, or is hidden`);
        }
      }
      return failures;
    }),
  );
  expect(problems).toEqual([]);
}

test('verification filters compose with colorway search and save one model', async ({ page }) => {
  const state = await mockApp(page, { empty: true, pro3: true });
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('button', { name: 'Set up a controller', exact: true }).first().click();
  const filters = page.getByRole('group', { name: 'Verification status' });
  const search = page.getByRole('searchbox', { name: 'Search controller models' });
  const models = page.locator('.model-card');
  const colorway = page.getByRole('combobox', { name: 'Colorway' });
  await filters.getByRole('button', { name: 'Verified', exact: true }).click();
  await expect(models).toHaveCount(2);
  await expect(models.getByText('Verified', { exact: true })).toHaveCount(2);
  await search.fill('rare 40th');
  await expect(models).toHaveCount(1);
  await expect(models).toContainText('Ultimate 3-mode');
  await expect(models).toContainText('Rare 40th Anniversary Edition');
  await expect(models.locator('img')).toHaveAttribute('src', /ultimate-3-mode-rare\.png$/);
  await filters.getByRole('button', { name: 'Unverified' }).click();
  await expect(models).toHaveCount(0);
  await search.clear();
  await expect(models).toHaveCount(2);
  await expect(models.getByText('Verified', { exact: true })).toHaveCount(0);
  await filters.getByRole('button', { name: 'All', exact: true }).click();
  await page.getByRole('button', { name: /Ultimate 3-mode/ }).click();
  await colorway.selectOption('rare-40th');
  await expect(page.locator('.personalize img')).toHaveAttribute('src', /ultimate-3-mode-rare\.png$/);
  await search.fill('pro 3 purple');
  await expect(models).toHaveCount(1);
  await models.click();
  await expect(colorway).toHaveValue('');
  await expect(colorway.getByText(/Rare/)).toHaveCount(0);
  await expect(page.locator('.personalize')).toContainText('direct 2.4 GHz');
  await colorway.selectOption('purple');
  await page.getByRole('button', { name: 'Save & connect' }).click();
  await expect(page.getByRole('heading', { name: 'Connect your controller.' })).toBeVisible();
  expect(state.profiles[0]).toMatchObject({
    model_id: 'pro-3', colorway: 'purple', color: 'mint', binding: null,
    nickname: 'Pro 3 Bluetooth Gamepad',
  });
  expect(state.calls.filter((item) => item.parameters.operation_id).map((item) => item.action))
    .toEqual(['profile_save']);
});

test('editing the physical finish preserves the label and receiver', async ({ page }) => {
  const state = await mockApp(page);
  await page.goto('/#token=' + TOKEN);
  const card = page.locator('.profile-card').first();
  await expect(card).toContainText('Rare 40th Anniversary Edition');
  await expect(card.getByText('Verified', { exact: true })).toBeVisible();
  await card.getByRole('button', { name: 'Edit Living room controller' }).click();
  const colorway = page.getByRole('combobox', { name: 'Colorway' });
  await expect(colorway).toHaveValue('rare-40th');
  await colorway.selectOption('jade');
  await page.getByRole('button', { name: 'Save label' }).click();
  await expect(card).toContainText('Jade');
  await expect(card.locator('img')).toHaveAttribute('src', /ultimate-3-mode\.png$/);
  expect(state.profiles[0]).toEqual({ ...defaultProfile, colorway: 'jade' });
  await page.reload();
  await expect(card).toContainText('Jade');
});

test('guided controller setup reviews exact changes and records only explicit observations', async ({
  page,
}, info) => {
  const state = await mockApp(page, { empty: true });
  await page.goto('/#token=' + TOKEN);
  await expect(
    page.getByRole('button', { name: 'Set up a controller', exact: true }).first(),
  ).toBeEnabled();
  await page.screenshot({ path: info.outputPath('home.png'), fullPage: true });
  expect(page.url()).not.toContain(TOKEN);
  await page.getByRole('button', { name: 'Set up a controller', exact: true }).first().click();
  await expect(page.getByRole('heading', { name: 'Which controller is yours?' })).toBeVisible();
  await page.getByRole('button', { name: new RegExp('Ultimate 3-mode Controller') }).click();
  await page.getByRole('combobox', { name: 'Colorway' }).selectOption('rare-40th');
  await page.getByLabel('Controller name', { exact: true }).fill('Family room Rare');
  await page.getByLabel('Preferred player').selectOption('1');
  await page.screenshot({ path: info.outputPath('controller-picker.png'), fullPage: true });
  await page.getByRole('button', { name: 'Save & connect' }).click();
  await expect(page.getByRole('heading', { name: 'Connect your controller.' })).toBeVisible();
  const advice = page.locator('.notice').filter({ hasText: 'Remote Desktop (RDP) or SSH' });
  await expect(advice).toContainText('TV or monitor');
  await expect(advice).toContainText('permission');
  await page.getByRole('button', { name: /8BitDo Receiver/ }).click();
  await page.getByRole('button', { name: 'Use this connection' }).click();
  await expect(page.getByRole('heading', { name: 'Wake up, ready to play.' })).toBeVisible();
  await page.getByRole('button', { name: 'Review wake settings' }).click();
  const dialog = page.getByRole('dialog');
  await expect(dialog).toContainText('2dc8:3106');
  await dialog.getByRole('button', { name: 'Apply wake settings', exact: true }).click();
  await expect(page.getByText('Wake settings were verified.', { exact: false })).toBeVisible();
  await page.getByRole('button', { name: 'Continue to TV & Steam' }).click();
  await page.getByRole('button', { name: 'Apply reviewed setup', exact: true }).click();
  await expect(dialog).toContainText('USB 1-2');
  await dialog.getByRole('button', { name: 'Apply reviewed setup', exact: true }).click();
  await expect(
    page.getByRole('heading', { name: 'Your setup is ready for a test.' }),
  ).toBeVisible();
  await page.getByRole('button', { name: 'Continue to testing' }).click();
  await expect(page.getByRole('heading', { name: 'Give it a real-world try.' })).toBeVisible();
  await expect(page.locator('.page-heading')).toContainText('TV or monitor');
  await expect(page.locator('.page-heading')).toContainText('picture and sound');
  await expect(page.getByText(/Turn the controller off before each wake test/)).toBeVisible();
  await expect(page.getByText(/power switch or button/)).toBeVisible();
  await expect(page.getByText(/back on in the same mode/)).toBeVisible();
  await page
    .getByRole('group', { name: 'Controller input', exact: true })
    .getByLabel('Worked', { exact: true })
    .check();
  await page
    .getByRole('group', { name: 'TV picture', exact: true })
    .getByLabel('Didn’t work', { exact: true })
    .check();
  await page.getByRole('button', { name: 'Save my observations' }).click();
  await expect(page.getByRole('button', { name: 'Observations saved' })).toBeDisabled();
  await page.getByRole('button', { name: 'Finish setup' }).click();
  await expect(page.getByRole('heading', { name: 'All yours, Family room Rare.' })).toBeVisible();
  const wake = state.calls.find((call) => call.action === 'wake_apply')!;
  expect(wake.parameters.target).toEqual(target);
  expect(wake.parameters.confirm).toBe(true);
  expect(wake.parameters.review).toBeTruthy();
  const observed = state.calls.find((call) => call.action === 'verification_record')!;
  expect(observed.parameters.answers).toEqual({
    input: 'yes',
    trigger: 'skip',
    wake: 'skip',
    picture: 'no',
    audio: 'skip',
  });
  expect(state.calls.filter((call) => call.action === 'suspend')).toHaveLength(0);
});

test('interrupted request is recovered after reload without another mutation', async ({ page }) => {
  const state = await mockApp(page, { empty: true, disconnectOn: 'profile_save' });
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('button', { name: 'Set up a controller', exact: true }).first().click();
  await page.getByRole('button', { name: /Ultimate 3-mode Controller/ }).click();
  await page.getByRole('button', { name: 'Save & connect' }).click();
  await expect(page.getByRole('alert')).toContainText('never repeated automatically');
  await page.reload();
  await expect(page.getByText('A previous request finished.', { exact: false })).toBeVisible();
  expect(state.calls.filter((call) => call.action === 'profile_save')).toHaveLength(1);
  await expect(page.locator('.profile-card')).toContainText(model.name.replace(/^8BitDo /, ''));
});

test('expired authentication asks for the launcher and never submits changes', async ({ page }) => {
  const state = await mockApp(page, { expired: true });
  await page.goto('/#token=' + TOKEN);
  await expect(
    page.getByText('Reopen PudgyPad from your launcher.', { exact: true }),
  ).toBeVisible();
  expect(page.url()).not.toContain(TOKEN);
  expect(state.calls).toHaveLength(0);
});

test('settings conflict preserves the draft and requires deliberate reload', async ({
  page,
}, info) => {
  const state = await mockApp(page, { conflict: true });
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('button', { name: 'Settings', exact: true }).click();
  const delay = page.getByLabel('Resume delay (seconds)');
  await delay.fill('8');
  await page.getByRole('button', { name: 'Review & save preferences' }).click();
  await page
    .getByRole('dialog')
    .getByRole('button', { name: 'Save preferences', exact: true })
    .click();
  await expect(page.getByRole('alert')).toContainText('Settings changed in another window');
  await expect(delay).toHaveValue('8');
  expect(state.calls.filter((call) => call.action === 'settings_save')).toHaveLength(1);
  await page.screenshot({ path: info.outputPath('settings-conflict.png'), fullPage: true });
  await page.getByRole('button', { name: 'Reload settings' }).click();
  await expect(delay).toHaveValue('5');
});

test('Bluetooth pairing requires a reviewed exact radio and explicit trust choice', async ({
  page,
}) => {
  const state = await mockApp(page);
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('button', { name: 'Bluetooth', exact: true }).click();
  await page.getByLabel('Trust the controller I choose').check();
  await page.getByRole('button', { name: 'Pair & connect', exact: true }).click();
  const dialog = page.getByRole('dialog');
  await expect(dialog).toContainText('hci0');
  await expect(dialog).toContainText('AA:BB:CC:DD:EE:FF');
  await dialog.getByRole('button', { name: 'Pair & connect', exact: true }).click();
  await expect(page.getByText('Connected', { exact: true })).toBeVisible();
  expect(state.calls.find((call) => call.action === 'bluetooth_connect')?.parameters).toMatchObject(
    { adapter: 'hci0', address: 'AA:BB:CC:DD:EE:FF', pair: true, trust: true, confirm: true },
  );
});

test('support export downloads the selected report and uploads nothing', async ({ page }) => {
  const state = await mockApp(page);
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('button', { name: 'Test history', exact: true }).click();
  await page.getByLabel('Controller connection').selectOption({ label: 'Living room controller' });
  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Download support report', exact: true }).click();
  expect((await download).suggestedFilename()).toMatch(
    /^button-buddy-report-\d{4}-\d{2}-\d{2}\.json$/,
  );
  expect(state.calls.find((call) => call.action === 'support_report')?.parameters).toEqual({
    target,
  });
  expect(state.calls.every((call) => !call.parameters.operation_id)).toBe(true);
});

test('keyboard focus, modal cancellation and mobile TV zoom remain usable', async ({
  page,
}, info) => {
  const state = await mockApp(page);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('combobox', { name: 'Interface size' }).selectOption('150');
  await expect(page.locator('html')).toHaveAttribute('data-zoom', '150');
  await page.reload();
  await expect(page.getByRole('combobox', { name: 'Interface size' })).toHaveValue('150');
  await page.getByRole('button', { name: 'My controllers', exact: true }).click();
  const edit = page.getByRole('button', { name: 'Edit Living room controller' });
  await edit.focus();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('dialog')).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).toHaveCount(0);
  await expect(edit).toBeFocused();
  await expectReadableNavigation(page);
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1),
  ).toBe(true);
  await page.screenshot({ path: info.outputPath('mobile-tv-size.png'), fullPage: true });
  expect(state.calls.filter((call) => call.parameters.operation_id)).toHaveLength(0);
});

test('HTML and shipped scripts make no third-party runtime requests', async ({ page }) => {
  const origins = new Set<string>();
  page.on('request', (request) => origins.add(new URL(request.url()).origin));
  await mockApp(page);
  await page.goto('/#token=' + TOKEN);
  await expect(
    page.getByRole('button', { name: 'Set up a controller', exact: true }).first(),
  ).toBeEnabled();
  expect([...origins]).toEqual(['http://127.0.0.1:4173']);
  const secrets = await page.evaluate(() =>
    JSON.stringify({ local: { ...localStorage }, session: { ...sessionStorage } }),
  );
  expect(secrets).not.toContain(TOKEN);
});

test('a new origin discovers unknown server work before allowing another change', async ({
  page,
}) => {
  const state = await mockApp(page, { remoteUnknown: true });
  await page.goto('/#token=' + TOKEN);
  await expect(page.getByText('The outcome is unknown.', { exact: false })).toBeVisible();
  await page.getByRole('button', { name: 'Set up a controller', exact: true }).first().click();
  await page.getByRole('button', { name: /Ultimate 3-mode Controller/ }).click();
  await expect(page.getByRole('button', { name: 'Save & connect' })).toBeDisabled();
  await page.getByRole('button', { name: 'I reviewed the current setup' }).click();
  await expect(page.getByRole('button', { name: 'Save & connect' })).toBeEnabled();
  expect(state.calls.filter((call) => call.action === 'operation_ack')).toHaveLength(1);
  expect(state.calls.filter((call) => call.parameters.operation_id)).toHaveLength(0);
});

test('Home keeps Pudgy visible at 200 percent across screen sizes', async ({ page }) => {
  await mockApp(page);
  await page.goto('/#token=' + TOKEN);
  await expect(page.locator('html')).toHaveAttribute('data-zoom', '200');
  const pudgy = page.getByRole('img', { name: 'Pudgy holding his controller' });
  await pudgy.evaluate((image: HTMLImageElement) => image.decode());

  for (const [width, height] of [
    [3840, 2160],
    [1920, 1080],
    [1280, 720],
    [390, 844],
  ] as const) {
    await page.setViewportSize({ width, height });
    await expect(pudgy).toBeVisible();
    await expect(page.locator('.mascot-frame')).toBeInViewport({ ratio: 1 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(
      width + 1,
    );
  }
});

test('TV sizing shortcuts and offline help work at 200 percent on a narrow screen', async ({
  page,
}, info) => {
  await mockApp(page);
  await page.goto('/#token=' + TOKEN);
  await expect(page.locator('html')).toHaveAttribute('data-zoom', '200');
  await page.keyboard.press('Control+Shift+Minus');
  await expect(page.locator('html')).toHaveAttribute('data-zoom', '150');
  await page.keyboard.press('Control+Shift+Equal');
  await expect(page.locator('html')).toHaveAttribute('data-zoom', '200');
  await page.keyboard.press('F1');
  await expect(page.getByRole('heading', { name: 'A little help, right here.' })).toBeVisible();
  await expect(page.getByRole('dialog')).toContainText('tap SYNC once');
  const remote = page.getByRole('dialog').locator('details').filter({ hasText: 'RDP or SSH' });
  await remote.locator('summary').click();
  await expect(remote.locator('p')).toContainText('sign-in screen');
  await expect(remote.locator('p')).toContainText('unlock');
  await page.keyboard.press('Escape');
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole('button', { name: 'Settings', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Your play routine.' })).toBeVisible();
  await expect(page.getByLabel('Steam installation')).toBeVisible();
  await expectReadableNavigation(page);
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1),
  ).toBe(true);
  await page.screenshot({ path: info.outputPath('mobile-tv-200.png'), fullPage: true });
  await page.keyboard.press('Control+Shift+Minus');
  await expect(page.locator('html')).toHaveAttribute('data-zoom', '150');
  await page.keyboard.press('Control+Shift+Digit0');
  await expect(page.locator('html')).toHaveAttribute('data-zoom', '200');
});

test('a standard gamepad moves focus and activates a selected control', async ({ page }) => {
  await page.addInitScript(() => {
    const pad = {
      connected: true,
      mapping: 'standard',
      axes: [0, 0],
      buttons: Array.from({ length: 17 }, () => ({ pressed: false, value: 0, touched: false })),
    };
    Object.defineProperty(window, '__testGamepad', { value: pad });
    Object.defineProperty(navigator, 'getGamepads', { value: () => [pad] });
  });
  await mockApp(page);
  let finishLoading!: () => void;
  const loading = new Promise<void>((resolve) => {
    finishLoading = resolve;
  });
  await page.route('**/api/request', async (route) => {
    if (route.request().postDataJSON().action === 'operation_list') await loading;
    await route.fallback();
  });
  await page.goto('/#token=' + TOKEN);
  await expect(page.getByText('Getting your controllers and settings ready…')).toBeVisible();
  const controllers = page.getByRole('button', { name: 'My controllers', exact: true });
  await controllers.focus();
  await expect(controllers).toBeFocused();
  finishLoading();
  await expect(
    page.getByRole('heading', { name: 'Your couch. Your controller. Your way.' }),
  ).toBeVisible();
  await expect(controllers).toBeFocused();
  await page.evaluate(() => {
    (
      window as unknown as { __testGamepad: { buttons: { pressed: boolean }[] } }
    ).__testGamepad.buttons[0]!.pressed = true;
  });
  const heading = page.getByRole('heading', { name: 'A controller for everyone.' });
  await expect(heading).toBeVisible();
  await expect(heading).toBeFocused();
  await page.evaluate(() => {
    (
      window as unknown as { __testGamepad: { buttons: { pressed: boolean }[] } }
    ).__testGamepad.buttons[0]!.pressed = false;
  });
  await controllers.focus();
  await page.evaluate(() => {
    (
      window as unknown as { __testGamepad: { buttons: { pressed: boolean }[] } }
    ).__testGamepad.buttons[13]!.pressed = true;
  });
  await expect(page.getByRole('button', { name: 'Bluetooth', exact: true })).toBeFocused();
  await page.evaluate(() => {
    (
      window as unknown as { __testGamepad: { buttons: { pressed: boolean }[] } }
    ).__testGamepad.buttons[13]!.pressed = false;
  });
});

test('switching the exact connection clears unsaved and saved physical answers', async ({
  page,
}) => {
  const state = await mockApp(page, { secondDevice: true });
  await page.goto('/#token=' + TOKEN);
  await page.locator('.profile-main').click();
  await expect(page.getByText(/Remote Desktop \(RDP\) or SSH/)).toBeVisible();
  await page.getByRole('button', { name: 'Use this connection' }).click();
  await page.getByRole('button', { name: 'Skip USB wake' }).click();
  await page.getByRole('button', { name: 'Continue to testing' }).click();
  await page
    .getByRole('group', { name: 'Controller input', exact: true })
    .getByLabel('Worked', { exact: true })
    .check();
  await page.getByRole('button', { name: 'Save my observations' }).click();
  await expect(page.getByRole('button', { name: 'Observations saved' })).toBeDisabled();
  await page.getByRole('button', { name: 'Back', exact: true }).click();
  await page.getByRole('button', { name: 'Back', exact: true }).click();
  await page.getByRole('button', { name: 'Back', exact: true }).click();
  await page.getByRole('button', { name: /Second 8BitDo Receiver/ }).click();
  await page.getByRole('button', { name: 'Use this connection' }).click();
  await page.getByRole('button', { name: 'Skip USB wake' }).click();
  await page.getByRole('button', { name: 'Continue to testing' }).click();
  const group = page.getByRole('group', { name: 'Controller input', exact: true });
  await expect(group.getByLabel('Not tested', { exact: true })).toBeChecked();
  await expect(group.getByLabel('Worked', { exact: true })).not.toBeChecked();
  await page.getByRole('button', { name: 'Save my observations' }).click();
  await expect(page.getByRole('button', { name: 'Observations saved' })).toBeDisabled();
  const last = state.calls.filter((call) => call.action === 'verification_record').at(-1)!;
  expect(last.parameters.target).toEqual({ ...target, port: '1-3' });
  expect(last.parameters.answers).toEqual({
    input: 'skip',
    trigger: 'skip',
    wake: 'skip',
    picture: 'skip',
    audio: 'skip',
  });
});

test('finish-page Steam launch clears the previous input answer before another save', async ({
  page,
}) => {
  await mockApp(page);
  await page.goto('/#token=' + TOKEN);
  await page.locator('.profile-main').click();
  await page.getByRole('button', { name: 'Use this connection' }).click();
  await page.getByRole('button', { name: 'Skip USB wake' }).click();
  await page.getByRole('button', { name: 'Continue to testing' }).click();
  await page
    .getByRole('group', { name: 'Controller input', exact: true })
    .getByLabel('Worked', { exact: true })
    .check();
  await page.getByRole('button', { name: 'Save my observations' }).click();
  await expect(page.getByRole('button', { name: 'Observations saved' })).toBeDisabled();
  await page.getByRole('button', { name: 'Finish setup' }).click();
  await page.getByRole('button', { name: 'Open Steam', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Open Steam', exact: true })).toBeEnabled();
  await page.getByRole('button', { name: 'Test again', exact: true }).click();
  await expect(
    page
      .getByRole('group', { name: 'Controller input', exact: true })
      .getByLabel('Not tested', { exact: true }),
  ).toBeChecked();
});

test('history ignores an older connection response that arrives after a newer selection', async ({
  page,
}) => {
  const state = await mockApp(page);
  const second = { ...target, port: '1-3' };
  state.profiles.push({
    ...defaultProfile,
    id: 'cccccccc-cccc-4ccc-8ccc-cccccccccccc',
    nickname: 'Second controller',
    binding: second as typeof defaultProfile.binding,
  });
  let release!: () => void;
  const delayed = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route('**/api/request', async (route) => {
    const request = route.request().postDataJSON();
    if (request.action !== 'verification_history' || request.parameters.target.port !== '1-2') {
      await route.fallback();
      return;
    }
    await delayed;
    const item = {
      id: 'old-a',
      check: 'input',
      answer: 'yes',
      date: '2026-12-14T15:00:00Z',
      stale: false,
    };
    await route.fulfill({
      json: {
        api_version: 1,
        ok: true,
        result: { checks: ['input'], history: [item], latest: { input: item } },
      },
    });
  });
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('button', { name: 'Test history', exact: true }).click();
  await page.getByLabel('Controller connection').selectOption({ label: 'Living room controller' });
  await page.getByLabel('Controller connection').selectOption({ label: 'Second controller' });
  await expect(
    page.getByRole('heading', { name: 'A clean page for your next test.' }),
  ).toBeVisible();
  release();
  await expect(
    page.getByRole('heading', { name: 'A clean page for your next test.' }),
  ).toBeVisible();
  await expect(page.getByText('Worked', { exact: true })).toHaveCount(0);
});

test('existing shortcut key stays authoritative and Decky is checked only on request', async ({
  page,
}) => {
  const state = await mockApp(page, { shortcutKey: 'Ctrl+Alt+Shift+C' });
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('button', { name: 'Settings', exact: true }).click();
  await expect(page.getByLabel('Keyboard shortcut')).toHaveValue('Ctrl+Alt+Shift+C');
  await expect(page.getByLabel('Keyboard shortcut')).toBeDisabled();
  await page.getByText('Desktop shortcut options', { exact: true }).click();
  await expect(
    page.getByRole('button', { name: 'Install desktop shortcut', exact: true }),
  ).toBeDisabled();
  const mapping = page.locator('.steam-mapping');
  await mapping.locator('summary').click();
  await expect(mapping.locator('kbd')).toHaveText(['Ctrl + Alt + Shift + C', 'C']);
  await expect(mapping).toContainText('Add Control, then C');
  const captures = mapping.locator('img');
  await expect(captures).toHaveCount(4);
  for (const capture of await captures.all()) {
    await capture.scrollIntoViewIfNeeded();
    await expect(capture).toBeVisible();
    await capture.evaluate((image: HTMLImageElement) => image.decode());
  }
  await page.getByRole('button', { name: 'Help & recovery', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Check Decky', exact: true })).toBeVisible();
  expect(state.calls.filter((call) => call.action === 'decky_check')).toHaveLength(0);
  await page.getByRole('button', { name: 'Check Decky', exact: true }).click();
  await expect(
    page.getByText('The optional Decky companion is not installed.', { exact: false }),
  ).toBeVisible();
  expect(state.calls.filter((call) => call.action === 'decky_check')).toHaveLength(1);
});

test('TV shortcut preparation requires review and leaves the Steam assignment for the user', async ({
  page,
}, info) => {
  const state = await mockApp(page);
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('button', { name: 'Settings', exact: true }).click();
  await page.getByLabel('Keyboard shortcut').selectOption('Ctrl+Alt+Shift+C');
  await expect(page.getByRole('button', { name: 'Open PudgyPad layout in Steam' })).toHaveCount(0);
  const prepare = page.getByRole('button', { name: 'Prepare shortcut & open Steam', exact: true });
  await prepare.click();
  const dialog = page.getByRole('dialog');
  await expect(dialog).toContainText('Ctrl+Alt+Shift+C');
  await expect(dialog).toContainText('You will still assign Xbox/Guide/Home + X');
  await dialog.getByRole('button', { name: 'Cancel', exact: true }).click();
  expect(state.calls.filter((call) => call.action === 'shortcut_prepare')).toHaveLength(0);
  expect(state.shortcut).toBe(false);
  expect(state.steamSettingsRequests).toBe(0);

  await prepare.click();
  await dialog.getByRole('button', { name: 'Prepare shortcut & open Steam', exact: true }).click();
  const mapping = page.locator('.steam-mapping');
  await expect(mapping).toHaveAttribute('open', '');
  await expect(mapping.locator('kbd')).toHaveText(['Ctrl + Alt + Shift + C', 'C']);
  await expect(mapping).toContainText(
    'Assigning and saving the controller buttons is a separate step in Steam.',
  );
  await expect(page.getByLabel('Keyboard shortcut')).toBeDisabled();
  const call = state.calls.find((item) => item.action === 'shortcut_prepare')!;
  expect(call.parameters.key).toBe('Ctrl+Alt+Shift+C');
  expect(call.parameters.community_layout).toBeUndefined();
  expect(call.parameters.confirm).toBe(true);
  expect(state.shortcut).toBe(true);
  expect(state.steamSettingsRequests).toBe(1);
  expect(state.observations).toHaveLength(0);
  await page
    .locator('.shortcut-section')
    .screenshot({ path: info.outputPath('tv-shortcut-prepared.png') });

  await page.getByRole('combobox', { name: 'Interface size' }).selectOption('200');
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(mapping.locator('kbd')).toHaveText(['Ctrl + Alt + Shift + C', 'C']);
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1),
  ).toBe(true);
  await page
    .locator('.shortcut-section')
    .screenshot({ path: info.outputPath('tv-shortcut-mobile-200.png') });
});

test('compact shortcut preparation reviews the existing key before requesting Steam', async ({
  page,
}) => {
  const state = await mockApp(page, { shortcutKey: 'Ctrl+Alt+Shift+C' });
  await page.goto('/#token=' + TOKEN);
  await page.locator('.profile-main').click();
  await page.getByRole('button', { name: 'Use this connection', exact: true }).click();
  await page.getByRole('button', { name: 'Continue to TV & Steam', exact: true }).click();
  await page
    .getByText('Optional: repeat TV refresh with Xbox/Guide/Home + X', { exact: true })
    .click();
  await expect(page.getByLabel('Keyboard shortcut')).toHaveValue('Ctrl+Alt+Shift+C');
  await expect(page.getByRole('button', { name: 'Open PudgyPad layout in Steam' })).toHaveCount(0);
  await page.getByRole('button', { name: 'Open Steam to map Xbox/Guide/Home + X' }).click();
  const dialog = page.getByRole('dialog');
  await expect(dialog).toContainText('Ctrl+Alt+Shift+C is already registered');
  await expect(dialog).not.toContainText('Ctrl+Alt+Shift+R');
  expect(state.calls.filter((call) => call.action === 'shortcut_prepare')).toHaveLength(0);
  await dialog.getByRole('button', { name: 'Open Steam', exact: true }).click();
  await expect(page.getByLabel('Keyboard shortcut')).toHaveValue('Ctrl+Alt+Shift+C');
  await expect(page.locator('.steam-mapping')).toHaveAttribute('open', '');
  const call = state.calls.find((item) => item.action === 'shortcut_prepare')!;
  expect(call.parameters.key).toBe('Ctrl+Alt+Shift+C');
  expect(call.parameters.target).toEqual(target);
  expect(state.steamSettingsRequests).toBe(1);
  expect(state.observations).toEqual([
    expect.objectContaining({ target, check: 'input', answer: 'skip' }),
  ]);
});

test('the community layout only requests Steam and invalidates input after confirmation', async ({
  page,
}) => {
  const state = await mockApp(page);
  await page.goto('/#token=' + TOKEN);
  await page.locator('.profile-main').click();
  await page.getByRole('button', { name: 'Use this connection', exact: true }).click();
  await page.getByRole('button', { name: 'Continue to TV & Steam', exact: true }).click();
  await page.getByRole('button', { name: 'Continue to testing' }).click();
  const input = page.getByRole('group', { name: 'Controller input', exact: true });
  await input.getByLabel('Worked', { exact: true }).check();
  await page.getByRole('button', { name: 'Save my observations', exact: true }).click();
  await expect(
    page.getByRole('button', { name: 'Observations saved', exact: true }),
  ).toBeDisabled();

  const back = page.locator('.wizard-top').getByRole('button', { name: 'Back', exact: true });
  await back.click();
  await page
    .getByText('Optional: repeat TV refresh with Xbox/Guide/Home + X', { exact: true })
    .click();
  const preview = page.getByRole('button', { name: 'Open PudgyPad layout in Steam' });
  await preview.click();
  const dialog = page.getByRole('dialog');
  await expect(dialog).toContainText('Ctrl+Alt+Shift+R');
  await expect(dialog).toContainText('replaces your entire Guide Button Chord Layout');
  await dialog.getByRole('button', { name: 'Cancel', exact: true }).click();
  await page.getByRole('button', { name: 'Continue to testing' }).click();
  await expect(input.getByLabel('Worked', { exact: true })).toBeChecked();
  await expect(
    page.getByRole('button', { name: 'Observations saved', exact: true }),
  ).toBeDisabled();
  expect(state.calls.filter((call) => call.action === 'shortcut_prepare')).toHaveLength(0);

  await back.click();
  await page
    .getByText('Optional: repeat TV refresh with Xbox/Guide/Home + X', { exact: true })
    .click();
  await preview.click();
  await dialog.getByRole('button', { name: 'Open community layout', exact: true }).click();
  await expect(page.locator('.shortcut-section')).toContainText('Apply Layout');
  await expect(page.locator('.steam-mapping')).not.toHaveAttribute('open', '');
  await page.getByText('Test shortcut', { exact: true }).click();
  await expect(page.getByText(/Record the result under Controller shortcut/)).toBeVisible();
  const call = state.calls.find((item) => item.action === 'shortcut_prepare')!;
  expect(call.parameters).toMatchObject({
    key: 'Ctrl+Alt+Shift+R',
    community_layout: true,
    confirm: true,
    target,
  });
  await page.getByRole('button', { name: 'Continue to testing' }).click();
  await expect(input.getByLabel('Not tested', { exact: true })).toBeChecked();
  await expect(input.getByLabel('Worked', { exact: true })).not.toBeChecked();
  await expect(
    page.getByRole('button', { name: 'Save my observations', exact: true }),
  ).toBeEnabled();
  await expect(page.getByRole('button', { name: 'Observations saved', exact: true })).toHaveCount(
    0,
  );
  await expect(input).toContainText('Last recorded: not tested');
  expect(state.calls.filter((call) => call.action === 'verification_record')).toHaveLength(1);
  expect(state.latest.input).toMatchObject({ answer: 'skip' });

  await input.getByLabel('Worked', { exact: true }).check();
  await page.getByRole('button', { name: 'Save my observations', exact: true }).click();
  await expect(
    page.getByRole('button', { name: 'Observations saved', exact: true }),
  ).toBeDisabled();
  expect(state.calls.filter((call) => call.action === 'verification_record')).toHaveLength(2);
});

test('a failed preview keeps the installed key and manual fallback available', async ({ page }) => {
  const state = await mockApp(page, { steamRequestFails: true });
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('button', { name: 'Settings', exact: true }).click();
  await page.getByRole('button', { name: 'Open PudgyPad layout in Steam' }).click();
  const dialog = page.getByRole('dialog');
  await dialog.getByRole('button', { name: 'Open community layout' }).click();
  await expect(page.locator('.shortcut-section')).toContainText('request could not be confirmed');
  await expect(page.getByLabel('Keyboard shortcut')).toBeDisabled();
  state.steamRequestFails = false;
  await page.getByRole('button', { name: 'Set up manually', exact: true }).click();
  await expect(dialog).toContainText('Ctrl+Alt+Shift+R is already registered');
  await dialog.getByRole('button', { name: 'Open Steam', exact: true }).click();
  await expect(page.locator('.steam-mapping')).toHaveAttribute('open', '');
  const calls = state.calls.filter((call) => call.action === 'shortcut_prepare');
  expect(calls.map((call) => call.parameters.community_layout)).toEqual([true, undefined]);
  expect(state.observations).toHaveLength(0);
});

test('a shortcut conflict found during preparation leaves Steam and the shortcut unchanged', async ({
  page,
}) => {
  const state = await mockApp(page);
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('button', { name: 'Settings', exact: true }).click();
  const preview = page.getByRole('button', { name: 'Open PudgyPad layout in Steam' });
  await preview.click();
  const dialog = page.getByRole('dialog');
  await expect(dialog).toBeVisible();
  state.shortcutConflict = true;
  await dialog.getByRole('button', { name: 'Open community layout' }).click();
  await expect(page.getByRole('alert')).toContainText('Plasma already uses this keyboard shortcut');
  await expect(preview).toBeDisabled();
  expect(state.shortcut).toBe(false);
  expect(state.steamSettingsRequests).toBe(0);
});

test('an unconfirmed Steam request keeps the prepared key for a deliberate retry', async ({
  page,
}) => {
  const state = await mockApp(page, { steamRequestFails: true });
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('button', { name: 'Settings', exact: true }).click();
  await page.getByLabel('Keyboard shortcut').selectOption('Ctrl+Alt+Shift+C');
  await page.getByRole('button', { name: 'Prepare shortcut & open Steam', exact: true }).click();
  const dialog = page.getByRole('dialog');
  await dialog.getByRole('button', { name: 'Prepare shortcut & open Steam', exact: true }).click();
  await expect(page.locator('.shortcut-section')).toContainText('request could not be confirmed');
  await expect(page.getByLabel('Keyboard shortcut')).toHaveValue('Ctrl+Alt+Shift+C');
  await expect(page.getByLabel('Keyboard shortcut')).toBeDisabled();
  await expect(
    page.getByRole('button', { name: 'Try opening Steam again', exact: true }),
  ).toBeEnabled();
  expect(state.shortcut).toBe(true);
  expect(state.steamSettingsRequests).toBe(1);

  state.steamRequestFails = false;
  await page.getByRole('button', { name: 'Try opening Steam again', exact: true }).click();
  await expect(dialog).toContainText('Ctrl+Alt+Shift+C is already registered');
  await dialog.getByRole('button', { name: 'Open Steam', exact: true }).click();
  await expect(
    page.getByRole('button', { name: 'Open Steam to map Xbox/Guide/Home + X', exact: true }),
  ).toBeEnabled();
  await expect(page.locator('.steam-mapping')).toHaveAttribute('open', '');
  const calls = state.calls.filter((call) => call.action === 'shortcut_prepare');
  expect(calls).toHaveLength(2);
  expect(calls.every((call) => call.parameters.key === 'Ctrl+Alt+Shift+C')).toBe(true);
  expect(state.steamSettingsRequests).toBe(2);
  expect(state.observations).toHaveLength(0);
});

test('an unplugged saved receiver can restore its policy without enabling absent hardware', async ({
  page,
}) => {
  const state = await mockApp(page, { missingDevice: true });
  await page.goto('/#token=' + TOKEN);
  await page.locator('.profile-main').click();
  await expect(page.getByRole('button', { name: 'Use this connection' })).toBeDisabled();
  await page.getByRole('button', { name: 'Review saved wake policy restore' }).click();
  const dialog = page.getByRole('dialog');
  await expect(dialog).toContainText('USB 1-2');
  await dialog.getByRole('button', { name: 'Restore wake policy', exact: true }).click();
  await expect(
    page.getByText('The saved wake policy was removed.', { exact: false }),
  ).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Connect your controller.' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Use this connection' })).toBeDisabled();
  expect(state.calls.find((call) => call.action === 'wake_apply')?.parameters).toMatchObject({
    target,
    undo: true,
    state: 'enabled',
    persistent: false,
    parents: false,
    confirm: true,
  });
});
