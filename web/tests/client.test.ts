import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  ApiError,
  BrowserClient,
  CSRF_KEY,
  OPERATION_PREFIX,
  takeLaunchToken,
  type Store,
} from '../src/client.js';
import type { Data } from '../src/types.js';

class MemoryStore implements Store {
  values = new Map<string, string>();
  get length() {
    return this.values.size;
  }
  key(index: number) {
    return [...this.values.keys()][index] || null;
  }
  getItem(key: string) {
    return this.values.get(key) ?? null;
  }
  setItem(key: string, value: string) {
    this.values.set(key, value);
  }
  removeItem(key: string) {
    this.values.delete(key);
  }
}
const ID1 = '11111111-1111-4111-8111-111111111111';
const ID2 = '22222222-2222-4222-8222-222222222222';
const CSRF = 'fixture-proof-that-is-not-the-launch-token-12345';
const ok = (result: Data) => ({ api_version: 1, ok: true, result });
const error = (code: string, message: string) => ({
  api_version: 1,
  ok: false,
  error: { code, message },
});
const response = (value: unknown, status = 200) =>
  new Response(JSON.stringify(value), { status, headers: { 'Content-Type': 'application/json' } });
type Request = { api_version: number; action: string; parameters: Data };
function fetcher(
  handler: (request: Request, init: RequestInit, url: string) => unknown | Promise<unknown>,
): typeof fetch {
  return (async (url, init) => {
    const value = await handler(JSON.parse(String(init?.body)) as Request, init || {}, String(url));
    return value instanceof Response ? value : response(value);
  }) as typeof fetch;
}
function setup(
  handler: (request: Request, init: RequestInit, url: string) => unknown | Promise<unknown>,
  store = new MemoryStore(),
  id = ID1,
) {
  const sessionStore = new MemoryStore();
  sessionStore.setItem(CSRF_KEY, CSRF);
  const client = new BrowserClient(
    fetcher((request, init, url) => {
      if (request.action === 'operation_list') return ok({ operations: [], next_cursor: null });
      if (request.action === 'operation_ack')
        return ok({ operation_id: request.parameters.id, acknowledged: true });
      return handler(request, init, url);
    }),
    store,
    () => id,
    async () => {},
    sessionStore,
  );
  return { client, store, sessionStore };
}
function saved(store: MemoryStore, id = ID1) {
  store.setItem(
    OPERATION_PREFIX + id,
    JSON.stringify({ id, action: 'settings_save', label: 'Save preferences', started: 1 }),
  );
}

test('bootstrap removes the fragment before exchange and only stores the CSRF proof', async () => {
  const order: string[] = [],
    calls: { url: string; data: unknown; init: RequestInit }[] = [];
  const store = new MemoryStore(),
    sessionStore = new MemoryStore();
  const secret = 'launch-secret';
  const token = takeLaunchToken(
    { hash: '#token=' + secret, pathname: '/', search: '?view=home' },
    {
      replaceState: (_data, _unused, url) => {
        order.push('removed');
        assert.equal(url, '/?view=home');
      },
    },
  );
  const client = new BrowserClient(
    fetcher((request, init, url) => {
      order.push(url);
      calls.push({ url, data: request, init });
      return url === '/api/session' ? { ok: true, csrf_token: CSRF } : ok({});
    }),
    store,
    () => ID1,
    async () => {},
    sessionStore,
  );
  await client.session(token);
  assert.deepEqual(order, ['removed', '/api/session', '/api/request']);
  assert.deepEqual(calls[0]?.data, { token: secret });
  assert.equal((calls[0]?.init.headers as Data)['X-Button-Buddy-Client'], '1');
  assert.equal((calls[1]?.init.headers as Data)['X-Button-Buddy-CSRF'], CSRF);
  assert.equal(calls[1]?.init.credentials, 'same-origin');
  assert.equal(calls[1]?.init.redirect, 'error');
  assert.equal(sessionStore.getItem(CSRF_KEY), CSRF);
  assert.ok(!JSON.stringify([...store.values, ...sessionStore.values]).includes(secret));
});

