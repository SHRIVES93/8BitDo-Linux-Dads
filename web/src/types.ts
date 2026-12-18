export type Data = Record<string, unknown>;
export type Target =
  | { kind: 'usb'; port: string; id: string }
  | { kind: 'bluetooth'; adapter: string; address: string };
export type Envelope =
  | { api_version: 1; ok: true; result: Data }
  | { api_version: 1; ok: false; error: { code: string; message: string } };
export interface Model {
  id: string;
  name: string;
  family: string;
  image: string | null;
  connections: string[];
  connection_note: string;
  aliases: string[];
  colorways: { id: string; name: string; image: string | null }[];
  verified: boolean;
  evidence: string;
  product_url: string;
}
export interface Catalog {
  controllers: Model[];
  unknown: Model;
  colors: Record<string, string>;
}
export type ConnectionType = 'auto' | 'receiver' | 'adapter' | 'adapter2' | 'bluetooth' | 'wired';
export type ButtonPair = 'off' | 'start-select' | 'select-b' | 'select-a';
export interface ControllerShortcuts {
  steam: ButtonPair;
  refresh: ButtonPair;
  sleep: 'off' | 'start-select-b';
}
export interface Profile {
  id: string;
  model_id: string;
  colorway?: string | null;
  nickname: string;
  color: string;
  preferred_player: number | null;
  binding: Target | null;
  connection_type?: ConnectionType;
  wake_launch?: boolean;
  shortcuts?: ControllerShortcuts;
  steam_player: number | null;
  steam_confirmed_at: string | null;
}
export interface Profiles {
  profiles: Profile[];
  revision: string;
}
export interface Device {
  target: Target;
  name?: string;
  label?: string;
  product?: string;
  kind?: string;
  port?: string;
  id?: string;
  address?: string;
  adapter?: string;
  connected?: boolean;
  paired?: boolean;
  trusted?: boolean;
  wake_allowed?: boolean | null;
  wake_target?: Extract<Target, { kind: 'usb' }> | null;
  gamepad?: boolean;
  wakeup?: string;
  wake_policy?: Data;
  [key: string]: unknown;
}
export interface SharedHub {
  key: string;
  hub: string;
  state: 'enabled' | 'disabled';
  original: 'enabled' | 'disabled';
  managed: boolean;
  ports: string[];
}
export interface Devices {
  shared_hubs?: SharedHub[];
  usb: Device[];
  bluetooth: Device[];
  problems: string[];
}
export interface Plan {
  review: string;
  summary: string;
  target?: Target;
  ready?: boolean;
  pro3_layout_saved?: boolean;
  checks?: string[];
  actions?: string[];
  blockers?: string[];
  plan?: unknown;
  features?: string[];
  can_install?: boolean;
}
export interface SettingField {
  key: string;
  label: string;
  group: string;
  type: 'boolean' | 'integer' | 'select' | 'text';
  options?: { value: string; label: string }[];
  minimum?: number;
  maximum?: number;
}
export interface Settings {
  settings: Record<string, string>;
  settings_revision: string;
  fields: SettingField[];
  hdmi_warning: string;
}
export type Answer = 'yes' | 'no' | 'skip';
export type Check = 'input' | 'trigger' | 'wake' | 'picture' | 'audio';
export interface Observation {
  check: Check;
  answer: Answer;
  date: string;
  stale?: boolean;
  id: string;
}
export interface Verification {
  checks: Check[];
  history: Observation[];
  latest: Partial<Record<Check, Observation>>;
}
export interface Bluetooth {
  adapters: {
    adapter: string;
    address: string;
    name: string;
    powered: boolean;
    is_default: boolean;
    usb_port?: string;
    usb_id?: string;
  }[];
  devices: Device[];
}
export const CHECKS: Record<Check, string> = {
  input: 'Controller input',
  trigger: 'Controller shortcut',
  wake: 'Wake from sleep',
  picture: 'TV picture',
  audio: 'TV audio',
};
export const EMPTY_ANSWERS: Record<Check, Answer> = {
  input: 'skip',
  trigger: 'skip',
  wake: 'skip',
  picture: 'skip',
  audio: 'skip',
};
export const object = (value: unknown): value is Data =>
  typeof value === 'object' && value !== null && !Array.isArray(value);
export const text = (value: unknown, fallback = ''): string =>
  typeof value === 'string' ? value : fallback;
export const targetKey = (target: Target | null): string =>
  !target
    ? ''
    : target.kind === 'usb'
      ? `usb:${target.port}:${target.id}`
      : `bluetooth:${target.adapter}:${target.address}`;
export const targetLabel = (target: Target): string =>
  target.kind === 'usb'
    ? `USB ${target.port} · ${target.id}`
    : `Bluetooth · ${target.adapter} · ${target.address}`;
export const deviceName = (device: Device): string =>
  device.name ||
  device.label ||
  device.product ||
  (device.target.kind === 'usb' ? 'USB connection' : 'Bluetooth controller');
export function dateLabel(value: string | null | undefined): string {
  if (!value) return 'Not checked yet';
  const date = new Date(value);
  return Number.isNaN(date.valueOf())
    ? 'Date unavailable'
    : date.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });
}
