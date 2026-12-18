import { object, type Data, type Envelope } from './types.js';

export class ApiError extends Error {
  constructor(
    public readonly code: string,
    message: string,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}
export const OPERATION_PREFIX = 'button-buddy.browser.operation.v1:';
export type Store = Pick<Storage, 'getItem' | 'setItem' | 'removeItem' | 'length' | 'key'>;
export type Pending = {
  id: string;
  action: string;
  label: string;
  started: number;
  state: 'queued' | 'running' | 'outcome_unknown' | 'not_found' | 'checking';
  message?: string;
};
export interface ClientState {
  connection: 'connecting' | 'ready' | 'offline' | 'expired';
  pending: Pending[];
  storageProblem: boolean;
  recoveryProblem: boolean;
}
const uuid = (value: unknown): value is string =>
  typeof value === 'string' &&
  /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(value);

export function envelope(value: unknown): Envelope {
  if (!object(value) || value.api_version !== 1)
    throw new ApiError(
      'incompatible_response',
      'This page and the installed app use different versions. Reopen PudgyPad from your launcher.',
    );
  if (value.ok === true && object(value.result)) return value as Envelope;
  if (
    value.ok === false &&
    object(value.error) &&
    typeof value.error.code === 'string' &&
    typeof value.error.message === 'string'
  )
    return value as Envelope;
  throw new ApiError(
    'incompatible_response',
    'PudgyPad returned an incomplete reply. Refresh the current state before continuing.',
  );
}
export function unpack(value: unknown): Data {
  const response = envelope(value);
  if (!response.ok) throw new ApiError(response.error.code, response.error.message);
  return response.result;
}
export function browserStorage(): Store | null {
  try {
    return globalThis.localStorage;
  } catch {
    return null;
  }
}
export function browserSessionStorage(): Store | null {
  try {
    return globalThis.sessionStorage;
  } catch {
    return null;
  }
}
export const CSRF_KEY = 'button-buddy.browser.csrf.v1';

/** One key per request avoids lost IDs when another tab writes at the same time.
 * Only request identity is saved; never tokens, parameters, hardware or names. */
export class BrowserClient {
  private state: ClientState = {
    connection: 'connecting',
    pending: [],
    storageProblem: false,
    recoveryProblem: true,
  };
  private listeners = new Set<() => void>();
  private active = false;
  private csrf: string | null = null;
  constructor(
    private readonly transport: typeof fetch = globalThis.fetch.bind(globalThis),
    private readonly store: Store | null = browserStorage(),
    private readonly newId: () => string = () => crypto.randomUUID(),
    private readonly pause: () => Promise<void> = () =>
      new Promise((resolve) => setTimeout(resolve, 1000)),
    private readonly sessionStore: Store | null = browserSessionStorage(),
  ) {
    try {
      this.csrf = this.sessionStore?.getItem(CSRF_KEY) || null;
    } catch {
      /* The launcher can establish a new session. */
    }
    this.reloadPending();
  }
  getSnapshot = (): ClientState => this.state;
  subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };
  private update(patch: Partial<ClientState>): void {
    this.state = { ...this.state, ...patch };
    this.listeners.forEach((fn) => fn());
  }
  private change(id: string, patch: Partial<Pending>): void {
    this.update({
      pending: this.state.pending.map((item) => (item.id === id ? { ...item, ...patch } : item)),
    });
  }
  reloadPending = (): void => {
    if (!this.store) return;
    try {
      const pending: Pending[] = [],
        keys = Array.from({ length: this.store.length }, (_, index) => this.store!.key(index));
      let bad = false;
      for (const key of keys) {
        if (!key?.startsWith(OPERATION_PREFIX)) continue;
        try {
          const saved: unknown = JSON.parse(this.store.getItem(key) || 'null');
          if (
            !object(saved) ||
            !uuid(saved.id) ||
            key !== OPERATION_PREFIX + saved.id ||
            typeof saved.action !== 'string' ||
            typeof saved.label !== 'string' ||
            typeof saved.started !== 'number' ||
            !Number.isFinite(saved.started)
          ) {
            bad = true;
            continue;
          }
          const live = this.state.pending.find((item) => item.id === saved.id);
          pending.push({
            id: saved.id,
            action: saved.action,
            label: saved.label,
            started: saved.started,
            state: live?.state || 'checking',
            message: live?.message,
          });
        } catch {
          bad = true;
        }
      }
      this.update({ pending: pending.sort((a, b) => a.started - b.started), storageProblem: bad });
    } catch {
      this.update({ storageProblem: true });
    }
  };
  private remember(operation: Pending): void {
    if (!this.store)
      throw new ApiError(
        'storage_unavailable',
        'Allow local site storage in this browser before making changes. PudgyPad needs to remember requests across a reconnect.',
      );
    const raw = JSON.stringify({
      id: operation.id,
      action: operation.action,
      label: operation.label,
      started: operation.started,
    });
    try {
      if (this.store.getItem(OPERATION_PREFIX + operation.id) !== null)
        throw new Error('duplicate request ID');
      this.store.setItem(OPERATION_PREFIX + operation.id, raw);
      if (this.store.getItem(OPERATION_PREFIX + operation.id) !== raw)
        throw new Error('not persisted');
    } catch {
      throw new ApiError(
        'storage_unavailable',
        'This browser could not save the request ID. Free local site storage, then try again. No change was sent.',
      );
    }
    this.update({ pending: [...this.state.pending, operation] });
  }
  private forget(id: string): void {
    try {
      this.store?.removeItem(OPERATION_PREFIX + id);
    } catch {
      this.change(id, {
        state: 'outcome_unknown',
        message:
          'The result is known, but this browser could not clear its saved request. Allow site storage and check again.',
      });
      return;
    }
    this.update({ pending: this.state.pending.filter((item) => item.id !== id) });
  }
  private async acknowledgeStored(id: string): Promise<void> {
    const receipt = await this.read('operation_ack', { id, confirm: true });
    if (receipt.operation_id !== id || receipt.acknowledged !== true) {
      throw new ApiError(
        'invalid_receipt',
        'The app could not acknowledge this request. Check its status again.',
      );
    }
    this.forget(id);
  }
  /** Bookkeeping only, after deliberate review. It never starts/replays work. */
  async acknowledge(id: string): Promise<void> {
    const item = this.state.pending.find((item) => item.id === id);
    if (item && ['outcome_unknown', 'not_found'].includes(item.state))
      await this.acknowledgeStored(id);
  }
  /** The service is authoritative across browser profiles and port changes. */
  async discoverOperations(): Promise<void> {
    this.update({ recoveryProblem: true });
    let cursor: string | null = null;
    const visited = new Set<string>();
    do {
      const value: Data = await this.read('operation_list', {
        limit: 100,
        ...(cursor ? { cursor } : {}),
      });
      if (
        !Array.isArray(value.operations) ||
        value.operations.length > 200 ||
        (value.next_cursor !== null &&
          (typeof value.next_cursor !== 'string' ||
            !value.next_cursor ||
            value.next_cursor.length > 200))
      ) {
        throw new ApiError(
          'invalid_receipt',
          'The local request history could not be read. Reopen PudgyPad before making changes.',
        );
      }
      this.reloadPending();
      for (const raw of value.operations) {
        if (
          !object(raw) ||
          !uuid(raw.operation_id) ||
          typeof raw.action !== 'string' ||
          typeof raw.created_at !== 'number' ||
          !Number.isFinite(raw.created_at) ||
          !['queued', 'running', 'completed', 'outcome_unknown', 'not_found'].includes(
            String(raw.state),
          )
        ) {
          throw new ApiError(
            'invalid_receipt',
            'The local request history returned an incomplete entry. Check again before making changes.',
          );
        }
        if (this.state.pending.some((item) => item.id === raw.operation_id)) continue;
        const labels: Record<string, string> = {
          profile_save: 'Save controller label',
          setup_apply: 'Apply TV & Steam setup',
          console_apply: 'Review console setup in Settings',
          plex_apply: 'Review Plex HTPC in Settings',
          wake_apply: 'Apply USB wake settings',
          settings_save: 'Save preferences',
          bluetooth_power_on: 'Turn on Bluetooth',
          bluetooth_scan: 'Look for Bluetooth controllers',
          bluetooth_connect: 'Connect Bluetooth controller',
          bluetooth_wake: 'Change Bluetooth controller wake',
          suspend: 'Test sleep and wake',
          dependencies_install: 'Install missing tools',
          verification_record: 'Save test observations',
          startup: 'Update login recovery',
          listener: 'Update resume helper',
          receiver: 'Update controller shortcut',
        };
        this.remember({
          id: raw.operation_id,
          action: raw.action,
          label: labels[raw.action] || 'Previous setup action',
          started: raw.created_at * 1000,
          state: raw.state === 'completed' ? 'checking' : (raw.state as Pending['state']),
        });
      }
      cursor = value.next_cursor as string | null;
      if (cursor && visited.has(cursor))
        throw new ApiError(
          'invalid_receipt',
          'The local request history repeated a page. Check it again before making changes.',
        );
      if (cursor) visited.add(cursor);
    } while (cursor);
    this.update({ recoveryProblem: false });
  }
  private async http(path: string, body: Data): Promise<{ status: number; value: unknown }> {
    const controller = new AbortController(),
      timer = setTimeout(() => controller.abort(), 20000);
    try {
      const response = await this.transport(path, {
        method: 'POST',
        credentials: 'same-origin',
        cache: 'no-store',
        redirect: 'error',
        headers: {
          'Content-Type': 'application/json',
          'X-Button-Buddy-Client': '1',
          ...(path === '/api/request' && this.csrf ? { 'X-Button-Buddy-CSRF': this.csrf } : {}),
        },
        body: JSON.stringify(body),
        signal: controller.signal,
      });
      if (response.status === 401) {
        this.csrf = null;
        try {
          this.sessionStore?.removeItem(CSRF_KEY);
        } catch {
          /* Never reuse the in-memory proof after rejection. */
        }
        this.update({ connection: 'expired' });
        throw new ApiError(
          'session_expired',
          'This local session has ended. Reopen PudgyPad from your desktop launcher to continue.',
        );
      }
      const value: unknown = await response.json();
      this.update({ connection: 'ready' });
      return { status: response.status, value };
    } catch (error) {
      if (error instanceof ApiError) throw error;
      this.update({ connection: 'offline' });
      throw new ApiError(
        'connection_lost',
        'The local app is not responding. Reopen it from your launcher, then check the request status here. Changes are never repeated automatically.',
      );
    } finally {
      clearTimeout(timer);
    }
  }
  async session(token: string | null): Promise<void> {
    if (token) {
      const response = await this.http('/api/session', { token });
      if (
        response.status !== 200 ||
        !object(response.value) ||
        response.value.ok !== true ||
        typeof response.value.csrf_token !== 'string' ||
        response.value.csrf_token.length < 32
      ) {
        throw new ApiError(
          'session_failed',
          'Could not open this local session. Launch PudgyPad again.',
        );
      }
      this.csrf = response.value.csrf_token;
      try {
        this.sessionStore?.setItem(CSRF_KEY, this.csrf);
      } catch {
        /* In-memory proof is sufficient until this tab closes. */
      }
    }
    await this.read('status');
  }
  async read<T = Data>(action: string, parameters: Data = {}): Promise<T> {
    const response = await this.http('/api/request', { api_version: 1, action, parameters });
    return unpack(response.value) as T;
  }
  async receipt(id: string): Promise<Data | null> {
    const value = await this.read('operation_status', { id });
    if (
      value.operation_id !== id ||
      !['queued', 'running', 'completed', 'outcome_unknown', 'not_found'].includes(
        String(value.state),
      )
    ) {
      throw new ApiError(
        'invalid_receipt',
        'The saved request could not be matched to its result. Check its status again before making another change.',
      );
    }
    if (value.state === 'completed') {
      const result = envelope(value.result);
      await this.acknowledgeStored(id);
      return unpack(result);
    }
    this.change(id, { state: value.state as Pending['state'] });
    return null;
  }
  async reconcile(): Promise<{ id: string; result?: Data; error?: string }[]> {
    this.reloadPending();
    await this.discoverOperations();
    const outcomes = [];
    for (const item of [...this.state.pending]) {
      try {
        const result = await this.receipt(item.id);
        outcomes.push({ id: item.id, ...(result ? { result } : {}) });
      } catch (error) {
        outcomes.push({
          id: item.id,
          error: error instanceof Error ? error.message : 'Could not check this request.',
        });
      }
    }
    return outcomes;
  }
  async mutate<T = Data>(
    action: string,
    parameters: Data = {},
    label = 'Update setup',
  ): Promise<T> {
    this.reloadPending();
    if (
      this.active ||
      this.state.pending.length ||
      this.state.storageProblem ||
      this.state.recoveryProblem
    )
      throw new ApiError(
        'operation_pending',
        'Check the previous request and review its outcome before making another change.',
      );
    if (this.state.connection !== 'ready')
      throw new ApiError(
        'connection_required',
        'Reconnect to the local app before making changes.',
      );
    const id = this.newId();
    if (!uuid(id))
      throw new ApiError(
        'invalid_id',
        'This browser could not create a safe request ID. Use a current browser.',
      );
    this.remember({ id, action, label, started: Date.now(), state: 'queued' });
    this.active = true;
    try {
      const response = await this.http('/api/request', {
        api_version: 1,
        action,
        parameters: { ...parameters, operation_id: id },
      });
      const reply = envelope(response.value);
      // A generic HTTP/API error is not a durable receipt. Keep the ID until
      // operation_status confirms completion or the user reviews an unknown.
      if (!reply.ok) return unpack(reply) as T;
      if (
        response.status !== 202 ||
        reply.result.operation_id !== id ||
        !['queued', 'running', 'completed', 'outcome_unknown', 'not_found'].includes(
          String(reply.result.state),
        )
      ) {
        throw new ApiError(
          'invalid_receipt',
          'The app did not confirm this request. Check its status before making another change.',
        );
      }
      for (let polls = 0; polls < 600; polls++) {
        const result = await this.receipt(id);
        if (result) return result as T;
        const pending = this.state.pending.find((item) => item.id === id);
        if (!pending || ['outcome_unknown', 'not_found'].includes(pending.state)) {
          throw new ApiError(
            'outcome_unknown',
            'This request has no confirmed outcome. Review the current setup before deliberately making another change.',
          );
        }
        await this.pause();
      }
      throw new ApiError(
        'operation_waiting',
        'This action is taking longer than expected. Check its status below; it will not be sent again.',
      );
    } finally {
      this.active = false;
    }
  }
}

/** Remove the launch secret before any asynchronous work or UI is rendered. */
export function takeLaunchToken(
  location: Pick<Location, 'hash' | 'pathname' | 'search'>,
  history: Pick<History, 'replaceState'>,
): string | null {
  const token = new URLSearchParams(location.hash.replace(/^#/, '')).get('token');
  if (location.hash) history.replaceState(null, '', location.pathname + location.search);
  return token;
}