test('mutation persists its UUID before sending, then settles the matching durable result', async () => {
  const calls: string[] = [],
    store = new MemoryStore();
  const { client } = setup((request, init) => {
    calls.push(request.action);
    assert.equal((init.headers as Data)['Content-Type'], 'application/json');
    if (request.action === 'status') return ok({});
    if (request.action === 'profile_save') {
      assert.equal(request.parameters.operation_id, ID1);
      assert.ok(store.getItem(OPERATION_PREFIX + ID1));
      assert.ok(!store.getItem(OPERATION_PREFIX + ID1)?.includes('Private nickname'));
      return response(ok({ operation_id: ID1, state: 'queued' }), 202);
    }
    return ok({
      operation_id: ID1,
      state: 'completed',
      result: ok({ message: 'Saved', profile: { id: 'profile' } }),
    });
  }, store);
  await client.read('status');
  await client.discoverOperations();
  assert.equal(
    (
      await client.mutate(
        'profile_save',
        { changes: { nickname: 'Private nickname' } },
        'Save label',
      )
    ).message,
    'Saved',
  );
  assert.deepEqual(calls, ['status', 'profile_save', 'operation_status']);
  assert.equal(store.length, 0);
  assert.deepEqual(client.getSnapshot().pending, []);
});

test('blocked storage prevents any mutation being sent', async () => {
  let mutations = 0;
  const store = new MemoryStore();
  store.setItem = () => {
    throw new Error('quota');
  };
  const { client } = setup((request) => {
    if (request.action !== 'status') mutations++;
    return ok({});
  }, store);
  await client.read('status');
  await client.discoverOperations();
  await assert.rejects(
    client.mutate('settings_save'),
    (error: unknown) => error instanceof ApiError && error.code === 'storage_unavailable',
  );
  assert.equal(mutations, 0);
});

test('an interrupted write survives a reload and is only queried, never replayed', async () => {
  let mutations = 0;
  const store = new MemoryStore();
  const handler = (request: Request) => {
    if (request.action === 'settings_save') {
      mutations++;
      throw new Error('connection lost');
    }
    if (request.action === 'operation_status')
      return ok({
        operation_id: ID1,
        state: 'completed',
        result: ok({ message: 'Saved while disconnected' }),
      });
    return ok({});
  };
  const first = setup(handler, store).client;
  await first.read('status');
  await first.discoverOperations();
  await assert.rejects(first.mutate('settings_save'));
  assert.equal(first.getSnapshot().connection, 'offline');
  assert.equal(store.length, 1);
  const reopened = setup(handler, store).client;
  const outcomes = await reopened.reconcile();
  assert.equal(outcomes[0]?.result?.message, 'Saved while disconnected');
  assert.equal(mutations, 1);
  assert.equal(store.length, 0);
});

test('queued and running requests are polled without a second submission', async () => {
  let mutations = 0,
    polls = 0;
  const { client } = setup((request) => {
    if (request.action === 'status') return ok({});
    if (request.action === 'setup_apply') {
      mutations++;
      return response(ok({ operation_id: ID1, state: 'queued' }), 202);
    }
    polls++;
    return ok(
      polls < 3
        ? { operation_id: ID1, state: polls === 1 ? 'queued' : 'running' }
        : { operation_id: ID1, state: 'completed', result: ok({ ready: true }) },
    );
  });
  await client.read('status');
  await client.discoverOperations();
  assert.equal((await client.mutate('setup_apply')).ready, true);
  assert.equal(mutations, 1);
  assert.equal(polls, 3);
});

test('unknown outcomes remain pending until explicit acknowledgement', async () => {
  let mutations = 0;
  const store = new MemoryStore();
  saved(store);
  const { client } = setup((request) => {
    if (request.action === 'operation_status')
      return ok({ operation_id: ID1, state: 'outcome_unknown' });
    mutations++;
    return ok({});
  }, store);
  await client.reconcile();
  assert.equal(client.getSnapshot().pending[0]?.state, 'outcome_unknown');
  await assert.rejects(client.mutate('settings_save'), /previous request/);
  assert.equal(mutations, 0);
  await client.acknowledge(ID1);
  assert.equal(store.length, 0);
  assert.equal(mutations, 0);
});

test('a missing receipt is not treated as a cancelled request', async () => {
  const store = new MemoryStore();
  saved(store);
  const { client } = setup(() => ok({ operation_id: ID1, state: 'not_found' }), store);
  await client.reconcile();
  assert.equal(client.getSnapshot().pending[0]?.state, 'not_found');
  assert.equal(store.length, 1);
});

