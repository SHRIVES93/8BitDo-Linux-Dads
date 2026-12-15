import { readFile } from 'node:fs/promises';
import { test, expect } from '@playwright/test';
import { mockApp, TOKEN, wakeResearch } from './fixture.js';

test('wake prompt and system draft work without a controller or hardware changes', async ({
  page,
}, info) => {
  const state = await mockApp(page, { empty: true });
  const origins = new Set<string>();
  page.on('request', (request) => origins.add(new URL(request.url()).origin));
  await page.addInitScript(() => {
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: {
        writeText: async (value: string) => {
          document.documentElement.dataset.copiedPrompt = value;
        },
      },
    });
  });
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('button', { name: 'Help & recovery', exact: true }).click();
  const panel = page.getByRole('region', { name: 'Explore wake options' });
  await expect(panel.getByRole('button', { name: 'Copy AI prompt' })).toBeEnabled();
  await panel.getByRole('button', { name: 'Copy AI prompt' }).click();
  await expect(panel.getByRole('status')).toContainText('Prompt copied.');
  await expect(page.locator('html')).toHaveAttribute('data-copied-prompt', wakeResearch.prompt);

  const downloaded = page.waitForEvent('download');
  await panel.getByRole('button', { name: 'Download system report draft' }).click();
  const download = await downloaded;
  expect(download.suggestedFilename()).toMatch(
    /^button-buddy-system-report-\d{4}-\d{2}-\d{2}\.json$/,
  );
  const content = JSON.parse(await readFile((await download.path())!, 'utf8'));
  expect(content).toEqual(wakeResearch.report);
  expect(content.hardware.motherboard.model).toBe('unknown');
  expect(
    Object.values(content.results).every(
      (item) => (item as { status: string }).status === 'not_tested',
    ),
  ).toBe(true);
  expect(state.calls.filter((call) => call.action === 'wake_research')).toEqual([
    { action: 'wake_research', parameters: {} },
  ]);
  expect(state.calls.filter((call) => call.action === 'support_report')).toHaveLength(0);
  expect(state.calls.every((call) => !call.parameters.operation_id)).toBe(true);
  expect([...origins]).toEqual(['http://127.0.0.1:4173']);
  await expect(
    panel.getByRole('link', { name: 'Read about the remote power-button fallback' }),
  ).toHaveAttribute('href', wakeResearch.documentation_url + '#physical-remote-power-button');
  await panel.screenshot({ path: info.outputPath('wake-research.png') });
});

test('a blocked clipboard leaves the full prompt selected for manual copying at TV size', async ({
  page,
}, info) => {
  await mockApp(page, { empty: true });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.addInitScript(() => {
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: {
        writeText: async () => {
          throw new DOMException('Clipboard denied', 'NotAllowedError');
        },
      },
    });
  });
  await page.goto('/#token=' + TOKEN);
  await page.getByRole('combobox', { name: 'Interface size' }).selectOption('200');
  await page.getByRole('button', { name: 'Help & recovery', exact: true }).click();
  const panel = page.getByRole('region', { name: 'Explore wake options' });
  await panel.getByRole('button', { name: 'Copy AI prompt' }).click();
  const prompt = panel.getByRole('textbox', { name: 'Wake-on-LAN starting prompt' });
  await expect(prompt).toBeVisible();
  await expect(prompt).toBeFocused();
  await expect(prompt).toHaveValue(wakeResearch.prompt);
  await expect(panel.getByRole('status')).toContainText('copy it manually');
  expect(
    await prompt.evaluate((element: HTMLTextAreaElement) => [
      element.selectionStart,
      element.selectionEnd,
    ]),
  ).toEqual([0, wakeResearch.prompt.length]);
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1),
  ).toBe(true);
  await prompt.screenshot({ path: info.outputPath('wake-prompt-mobile.png') });
});
