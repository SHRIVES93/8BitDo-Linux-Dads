import type { Page } from '@playwright/test';
import type { Data, Profile } from '../src/types.js';

export const TOKEN = 'fixture-launch-token-kept-out-of-storage-123456';
export const PROOF = 'fixture-csrf-proof-scoped-to-this-origin-123456';
export const target = { kind: 'usb', port: '1-2', id: '2dc8:3106' };
export const pro3Target = { ...target, id: '2dc8:310b' };
export const sharedHubKey = '0000:00:14.0-0x8086-0xa36d';
export const pro3Reviews = { xinput: '1'.repeat(64), switch: '2'.repeat(64), off: '3'.repeat(64) };
export const wakeResearch = {
  prompt:
    'Ask for my exact motherboard, network adapter and BIOS.\n\nSeparate packet arrival, sleep wake and shutdown power-on.',
  report: {
    schema: 1,
    kind: 'system',
    version: 'test-build',
    hardware: { motherboard: { model: 'unknown' }, network: { model: 'unknown' } },
    changes: { bios_changes: 'unknown', os_changes: 'unknown', extra_hardware: 'unknown' },
    results: {
      wol_sleep: { status: 'not_tested', basis: 'unknown', evidence: 'unknown' },
      wol_shutdown: { status: 'not_tested', basis: 'unknown', evidence: 'unknown' },
      usb_power_shutdown: { status: 'not_tested', basis: 'unknown', evidence: 'unknown' },
      usb_wake_sleep: { status: 'not_tested', basis: 'unknown', evidence: 'unknown' },
      cec_tv_power: { status: 'not_tested', basis: 'unknown', evidence: 'unknown' },
    },
  },
  documentation_url: 'https://github.com/SHRIVES93/pudgypad/blob/main/docs/wake-on-lan.md',
  contribution_url: 'https://github.com/SHRIVES93/pudgypad/blob/main/docs/hardware-notes.md',
};
export const model = {
  id: 'ultimate-3-mode',
  name: '8BitDo Ultimate 3-mode Controller for Xbox',
  family: 'Ultimate',
  image: '/assets/controllers/ultimate-3-mode.png',
  connections: ['2.4 GHz receiver', 'Bluetooth', 'USB cable'],
  aliases: ['ultimate 3'],
  colorways: [
    { id: 'black', name: 'Black', image: null },
    { id: 'jade', name: 'Jade', image: null },
    { id: 'rare-40th', name: 'Rare 40th Anniversary Edition', image: '/assets/controllers/ultimate-3-mode-rare.png' },
  ],
  verified: true,
  connection_note:
    'PC connection uses its 2.4 GHz receiver or USB. Select the exact detected connection.',
  evidence: 'Tested on CachyOS with the Rare 40th Anniversary Edition in XInput over 2.4 GHz.',
  product_url: 'https://www.8bitdo.com/',
};
export const defaultProfile: Profile = {
  id: 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
  model_id: model.id,
  colorway: 'rare-40th',
  nickname: 'Living room controller',
  color: 'mint',
  preferred_player: 1,
  binding: target as Profile['binding'],
  steam_player: null,
  steam_confirmed_at: null,
};
export const initialSettings = {
  RESUME_DELAY: '5',
  OPEN_STEAM_BIG_PICTURE: '1',
  STEAM_CLIENT: 'auto',
  START_STEAM: '1',
  WAKE_DISPLAY: '0',
  REFRESH_DISPLAY_DPMS: '1',
  REFRESH_DISPLAY_MODE: '0',
  KSCREEN_OUTPUT: 'HDMI-A-1',
  KSCREEN_TEMP_MODE: '1920x1080@60',
  KSCREEN_RETURN_MODE: '',
};
const revision = 'a'.repeat(64),
  review = 'b'.repeat(64);
