import { CompanionError, type Parameters, type Status, parseOperationReceipt, parseStatus, unpack } from "./protocol.js";

export type Transport = (action: string, parameters: Parameters) => Promise<unknown>;
export interface State {
  status: Status | null;
  busy: boolean;
  error: string | null;
  message: string | null;
}

function messageFor(error: unknown): string {
  return error instanceof CompanionError ? error.message
    : "Could not reach Button Buddy. Check the desktop installation, then refresh status.";
}

export type OperationStore = Pick<Storage, "getItem" | "setItem" | "removeItem" | "length" | "key">;
const LEGACY_OPERATION_KEY = "button-buddy.pending-operation.v1";
const OPERATION_PREFIX = "button-buddy.pending-operation.v2:";
const validOperationId = (id: string) => id.length === 36 && /^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/.test(id);
function browserStore(): OperationStore | null {
  try { return typeof localStorage === "undefined" ? null : localStorage; } catch { return null; }
}

/** One in-flight request per panel. A failed write is never retried. */
export class CompanionClient {
  state: State = { status: null, busy: false, error: null, message: null };
  private readonly listeners = new Set<(state: State) => void>();

  private readonly pendingOperations = new Set<string>();
  private invalidStoredOperation = false;
  constructor(private readonly transport: Transport, private readonly operationStore = browserStore()) {
    this.readPendingOperations();
  }

  private readPendingOperations(): void {
    const store = this.operationStore;
    if (!store) return;
    try {
      const keys = Array.from({ length: store.length }, (_, index) => store.key(index));
      for (const key of keys) {
        if (!key || (key !== LEGACY_OPERATION_KEY && !key.startsWith(OPERATION_PREFIX))) continue;
        const id = store.getItem(key);
        if (id === null) continue;
        if (validOperationId(id) && (key === LEGACY_OPERATION_KEY || key === OPERATION_PREFIX + id)) {
          this.pendingOperations.add(id);
          if (key === LEGACY_OPERATION_KEY) {
            try { store.setItem(OPERATION_PREFIX + id, id); } catch { /* Retain the legacy pointer until recovery. */ }
          }
        } else {
          this.invalidStoredOperation = true;
          if (store.getItem(key) === id) store.removeItem(key);
        }
      }
    } catch { /* A live panel retains its IDs when browser storage is unavailable. */ }
  }

  private rememberOperation(id: string): void {
    this.pendingOperations.add(id);
    try {
      this.operationStore?.setItem(OPERATION_PREFIX + id, id);
    } catch { /* The live panel still retains its operation ID. */ }
  }

  private forgetOperation(id: string): void {
    this.pendingOperations.delete(id);
    try {
      for (const key of [OPERATION_PREFIX + id, LEGACY_OPERATION_KEY]) {
        if (this.operationStore?.getItem(key) === id) this.operationStore.removeItem(key);
      }
    } catch { /* A retained receipt can be queried again safely after reopening. */ }
  }

  private async recoverOperations(status: Status): Promise<void> {
    this.readPendingOperations();
    const errors: string[] = [], messages: string[] = [];
    if (this.invalidStoredOperation) {
      errors.push("A saved request ID was unreadable. Review the current setup, then refresh before deliberately starting another action. It was not repeated.");
      this.invalidStoredOperation = false;
    }
    if (!this.pendingOperations.size) {
      if (errors.length) this.update({ error: errors.join("\n") });
      return;
    }
    if (!status.capabilities.operations) {
      this.update({ error: "Update Button Buddy to check the previous request before starting another action." });
      return;
    }
    for (const id of [...this.pendingOperations]) {
      try {
        const receipt = parseOperationReceipt(unpack(await this.transport("operation_status", { id })), id);
        if (receipt.state === "running") {
          errors.push("A previous operation is still running. Refresh status to check again.");
          continue;
        }
        this.forgetOperation(id);
        if (receipt.state === "completed") {
          if (receipt.result.ok) {
            messages.push(typeof receipt.result.result.message === "string" ? receipt.result.result.message
              : "A previous operation finished. Review the current setup and physical result before continuing.");
          } else {
            errors.push(receipt.result.error.message);
          }
        } else {
          errors.push("A previous operation has no confirmed outcome. Review the current setup, then refresh before deliberately starting another action. It was not repeated.");
        }
      } catch (error) {
        // Keep this ID until its own valid receipt is available. A malformed
        // reply or a different operation's response cannot settle it.
        errors.push(messageFor(error));
      }
    }
    this.update({ message: messages.length ? [...new Set(messages)].join("\n") : null,
      error: errors.length ? [...new Set(errors)].join("\n") : null });
  }

  subscribe(listener: (state: State) => void): () => void {
    this.listeners.add(listener);
    listener(this.state);
    return () => { this.listeners.delete(listener); };
  }

  private update(patch: Partial<State>): void {
    this.state = { ...this.state, ...patch };
    this.listeners.forEach((listener) => listener(this.state));
  }

  private async read(): Promise<Status> {
    return parseStatus(unpack(await this.transport("status", {})));
  }

  async refresh(): Promise<void> {
    if (this.state.busy) return;
    this.update({ busy: true, error: null, message: null });
    try {
      const status = await this.read();
      this.update({ status });
      await this.recoverOperations(status);
    } catch (error) {
      this.update({ error: messageFor(error) });
    } finally {
      this.update({ busy: false });
    }
  }

  async run(action: string, parameters: Parameters = {}): Promise<void> {
    if (this.state.busy || this.state.error || !this.state.status) return;
    this.update({ busy: true, error: null, message: null });
    let completed = false;
    let operationId: string | null = null;
    try {
      if (this.state.status.capabilities.operations && typeof globalThis.crypto?.randomUUID === "function") {
        operationId = globalThis.crypto.randomUUID();
        this.rememberOperation(operationId);
        parameters = { ...parameters, operation_id: operationId };
      }
      const result = unpack(await this.transport(action, parameters));
      completed = true;
      this.update({
        status: await this.read(),
        message: typeof result.message === "string" ? result.message : "Updated.",
      });
      if (operationId) this.forgetOperation(operationId);
    } catch (error) {
      // On conflicts or partial failures, show the latest available state without
      // replaying the action. Keep controls disabled until an explicit refresh.
      if (!completed) {
        try { this.update({ status: await this.read() }); } catch { /* Keep last known state. */ }
      }
      this.update({ error: completed
        ? "The action completed, but status could not be refreshed. Refresh status before making another change."
        : messageFor(error) });
    } finally {
      this.update({ busy: false });
    }
  }

  async setting(key: "OPEN_STEAM_BIG_PICTURE" | "START_STEAM" | "RESUME_DELAY", value: string): Promise<void> {
    if (!this.state.status || this.state.status.capabilities.settings === false) return;
    await this.run("settings", { changes: { [key]: value }, revision: this.state.status.revision });
  }

  get canStopListener(): boolean {
    const listener = this.state.status?.services.listener;
    return !!listener && (listener.active || (listener.enabled && listener.enablement_known !== false));
  }

  async stopListener(): Promise<void> {
    if (this.canStopListener) await this.run("listener", { enabled: false });
  }
}
