import { CompanionError, type Parameters, type Status, parseStatus, unpack } from "./protocol.js";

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

export type OperationStore = Pick<Storage, "getItem" | "setItem" | "removeItem">;
const OPERATION_KEY = "button-buddy.pending-operation.v1";
function browserStore(): OperationStore | null {
  try { return typeof localStorage === "undefined" ? null : localStorage; } catch { return null; }
}

/** One in-flight request per panel. A failed write is never retried. */
export class CompanionClient {
  state: State = { status: null, busy: false, error: null, message: null };
  private readonly listeners = new Set<(state: State) => void>();

  private pendingOperation: string | null = null;
  constructor(private readonly transport: Transport, private readonly operationStore = browserStore()) {
    try { this.pendingOperation = operationStore?.getItem(OPERATION_KEY) ?? null; } catch { /* Storage is optional. */ }
  }

  private rememberOperation(id: string | null): void {
    this.pendingOperation = id;
    try {
      if (id) this.operationStore?.setItem(OPERATION_KEY, id);
      else this.operationStore?.removeItem(OPERATION_KEY);
    } catch { /* The live panel still retains its operation ID. */ }
  }

  private async recoverOperation(status: Status): Promise<void> {
    if (!this.pendingOperation) return;
    if (!status.capabilities.operations) {
      this.update({ error: "Update Button Buddy to check the previous request before starting another action." });
      return;
    }
    const receipt = unpack(await this.transport("operation_status", { id: this.pendingOperation }));
    if (receipt.state === "running") {
      this.update({ error: "The previous operation is still running. Refresh status to check again." });
      return;
    }
    this.rememberOperation(null);
    if (receipt.state === "completed") {
      const result = unpack(receipt.result);
      this.update({ message: typeof result.message === "string" ? result.message
        : "The previous operation finished. Review the current setup and physical result before continuing." });
    } else {
      this.update({ error: "The previous operation has no confirmed outcome. Review the current setup, then refresh before deliberately starting another action. It was not repeated." });
    }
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
      await this.recoverOperation(status);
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
    if (this.state.status.capabilities.operations && typeof globalThis.crypto?.randomUUID === "function") {
      const id = globalThis.crypto.randomUUID();
      this.rememberOperation(id);
      parameters = { ...parameters, operation_id: id };
    }
    try {
      const result = unpack(await this.transport(action, parameters));
      completed = true;
      this.update({
        status: await this.read(),
        message: typeof result.message === "string" ? result.message : "Updated.",
      });
      this.rememberOperation(null);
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
}
