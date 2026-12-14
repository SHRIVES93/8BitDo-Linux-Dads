/** The installed application is the authority for settings and device state. */
export const API_VERSION = 1;

export type Parameters = Record<string, unknown>;
export type Envelope =
  | { api_version: number; ok: true; result: Record<string, unknown> }
  | { api_version: number; ok: false; error: { code: string; message: string } };

export interface Status {
  version: string;
  revision: string;
  settings: Record<string, string>;
  diagnostics: {
    distribution: string;
    desktop: string;
    session: string;
    usb: { id: string; port?: string; gamepad: boolean; xpad: boolean; wake: string }[] | null;
    guidance: string[];
  };
  services: {
    listener: { enabled: boolean; active: boolean; state?: string };
    receiver: { enabled: boolean; active: boolean; state?: string };
  };
  receiver: { id: string | null; port?: string | null; trigger: "xbox" | "connect" | "legacy" | null };
  startup: { enabled: boolean; saved: boolean; error: string | null };
  capabilities: { refresh_display: boolean; open_desktop: boolean; receiver: boolean; settings?: boolean; listener?: boolean; startup?: boolean };
  health?: { settings: { state: "available" | "unavailable"; reason: string | null } };
  warnings: string[];
}

export class CompanionError extends Error {
  constructor(public readonly code: string, message: string) {
    super(message);
    this.name = "CompanionError";
  }
}

const object = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null && !Array.isArray(value);
const strings = (value: unknown): value is string[] =>
  Array.isArray(value) && value.every((item) => typeof item === "string");
const incompatible = () => new CompanionError(
  "incompatible_response",
  "Button Buddy returned an incompatible response. Update the application and Decky plugin together.",
);

export function unpack(response: unknown): Record<string, unknown> {
  if (!object(response) || response.api_version !== API_VERSION) {
    throw incompatible();
  }
  if (response.ok === false && object(response.error)
      && typeof response.error.code === "string" && typeof response.error.message === "string") {
    throw new CompanionError(response.error.code, response.error.message);
  }
  if (response.ok !== true || !object(response.result)) throw incompatible();
  return response.result;
}

export function parseStatus(value: Record<string, unknown>): Status {
  const { settings, diagnostics, services, receiver, startup, capabilities } = value;
  const unavailable = object(value.health) && object(value.health.settings)
    && value.health.settings.state === "unavailable" && value.health.settings.reason === "settings_unreadable"
    && object(capabilities) && capabilities.settings === false;
  const validSettings = object(settings) && (unavailable
    ? Object.keys(settings).length === 0 && value.revision === ""
    : ["0", "1"].includes(String(settings.OPEN_STEAM_BIG_PICTURE))
      && ["0", "1"].includes(String(settings.START_STEAM))
      && typeof settings.RESUME_DELAY === "string" && /^(?:[0-9]|[1-5][0-9]|60)$/.test(settings.RESUME_DELAY));
  if (typeof value.version !== "string" || typeof value.revision !== "string"
      || !object(settings) || !Object.values(settings).every((item) => typeof item === "string")
      || !validSettings
      || !object(diagnostics) || !strings(diagnostics.guidance)
      || ![diagnostics.distribution, diagnostics.desktop, diagnostics.session].every((item) => typeof item === "string")
      || !object(services) || !object(receiver) || !object(startup) || !object(capabilities)
      || !strings(value.warnings)) throw incompatible();
  for (const name of ["listener", "receiver"]) {
    const service = services[name];
    if (!object(service) || typeof service.active !== "boolean" || typeof service.enabled !== "boolean") {
      throw incompatible();
    }
  }
  if (diagnostics.usb !== null && (!Array.isArray(diagnostics.usb) || !diagnostics.usb.every((pad) =>
    object(pad) && typeof pad.id === "string" && typeof pad.gamepad === "boolean"
      && typeof pad.xpad === "boolean" && typeof pad.wake === "string"))) throw incompatible();
  if ((receiver.id !== null && (typeof receiver.id !== "string" || !/^2dc8:[a-f0-9]{4}$/.test(receiver.id)))
      || (receiver.port != null && (typeof receiver.port !== "string" || !/^[0-9]+-[0-9]+(?:\.[0-9]+)*$/.test(receiver.port)))
      || ![null, "xbox", "connect", "legacy"].includes(receiver.trigger as string | null)
      || typeof startup.enabled !== "boolean" || typeof startup.saved !== "boolean"
      || (startup.error !== null && typeof startup.error !== "string")
      || !["refresh_display", "open_desktop", "receiver"].every((key) => typeof capabilities[key] === "boolean")) {
    throw incompatible();
  }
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