const fields = [
  {
    key: 'RESUME_DELAY',
    label: 'Resume delay (seconds)',
    group: 'After resume',
    type: 'integer',
    minimum: 0,
    maximum: 60,
  },
  ...[
    ['OPEN_STEAM_BIG_PICTURE', 'Open Steam Big Picture'],
    ['START_STEAM', 'Start Steam if closed'],
  ].map(([key, label]) => ({ key, label, group: 'Steam', type: 'boolean' })),
  {
    key: 'STEAM_CLIENT',
    label: 'Steam installation',
    group: 'Steam',
    type: 'select',
    options: ['auto', 'native', 'flatpak'].map((value) => ({ value, label: value })),
  },
  ...[
    ['WAKE_DISPLAY', 'Request screen power on'],
    ['REFRESH_DISPLAY_DPMS', 'Refresh screen power for two seconds'],
    ['REFRESH_DISPLAY_MODE', 'Cycle display resolution (HDMI risk)'],
  ].map(([key, label]) => ({ key, label, group: 'Display', type: 'boolean' })),
  ...[
    ['KSCREEN_OUTPUT', 'Display output'],
    ['KSCREEN_TEMP_MODE', 'Temporary timing'],
    ['KSCREEN_RETURN_MODE', 'Expected current timing'],
  ].map(([key, label]) => ({ key, label, group: 'Display mode', type: 'text' })),
];
const success = (result: Data) => ({ api_version: 1, ok: true, result });

