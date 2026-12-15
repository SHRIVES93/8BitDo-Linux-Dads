import assert from 'node:assert/strict';
import { test } from 'node:test';
import { BrowserClient } from '../src/client.js';
import { readWakeResearch } from '../src/wake-research.js';
import { downloadSystemReport } from '../src/download.js';
import type { Data } from '../src/types.js';

const resources = {
  prompt: 'Ask about my actual motherboard and network adapter.\n\nTest actual wake separately.',
  report: {
    schema: 1,
    kind: 'system',
    hardware: { motherboard: { model: 'unknown' }, network: { model: 'unknown' } },
    results: {
      wol_sleep: { status: 'not_tested', basis: 'unknown', evidence: 'unknown' },
      wol_shutdown: { status: 'not_tested', basis: 'unknown', evidence: 'unknown' },
    },
  },
  documentation_url: 'https://github.com/SHRIVES93/button-buddy-95/blob/main/docs/wake-on-lan.md',
  contribution_url: 'https://github.com/SHRIVES93/button-buddy-95/blob/main/docs/hardware-notes.md',
};

function client(result: Data, calls: Data[] = []) {
  return new BrowserClient(
    (async (_url, init) => {
      calls.push(JSON.parse(String(init?.body)) as Data);
      return Response.json({ api_version: 1, ok: true, result });
    }) as typeof fetch,
    null,
    undefined,
    undefined,
    null,
  );
}

test('wake research reads a target-free draft without inferring hardware or results', async () => {
  const calls: Data[] = [];
  const result = await readWakeResearch(client(resources, calls));
  assert.deepEqual(calls, [{ api_version: 1, action: 'wake_research', parameters: {} }]);
  assert.deepEqual(result, resources);
  assert.equal(result.prompt, resources.prompt);
  assert.deepEqual(result.report, resources.report);
});

test('incomplete wake resources and unsafe document links are not offered for sharing', async () => {
  for (const change of [
    { prompt: '' },
    { prompt: null },
    { report: null },
    { report: [] },
    { documentation_url: 'javascript:alert(1)' },
    { contribution_url: 'http://example.invalid/' },
  ]) {
    await assert.rejects(
      readWakeResearch(client({ ...resources, ...change })),
      /wake research resources could not be read/,
    );
  }
});

test('a missing system report cannot be downloaded as an empty success report', () => {
  for (const invalid of [null, undefined, [], 'not a report']) {
    assert.throws(() => downloadSystemReport(invalid), /system report draft is not available/);
  }
});