test('a receipt for another ID cannot settle this request', async () => {
  const store = new MemoryStore();
  saved(store);
  const { client } = setup(
    () => ok({ operation_id: ID2, state: 'completed', result: ok({}) }),
    store,
  );
  const result = await client.reconcile();
  assert.match(result[0]?.error || '', /matched/);
  assert.ok(store.getItem(OPERATION_PREFIX + ID1));
});

test('independent tab keys survive when one request finishes', async () => {
  const store = new MemoryStore();
  saved(store, ID1);
  saved(store, ID2);
  const { client } = setup(
    (request) =>
      ok(
        request.parameters.id === ID1
          ? { operation_id: ID1, state: 'completed', result: ok({}) }
          : { operation_id: ID2, state: 'running' },
      ),
    store,
  );
  await client.reconcile();
  assert.equal(store.getItem(OPERATION_PREFIX + ID1), null);
  assert.ok(store.getItem(OPERATION_PREFIX + ID2));
  await client.acknowledge(ID2);
  assert.ok(store.getItem(OPERATION_PREFIX + ID2), 'running work cannot be acknowledged away');
});

test('a completed failure is displayed and its own receipt is cleared', async () => {
  const store = new MemoryStore();
  saved(store);
  const { client } = setup(
    () =>
      ok({
        operation_id: ID1,
        state: 'completed',
        result: error('settings_conflict', 'Another window changed settings. Reload them.'),
      }),
    store,
  );
  const outcomes = await client.reconcile();
  assert.match(outcomes[0]?.error || '', /Another window/);
  assert.equal(store.length, 0);
});

test('a generic mutation error does not discard an unconfirmed ID', async () => {
  const { client, store } = setup((request) =>
    request.action === 'status'
      ? ok({})
      : response(error('outcome_unknown', 'Check this request.'), 503),
  );
  await client.read('status');
  await client.discoverOperations();
  await assert.rejects(client.mutate('setup_apply'), /Check this request/);
  assert.ok(store.getItem(OPERATION_PREFIX + ID1));
});

test('401 clears only the proof and preserves request recovery IDs', async () => {
  const store = new MemoryStore();
  saved(store);
  const { client, sessionStore } = setup(
    () => response(error('unauthorized', 'Ended'), 401),
    store,
  );
  await assert.rejects(client.read('status'), /Reopen Button Buddy from your desktop launcher/);
  assert.equal(client.getSnapshot().connection, 'expired');
  assert.equal(sessionStore.getItem(CSRF_KEY), null);
  assert.ok(store.getItem(OPERATION_PREFIX + ID1));
});

test('same-tab reload reuses the proof without the launch secret', async () => {
  const { client } = setup((request, init, url) => {
    assert.equal(url, '/api/request');
    assert.equal((init.headers as Data)['X-Button-Buddy-CSRF'], CSRF);
    return ok({});
  });
  await client.session(null);
  assert.equal(client.getSnapshot().connection, 'ready');
});

test('malformed storage blocks changes while leaving the record available for review', async () => {
  const store = new MemoryStore();
  store.setItem(OPERATION_PREFIX + ID1, '{broken');
  const { client } = setup(() => ok({}), store);
  await client.read('status');
  await client.discoverOperations();
  await assert.rejects(client.mutate('settings_save'), /previous request/);
  assert.equal(store.getItem(OPERATION_PREFIX + ID1), '{broken');
  assert.equal(client.getSnapshot().storageProblem, true);
});

test('version skew fails closed and does not accept an unversioned result', async () => {
  const { client } = setup(() => ({ api_version: 2, ok: true, result: {} }));
  await assert.rejects(client.read('status'), /different versions/);
});

test('a malformed completion cannot delete the pending receipt', async () => {
  const store = new MemoryStore();
  saved(store);
  const { client } = setup(
    () => ok({ operation_id: ID1, state: 'completed', result: { ok: true } }),
    store,
  );
  assert.ok((await client.reconcile())[0]?.error);
  assert.equal(store.length, 1);
});