export interface FixtureOptions {
  empty?: boolean;
  nso?: boolean;
  pcBluetooth?: boolean;
  pro3?: boolean;
  evdev?: 'missing' | 'denied' | 'unavailable' | 'incomplete';
  expired?: boolean;
  disconnectOn?: string;
  conflict?: boolean;
  remoteUnknown?: boolean;
  secondDevice?: boolean;
  shortcutKey?: string;
  shortcutConflict?: boolean;
  steamRequestFails?: boolean;
  missingDevice?: boolean;
}
export async function mockApp(page: Page, options: FixtureOptions = {}) {
  const receiver = options.pro3 ? pro3Target : target;
  const state = {
    calls: [] as { action: string; parameters: Data }[],
    profiles: options.empty ? ([] as Profile[]) : [{ ...defaultProfile }],
    settings: { ...initialSettings },
    receipts: new Map<string, Data>(),
    operations: new Map<string, Data>(),
    observations: [] as Data[],
    latest: {} as Data,
    wake: false,
    firmware: { status: 'unavailable', version: null, source: null } as Data,
    receiverId: receiver.id,
    noWakeSwitch: false,
    viaHub: false,
    unplugged: !!options.missingDevice,
    hubWake: 'disabled',
    hubOriginal: null as string | null,
    temporaryWake: false,
    ready: false,
    listener: false,
    disconnected: false,
    paired: false,
    radioOn: true,
    gamepadDetected: true,
    controllerWake: false as boolean | null,
    radioWake: false,
    shortcut: !!options.shortcutKey,
    shortcutKey: options.shortcutKey || 'Ctrl+Alt+Shift+R',
    shortcutConflict: !!options.shortcutConflict,
    steamRequestFails: !!options.steamRequestFails,
    steamSettingsRequests: 0,
    plex: {
      accounts: [] as string[],
      running: false,
      installed: false,
      shortcut: 'available',
      art: 'available',
      layout: 'available',
    },
    consoleOptions: [
      { id: 'steam', state: 'available', detail: 'Native Steam', review: '1'.repeat(64) },
      { id: 'cursor', state: 'available', detail: 'KWin Hide Cursor', review: '2'.repeat(64) },
      { id: 'lock', state: 'available', detail: 'Skip automatic locking after sleep.', review: '3'.repeat(64) },
      { id: 'login', state: 'manual', detail: 'Plasma Login', review: '4'.repeat(64) },
    ],
    layout: 'off',
    testReview: 'c'.repeat(64),
    buttonTest: { ready: false, remaining: 0, home: false, refresh: false, suspend: false },
    testUnavailable: false,
    testInterrupted: false,
    evdev: options.evdev,
  };
  const usb = () => ({
    target: { ...receiver, port: state.viaHub ? '1-11.4' : receiver.port, id: state.receiverId },
    port: state.viaHub ? '1-11.4' : receiver.port,
    id: state.receiverId,
    name: options.pro3 ? '8BitDo Pro 3 Receiver' : state.receiverId === '2dc8:3107' ? 'IDLE' : '8BitDo Receiver',
    kind: ['2dc8:3107', '2dc8:3109'].includes(state.receiverId) ? 'receiver' : 'controller',
    drivers: ['xpad'],
    gamepads: ['2dc8:3107', '2dc8:3109'].includes(state.receiverId) ? [] : ['event-test'],
    parents: [
      ...(state.viaHub ? [{ kind: 'hub', port: '1-11', wakeup: 'enabled' }] : []),
      { kind: 'root', port: 'usb1', wakeup: state.hubWake },
    ],
    wakeup: state.noWakeSwitch ? 'unavailable' : state.wake ? 'enabled' : 'disabled',
    wake_policy: {
      state: state.wake ? 'enabled' : 'disabled',
      persistent: state.wake && !state.temporaryWake,
      managed: state.wake,
      managed_identity: state.wake ? state.receiverId : null,
      include_parents: false,
      manageable: !state.noWakeSwitch,
    },
  });
  const radio = { kind: 'usb', port: '1-14', id: '8087:0aaa' };
  const bluetooth = () => ({
    adapters: [
      {
        adapter: 'hci0',
        address: '00:00:00:00:00:01',
        name: 'Built-in Bluetooth',
        powered: state.radioOn,
        is_default: true,
        ...(options.pcBluetooth ? { usb_port: radio.port, usb_id: radio.id } : {}),
      },
      ...(options.pcBluetooth
        ? [{ adapter: 'hci1', name: 'External Bluetooth', powered: true, is_default: false }]
        : []),
    ],
    default_adapter: 'hci0',
    devices: [
      {
        address: 'AA:BB:CC:DD:EE:FF',
        adapter: 'hci0',
        name: options.pcBluetooth ? 'N64 Controller' : '8BitDo Pro 2',
        paired: state.paired,
        connected: state.paired,
        trusted: state.paired,
        target: { kind: 'bluetooth', adapter: 'hci0', address: 'AA:BB:CC:DD:EE:FF' },
      },
    ],
  });
  const settings = () => ({
    settings: state.settings,
    settings_revision: revision,
    revision,
    fields,
    hdmi_warning:
      'HDMI mode changes can cause a loud soundbar pop even while muted. Disconnect affected audio equipment before using this option.',
  });
  const setup = (selected: unknown) => ({
    target: selected,
    pro3_layout_saved: state.layout !== 'off',
    review,
    ready: state.ready,
    checks: ['Exact receiver found on USB 1-2.', 'Plasma Wayland display tools are available.'],
    actions: state.ready
      ? []
      : ['Enable the chosen receiver shortcut.', 'Save the managed setup for login.'],
    blockers: [],
    summary:
      'USB 1-2 · 2dc8:3106\nEnable the Xbox/Guide/Home button TV shortcut and save the managed setup for login.',
  });
  function result(action: string, params: Data): Data {
    if (options.pro3 && action === 'pro3_test') {
      const test = { ready: true, remaining: 20, home: false, refresh: false, suspend: false };
      const test_review = 'd'.repeat(64);
      if (!state.testInterrupted) {
        state.buttonTest = test;
        state.testReview = test_review;
      }
      return { message: 'Button test requested.', test, test_review };
    }
    if (options.pro3 && (action === 'pro3_check' || action === 'pro3_apply')) {
      if (state.evdev)
        return {
          current: 'off',
          running: false,
          source: '',
          problem: 'Python evdev is unavailable.',
          needs_evdev: true,
          choices: {},
        };
      if (action === 'pro3_apply') state.layout = String(params.layout);
      const choice = (layout: keyof typeof pro3Reviews) => ({
        review: pro3Reviews[layout],
        summary:
          layout === 'off'
            ? 'USB 1-2 · Remove the saved layout.'
            : `USB 1-2 · ${layout} · Home + B to sleep, Home + X to refresh.`,
      });
      return {
        current: state.layout,
        running: state.layout !== 'off',
        ...(state.layout !== 'off' && !state.testUnavailable
          ? { test_review: state.testReview, test: state.buttonTest }
          : {}),
        source: 'xpad',
        problem: '',
        needs_evdev: false,
        choices: {
          switch: choice('switch'),
          xinput: choice('xinput'),
          ...(state.layout !== 'off' ? { off: choice('off') } : {}),
        },
      };
    }
    if (action === 'status')
      return {
        version: 'test-build',
        revision,
        settings: state.settings,
        services: {
          listener: {
            active: state.ready || state.listener,
            enabled: state.ready || state.listener,
            state: state.ready || state.listener ? 'active' : 'inactive',
          },
          receiver: {
            active: state.ready,
            enabled: state.ready,
            state: state.ready ? 'active' : 'inactive',
          },
        },
        startup: { enabled: state.ready, saved: state.ready, error: null },
        receiver: { id: target.id, port: target.port, trigger: 'xbox' },
        capabilities: {
          operations: true,
          refresh_display: true,
          settings: true,
          receiver: true,
          listener: true,
          startup: true,
        },
        diagnostics: {
          distribution: 'cachyos',
          desktop: 'Plasma',
          session: 'wayland',
          guidance: [],
        },
        warnings: [],
      };
    if (action === 'firmware_check') return state.firmware;
    if (action === 'catalog')
      return {
        controllers: [
          model,
          ...(options.pcBluetooth || options.nso ? [{
            ...model, id: 'nso-n64', name: 'NSO Nintendo 64 Controller',
            family: 'Nintendo Switch Online', image: '/assets/controllers/nso-n64.png',
            aliases: ['N64'], colorways: [], verified: false, evidence: 'Unverified',
            connection_note: 'Pair with an adapter or use PC Bluetooth.',
          }] : []),
          ...(options.nso ? [{
            ...model, id: 'nso-snes', name: 'NSO SNES Controller',
            family: 'Nintendo Switch Online', image: '/assets/controllers/nso-snes.png',
            aliases: ['Super Nintendo Entertainment System', 'Super NES'],
            colorways: [], verified: false, evidence: 'Unverified',
            connection_note: 'Pair with an adapter or use PC Bluetooth.',
          }] : []),
          ...(options.pro3
            ? [
                {
                  ...model,
                  id: 'pro-3',
                  name: '8BitDo Pro 3 Bluetooth Gamepad',
                  family: 'Pro',
                  image: '/assets/controllers/pro-3.png',
                  aliases: ['Pro 3'],
                  colorways: [
                    { id: 'orange', name: 'Orange', image: null },
                    { id: 'purple', name: 'Purple', image: null },
                  ],
                  evidence: 'Tested on CachyOS with XInput and a direct 2.4 GHz receiver in S/X mode.',
                },
              ]
            : []),
          {
            ...model,
            id: 'pro-2',
            name: '8BitDo Pro 2 Bluetooth Gamepad',
            image: '/assets/controllers/pro-2.png',
            aliases: ['Pro 2'],
            colorways: [{ id: 'gray', name: 'Gray', image: null }],
            verified: false,
            evidence: 'Not personally tested',
          },
          {
            ...model,
            id: 'sn30-pro',
            name: '8BitDo SN30 Pro',
            image: '/assets/controllers/sn30-pro.png',
            aliases: ['SN30'],
            colorways: [{ id: 'gray', name: 'Gray', image: null }],
            verified: false,
            evidence: 'Not personally tested',
          },
        ],
        unknown: { ...model, id: 'unknown', name: 'Another controller', image: null, aliases: [],
          colorways: [], verified: false, evidence: 'Not personally tested' },
        colors: {
          mint: '#4dd6b6',
          blue: '#6ba8ff',
          violet: '#b49aff',
          coral: '#ff9588',
          amber: '#f4c66a',
          pink: '#ed9ace',
        },
      };
    if (action === 'profiles') return { profiles: state.profiles, revision };
    if (action === 'profile_save') {
      const changes = params.changes as Data,
        existing = state.profiles.find((profile) => profile.id === params.id);
      const profile = {
        ...(existing || { ...defaultProfile, binding: null }),
        ...changes,
      } as Profile;
      state.profiles = existing
        ? state.profiles.map((item) => (item.id === profile.id ? profile : item))
        : [...state.profiles, profile];
      return { profile, revision, message: 'Controller label saved.' };
    }
    if (action === 'profile_delete') {
      state.profiles = state.profiles.filter((profile) => profile.id !== params.id);
      return { revision, message: 'Label removed.' };
    }
    if (action === 'profile_steam_player') {
      state.profiles = state.profiles.map((profile) =>
        profile.id === params.id
          ? {
              ...profile,
              steam_player: params.player as number | null,
              steam_confirmed_at: params.player ? '2026-12-14T15:00:00Z' : null,
            }
          : profile,
      );
      return { profile: state.profiles[0], revision, message: 'Steam observation saved.' };
    }
    if (action === 'devices')
      return {
        usb: state.unplugged
          ? []
          : [
              usb(),
              ...(options.pcBluetooth ? [{
                ...radio, kind: 'bluetooth', name: 'Intel Bluetooth', target: radio,
                wakeup: state.radioWake ? 'enabled' : 'disabled',
                wake_policy: { manageable: true, persistent: state.radioWake },
              }] : []),
              ...(options.secondDevice
                ? [
                    {
                      ...usb(),
                      name: 'Second 8BitDo Receiver',
                      port: '1-3',
                      target: { ...target, port: '1-3' },
                    },
                  ]
                : []),
            ],
        shared_hubs:
          (options.pro3 || options.nso) && (state.hubOriginal || (!state.viaHub && !state.unplugged))
            ? [
                {
                  key: sharedHubKey,
                  hub: 'usb1',
                  state: state.hubWake,
                  original: state.hubOriginal ?? state.hubWake,
                  managed: !!state.hubOriginal,
                  ports: state.viaHub || state.unplugged ? [] : [receiver.port],
                },
              ]
            : [],
        bluetooth: state.paired && state.gamepadDetected
          ? bluetooth().devices.map((device) => ({
              ...device,
              wake_allowed: state.controllerWake,
              wake_target: options.pcBluetooth ? radio : null,
            }))
          : [],
        problems: [],
      };
    if (action === 'listener') {
      state.listener = params.enabled === true;
      return { message: 'Updated resume helper.' };
    }
    if (action === 'plex_check') {
      const { accounts, running, installed, shortcut, art, layout } = state.plex;
      const account = String(params.account || '');
      const options = [
        { id: 'install', state: installed ? 'already' : 'available', detail: installed ? 'Plex installed.' : 'Download from Flathub.', review },
      ];
      if (!accounts.length || account) {
        options.push({ id: 'shortcut', state: installed ? shortcut : 'unavailable', detail: 'Native Steam shortcut', review });
        if (shortcut !== 'available') {
          options.push({ id: 'art', state: art, detail: 'Plex library images', review });
        }
        options.push({ id: 'layout', state: layout, detail: 'Local XInput templates', review });
      }
      return { accounts, account, running, options, problem: '' };
    }
    if (action === 'plex_apply') {
      const feature = params.feature;
      if (feature === 'install') state.plex.installed = true;
      else if (feature === 'shortcut' || feature === 'art' || feature === 'layout') {
        state.plex[feature] = params.undo ? 'available' : 'managed';
        if (feature === 'shortcut') state.plex.art = state.plex.shortcut;
      }
      return { message: 'Plex setup updated.' };
    }
    if (action === 'console_check') return { options: state.consoleOptions };
    if (action === 'console_apply') {
      const option = state.consoleOptions.find((item) => item.id === params.feature)!;
      if (option.id === 'login')
        return {
          message: 'Requested KDE Login Screen. Choose your account and session there and select Apply to finish.',
        };
      option.state = params.undo ? 'available' : 'managed';
      option.review = '5'.repeat(64);
      return { message: 'Desktop settings updated.' };
    }
    if (action === 'setup_check') return setup(params.target);
    if (action === 'setup_apply') {
      state.ready = true;
      return setup(params.target);
    }
    if (params.shared_hub === sharedHubKey && action === 'wake_preview')
      return {
        review,
        summary: `Shared hub usb1 · ${params.undo ? 'Restore ' + state.hubOriginal : 'Enable'}`,
        plan: {},
      };
    if (params.shared_hub === sharedHubKey && action === 'wake_apply') {
      if (params.undo) {
        state.hubWake = state.hubOriginal ?? state.hubWake;
        state.hubOriginal = null;
      } else {
        state.hubOriginal ??= state.hubWake;
        state.hubWake = 'enabled';
      }
      return { verified: true, message: 'Hub settings read back.' };
    }
    if (options.pcBluetooth && (params.target as Data)?.port === radio.port) {
      if (action === 'wake_preview') return { review, summary: 'USB 1-14 · 8087:0aaa' };
      if (action === 'wake_apply') {
        state.radioWake = params.state === 'enabled' && !params.undo;
        return { verified: true };
      }
    }
    if (action === 'wake_preview')
      return {
        target: params.target,
        review,
        summary: `USB 1-2 · ${state.receiverId}\nSet wake ${params.state}.\n${params.persistent ? 'Save the policy for this connection.' : 'Use this setting for now.'}`,
        plan: { port: '1-2', id: state.receiverId, state: params.state },
      };
    if (action === 'wake_apply') {
      state.wake = params.state === 'enabled' && !params.undo;
      state.temporaryWake = params.receiver_only === true;
      return { verified: true, message: 'Wake settings read back.', device: usb(), plan: {} };
    }
    if (action === 'quiver_layout') {
      const buttons = ['A', 'B', 'Z', 'L', 'R', 'Start', 'C up', 'C down', 'C left', 'C right'];
      const direct = params.connection === 'bluetooth';
      const outputs =
        params.project === 'zelda64'
          ? ['A', 'X', 'LT', 'LB', 'RT', 'Start', 'Right stick click', 'RB', 'Y', 'B']
          : ['A', 'X', 'LT', 'Right stick click', 'RT', 'Start', 'RB', 'LB', 'Y', 'B'];
      const mapping = 'SDL_GAMECONTROLLERCONFIG=' + String(params.project);
      const flags = direct
        ? 'SDL_JOYSTICK_HIDAPI_NINTENDO_CLASSIC=0 ' + mapping
        : params.inputs
          ? mapping
          : '';
      return {
        ready: !options.missingDevice,
        message: direct
          ? options.missingDevice
            ? 'Connect a Bluetooth N64 controller.'
            : 'Bluetooth connected. No calibration required.'
          : options.missingDevice
            ? 'Connect one receiver.'
            : 'Found an 8BitDo receiver.',
        existing: true,
        camera: params.project === 'zelda64',
        steps: buttons.map((button, index) => ({ button, output: outputs[index] })),
        options: options.missingDevice ? '' : flags,
      };
    }
    if (action === 'settings_get') return settings();
    if (action === 'settings_save') {
      Object.assign(state.settings, params.changes);
      return { ...settings(), message: 'Preferences saved.' };
    }
    if (action === 'display_diagnose')
      return {
        summary: 'HDMI 1 · link connected · output enabled · DPMS on\nKernel journal unavailable.',
        window_minutes: 15,
      };
    if (action === 'display_modes')
      return {
        outputs: [
          {
            name: 'HDMI-A-1',
            current: '1',
            current_timing: '3840x2160@120',
            modes: [
              { id: '1', timing: '3840x2160@120' },
              { id: '2', timing: '1920x1080@60' },
            ],
          },
        ],
      };
    if (action === 'display_cycle_preview')
      return { review, summary: 'HDMI-A-1: 3840x2160@120 → 1920x1080@60 → 3840x2160@120.' };
    if (action === 'verification_history') {
      const observations = state.observations.filter(
        (item) => JSON.stringify(item.target) === JSON.stringify(params.target),
      );
      return {
        checks: ['input', 'trigger', 'wake', 'picture', 'audio'],
        history: observations,
        latest: Object.fromEntries(observations.map((item) => [String(item.check), item])),
      };
    }
    if (action === 'verification_record') {
      for (const [check, answer] of Object.entries(params.answers as Data)) {
        const observation = {
          target: params.target,
          id: `${check}-${state.observations.length}`,
          check,
          answer,
          date: '2026-12-14T15:00:00Z',
          stale: false,
        };
        state.observations.push(observation);
        state.latest[check] = observation;
      }
      return {
        observations: state.observations,
        latest: state.latest,
        message: 'Observations saved.',
      };
    }
    if (action === 'support_report')
      return {
        report: {
          schema: 1,
          selected_connection: { kind: 'usb', id: target.id, port: target.port },
          observations: state.observations,
        },
      };
    if (action === 'bluetooth_power_on') {
      state.radioOn = true;
      return { adapter: params.adapter, powered: true };
    }
    if (action === 'bluetooth_devices' || action === 'bluetooth_scan') return bluetooth();
    if (action === 'bluetooth_wake') {
      state.controllerWake = params.enabled === true;
      return { target: params.target, wake_allowed: state.controllerWake, verified: true };
    }
    if (action === 'bluetooth_connect') {
      state.paired = true;
      return { device: bluetooth().devices[0], message: 'Controller paired and connected.' };
    }
    if (action === 'shortcut_prepare') {
      state.shortcut = true;
      state.shortcutKey = String(params.key || 'Ctrl+Alt+Shift+R');
      state.steamSettingsRequests++;
      return {
        state: 'installed',
        key: state.shortcutKey,
        legacy: false,
        steam_requested: !state.steamRequestFails,
        message: state.steamRequestFails
          ? `Desktop shortcut ${state.shortcutKey} is ready. The Steam request could not be confirmed. Try again or map the shortcut manually.`
          : params.community_layout
            ? 'Requested the PudgyPad community layout in Steam. Review it and choose Apply Layout.'
            : `Desktop shortcut ${state.shortcutKey} is ready. Assign Xbox/Guide/Home + X to ${state.shortcutKey} and save the layout in Steam, then test it.`,
      };
    }
    if (action === 'shortcut_install') {
      state.shortcut = true;
      state.shortcutKey = String(params.key || 'Ctrl+Alt+Shift+R');
    }
    if (action === 'shortcut_remove') state.shortcut = false;
    if (action === 'shortcut_inspect' && state.shortcutConflict)
      return {
        state: 'conflict',
        key: params.key || 'Ctrl+Alt+Shift+R',
        message: `Plasma already uses ${params.key || 'Ctrl+Alt+Shift+R'}. Choose another letter.`,
        legacy: false,
      };
    if (action.startsWith('shortcut_'))
      return {
        state: state.shortcut ? 'installed' : 'available',
        key: state.shortcut ? state.shortcutKey : params.key || 'Ctrl+Alt+Shift+R',
        message: state.shortcut
          ? 'The shortcut is installed.'
          : 'This keyboard shortcut is available.',
        legacy: false,
      };
    if (action === 'system_checks')
      return {
        report: {
          distribution: 'cachyos',
          desktop: 'Plasma',
          session: 'wayland',
          bluez: 'active',
          native_steam: true,
          guidance: ['Record physical wake separately from USB wake settings.'],
        },
        repairs: [],
      };
    if (action === 'decky_check')
      return {
        report: { loader: 'not_found', plugin: 'not_found' },
        summary: 'The optional Decky companion is not installed. The main app works independently.',
      };
    if (action === 'power_on')
      return {
        guidance: 'Check motherboard USB standby power for shutdown wake. This remains untested.',
      };
    if (action === 'wake_research') return wakeResearch;
    if (action === 'recovery_status')
      return { summary: 'Managed setup available for login recovery.' };
    if (action.startsWith('dependencies_') && options.evdev) {
      if (action === 'dependencies_install' && state.evdev === 'missing') state.evdev = undefined;
      return {
        features: params.features,
        review,
        ready: !state.evdev,
        can_install: state.evdev !== 'unavailable',
        packages: state.evdev ? ['python-evdev'] : [],
        summary: !state.evdev
          ? 'All selected tools are installed.'
          : state.evdev === 'unavailable'
            ? 'Graphical authorization is unavailable.'
            : 'Missing Python evdev. Install python-evdev via pacman.',
      };
    }
    if (action.startsWith('dependencies_'))
      return {
        features: params.features,
        review,
        ready: action === 'dependencies_install',
        can_install: true,
        packages: ['example-tool'],
        summary: 'Install the reviewed display tools.',
      };
    if (action === 'operation_list')
      return { operations: [...state.operations.values()], next_cursor: null };
    if (action === 'operation_ack') {
      state.operations.delete(String(params.id));
      return { operation_id: params.id, acknowledged: true, state: 'completed' };
    }
    if (
      [
        'suspend',
        'resume_test',
        'refresh_display',
        'display_cycle',
        'steam_launch',
        'steam_controller_settings',
        'receiver',
        'startup',
      ].includes(action)
    )
      return { message: 'Requested. Check the physical result yourself.' };
    throw new Error(`No browser test fixture for ${action}`);
  }
  if (options.remoteUnknown) {
    const id = 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb';
    state.operations.set(id, {
      operation_id: id,
      action: 'setup_apply',
      state: 'outcome_unknown',
      created_at: 1797260400,
    });
    state.receipts.set(id, { operation_id: id, state: 'outcome_unknown' });
  }
  await page.route('**/api/session', async (route) => {
    const body: unknown = route.request().postDataJSON();
    if (JSON.stringify(body) !== JSON.stringify({ token: TOKEN }))
      throw new Error('Unexpected bootstrap token');
    await route.fulfill({
      status: options.expired ? 401 : 200,
      json: options.expired ? { ok: false } : { ok: true, csrf_token: PROOF },
    });
  });
  await page.route('**/api/request', async (route) => {
    if (options.expired) {
      await route.fulfill({
        status: 401,
        json: { api_version: 1, ok: false, error: { code: 'session_expired', message: 'Expired' } },
      });
      return;
    }
    const headers = route.request().headers();
    if (headers['x-button-buddy-client'] !== '1' || headers['x-button-buddy-csrf'] !== PROOF)
      throw new Error('Missing authenticated client headers');
    const { action, parameters } = route.request().postDataJSON() as {
      action: string;
      parameters: Data;
    };
    state.calls.push({ action, parameters });
    if (action === 'operation_status') {
      await route.fulfill({
        json: success(
          state.receipts.get(String(parameters.id)) || {
            operation_id: parameters.id,
            state: 'not_found',
          },
        ),
      });
      return;
    }
    if (parameters.operation_id) {
      const id = String(parameters.operation_id);
      if (action === 'shortcut_prepare' && parameters.target)
        result('verification_record', { target: parameters.target, answers: { input: 'skip' } });
      let outcome =
        options.conflict && action === 'settings_save'
          ? {
              api_version: 1,
              ok: false,
              error: {
                code: 'settings_conflict',
                message: 'Settings changed in another window. Reload settings and try again.',
              },
            }
          : ['shortcut_prepare', 'shortcut_install'].includes(action) &&
              (state.shortcutConflict ||
                (state.shortcut &&
                  state.shortcutKey !== String(parameters.key || 'Ctrl+Alt+Shift+R')))
            ? {
                api_version: 1,
                ok: false,
                error: {
                  code: 'action_failed',
                  message: 'Plasma already uses this keyboard shortcut. Check its current state.',
                },
              }
            : success(result(action, parameters));
      if (action === 'dependencies_install' && state.evdev === 'denied')
        outcome = {
          api_version: 1,
          ok: false,
          error: { code: 'action_failed', message: 'Administrator approval was cancelled.' },
        };
      state.receipts.set(id, { operation_id: id, state: 'completed', result: outcome });
      state.operations.set(id, {
        operation_id: id,
        action,
        state: 'completed',
        created_at: 1797260400,
      });
      if (options.disconnectOn === action && !state.disconnected) {
        state.disconnected = true;
        await route.abort('connectionfailed');
        return;
      }
      await route.fulfill({ status: 202, json: success({ operation_id: id, state: 'queued' }) });
      return;
    }
    await route.fulfill({ json: success(result(action, parameters)) });
  });
  return state;
}
