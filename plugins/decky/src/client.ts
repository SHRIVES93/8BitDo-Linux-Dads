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

/** One in-flight request per panel. A failed write is never retried. */
export class CompanionClient {
  state: State = { status: null, busy: false, error: null, message: null };
  private readonly listeners = new Set<(state: State) => void>();

  constructor(private readonly transport: Transport) {}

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
      this.update({ status: await this.read() });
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
    try {
      const result = unpack(await this.transport(action, parameters));
      completed = true;
      this.update({
        status: await this.read(),
        message: typeof result.message === "string" ? result.message : "Updated.",
      });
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