test('a new browser origin discovers every unacknowledged request through opaque pages', async () => {
  const store = new MemoryStore(),
    session = new MemoryStore(),
    calls: Request[] = [];
  const cursor = 'row:18:' + ID1;
  const client = new BrowserClient(
    fetcher((request) => {
      calls.push(request);
      if (request.action === 'operation_list')
        return ok(
          request.parameters.cursor
            ? {
                operations: [
                  { operation_id: ID2, action: 'wake_apply', state: 'not_found', created_at: 12 },
                ],
                next_cursor: null,
              }
            : {
                operations: [
                  {
                    operation_id: ID1,
                    action: 'setup_apply',
                    state: 'outcome_unknown',
                    created_at: 11,
                  },
                ],
                next_cursor: cursor,
              },
        );
      if (request.action === 'operation_status')
        return ok({
          operation_id: request.parameters.id,
          state: request.parameters.id === ID1 ? 'outcome_unknown' : 'not_found',
        });
      if (request.action === 'operation_ack')
        return ok({
          operation_id: request.parameters.id,
          acknowledged: true,
          state: 'outcome_unknown',
        });
      throw new Error('No work may be replayed');
    }),
    store,
    () => ID1,
    async () => {},
    session,
  );
  await client.reconcile();
  assert.equal(store.length, 2);
  assert.equal(client.getSnapshot().pending.length, 2);
  assert.deepEqual(
    calls.filter((item) => item.action === 'operation_list').map((item) => item.parameters),
    [{ limit: 100 }, { limit: 100, cursor }],
  );
  assert.equal(calls.filter((item) => item.action === 'operation_ack').length, 0);
  await client.acknowledge(ID1);
  assert.equal(store.length, 1);
  assert.deepEqual(calls.at(-1), {
    api_version: 1,
    action: 'operation_ack',
    parameters: { id: ID1, confirm: true },
  });
});

test('an unreadable server history blocks new changes, including without local IDs', async () => {
  const { store, sessionStore } = setup(() => ok({}));
  const client = new BrowserClient(
    fetcher((request) =>
      request.action === 'operation_list' ? ok({ operations: [], next_cursor: 42 }) : ok({}),
    ),
    store,
    () => ID1,
    async () => {},
    sessionStore,
  );
  await assert.rejects(client.reconcile(), /history could not be read/);
  assert.equal(client.getSnapshot().recoveryProblem, true);
  await assert.rejects(client.mutate('settings_save'), /previous request/);
});

test('failed acknowledgement retains a known completion until bookkeeping can finish', async () => {
  const store = new MemoryStore();
  saved(store);
  const client = new BrowserClient(
    fetcher((request) => {
      if (request.action === 'operation_list') return ok({ operations: [], next_cursor: null });
      if (request.action === 'operation_status')
        return ok({ operation_id: ID1, state: 'completed', result: ok({ message: 'Saved' }) });
      throw new Error('ack connection interrupted');
    }),
    store,
    () => ID1,
    async () => {},
    new MemoryStore(),
  );
  assert.ok((await client.reconcile())[0]?.error);
  assert.ok(store.getItem(OPERATION_PREFIX + ID1));
});

test('failed initial status cannot enable writes before mandatory recovery discovery', async () => {
  const calls: string[] = [];
  const { client } = setup((request) => {
    calls.push(request.action);
    return request.action === 'status'
      ? error('status_unavailable', 'Status is temporarily unavailable.')
      : ok({});
  });
  await assert.rejects(client.session(null), /temporarily unavailable/);
  await client.read('settings_get');
  assert.equal(client.getSnapshot().connection, 'ready');
  assert.equal(client.getSnapshot().recoveryProblem, true);
  await assert.rejects(client.mutate('profile_save'), /previous request/);
  assert.deepEqual(calls, ['status', 'settings_get']);
});

test('existing admissions in a 202 reply are polled without another submission', async () => {
  for (const state of ['running', 'completed', 'outcome_unknown', 'not_found']) {
    let submissions = 0,
      polls = 0;
    const { client } = setup((request) => {
      if (request.action === 'status') return ok({});
      if (request.action === 'settings_save') {
        submissions++;
        return response(ok({ operation_id: ID1, state }), 202);
      }
      polls++;
      return ok({
        operation_id: ID1,
        state: 'completed',
        result: ok({ message: 'Existing receipt' }),
      });
    });
    await client.read('status');
    await client.discoverOperations();
    assert.equal((await client.mutate('settings_save')).message, 'Existing receipt');
    assert.equal(submissions, 1, state);
    assert.equal(polls, 1, state);
  }
});
