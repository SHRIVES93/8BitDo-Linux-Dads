import { type Status, validStatus } from "./status.generated.js";
export type { Status } from "./status.generated.js";
/** The installed application is the authority for settings and device state. */
export const API_VERSION = 1;

export type Parameters = Record<string, unknown>;
export type Envelope =
  | { api_version: number; ok: true; result: Record<string, unknown> }
  | { api_version: number; ok: false; error: { code: string; message: string } };


export class CompanionError extends Error {
  constructor(public readonly code: string, message: string) {
    super(message);
    this.name = "CompanionError";
  }
}

const object = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null && !Array.isArray(value);
const incompatible = () => new CompanionError(
  "incompatible_response",
  "Button Buddy returned an incompatible response. Update the application and Decky plugin together.",
);

function parseEnvelope(response: unknown): Envelope {
  if (!object(response) || response.api_version !== API_VERSION) {
    throw incompatible();
  }
  if (response.ok === false && object(response.error)
      && typeof response.error.code === "string" && typeof response.error.message === "string") {
    return response as Envelope;
  }
  if (response.ok !== true || !object(response.result)) throw incompatible();
  return response as Envelope;
}

export function unpack(response: unknown): Record<string, unknown> {
  const envelope = parseEnvelope(response);
  if (!envelope.ok) throw new CompanionError(envelope.error.code, envelope.error.message);
  return envelope.result;
}

export type OperationReceipt =
  | { operation_id: string; state: "running" | "outcome_unknown" | "not_found" }
  | { operation_id: string; state: "completed"; result: Envelope };

export function parseOperationReceipt(value: Record<string, unknown>, expectedId: string): OperationReceipt {
  if (value.operation_id !== expectedId || typeof value.state !== "string"
      || !["running", "completed", "outcome_unknown", "not_found"].includes(value.state)) {
    throw incompatible();
  }
  if (value.state !== "not_found" && (![value.created_at, value.updated_at].every(
    timestamp => typeof timestamp === "number" && Number.isSafeInteger(timestamp) && timestamp >= 0))) {
    throw incompatible();
  }
  if (value.state === "completed") {
    return { operation_id: expectedId, state: "completed", result: parseEnvelope(value.result) };
  }
  return value as OperationReceipt;
}

export function parseStatus(value: Record<string, unknown>): Status {
  const { settings, capabilities } = value;
  const unavailable = object(value.health) && object(value.health.settings)
    && value.health.settings.state === "unavailable" && value.health.settings.reason === "settings_unreadable"
    && object(capabilities) && capabilities.settings === false;
  const validSettings = object(settings) && (unavailable
    ? Object.keys(settings).length === 0 && value.revision === ""
    : ["0", "1"].includes(String(settings.OPEN_STEAM_BIG_PICTURE))
      && ["0", "1"].includes(String(settings.START_STEAM))
      && typeof settings.RESUME_DELAY === "string" && /^(?:[0-9]|[1-5][0-9]|60)$/.test(settings.RESUME_DELAY));
  if (!validStatus(value) || !validSettings) throw incompatible();
  return value as unknown as Status;
}

export function receiverKey(id: string | null, port?: string | null): string {
  return id ? id + (port ? "|" + port : "") : "";
}

export function receiverOptions(status: Status): { data: string; label: string }[] {
  const pads = (status.diagnostics.usb ?? []).filter((pad) => /^2dc8:[a-f0-9]{4}$/.test(pad.id));
  const options = new Map<string, { data: string; label: string }>();
  for (const pad of pads) {
    const data = receiverKey(pad.id, pad.port);
    options.set(data, { data, label: `${pad.id}${pad.port ? " · USB " + pad.port : ""}${pad.gamepad ? " · connected" : " · no controller input"}` });
  }
  const saved = receiverKey(status.receiver.id, status.receiver.port);
  if (saved && !options.has(saved)) {
    options.set(saved, { data: saved, label: `${status.receiver.id}${status.receiver.port ? " · USB " + status.receiver.port : " · older unscoped setup"} · no controller input` });
  }
  return [...options.values()];
}
