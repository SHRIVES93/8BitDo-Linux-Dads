import { useCallback, useEffect, useRef, useState } from 'react';
import {
  ColorPicker,
  ColorwayPicker,
  Details,
  Empty,
  Heading,
  HistoryList,
  Icon,
  Loader,
  ModelImage,
  Notice,
  VerifiedBadge,
  connectionNames,
  serviceState,
  statusPart,
} from './components.js';
import { ConsoleSetup } from './ConsoleSetup.js';
import { useApp } from './context.js';
import { exportReport } from './download.js';
import { BluetoothPanel, ShortcutTools } from './pages.js';
import {
  CHECKS,
  EMPTY_ANSWERS,
  dateLabel,
  deviceName,
  object,
  targetKey,
  targetLabel,
  text,
  type Answer,
  type ButtonPair,
  type Check,
  type ConnectionType,
  type ControllerShortcuts,
  type Data,
  type Device,
  type Devices,
  type Model,
  type Plan,
  type Profile,
  type Settings,
  type SharedHub,
  type Target,
  type Verification,
} from './types.js';

const steps = ['Your controller', 'Connect', 'USB wake', 'TV & Steam', 'Test & finish'];
const hubWarning =
  'Other devices on this hub could wake the PC. This setting persists across reboots, even with the receiver unplugged.';

const noHome = (id: string) => ['nso-nes', 'nso-famicom', 'nso-snes', 'nso-sfc'].includes(id);
const viaAdapter = (path: ConnectionType) => path === 'adapter' || path === 'adapter2';
const matchesPath = (path: ConnectionType, target: Target | null) =>
  !target || path === 'auto' || (path === 'bluetooth') === (target.kind === 'bluetooth');
const pairNames: Record<ButtonPair, string> = {
  off: 'Off',
  'start-select': 'Start + Select',
  'select-b': 'Select + B (east)',
  'select-a': 'Select + A (south)',
};
const noShortcuts: ControllerShortcuts = { steam: 'off', refresh: 'off', sleep: 'off' };

type FirmwareResult = {
  status: 'reported' | 'unlinked' | 'unavailable' | 'disconnected' | 'changed' | 'ambiguous';
  version: string | null;
  source: 'fwupd' | 'bluetooth' | null;
};

// These are entry points, never a list of releases or a firmware match.
const onlineModels = new Set([
  'pro-3', 'lite-2', 'sn30-pro', 'ultimate-2-bluetooth',
  'ultimate-2-wireless', 'ultimate-2c-wired', 'ultimate-2c-wireless',
]);

export function FirmwarePanel({ profile }: { profile: Profile }) {
  const { client, catalog, profiles } = useApp();
  const [result, setResult] = useState<FirmwareResult | null>(null);
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState(false);
  const model = catalog?.controllers.find((item) => item.id === profile.model_id);
  const ownPad = model?.name.startsWith('8BitDo ');
  const path = profile.connection_type || 'auto';
  const adapter = viaAdapter(path);
  const usb = profile.binding?.kind === 'usb';
  const radio = profile.binding?.kind === 'bluetooth';
  const linked = profiles.profiles.find((item) => item.id === profile.id);
  const saved = linked && targetKey(linked.binding) === targetKey(profile.binding) &&
    linked.model_id === profile.model_id && (linked.connection_type || 'auto') === path;
  const component = radio ? 'Controller' : adapter ? connectionNames[path]
    : path === 'receiver' ? '2.4 GHz receiver' : path === 'wired' ? 'Wired device' : 'USB device';
  const online = onlineModels.has(profile.model_id);
  const xbox = profile.model_id === 'ultimate-3-mode';
  const nintendo = profile.model_id.startsWith('nso-') || profile.model_id === 'switch-pro';

  async function check() {
    setResult(null);
    setError(false);
    setChecking(true);
    try {
      const reading = await client.read<FirmwareResult>('firmware_check', {
        id: profile.id, revision: profiles.revision,
      });
      setResult(reading);
    } catch {
      setError(true);
    } finally {
      setChecking(false);
    }
  }

  return (
    <details className="details firmware">
      <summary>Firmware & updates</summary>
      {profile.binding && saved ? (
        <>
          <p className="firmware-device">
            <strong>{component}</strong>
            {profile.binding.kind === 'usb' && <span>USB {profile.binding.port}</span>}
          </p>
          {usb && path !== 'wired' && (
            <p>A USB check can only read the plugged-in device. A wireless controller has its own firmware.</p>
          )}
          <button className="button secondary small" type="button" disabled={checking} onClick={check}>
            {checking ? 'Checking…' : 'Check firmware version'}
          </button>
          <div role="status" aria-live="polite">
            {result?.status === 'reported' && (
              <p className="firmware-result">
                <strong>{component} firmware {result.version}</strong>
                <span>Reported by {result.source === 'fwupd' ? 'fwupd' : 'Bluetooth'}</span>
              </p>
            )}
            {result?.status === 'ambiguous' && <p>More than one matching USB device. Leave only the one you want to check connected and try again.</p>}
            {result?.status === 'disconnected' && <p>Reconnect the saved USB device to the same port and check again.</p>}
            {result?.status === 'changed' && <p>The USB connection changed during the check. Try again.</p>}
            {result?.status === 'unavailable' && (
              <p>Version unavailable on this connection. {radio && 'Make sure the controller is connected. '}Check with the manufacturer’s updater.</p>
            )}
            {(error || result?.status === 'unlinked') && <p>Couldn’t check this device. Refresh PudgyPad and reopen the controller.</p>}
          </div>
        </>
      ) : (
        <p>{profile.binding ? 'Refresh PudgyPad to check the saved connection.' : 'Link a connection to check its version here.'}</p>
      )}
      {ownPad && model && (
        <section>
          <h3>{model.name}</h3>
          {online ? (
            <>
              <p>Open in Chrome or Chromium and choose your exact model. Connect the controller by USB. If a receiver is listed, check it separately.</p>
              <a href="https://web.8bitdo.com/" target="_blank" rel="noopener noreferrer">Open 8BitDo web updater ↗</a>
            </>
          ) : (
            <>
              {xbox && <p>Choose your exact edition in Ultimate Software X. The Rare 40th Anniversary edition has its own firmware.</p>}
              <a href="https://app.8bitdo.com/" target="_blank" rel="noopener noreferrer">
                {xbox ? 'Find Ultimate Software X' : 'Find your model’s 8BitDo software'} ↗
              </a>
            </>
          )}
        </section>
      )}
      {adapter && (
        <section>
          <h3>{connectionNames[path]}</h3>
          <p>Update the adapter separately using 8BitDo’s Upgrade Tool on Windows or macOS.</p>
          <a href="https://support.8bitdo.com/firmware-updater.html" target="_blank" rel="noopener noreferrer">Get 8BitDo Upgrade Tool ↗</a>
        </section>
      )}
      {nintendo && (
        <section>
          <h3>Nintendo controller</h3>
          <p>Check controller updates on the compatible Nintendo console.</p>
        </section>
      )}
      {!(ownPad || nintendo) && <p>Use the controller manufacturer’s updater for the controller itself.</p>}
      {(ownPad || adapter) && (
        <p><a href="https://support.8bitdo.com/" target="_blank" rel="noopener noreferrer">8BitDo support and release notes ↗</a></p>
      )}
      <small>Only the manufacturer’s tool installs updates. After updating, reconnect and retest input and wake.</small>
    </details>
  );
}

function ConnectionPicker({
  path, change, binding,
}: {
  path: ConnectionType;
  change: (path: ConnectionType) => void;
  binding?: Target | null;
}) {
  return (
    <label className="field">
      <span>Connection method</span>
      <select
        aria-label="Connection method"
        value={path}
        onChange={(event) => change(event.target.value as ConnectionType)}
      >
        {(Object.keys(connectionNames) as ConnectionType[]).map((value) => (
          <option key={value} value={value} disabled={!matchesPath(value, binding || null)}>
            {connectionNames[value]}
          </option>
        ))}
      </select>
      <small>
        {viaAdapter(path)
          ? 'Press the adapter’s pairing button, then pair one controller to it. Choose the USB device with controller input. An Xbox name can appear in XInput mode.'
          : path === 'bluetooth'
            ? 'Use the PC’s built-in Bluetooth or a standard Bluetooth radio. For an 8BitDo USB Wireless Adapter, choose its own connection method.'
            : path === 'receiver'
              ? 'Use the controller’s own receiver. Choose the USB port with controller input.'
              : path === 'wired'
                ? 'Connect a USB data cable. Wireless reconnect tests won’t apply.'
                : 'Choose your adapter above if you know it. A USB ID alone can identify several different receivers.'}
      </small>
    </label>
  );
}

export function WakeOptions({
  profile, onSaved, editor = false,
}: {
  profile: Profile;
  onSaved: (updated: Profile) => void;
  editor?: boolean;
}) {
  const app = useApp();
  const [path, setPath] = useState<ConnectionType>(profile.connection_type || 'auto');
  const [launch, setLaunch] = useState(!!profile.wake_launch);
  const [keys, setKeys] = useState(profile.shortcuts || noShortcuts);
  const [problem, setProblem] = useState('');
  const listener = serviceState(app.status, 'listener');
  const capabilities = statusPart(app.status, 'capabilities');
  const helperAction = listener.active ? 'Restart resume helper' : 'Enable resume helper';
  const binding = profile.binding;
  const active = launch || Object.values(keys).some((value) => value !== 'off');
  const pathChanged = path !== (profile.connection_type || 'auto');
  const dirty = pathChanged || launch !== !!profile.wake_launch ||
    (['steam', 'refresh', 'sleep'] as const).some((key) =>
      keys[key] !== (profile.shortcuts || noShortcuts)[key]);
  const save = () => {
    const revision = app.profiles.revision;
    const current = app.profiles.profiles.find((item) => item.id === profile.id);
    if (!current || current.model_id !== profile.model_id ||
        targetKey(current.binding) !== targetKey(binding) ||
        current.connection_type !== profile.connection_type ||
        current.wake_launch !== profile.wake_launch ||
        JSON.stringify(current.shortcuts) !== JSON.stringify(profile.shortcuts)) {
      setProblem('The profile changed. Reopen the controller and review its connection before saving.');
      return;
    }
    app.confirm({
      title: 'Save controller wake & shortcuts?',
      description: 'USB wake and background services stay unchanged.' +
        (binding?.kind === 'usb' ? ' These choices apply to any pad using this port and USB ID.' : ''),
      summary: [
        profile.nickname + ' · ' + connectionNames[path],
        binding && targetLabel(binding),
        launch
          ? 'Replace the usual resume routine. On a selected reconnect within 15 seconds, refresh screens for two seconds on Plasma Wayland and request Big Picture.'
          : profile.wake_launch && !app.profiles.profiles.some((p) => p.id !== profile.id && p.wake_launch)
            ? 'Turn off automatic launch and restore the usual display and Steam routine.'
            : 'Automatic launch off for this controller.',
        'Big Picture · ' + pairNames[keys.steam],
        'Screen refresh · ' + pairNames[keys.refresh],
        keys.sleep === 'off' ? 'Sleep · Off' :
          'Start + Select + B (east) for 4 seconds puts the PC to sleep without another prompt, even during a game. Save your work first.',
      ].filter(Boolean).join('\n'),
      button: 'Save wake options',
      danger: keys.sleep !== 'off',
      onConfirm: async () => {
        const result = await app.run<{ profile: Profile }>(
          'profile_save',
          {
            id: profile.id, revision,
            changes: {
              connection_type: path,
              ...(binding ? { wake_launch: launch, shortcuts: keys } : {}),
            },
            ...(active ? { confirm: true } : {}),
          },
          'Save controller wake and shortcuts',
        );
        if (!result) {
          setProblem('Couldn’t save. Check the connection and refresh the app before trying again.');
          return;
        }
        setProblem('');
        onSaved(result.profile);
        await app.refreshProfiles();
        app.message('Wake options saved for ' + result.profile.nickname + '.');
      },
    });
  };
  const enable = () => app.confirm({
    title: helperAction + '?',
    description: 'Run the helper now and at login. This activates saved button shortcuts and listens for the next resume.',
    button: helperAction,
    onConfirm: async () => {
      const result = await app.run('listener', { enabled: true }, helperAction);
      if (result) await app.refresh();
      setProblem(result ? '' : 'Couldn’t start the helper. Check Settings on the local desktop.');
    },
  });
  return (
    <section className={editor ? 'wake-options' : 'panel wake-options'} aria-label="Controller wake and shortcuts">
      {!editor && <h2>Pick up and play</h2>}
      {editor && <ConnectionPicker path={path} binding={binding} change={(value) => {
        setPath(value);
        setLaunch(false);
        setKeys(noShortcuts);
      }} />}
      <p className="caption">
        {binding ? targetLabel(binding) : 'Preview only. Link your controller in Connect to enable these options.'}
        {pathChanged && ' Changing connection method resets launch and shortcuts. Choose them again if needed.'}
      </p>
      <label className="check-field">
        <input
          type="checkbox"
          checked={launch}
          disabled={!binding}
          aria-label="Automatically launch on controller wake"
          onChange={(event) => setLaunch(event.target.checked)}
        />
        <span>
          <strong>Automatically launch on controller wake</strong>
          <small>
            {noHome(profile.model_id) ? 'Try Start to reconnect. ' : 'Reconnect the controller. '}
            After Linux wakes, refresh the TV on Plasma Wayland and request Steam Big Picture.
          </small>
        </span>
      </label>
      {launch && (
        <Notice title="This changes the automatic routine for this PC">
          The helper replaces the usual resume routine. It waits up to 15 seconds for a
          selected controller to reconnect, even if a different device woke the PC.
          Without a match, it skips the routine.
          All screens may go dark for two seconds and audio may pause.
          {statusPart(app.status, 'settings').START_STEAM !== '1' &&
            ' Keep Steam running or turn on “Start Steam if closed” in Settings.'}
        </Notice>
      )}
      <details className="details">
        <summary>Button shortcuts while awake</summary>
        <p>
          Hold a pair for two seconds. Games also receive these buttons. A and B refer to the
          XInput positions, which may differ from the letters on your pad.
        </p>
        {(['steam', 'refresh'] as const).map((key) => (
          <label className="field" key={key}>
            <span>{key === 'steam' ? 'Steam Big Picture' : 'Refresh all screens'}</span>
            <select
              disabled={!binding}
              value={keys[key]}
              onChange={(event) => {
                if (!event.target.selectedOptions[0]?.disabled)
                  setKeys({ ...keys, [key]: event.target.value as ButtonPair });
              }}
            >
              {(Object.keys(pairNames) as ButtonPair[]).map((pair) => (
                <option key={pair} value={pair}
                  disabled={pair !== 'off' && keys[key === 'steam' ? 'refresh' : 'steam'] === pair}>
                  {pairNames[pair]}
                </option>
              ))}
            </select>
          </label>
        ))}
        <label className="check-field">
          <input type="checkbox" disabled={!binding} checked={keys.sleep !== 'off'}
            onChange={(event) => setKeys({ ...keys, sleep: event.target.checked ? 'start-select-b' : 'off' })} />
          <span>Sleep with Start + Select + B (east)
            <small>Holding all three for four seconds puts your PC to sleep without another prompt.</small>
          </span>
        </label>
      </details>
      <div className="button-row">
        <button type="button" className="button secondary" disabled={!dirty || !app.canChange} onClick={save}>
          Review wake options
        </button>
        {dirty && <span className="subtle">Unsaved changes</span>}
      </div>
      <p className="caption">
        Resume helper · {listener.active ? 'Running' : 'Not running'} · {listener.enabled ? 'Starts at login' : 'Off at login'}.
        {listener.active && ' After updating, restart the helper or reboot once.'}
      </p>
      {binding && !dirty && active && (
        capabilities.listener === false ? (
          <Notice>Check the helper in Settings on the active local desktop before testing.</Notice>
        ) : (
          <button type="button" className="button secondary" disabled={!app.canChange} onClick={enable}>
            {helperAction}
          </button>
        )
      )}
      {problem && <p role="alert">{problem}</p>}
    </section>
  );
}

export function Wizard() {
  const app = useApp();
  const [step, setStep] = useState(app.selected ? 1 : 0),
    [profile, setProfile] = useState<Profile | null>(app.selected);
  const [path, setPath] = useState<ConnectionType>(app.selected?.connection_type || 'auto');
  const [modelId, setModelId] = useState(app.selected?.model_id || ''),
    [colorway, setColorway] = useState(app.selected?.colorway || ''),
    [nickname, setNickname] = useState(app.selected?.nickname || ''),
    [color, setColor] = useState(app.selected?.color || 'mint'),
    [player, setPlayer] = useState(app.selected?.preferred_player?.toString() || '');
  const [query, setQuery] = useState(''),
    [status, setStatus] = useState('All'),
    [showAll, setShowAll] = useState(false),
    [allUsb, setAllUsb] = useState(false);
  const [devices, setDevices] = useState<Devices | null>(null),
    [finding, setFinding] = useState(false),
    [radio, setRadio] = useState(''),
    [target, setTarget] = useState<Target | null>(app.selected?.binding || null);
  const [persistent, setPersistent] = useState(true),
    [parents, setParents] = useState(false),
    [wakeDone, setWakeDone] = useState(false);
  const [plan, setPlan] = useState<Plan | null>(null),
    [checking, setChecking] = useState(false),
    [wakeBusy, setWakeBusy] = useState(false);
  const [verification, setVerification] = useState<Verification | null>(null),
    [answers, setAnswers] = useState<Record<Check, Answer>>({ ...EMPTY_ANSWERS });
  const [savedAnswers, setSavedAnswers] = useState(false);
  const selectedKey = useRef(targetKey(target));
  const devicesRead = useRef(0),
    historyRead = useRef(0),
    planRead = useRef(0);
  const chooseTarget = (next: Target | null) => {
    if (targetKey(next) === selectedKey.current) return;
    selectedKey.current = targetKey(next);
    historyRead.current++;
    planRead.current++;
    setTarget(next);
    setWakeDone(false);
    setAnswers({ ...EMPTY_ANSWERS });
    setSavedAnswers(false);
    setVerification(null);
    setPlan(null);
    setChecking(false);
  };
  const chooseRadio = (next: string) => {
    setRadio(next);
    if (target?.kind === 'bluetooth' && target.adapter !== next) chooseTarget(null);
  };
  const choosePath = (next: ConnectionType) => {
    setPath(next);
    if (!matchesPath(next, target)) chooseTarget(null);
  };
  const model =
    app.catalog?.controllers.find((item) => item.id === modelId) || app.catalog?.unknown;
  const selectedDevice = [...(devices?.usb || []), ...(devices?.bluetooth || [])].find(
    (item) => targetKey(item.target) === targetKey(target),
  );
  const wakeTarget = target?.kind === 'usb' ? target : selectedDevice?.wake_target ?? null;
  const wakeDevice = devices?.usb.find(
    (device) => targetKey(device.target) === targetKey(wakeTarget),
  );
  const canSetWake =
    wakeDevice?.wake_policy?.manageable === true &&
    (wakeDevice.wakeup === 'enabled' || wakeDevice.wakeup === 'disabled');
  const nativeBluetooth = path === 'bluetooth' || target?.kind === 'bluetooth';
  const dedicated = path === 'auto' || path === 'receiver';
  const standardSetup = dedicated && !nativeBluetooth && !noHome(modelId);
  const usePro3 = modelId === 'pro-3' && dedicated && !nativeBluetooth;
  const pro3Port =
    usePro3 && target?.kind === 'usb' && ['2dc8:3109', '2dc8:310b'].includes(target.id)
      ? devices?.usb.find(
          (item) =>
            item.target.kind === 'usb' &&
            item.target.port === target.port &&
            ['2dc8:3109', '2dc8:310b'].includes(item.target.id) &&
            item.name?.toLowerCase() === '8bitdo pro 3 receiver',
        )
      : undefined;
  const adapterActive = viaAdapter(path) && selectedDevice?.target.kind === 'usb' &&
    Array.isArray(selectedDevice.gamepads) && selectedDevice.gamepads.length > 0;
  const receiverIdle = (viaAdapter(path) && !adapterActive) ||
    (pro3Port && Array.isArray(pro3Port.gamepads) && pro3Port.gamepads.length === 0);
  const selectedReceiver =
    pro3Port?.target.kind === 'usb' && targetKey(pro3Port.target) === targetKey(target)
      ? pro3Port.target
      : adapterActive && target?.kind === 'usb' && ['2dc8:3100', '2dc8:3105', '2dc8:3106'].includes(target.id)
        ? target
        : null;
  const savedHub = selectedReceiver && devices?.shared_hubs?.find(
    (hub) => hub.managed && hub.ports.includes(selectedReceiver.port),
  );
  const chooseStep = useCallback((value: number) => {
    setStep(value);
    window.scrollTo({ top: 0, behavior: 'instant' });
  }, []);
  useEffect(() => {
    const back = () => {
      if (step > 0) chooseStep(step - 1);
      else app.navigate('controllers');
    };
    window.addEventListener('button-buddy-back', back);
    return () => window.removeEventListener('button-buddy-back', back);
  }, [step, chooseStep, app.navigate]);
  useEffect(() => {
    document.querySelector<HTMLElement>('[data-page-heading]')?.focus({ preventScroll: true });
  }, [step]);
  const findDevices = useCallback(async () => {
    const generation = ++devicesRead.current;
    setFinding(true);
    try {
      const result = await app.client.read<Devices>('devices', { all: allUsb });
      if (devicesRead.current === generation) setDevices(result);
    } catch (error) {
      if (devicesRead.current === generation) {
        setDevices(null);
        app.report(error);
      }
    } finally {
      if (devicesRead.current === generation) setFinding(false);
    }
  }, [app.client, app.report, allUsb]);
  useEffect(() => {
    if (step >= 1 && step <= 2) void findDevices();
  }, [step, findDevices]);
  const checkSetup = useCallback(async () => {
    if (!target) return;
    const key = targetKey(target),
      generation = ++planRead.current;
    setChecking(true);
    setPlan(null);
    try {
      const result = await app.client.read<Plan>('setup_check', { target });
      if (selectedKey.current === key && planRead.current === generation) setPlan(result);
    } catch (error) {
      if (selectedKey.current === key && planRead.current === generation) app.report(error);
    } finally {
      if (selectedKey.current === key && planRead.current === generation) setChecking(false);
    }
  }, [target, app.client, app.report]);
  useEffect(() => {
    if (step === 3 && standardSetup) void checkSetup();
  }, [step, checkSetup, standardSetup]);
  const readHistory = useCallback(async () => {
    if (!target) return;
    const key = targetKey(target),
      generation = ++historyRead.current;
    try {
      const result = await app.client.read<Verification>('verification_history', { target });
      if (selectedKey.current === key && historyRead.current === generation)
        setVerification(result);
    } catch (error) {
      if (selectedKey.current === key && historyRead.current === generation) app.report(error);
    }
  }, [target, app.client, app.report]);
  useEffect(() => {
    if (step >= 4) void readHistory();
  }, [step, readHistory]);
  const invalidateTrial = () => {
    if (selectedKey.current !== targetKey(target)) return;
    historyRead.current++;
    setSavedAnswers(false);
    setAnswers({ ...EMPTY_ANSWERS });
    setVerification(null);
  };
  async function saveProfile() {
    const result = await app.run<{ profile: Profile }>(
      'profile_save',
      {
        ...(profile ? { id: profile.id } : {}),
        revision: app.profiles.revision,
        changes: {
          model_id: modelId,
          colorway: colorway || null,
          nickname: nickname.trim(),
          color,
          preferred_player: player ? Number(player) : null,
          ...(profile ? {} : { binding: null }),
        },
      },
      'Save controller label',
    );
    if (result) {
      setProfile(result.profile);
      setPath(result.profile.connection_type || 'auto');
      await app.refreshProfiles();
      chooseStep(1);
    }
  }
  async function useConnection() {
    if (!target || !profile || !canLink) return;
    const key = targetKey(target);
    const result = await app.run<{ profile: Profile }>(
      'profile_save',
      { id: profile.id, revision: app.profiles.revision, changes: { binding: target, connection_type: path } },
      'Link controller connection',
    );
    if (result) {
      setProfile(result.profile);
      await app.refreshProfiles();
      if (selectedKey.current === key) {
        app.setTarget(target);
        chooseStep(2);
      }
    }
  }
  function reviewControllerWake() {
    if (target?.kind !== 'bluetooth' || !selectedDevice?.paired ||
        typeof selectedDevice.wake_allowed !== 'boolean') return;
    const enabled = !selectedDevice.wake_allowed;
    const label = enabled ? 'Allow controller wake' : 'Turn off controller wake';
    app.confirm({
      title: label + '?',
      description: enabled
        ? 'Allow this paired controller to request wake from sleep. The radio’s USB wake setting stays unchanged.'
        : 'Remove wake permission for this controller. Pairing and the radio’s USB wake setting stay unchanged.',
      summary: deviceName(selectedDevice) + ' · ' + targetLabel(target),
      button: label,
      onConfirm: async () => {
        invalidateTrial();
        await app.run('bluetooth_wake', { target, enabled, confirm: true }, label);
        await findDevices();
      },
    });
  }
  async function reviewWake(
    state: 'enabled' | 'disabled' = 'enabled',
    undo = false,
    savedTarget?: Target,
    receiverOnly = false,
  ) {
    const baseTarget = savedTarget || wakeTarget;
    if (!baseTarget) return;
    const managedIdentity = savedTarget ? '' : text(wakeDevice?.wake_policy?.managed_identity);
    const policyTarget =
      undo && baseTarget.kind === 'usb' && /^[a-f0-9]{4}:[a-f0-9]{4}$/.test(managedIdentity)
        ? { ...baseTarget, id: managedIdentity }
        : baseTarget;
    const choices = {
      target: policyTarget,
      state,
      persistent: undo || receiverOnly ? false : persistent,
      parents: undo || receiverOnly || state === 'disabled' ? false : parents,
      ...(receiverOnly ? { receiver_only: true } : {}),
      ...(undo ? { undo: true } : {}),
    };
    setWakeBusy(true);
    const key = selectedKey.current;
    try {
      const review = await app.client.read<Plan>('wake_preview', choices);
      if (selectedKey.current !== key) return;
      app.confirm({
        title: undo
          ? 'Restore the previous USB wake policy?'
          : state === 'enabled'
            ? 'Allow this connection to wake the PC?'
            : 'Disable wake for this connection?',
        description: receiverOnly
          ? 'Enable wake for this USB port and ID until reset or reboot. Hubs and login settings stay unchanged. Choose Review receiver restore after testing.'
          : 'Review the exact USB connection below. Your desktop may ask for administrator approval. This checks wake settings; the physical wake test comes later.',
        summary: review.summary,
        button: undo ? 'Restore wake policy' : 'Apply wake settings',
        onConfirm: async () => {
          if (selectedKey.current === key) invalidateTrial();
          const result = await app.run(
            'wake_apply',
            { ...choices, review: review.review, confirm: true },
            undo ? 'Restore USB wake policy' : 'Apply USB wake settings',
          );
          if (result) {
            if (selectedKey.current === key && targetKey(baseTarget) === targetKey(wakeTarget))
              setWakeDone(!undo && state === 'enabled' && result.verified === true);
            await findDevices();
            app.message(
              result.verified === true
                ? undo
                  ? 'The saved wake policy was removed. Reconnect the controller before testing or applying a new wake choice.'
                  : receiverOnly
                    ? 'Receiver wake is enabled for this test. Check the PC separately, then review receiver restore.'
                    : 'The wake settings were applied and read back. Test waking this PC in the final step.'
                : 'The action returned, but wake settings need another check before relying on them.',
            );
          }
        },
      });
    } catch (error) {
      app.report(error);
    } finally {
      setWakeBusy(false);
    }
  }
  async function reviewSharedHub(hub: SharedHub, undo: boolean) {
    if (!undo && !selectedReceiver) return;
    const choices = undo
      ? { shared_hub: hub.key, undo: true }
      : { shared_hub: hub.key, target: selectedReceiver };
    const key = selectedKey.current;
    setWakeBusy(true);
    try {
      const review = await app.client.read<Plan>('wake_preview', choices);
      if (selectedKey.current !== key) return;
      app.confirm({
        title: undo ? 'Restore the original hub setting?' : 'Enable shared hub wake?',
        description: undo
          ? 'Remove the saved rule and restore the original wake setting for every port on this hub.'
          : hubWarning,
        summary: review.summary,
        button: undo ? 'Restore hub setting' : 'Enable shared hub wake',
        danger: true,
        onConfirm: async () => {
          invalidateTrial();
          await app.run(
            'wake_apply',
            { ...choices, review: review.review, confirm: true },
            undo ? 'Restore hub setting' : 'Enable shared hub wake',
          );
          await findDevices();
        },
      });
    } catch (error) {
      app.report(error);
    } finally {
      setWakeBusy(false);
    }
  }
  async function saveObservations() {
    if (!target) return;
    const key = targetKey(target);
    const result = await app.run(
      'verification_record',
      { target, answers },
      'Save my test observations',
    );
    if (result) {
      if (selectedKey.current !== key) return;
      setSavedAnswers(true);
      await readHistory();
      app.message('Your observations are saved for this connection, with today’s setup context.');
    }
  }
  if (!app.catalog)
    return (
      <Empty title="The controller list could not be loaded.">
        Use Refresh current state above, or reopen PudgyPad from your launcher.
      </Empty>
    );
  const tokens = (value: string) => value.toLowerCase().split(/[^a-z0-9]+/).filter(Boolean);
  const words = tokens(query);
  const matches = app.catalog.controllers.flatMap((item) => {
    if (status !== 'All' && item.verified !== (status === 'Verified')) return [];
    const names = tokens([item.name, item.id, item.family, ...item.aliases].join(' '));
    const extra = words.filter((word) => !names.some((name) => name.startsWith(word)));
    const finishes = extra.length
      ? item.colorways.filter((finish) =>
          extra.every((word) => tokens(finish.name).some((token) => token.startsWith(word))),
        )
      : [];
    if (extra.length && !finishes.length) return [];
    return [{ item, match: finishes.length === 1 ? finishes[0] : undefined }];
  });
  const visible = words.length || showAll ? matches : matches.slice(0, 6);
  const defaultName = (item?: Model) =>
    item && item.id !== 'unknown' ? item.name.replace(/^8BitDo /, '').slice(0, 80) : 'My controller';
  const chooseModel = (item: Model) => {
    if (item.id !== modelId) setColorway('');
    if (!nickname || (!profile && nickname === defaultName(model))) setNickname(defaultName(item));
    setModelId(item.id);
  };
  const pairing = path === 'bluetooth';
  const devicesList = pairing
    ? (devices?.bluetooth || []).filter((device) =>
        device.target.kind === 'bluetooth' && device.target.adapter === radio)
    : [...(devices?.usb || []).filter((item) => item.kind !== 'bluetooth' || allUsb),
       ...(devices?.bluetooth || [])];
  const canLink = !!selectedDevice && devicesList.includes(selectedDevice) &&
    !finding && !receiverIdle && matchesPath(path, target) &&
    !(target?.kind === 'usb' && selectedDevice.kind === 'bluetooth');
  const hubPanels =
    (usePro3 || viaAdapter(path)) &&
    devices?.shared_hubs?.map((hub) => {
      const selected = selectedReceiver && hub.ports.includes(selectedReceiver.port);
      if (!selected && !hub.managed) return null;
      return (
        <section className="panel" aria-label={`Shared hub wake · ${hub.hub}`} key={hub.key}>
          <h2>Shared hub wake · {hub.hub}</h2>
          <p aria-live="polite">
            {hub.managed ? 'Saved for reboots' : 'Optional'} · Hub wake is currently {hub.state}.
            {selected
              ? ` USB ${selectedReceiver.port} is on this hub.`
              : ' No receiver selected on this hub.'}
          </p>
          <Notice tone="warning">{hubWarning}</Notice>
          <p>Turning off this option restores the original hub setting ({hub.original}).</p>
          <div className="button-row">
            {selected && (!hub.managed || hub.state === 'disabled') && (
              <button
                className="button secondary"
                disabled={!app.canChange || finding || wakeBusy}
                onClick={() => void reviewSharedHub(hub, false)}
              >
                Review shared hub wake
              </button>
            )}
            {hub.managed && (
              <button
                className="button secondary"
                disabled={!app.canChange || finding || wakeBusy}
                onClick={() => void reviewSharedHub(hub, true)}
              >
                Review hub restore
              </button>
            )}
          </div>
        </section>
      );
    });
  return (
    <div className="wizard">
      <div className="wizard-top">
        <button
          className="text-button"
          onClick={() => (step ? chooseStep(step - 1) : app.navigate('controllers'))}
        >
          <Icon name="back" />
          {step ? 'Back' : 'My controllers'}
        </button>
        <span>{profile?.nickname || 'New controller setup'}</span>
      </div>
      <ol className="stepper" aria-label="Setup progress">
        {steps.map((label, index) => (
          <li
            key={label}
            className={
              step === index || (step === 5 && index === 4)
                ? 'current'
                : step > index
                  ? 'complete'
                  : ''
            }
            aria-current={step === index ? 'step' : undefined}
          >
            <span className="step-number">{step > index ? <Icon name="check" /> : index + 1}</span>
            <span>{index === 2 && nativeBluetooth ? 'Bluetooth wake' : label}</span>
          </li>
        ))}
      </ol>
      {step === 0 && (
        <>
          <Heading eyebrow="FIRST, A FAMILIAR FACE" title="Which controller is yours?">
            Choose your model, then its colorway. We’ll find the connection in the next step.
          </Heading>
          <div className="picker-layout">
            <div>
              <label className="search-field">
                <Icon name="search" />
                <input
                  type="search"
                  value={query}
                  onChange={(event) => setQuery(event.target.value)}
                  placeholder="Search by model, NSO, color or edition"
                  aria-label="Search controller models"
                />
              </label>
              <div className="model-filters" role="group" aria-label="Verification status">
                {['All', 'Verified', 'Unverified'].map((value) => (
                  <button
                    key={value}
                    aria-pressed={status === value}
                    onClick={() => {
                      setStatus(value);
                      setShowAll(false);
                    }}
                  >
                    {value}
                  </button>
                ))}
              </div>
              <p className="caption" role="status">
                {matches.length} {matches.length === 1 ? 'model' : 'models'} · Verified models have
                a tested setup. Check the connection shown for your model.
              </p>
              <div className="model-grid">
                {visible.map(({ item, match }) => (
                  <button
                    className={`model-card ${modelId === item.id ? 'chosen' : ''}`}
                    aria-pressed={modelId === item.id}
                    key={item.id}
                    onClick={() => chooseModel(item)}
                  >
                    <ModelImage model={item} colorway={match?.id || (modelId === item.id ? colorway : null)} />
                    <span className="model-name">
                      {item.name.replace(/^8BitDo /, '')}
                      {match && <span className="matched-finish">{match.name}</span>}
                    </span>
                    <VerifiedBadge model={item} />
                    {modelId === item.id && (
                      <span className="selected-check">
                        <Icon name="check" />
                      </span>
                    )}
                  </button>
                ))}
              </div>
              {!matches.length && (
                <div className="subtle">
                  No matching model.{' '}
                  <button className="text-button" onClick={() => {
                    setQuery('');
                    setStatus('All');
                  }}>
                    Clear filters
                  </button>
                </div>
              )}
              {!words.length && matches.length > 6 && (
                <button className="text-button show-more" onClick={() => setShowAll(!showAll)}>
                  {showAll ? 'Show common models' : `See all ${matches.length} controllers`}{' '}
                  <Icon name="chevron" />
                </button>
              )}
              {status !== 'Verified' && <button
                className={`unknown-controller ${modelId === 'unknown' ? 'chosen' : ''}`}
                onClick={() => app.catalog && chooseModel(app.catalog.unknown)}
                aria-pressed={modelId === 'unknown'}
              >
                <Icon name="controller" />
                <span>Another controller / I’m not sure</span>
                <Icon name="chevron" />
              </button>}
              <p className="caption">
                Photos show example finishes. All colorways of the same model share its setup.
              </p>
            </div>
            <aside className="panel personalize">
              <p className="eyebrow">MAKE IT YOURS</p>
              <h2>{modelId ? defaultName(model) : 'Choose a model'}</h2>
              <ModelImage model={modelId ? model : undefined} colorway={colorway} />
              {modelId && model?.verified && (
                <div className="model-evidence">
                  <VerifiedBadge model={model} />
                  <p>{model.evidence}</p>
                </div>
              )}
              {modelId && <p className="model-note">{model?.connection_note}</p>}
              <form
                onSubmit={(event) => {
                  event.preventDefault();
                  void saveProfile();
                }}
              >
                <ColorwayPicker model={model} value={colorway} onChange={setColorway} />
                <label className="field">
                  <span>Controller name</span>
                  <input
                    value={nickname}
                    onChange={(event) => setNickname(event.target.value)}
                    placeholder="e.g. Living room controller"
                    maxLength={80}
                    required
                  />
                </label>
                <ColorPicker colors={app.catalog.colors} value={color} onChange={setColor} />
                <label className="field">
                  <span>
                    Preferred player <small>optional</small>
                  </span>
                  <select value={player} onChange={(event) => setPlayer(event.target.value)}>
                    <option value="">No preference</option>
                    {[1, 2, 3, 4].map((number) => (
                      <option key={number} value={number}>
                        Player {number}
                      </option>
                    ))}
                  </select>
                  <small>
                    This label does not change Steam’s player order or controller lights.
                  </small>
                </label>
                <button
                  className="button primary full"
                  disabled={!app.canChange || !modelId || !nickname.trim()}
                  type="submit"
                >
                  Save & connect <Icon name="arrow" />
                </button>
              </form>
            </aside>
          </div>
        </>
      )}
      {step === 1 && (
        <>
          <Heading
            eyebrow="LET’S FIND EACH OTHER"
            title="Connect your controller."
            actions={!pairing && (
              <button
                className="button secondary"
                disabled={finding}
                onClick={() => {
                  void findDevices();
                }}
              >
                <Icon name="refresh" />
                {finding ? 'Looking…' : 'Look again'}
              </button>
            )}
          >
            <Notice title="Set up and test on the TV or monitor you’ll play on">
              Over Remote Desktop (RDP) or SSH, PudgyPad may see the receiver but lack permission
              to read your button presses.
            </Notice>
            {pairing ? (
              <>Choose the radio you want to use with {profile?.nickname || 'your controller'}.</>
            ) : usePro3 ? (
              <>
                For 2.4 GHz, plug in the Pro 3 receiver, undock the controller and set its rear
                switch to S/X. Press Start and wait for a solid light. Choose Look again, then
                select the receiver with controller input. Home (♥) is your Guide button.
              </>
            ) : (
              <>
                Plug in its receiver or USB cable, or connect it over Bluetooth. Choose the connection
                that belongs to {profile?.nickname || 'your controller'}.
              </>
            )}
          </Heading>
          <div className="panel connection-method">
            <ConnectionPicker path={path} change={choosePath} />
            {!pairing && (
              <button className="text-button" onClick={() => choosePath('bluetooth')}>
                Pair a Bluetooth controller <Icon name="arrow" />
              </button>
            )}
            {modelId === 'nso-gamecube' && viaAdapter(path) && (
              <Notice tone="warning">Pairing the NSO GameCube controller with this adapter is unconfirmed.</Notice>
            )}
            {noHome(modelId) && (
              <p>Try Start to reconnect. These controllers have no Home button. You can choose shortcuts in TV &amp; Steam.</p>
            )}
            {model?.verified && (
              <p>{path === 'receiver' ? model.evidence :
                'Only the 2.4 GHz receiver setup has been verified for this model. Check other connections separately.'}</p>
            )}
            {!matchesPath(path, target) && (
              <Notice>{path === 'bluetooth' ? 'Choose the Bluetooth controller by address.' :
                'Choose the matching USB connection below.'}</Notice>
            )}
            {target?.kind === 'usb' && selectedDevice?.kind === 'bluetooth' ? (
              <Notice>That’s the radio. Choose PC Bluetooth to link a controller paired to it.</Notice>
            ) : viaAdapter(path) && selectedDevice && !adapterActive && (
              <Notice>Turn on the paired controller. Choose Look again and select the active USB device before linking.</Notice>
            )}
            {profile?.binding && (targetKey(profile.binding) !== targetKey(target) || path !== (profile.connection_type || 'auto')) && (
              <p>Linking a different connection clears this controller’s automatic launch and shortcut choices.</p>
            )}
          </div>
          {pairing && (
            <BluetoothPanel
              modelId={modelId}
              initialAdapter={target?.kind === 'bluetooth' ? target.adapter : radio}
              onAdapterChange={chooseRadio}
              onRefresh={findDevices}
              onConnected={async (connected) => {
                chooseTarget(connected);
                await findDevices();
              }}
            />
          )}
          <div className={pairing ? undefined : 'split-layout'}>
            <section className="device-section">
              {pairing && <h2>Connected controllers</h2>}
              {devices &&
                !pairing &&
                profile?.binding?.kind === 'usb' &&
                !devices.usb.some(
                  (device) => targetKey(device.target) === targetKey(profile.binding),
                ) && (
                  <Notice title="The saved receiver is not connected.">
                    <p>
                      You can review removing its saved USB wake policy while it is unplugged.
                      Reconnect the receiver before enabling wake or starting a physical test.
                    </p>
                    <button
                      className="button secondary small"
                      disabled={!app.canChange || wakeBusy}
                      onClick={() => {
                        if (profile.binding) void reviewWake('enabled', true, profile.binding);
                      }}
                    >
                      Review saved wake policy restore
                    </button>
                  </Notice>
                )}
              {pairing && target && !selectedDevice && !finding && (
                <Notice tone="warning">
                  Linux hasn’t identified the selected device as a connected gamepad on this radio.
                  Check its input mode, then choose Refresh Bluetooth.
                </Notice>
              )}
              {finding && !devices ? (
                <Loader label="Looking for your controller…" />
              ) : devicesList.length ? (
                <div className="device-list">
                  {devicesList.map((device, index) => (
                    <DeviceCard
                      key={targetKey(device.target) || index}
                      device={device}
                      selected={targetKey(target) === targetKey(device.target)}
                      choose={() => chooseTarget(device.target)}
                    />
                  ))}
                </div>
              ) : pairing ? (
                !target && <p className="subtle">No gamepad connected on this radio yet.</p>
              ) : (
                <Empty title="Nothing connected yet.">
                  Turn on the controller, check its mode switch, and use a data-capable USB cable or
                  its receiver. Then choose Look again.
                </Empty>
              )}
              {devices?.problems.map((problem) => (
                <Notice key={problem} tone="warning">
                  {problem}
                </Notice>
              ))}
              {!pairing && (
                <label className="check-field">
                  <input
                    type="checkbox"
                    checked={allUsb}
                    onChange={(event) => setAllUsb(event.target.checked)}
                  />
                  <span>Show all USB devices</span>
                </label>
              )}
            </section>
            {!pairing && (
              <aside className="panel guidance">
                <Icon name="controller" />
                <h2>One connection at a time.</h2>
                <p>
                  The controller picture is a label. This step links the exact receiver, cable, or
                  Bluetooth connection detected on your PC.
                </p>
                <p>
                  Two identical receivers can appear separately. Unplug the one you want, choose Look
                  again, then reconnect it if you need help telling them apart.
                </p>
              </aside>
            )}
          </div>
          {pro3Port && (
            <ReceiverWake
              device={pro3Port}
              selected={targetKey(target) === targetKey(pro3Port.target)}
              busy={finding || wakeBusy}
              scan={() => void findDevices()}
              review={(undo) => void reviewWake('enabled', undo, undefined, !undo)}
            />
          )}
          {hubPanels}
          {usePro3 && target && (
            <Pro3Controls
              key={targetKey(target)}
              target={target}
              connected={
                !!selectedReceiver && Array.isArray(pro3Port?.gamepads) && pro3Port.gamepads.length === 1
              }
              onChange={invalidateTrial}
            />
          )}
          <div className="wizard-actions">
            <span>
              {target ? targetLabel(target) : 'Choose a detected connection to continue.'}
            </span>
            <button
              className="button primary"
              disabled={!app.canChange || !canLink}
              onClick={() => {
                void useConnection();
              }}
            >
              Use this connection <Icon name="arrow" />
            </button>
          </div>
        </>
      )}
      {step === 2 && (
        <>
          <Heading
            eyebrow="A LITTLE WAKE-UP CALL"
            title="Wake up, ready to play."
            actions={nativeBluetooth && (
              <button className="button secondary" disabled={finding || wakeBusy || !app.canChange}
                onClick={() => void findDevices()}>
                <Icon name="refresh" /> Check again
              </button>
            )}
          >
            {nativeBluetooth
              ? 'Check the controller and its radio separately. Keep a keyboard handy for the sleep test.'
              : 'Let this USB connection request wake from sleep. Your PC, receiver, and controller still need to support it.'}
          </Heading>
          {pro3Port && selectedReceiver && missingWakeSwitch(pro3Port) ? (
            <Pro3WakeHint device={pro3Port} />
          ) : usePro3 && target?.kind === 'usb' ? (
            <Notice>
              Docking can change the Pro 3 USB ID. A saved receiver setting covers only the selected
              ID and port. Test wake with another way to turn the PC on nearby.
            </Notice>
          ) : viaAdapter(path) ? (
            <Notice>
              Keep the controller on during setup. When you turn it off for the wake test,
              leave the adapter plugged in. Keep the active USB ID linked even if the ID changes.
              If wake fails, try a direct USB port.
            </Notice>
          ) : null}
          {hubPanels}
          <div className={nativeBluetooth ? 'split-layout bluetooth-wake' : 'split-layout'}>
            {target?.kind === 'bluetooth' && (
              <section className="panel wake-panel" aria-label="Controller wake">
                <div className="feature-symbol"><Icon name="bluetooth" /></div>
                <h2>Controller wake</h2>
                <p>{selectedDevice ? deviceName(selectedDevice) : profile?.nickname}</p>
                <div className="connection-pill">{targetLabel(target)}</div>
                {!selectedDevice ? (
                  <Notice>Reconnect the controller on this radio and choose Check again.</Notice>
                ) : !selectedDevice.paired ? (
                  <Notice>Go back to Connect and pair this controller before allowing wake.</Notice>
                ) : typeof selectedDevice.wake_allowed !== 'boolean' ? (
                  <Notice>
                    Linux didn’t report a wake permission for this controller. You can still
                    check the radio and test the controller.
                  </Notice>
                ) : (
                  <>
                    <dl className="fact-list" aria-live="polite">
                      <div>
                        <dt>Wake permission</dt>
                        <dd>{selectedDevice.wake_allowed ? 'Allowed' : 'Off'}</dd>
                      </div>
                    </dl>
                    <p>This permission applies only to the paired controller above.</p>
                    <button
                      className={selectedDevice.wake_allowed ? 'button secondary' : 'button primary'}
                      disabled={!app.canChange || wakeBusy || finding}
                      onClick={reviewControllerWake}
                    >
                      {selectedDevice.wake_allowed ? 'Turn off controller wake' : 'Allow controller wake'}
                    </button>
                  </>
                )}
              </section>
            )}
            <section className="panel wake-panel">
              <div className="feature-symbol">
                <Icon name="power" />
              </div>
              <h2>
                {nativeBluetooth
                  ? 'Bluetooth radio wake'
                  : canSetWake
                    ? 'Set up USB wake'
                    : pro3Port
                      ? 'Receiver wake unavailable'
                      : 'USB wake unavailable'}
              </h2>
              <p>
                {nativeBluetooth && !wakeTarget
                  ? 'No matching USB radio was found. You can continue setup without changing USB wake.'
                  : canSetWake
                    ? 'Review the detected connection before changing its wake settings.'
                    : wakeDevice
                      ? text(wakeDevice.wake_policy?.reason) || 'Linux has no usable wake switch for this device.'
                      : 'No matching USB device was found. Go back and choose Look again to check the port and ID.'}
              </p>
              {nativeBluetooth && wakeTarget && (
                <Notice tone="warning">
                  Built-in Bluetooth often uses USB internally. Allowing wake on this radio can
                  let other paired devices wake your PC.
                </Notice>
              )}
              {wakeTarget && (
                <>
                  <div className="connection-pill">
                    <Icon name="usb" />
                    {targetLabel(wakeTarget)}
                  </div>
                  <dl className="fact-list">
                    <div>
                      <dt>{pro3Port ? 'Receiver wake setting' : 'Current wake setting'}</dt>
                      <dd>
                        {text(
                          wakeDevice?.wakeup,
                          text(
                            object(wakeDevice?.wake_policy)
                              ? wakeDevice.wake_policy.state
                              : undefined,
                            'Check required',
                          ),
                        )}
                      </dd>
                    </div>
                    <div>
                      <dt>{pro3Port ? 'Saved receiver policy' : 'Saved policy'}</dt>
                      <dd>
                        {wakeDevice?.wake_policy?.persistent
                          ? 'Saved for this USB connection'
                          : 'Not saved'}
                      </dd>
                    </div>
                  </dl>
                  {!canSetWake && (
                    <Notice>
                      {savedHub
                        ? 'Your shared hub setting is separate. Continue to TV & Steam and test wake in the final step.'
                        : 'Choose Skip USB wake to keep setting up TV and Steam. Have another way to wake the PC.'}
                    </Notice>
                  )}
                  {canSetWake && (
                    <>
                      <label className="check-field">
                        <input
                          type="checkbox"
                          checked={persistent}
                          onChange={(event) => {
                            setPersistent(event.target.checked);
                            setWakeDone(false);
                          }}
                        />
                        <span>
                          Keep this wake setting after reconnects and restarts
                          <small>The saved policy is scoped to this USB path and device.</small>
                        </span>
                      </label>
                      <label className="check-field">
                        <input
                          type="checkbox"
                          checked={parents}
                          onChange={(event) => {
                            setParents(event.target.checked);
                            setWakeDone(false);
                          }}
                        />
                        <span>
                          Include supported external USB hubs
                          <small>
                            Use this when the controller connects through a hub. The review lists every
                            affected device.
                          </small>
                        </span>
                      </label>
                      <button
                        className="button primary"
                        disabled={!app.canChange || wakeBusy || finding}
                        onClick={() => {
                          void reviewWake();
                        }}
                      >
                        {wakeBusy ? 'Preparing review…' : 'Review wake settings'} <Icon name="arrow" />
                      </button>
                      {wakeDone && wakeDevice?.wakeup === 'enabled' && (
                        <Notice tone="success">
                          Wake settings were verified. We’ll test physical wake in the final step.
                        </Notice>
                      )}
                    </>
                  )}
                  {(canSetWake || wakeDevice?.wake_policy?.managed === true) && (
                    <details className="details">
                      <summary>{canSetWake ? 'Disable or restore USB wake' : 'Restore USB wake'}</summary>
                      <p>
                        Review these changes before applying them. Restore removes PudgyPad’s
                        saved policy for this connection.
                      </p>
                      <div className="button-row">
                        {canSetWake && (
                          <button
                            className="button secondary small"
                            disabled={!app.canChange || wakeBusy}
                            onClick={() => {
                              void reviewWake('disabled');
                            }}
                          >
                            Review disable wake
                          </button>
                        )}
                        <button
                          className="button secondary small"
                          disabled={!app.canChange || wakeBusy}
                          onClick={() => {
                            void reviewWake('enabled', true);
                          }}
                        >
                          Review restore policy
                        </button>
                      </div>
                    </details>
                  )}
                </>
              )}
            </section>
            {!nativeBluetooth && (
              <aside className="panel guidance">
                <Icon name="help" />
                <h2>Sleep and power-off are different.</h2>
                <p>
                  USB wake here is for sleep. Starting from a full shutdown depends on your
                  motherboard firmware and standby power.
                </p>
                <p>
                  A successful settings check does not prove physical wake. Keep a keyboard or the
                  PC’s power button handy when you test.
                </p>
                <button className="text-button" onClick={() => app.navigate('help')}>
                  Read power-on guidance <Icon name="arrow" />
                </button>
              </aside>
            )}
          </div>
          <div className="wizard-actions">
            {!savedHub && (
              <button className="text-button" onClick={() => chooseStep(3)}>
                Skip USB wake
              </button>
            )}
            <button className="button primary" onClick={() => chooseStep(3)}>
              Continue to TV & Steam <Icon name="arrow" />
            </button>
          </div>
        </>
      )}
      {step === 3 && (
        <>
          <Heading
            eyebrow="YOUR LIVING ROOM ROUTINE"
            title="Bring your TV & Steam together."
            actions={standardSetup && (
              <button
                className="button secondary"
                disabled={checking}
                onClick={() => {
                  void checkSetup();
                }}
              >
                <Icon name="refresh" />
                Check again
              </button>
            )}
          >
            Choose what happens after the PC wakes. Test physical wake separately on your TV.
          </Heading>
          <ConsoleSetup wizard />
          {viaAdapter(path) && (
            <p className="subtle">
              Adapter wake · {wakeDevice?.wakeup || 'unknown'} · Shared hub wake · {savedHub?.state || 'no saved rule'}
            </p>
          )}
          {profile && (
            <WakeOptions profile={profile} onSaved={(updated) => {
              setProfile(updated);
              invalidateTrial();
            }} />
          )}
          {standardSetup && (checking ? (
            <Loader label="Checking this connection and your desktop…" />
          ) : plan ? (
            <section className="panel setup-plan">
              <div className="section-heading">
                <h2>{plan.ready ? 'Your setup is ready for a test.' : 'Here’s the plan.'}</h2>
                <span className={`badge ${plan.ready ? 'good' : ''}`}>
                  {plan.ready ? 'Settings checked' : 'Review required'}
                </span>
              </div>
              {plan.checks?.length ? (
                <ul className="check-list">
                  {plan.checks.map((check) => (
                    <li key={check}>
                      <Icon name="check" />
                      {check}
                    </li>
                  ))}
                </ul>
              ) : null}
              {plan.blockers?.map((blocker) => (
                <Notice key={blocker} tone="warning">
                  {blocker}
                </Notice>
              ))}
              {plan.actions?.length ? (
                <>
                  <h3>Changes to make</h3>
                  <ul className="action-list">
                    {plan.actions.map((action) => (
                      <li key={action}>{action}</li>
                    ))}
                  </ul>
                </>
              ) : null}
              <Details title="Review the complete plan" value={plan.summary} />
              <div className="button-row">
                <button
                  className="button primary"
                  disabled={!app.canChange || !!plan.blockers?.length || plan.ready}
                  onClick={() =>
                    app.confirm({
                      title: 'Apply this TV & Steam setup?',
                      description:
                        'The app will recheck this exact connection and the reviewed plan. If packages or driver changes are needed, your desktop may ask for administrator approval.',
                      summary: plan.summary,
                      button: 'Apply reviewed setup',
                      onConfirm: async () => {
                        invalidateTrial();
                        const result = await app.run<Plan>(
                          'setup_apply',
                          { target, review: plan.review, confirm: true },
                          'Apply TV & Steam setup',
                        );
                        if (result) {
                          setPlan(result);
                          await app.refresh();
                        }
                      },
                    })
                  }
                >
                  Apply reviewed setup
                </button>
                <button className="text-button" onClick={() => app.navigate('help')}>
                  Need help?
                </button>
              </div>
            </section>
          ) : (
            <Notice tone="warning">
              The setup check is not available. Choose Check again after reviewing the message
              above.
            </Notice>
          ))}
          {standardSetup && plan?.pro3_layout_saved ? (
            <Notice>
              Your saved Pro 3 layout handles Home + X when active. Skip the Steam mapping to avoid
              a second refresh when the controller connects.
            </Notice>
          ) : usePro3 && !plan ? (
            <Notice>
              Check your Pro 3 layout before adding a Steam shortcut. It may already handle Home +
              X.
            </Notice>
          ) : (
            !noHome(modelId) && <ShortcutTools compact onStart={invalidateTrial} />
          )}
          <div className="wizard-actions">
            <span>Continue whenever you’re ready to test. Navigation makes no changes.</span>
            <button className="button primary" onClick={() => chooseStep(4)}>
              Continue to testing <Icon name="arrow" />
            </button>
          </div>
        </>
      )}
      {step === 4 && (
        <>
          <Heading eyebrow="THE PART THAT COUNTS" title="Give it a real-world try.">
            Run these tests on the TV or monitor you’ll play on. Check the picture and sound
            there, then record what happened.
          </Heading>
          {nativeBluetooth ? (
            <Notice title="Test a fresh Bluetooth connection">
              Check the controller input first. Leave it connected until the PC is asleep.
              Steady controller lights alone don’t confirm wake. Reconnect the controller before saving results.
            </Notice>
          ) : path !== 'wired' && (
            <Notice title="Turn the controller off before each wake test">
              Check input while the PC is awake. Putting the PC to sleep can leave the controller
              connected. {target?.kind === 'usb' && 'Leave the receiver plugged in. '}
              Follow the steps under Sleep &amp; wake to test a fresh connection.
              {profile?.wake_launch && ' Watch for one TV refresh and Big Picture. Repeat with a keyboard wake and leave the controller off.'}
            </Notice>
          )}
          {usePro3 && target?.kind === 'usb' && (
            <Notice title="Test your Pro 3 layout with the PC awake first">
              Check A, B, X and Y in Steam. With a layout active, the first tap of Home (♥)
              refreshes the displays. Hold ♥ and tap X to repeat and request Big Picture.
              A refresh can interrupt HDMI audio. Save your work before ♥ + B puts the PC to sleep.
            </Notice>
          )}
          {profile && (
            <FirmwarePanel key={app.profiles.revision} profile={profile} />
          )}
          <TrialTools
            target={target}
            modelId={modelId}
            path={path}
            pro3Profile={usePro3 && profile && targetKey(profile.binding) === targetKey(target)
              ? profile.id : undefined}
            adapterProfile={viaAdapter(path) && profile && targetKey(profile.binding) === targetKey(target)
              ? profile.id : undefined}
            onStart={invalidateTrial}
            onTrial={async () => {
              if (selectedKey.current !== targetKey(target)) return;
              await readHistory();
            }}
          />
          <section className="panel observations">
            <div className="section-heading">
              <div>
                <h2>What did you notice?</h2>
                <p>Only your answers count as a passed physical test.</p>
              </div>
              <span className="badge">{profile?.nickname}</span>
            </div>
            {(Object.keys(CHECKS) as Check[]).map((check) => (
              <fieldset className="observation-row" key={check}>
                <legend>{CHECKS[check]}</legend>
                <div className="answer-options">
                  {(
                    [
                      { value: 'yes', label: 'Worked' },
                      { value: 'no', label: 'Didn’t work' },
                      { value: 'skip', label: 'Not tested' },
                    ] as { value: Answer; label: string }[]
                  ).map((answer) => (
                    <label
                      className={`answer ${answers[check] === answer.value ? 'selected' : ''} ${answer.value}`}
                      key={answer.value}
                    >
                      <input
                        type="radio"
                        name={`answer-${check}`}
                        value={answer.value}
                        checked={answers[check] === answer.value}
                        onChange={() => {
                          setAnswers({ ...answers, [check]: answer.value });
                          setSavedAnswers(false);
                        }}
                      />
                      {answer.label}
                    </label>
                  ))}
                </div>
                {verification?.latest[check] && (
                  <small className="previous-result">
                    Last recorded:{' '}
                    {verification.latest[check]?.answer === 'yes'
                      ? 'worked'
                      : verification.latest[check]?.answer === 'no'
                        ? 'didn’t work'
                        : 'not tested'}{' '}
                    · {dateLabel(verification.latest[check]?.date)}
                    {verification.latest[check]?.stale ? ' · setup changed; recheck' : ''}
                  </small>
                )}
              </fieldset>
            ))}
            <div className="button-row">
              <button
                className="button primary"
                disabled={!app.canChange || !target || savedAnswers}
                onClick={() => {
                  void saveObservations();
                }}
              >
                <Icon name={savedAnswers ? 'check' : 'history'} />
                {savedAnswers ? 'Observations saved' : 'Save my observations'}
              </button>
              <span className="subtle">Saved locally with a date and setup context.</span>
            </div>
          </section>
          {verification?.history.length ? (
            <details className="details">
              <summary>Previous tests for this connection</summary>
              <HistoryList items={verification.history} />
            </details>
          ) : null}
          <div className="wizard-actions">
            <span>
              {savedAnswers
                ? 'Your test notes are safely saved.'
                : 'You can finish without recording a pass.'}
            </span>
            <button className="button primary" onClick={() => chooseStep(5)}>
              Finish setup <Icon name="arrow" />
            </button>
          </div>
        </>
      )}
      {step === 5 && (
        <>
          <section className="finish-panel">
            <div className="finish-check">
              <Icon name="check" />
            </div>
            <p className="eyebrow">MAKE YOURSELF COMFORTABLE</p>
            <h1 tabIndex={-1} data-page-heading>
              All yours, {profile?.nickname || 'player one'}.
            </h1>
            <p>
              Your controller label and any applied settings are saved on this PC. Background
              helpers keep working when you close this tab.
            </p>
            <ModelImage model={model} colorway={colorway} />
            <div className="button-row">
              <button
                className="button primary"
                disabled={!app.canChange}
                onClick={async () => {
                  invalidateTrial();
                  await app.run('steam_launch', target ? { target } : {}, 'Open Steam Big Picture');
                  if (selectedKey.current === targetKey(target)) await readHistory();
                }}
              >
                <Icon name="steam" />
                Open Steam
              </button>
              <button className="button secondary" onClick={() => app.navigate('home')}>
                Back home
              </button>
            </div>
            <p className="caption">
              A saved setup is separate from a physical test. Review the observations below before
              relying on wake, picture, or audio.
            </p>
          </section>
          {verification && (
            <section className="panel">
              <div className="section-heading">
                <h2>Your latest observations</h2>
                <button className="text-button" onClick={() => chooseStep(4)}>
                  Test again <Icon name="arrow" />
                </button>
              </div>
              {Object.keys(verification.latest).length ? (
                <HistoryList
                  items={Object.values(verification.latest).filter((item) => item !== undefined)}
                />
              ) : (
                <p className="subtle">
                  No physical results have been recorded for this connection yet.
                </p>
              )}
              {target && (
                <button
                  className="button secondary small"
                  onClick={() => {
                    void exportReport(app.client, target).catch(app.report);
                  }}
                >
                  <Icon name="download" />
                  Download this connection’s report
                </button>
              )}
            </section>
          )}
        </>
      )}
    </div>
  );
}

function missingWakeSwitch(device: Device) {
  return device.wakeup === 'unavailable' || device.wakeup === 'unsupported';
}

function receiverPath(device: Device) {
  const path = Array.isArray(device.parents) ? device.parents.filter(object) : [];
  const hub = path.find((node) => node.kind === 'hub');
  const root = path.find((node) => node.kind === 'root');
  const direct = root && !hub && device.target.kind === 'usb' && /^\d+-\d+$/.test(device.target.port);
  return { hub, root, direct };
}

function Pro3WakeHint({ device }: { device: Device }) {
  const { hub, direct } = receiverPath(device);
  if (hub)
    return (
      <Notice title="Try a direct USB port">
        Linux shows a hub and no wake switch for this receiver. Turn off any saved Pro 3 layout
        before moving it. Take the dongle out of the dock if needed and plug it directly into a
        USB data port on your PC case or motherboard. In Connect, choose Look again and set up
        the layout on the new port when you see Direct USB connection.
      </Notice>
    );
  if (direct)
    return (
      <Notice title="This USB path is direct">
        Linux shows no wake switch for this receiver. One PC woke during a Pro 3 test with
        shared hub wake enabled. Results depend on your PC.
        Before testing sleep, turn the controller off or dock it for 10 seconds.
      </Notice>
    );
  return <p>Linux shows no wake switch. Choose Look again in Connect to check the USB path.</p>;
}

function ReceiverWake({
  device,
  selected,
  busy,
  scan,
  review,
}: {
  device: Device;
  selected: boolean;
  busy: boolean;
  scan: () => void;
  review: (undo: boolean) => void;
}) {
  const app = useApp();
  const policy = device.wake_policy;
  const { hub, root, direct } = receiverPath(device);
  const active = Array.isArray(device.gamepads) && device.gamepads.length > 0;
  const available = policy?.manageable === true && device.wakeup === 'disabled' && policy.managed === false;
  const restore =
    policy?.managed === true &&
    policy.persistent === false &&
    policy.include_parents === false &&
    device.target.kind === 'usb' &&
    policy.managed_identity === device.target.id;

  return (
    <section className="panel" aria-label="Receiver wake">
      <div className="section-heading">
        <h2>Receiver wake</h2>
        <button className="text-button" disabled={busy} onClick={scan}>
          Check receiver wake
        </button>
      </div>
      <p aria-live="polite">
        {targetLabel(device.target)} · {active ? 'Gamepad detected' : 'No gamepad input'}
        {direct ? ' · Direct USB connection' : hub ? ' · Via hub ' + text(hub.port) : ''}
        <br />
        Receiver wake · {text(device.wakeup, 'unknown')}
        {root && ' · Shared root hub ' + text(root.port) + ' · ' + text(root.wakeup, 'unknown')}
      </p>
      {!active && (
        <p>To save a connection, turn on the pad, choose Look again and select its active receiver.</p>
      )}
      {!selected ? (
        <Notice tone="warning">
          The USB ID changed. Select the current receiver card to review it. Your saved layout
          still uses its original port and ID.
        </Notice>
      ) : (
        <>
          {missingWakeSwitch(device) ? (
            <Pro3WakeHint device={device} />
          ) : text(policy?.reason) ? (
            <p>{text(policy?.reason)}</p>
          ) : available ? (
            <p>Try this receiver alone. This leaves USB hubs and your saved connection unchanged.</p>
          ) : device.wakeup === 'enabled' ? (
            <p>Wake is enabled. Test sleep separately to check whether the PC wakes.</p>
          ) : (
            <p>Review the current policy in USB wake before changing it.</p>
          )}
          {(available || restore) && (
            <button
              className="button secondary"
              disabled={!app.canChange || busy}
              onClick={() => review(restore)}
            >
              {restore ? 'Review receiver restore' : 'Review receiver-only test'}
            </button>
          )}
        </>
      )}
    </section>
  );
}

type Pro3Layout = 'xinput' | 'switch' | 'off';

interface ButtonTest {
  ready: boolean;
  remaining: number;
  home: boolean;
  refresh: boolean;
  suspend: boolean;
}

interface Pro3State {
  current: Pro3Layout;
  running: boolean;
  source: string;
  problem: string;
  needs_evdev: boolean;
  choices: Partial<Record<Pro3Layout, Plan>>;
  test_review?: string;
  test?: ButtonTest;
}

function Pro3ButtonTest({
  target,
  state,
  lock,
}: {
  target: Target;
  state: Pro3State;
  lock: (active: boolean) => void;
}) {
  const app = useApp();
  const [session, setSession] = useState<{ review: string; until: number } | null>(null);
  const [result, setResult] = useState<ButtonTest | 'lost' | null>(null);
  const layout = state.current;

  useEffect(() => {
    if (!session) return;
    lock(true);
    const { review } = session;
    const cutoff = session.until + 3000;
    let until = session.until;
    let stopped = false;
    let timer: number, watchdog: number;
    const finish = (last: ButtonTest | 'lost') => {
      if (stopped) return;
      stopped = true;
      setResult(last);
      setSession(null);
    };
    const lost = () => finish('lost');
    const poll = async () => {
      if (stopped) return;
      const sent = Date.now();
      try {
        const live = await app.client.read<Pro3State>('pro3_check', { target });
        if (stopped) return;
        const test = live.test;
        if (
          !test || live.test_review !== review || !live.running || live.problem ||
          live.current !== layout || document.hidden || Date.now() - sent > 1500
        ) return lost();
        if (!test.ready || test.remaining <= 0) return finish({ ...test, ready: false });
        if (Date.now() > cutoff) return lost();
        // A delayed receipt or read must never extend the service's test window.
        until = Math.min(until, sent + test.remaining * 1000);
        const remaining = Math.max(0, Math.floor((until - Date.now()) / 1000));
        setResult({ ...test, remaining });
        window.clearTimeout(watchdog);
        watchdog = window.setTimeout(lost, 2000);
        // Leave room for a 1.5-second read within the two-second watchdog.
        timer = window.setTimeout(poll, 400);
      } catch {
        lost();
      }
    };
    document.addEventListener('visibilitychange', lost);
    watchdog = window.setTimeout(lost, 2000);
    void poll();
    return () => {
      stopped = true;
      window.clearTimeout(timer);
      window.clearTimeout(watchdog);
      document.removeEventListener('visibilitychange', lost);
      lock(false);
    };
  }, [session, app.client, target, layout, lock]);

  function review() {
    app.confirm({
      title: 'Test Home shortcuts for 20 seconds?',
      description:
        'Close games and keep the controller connected. Wait for Ready before pressing buttons. Stop when prompted or if the connection drops.',
      summary: `${targetLabel(target)} · ${layout === 'switch' ? 'Nintendo Switch Pro' : 'XInput'}
PudgyPad pauses this layout’s TV refresh, Steam and sleep shortcuts during the test. Outside the test, Home + B can put the PC to sleep immediately.`,
      button: 'Start 20-second test',
      onConfirm: async () => {
        const until = Date.now() + 20000;
        const next = await app.run<{ test: ButtonTest; test_review: string }>(
          'pro3_test',
          { target, confirm: true, review: state.test_review },
          'Test Pro 3 buttons',
        );
        // Operation receipts can be replayed. Only a fresh read can show Ready.
        if (next?.test?.ready && next.test_review && Date.now() < until)
          setSession({ review: next.test_review, until });
        else setResult('lost');
      },
    });
  }

  if (result === 'lost')
    return (
      <Notice tone="warning" title="Release the buttons. Test unconfirmed.">
        Home + B may put the PC to sleep. Reconnect the controller and choose Check again.
      </Notice>
    );
  const complete = result?.home && result.refresh && result.suspend;
  const ready = result?.ready && result.remaining > 5 && !complete;
  return (
    <section aria-label="Pro 3 button test">
      <h3>Test Home shortcuts</h3>
      {result ? (
        <>
          <Notice
            tone={ready ? 'success' : 'warning'}
            title={ready ? `Ready · ${result.remaining} seconds left` : 'Release all buttons now.'}
          >
            {ready
              ? 'Tap Home (♥) once. For each pair, hold ♥ and tap the face button within three seconds. Release both before the next pair.'
              : result.ready
                ? `${complete ? 'All three detected.' : 'The test is finishing.'} ${result.remaining} seconds left.`
                : 'Test ended. Home + B can suspend the PC again. Wait a moment, then choose Check again for another test.'}
          </Notice>
          <dl className="fact-list" aria-live="polite">
            {([
              ['Home (♥)', result.home],
              [layout === 'switch' ? '♥ + X (top)' : '♥ + X (left)', result.refresh],
              [layout === 'switch' ? '♥ + B (bottom)' : '♥ + B (right)', result.suspend],
            ] as const).map(([name, seen]) => (
              <div key={name}>
                <dt>{name}</dt>
                <dd>{seen ? 'Detected' : 'Not detected'}</dd>
              </div>
            ))}
          </dl>
        </>
      ) : session ? (
        <p>Keep buttons released while PudgyPad checks the connection.</p>
      ) : state.test?.ready ? (
        <p>A test is already running. Release the buttons and choose Check again after it ends.</p>
      ) : (
        <>
          <p>Check the buttons without triggering this layout’s shortcuts. Wait for Ready.</p>
          <button className="button secondary" disabled={!app.canChange} onClick={review}>
            Review button test
          </button>
        </>
      )}
    </section>
  );
}

function Pro3Controls({
  target,
  connected,
  onChange,
}: {
  target: Target;
  connected: boolean;
  onChange: () => void;
}) {
  const app = useApp();
  const [state, setState] = useState<Pro3State | null>(null);
  const [busy, setBusy] = useState(false);
  const [testing, setTesting] = useState(false);
  const [checkError, setCheckError] = useState('');
  const [toolsError, setToolsError] = useState('');
  const generation = useRef(0);
  const supported = target.kind === 'usb' && ['2dc8:310b', '2dc8:3109'].includes(target.id);
  const check = useCallback(async () => {
    if (!supported) return;
    const id = ++generation.current;
    setBusy(true);
    setState(null);
    setCheckError('');
    try {
      const next = await app.client.read<Pro3State>('pro3_check', { target });
      if (id === generation.current) {
        setState(next);
        if (!next.needs_evdev) setToolsError('');
      }
    } catch (error) {
      if (id === generation.current)
        setCheckError(error instanceof Error ? error.message : 'Could not check the receiver.');
    } finally {
      if (id === generation.current) setBusy(false);
    }
  }, [supported, target, app.client]);
  useEffect(() => {
    void check();
    return () => {
      generation.current++;
    };
  }, [check]);

  async function tools() {
    const id = ++generation.current;
    setBusy(true);
    setToolsError('');
    const reportFailure = (error: unknown) => {
      if (id === generation.current)
        setToolsError(error instanceof Error ? error.message : 'Could not verify the input tools.');
    };
    try {
      const plan = await app.client.read<Plan>('dependencies_check', { features: ['pro3'] });
      if (id !== generation.current) return;
      if (plan.ready) return void check();
      if (!plan.can_install) return setToolsError(plan.summary);
      app.confirm({
        title: 'Install the Pro 3 input tools?',
        description: 'Review the system packages. Your desktop may ask for administrator approval.',
        summary: plan.summary,
        button: 'Install tools',
        onConfirm: async () => {
          if (id !== generation.current) return;
          try {
            // Keep the actual install error beside the receiver, even at TV zoom.
            const result = await app.client.mutate<Plan>(
              'dependencies_install',
              { features: plan.features, review: plan.review, confirm: true },
              'Install Pro 3 tools',
            );
            if (id !== generation.current) return;
            if (!result.ready) return setToolsError(result.summary || 'Input tools are still missing.');
            await check();
          } catch (error) {
            reportFailure(error);
          }
        },
      });
    } catch (error) {
      reportFailure(error);
    } finally {
      if (id === generation.current) setBusy(false);
    }
  }

  function choose(layout: Pro3Layout) {
    const plan = state?.choices[layout];
    if (!plan) return;
    const id = generation.current;
    const off = layout === 'off';
    app.confirm({
      title: off ? 'Return to the receiver’s original input?' : 'Use this layout and Home shortcuts?',
      description: off
        ? 'Close your game before changing controllers.'
        : 'Save your game first. This takes over the selected gamepad and enables a sleep shortcut.',
      summary: plan.summary,
      button: off ? 'Turn off layout' : 'Apply layout',
      danger: !off,
      onConfirm: async () => {
        if (id !== generation.current) return;
        onChange();
        const next = await app.run<Pro3State>(
          'pro3_apply',
          { target, layout, review: plan.review, confirm: true },
          'Update Pro 3 layout',
        );
        if (id !== generation.current) return;
        if (next) setState(next);
        else await check();
      },
    });
  }

  if (!supported)
    return (
      <Notice title="Choose the 2.4 GHz receiver">
        If Linux shows only a generic Switch Pro, fully exit Steam. Leave the rear switch on S/X,
        reconnect the receiver and power the controller back on. Choose Look again. Select the
        named Pro 3 receiver with controller input before reopening Steam. A generic Switch device
        cannot be identified safely.
      </Notice>
    );

  return (
    <section className="panel" aria-label="Pro 3 controls">
      <div className="section-heading">
        <h2>Pro 3 button layout</h2>
        <button className="text-button" disabled={busy || testing} onClick={() => void check()}>
          Check again
        </button>
      </div>
      <p className="subtle">
        {targetLabel(target)}
        {state?.source && ' · Linux driver ' + state.source}
      </p>
      {busy && <Loader label="Checking the receiver…" />}
      {checkError ? (
        <div role="alert">
          <Notice tone="warning">{checkError}</Notice>
        </div>
      ) : state?.needs_evdev && toolsError ? (
        <div role="alert">
          <Notice tone="warning" title="Check the Pro 3 input tools">
            {toolsError}
            {app.canChange && (
              <p>
                If desktop installation fails, run <code>pudgypad deps --features pro3 --apply</code>{' '}
                in a terminal as your desktop user. Then choose Check again.
              </p>
            )}
          </Notice>
        </div>
      ) : state?.problem ? (
        <Notice tone="warning">{state.problem}</Notice>
      ) : null}
      {state?.needs_evdev && (
        <button className="button secondary" disabled={!app.canChange || busy} onClick={() => void tools()}>
          Review input tools
        </button>
      )}
      {state && (
        <>
          <p>
            {state.current === 'off'
              ? 'Original input · no layout saved'
              : (state.running ? 'Active' : 'Saved, waiting for input') +
                ' · ' +
                (state.current === 'switch' ? 'Nintendo Switch Pro' : 'XInput')}
          </p>
          {state.choices.xinput && (
            <p>
              Choose where A goes. Nintendo puts A on the right and X on top. XInput puts A on
              the bottom and X on the left. Both use an Xbox-compatible virtual pad at login.
              The receiver firmware and Steam settings stay unchanged.
            </p>
          )}
          <div className="button-row">
            {(['switch', 'xinput', 'off'] as const).map(
              (layout) =>
                state.choices[layout] && (
                  <button
                    key={layout}
                    className={layout === state.current ? 'button primary' : 'button secondary'}
                    aria-pressed={layout === state.current}
                    disabled={
                      !app.canChange || busy || testing || state.test?.ready ||
                      (layout === state.current && state.running)
                    }
                    onClick={() => choose(layout)}
                  >
                    {layout === 'switch' ? 'Nintendo Switch Pro' : layout === 'xinput' ? 'XInput' : 'Turn off layout'}
                  </button>
                ),
            )}
          </div>
          {state.current !== 'off' && !testing && (
            <Notice>
              Outside a test, Home (♥) + B immediately suspends the PC. Home + X refreshes the TV and requests Big Picture.
              {state.current === 'switch' ? ' B is below, X is on top.' : ' B is on the right, X is on the left.'}
              {' '}After sleep, reconnect first. USB wake depends on your hardware. If Steam gets
              double presses, turn off the layout.
            </Notice>
          )}
          {connected && state.running && !state.problem && state.current !== 'off' && (
            state.test_review && state.test ? (
              <Pro3ButtonTest target={target} state={state} lock={setTesting} />
            ) : (
              <p>To use the button test after updating PudgyPad, sign out of your desktop and back in.</p>
            )
          )}
        </>
      )}
    </section>
  );
}

function DeviceCard({
  device,
  selected,
  choose,
}: {
  device: Device;
  selected: boolean;
  choose: () => void;
}) {
  return (
    <article className={`device-card ${selected ? 'chosen' : ''}`}>
      <button className="device-select" aria-pressed={selected} onClick={choose}>
        <span className="device-icon">
          <Icon name={device.target.kind === 'usb' ? 'usb' : 'bluetooth'} />
        </span>
        <span>
          <strong>{deviceName(device)}</strong>
          <small>{targetLabel(device.target)}</small>
          <span className="subtle">
            {device.target.kind === 'bluetooth'
              ? device.connected
                ? 'Connected'
                : 'Paired / discovered'
              : Array.isArray(device.gamepads) && device.gamepads.length
                ? 'Controller input detected'
                : text(device.kind, 'USB device')}
          </span>
        </span>
        <span className="choice-indicator">{selected && <Icon name="check" />}</span>
      </button>
      <Details title="Connection details" value={{ ...device, target: device.target }} />
    </article>
  );
}

function wirelessTest(modelId: string, pro3: boolean) {
  if (pro3) {
    return {
      before: 'Dock the controller for 10 seconds or turn it off. Check that the player lights go out.',
      after: 'Once the PC has been asleep for 20 seconds, lift the controller or restore its previous mode. Press Start if needed.',
    };
  }
  if (modelId.startsWith('nso-')) {
    const wake = modelId === 'nso-famicom'
      ? 'tap Start (or A on a controller without Start)'
      : noHome(modelId) ? 'tap Start' : 'press Home';
    return {
      before: 'Tap SYNC once on the controller. Holding it starts pairing. Wait for the player lights to go out.',
      after: `Once the PC has been asleep for 15 seconds, ${wake} to turn the controller back on.`,
    };
  }
  return {
    before: 'Note the current mode. Turn the controller off using its power switch or button and wait for its player lights to go out.',
    after: 'Once the PC has been asleep for 15 seconds, turn the controller back on in the same mode.',
  };
}

export function TrialTools({
  target,
  modelId,
  path,
  pro3Profile,
  adapterProfile,
  onStart,
  onTrial,
}: {
  target: Target | null;
  modelId: string;
  path: ConnectionType;
  pro3Profile?: string;
  adapterProfile?: string;
  onStart: () => void;
  onTrial: () => Promise<void>;
}) {
  const app = useApp(),
    capabilities = statusPart(app.status, 'capabilities');
  const [checkingSleep, setCheckingSleep] = useState(false);
  const [checkingHdmi, setCheckingHdmi] = useState(false);
  const [hdmiReport, setHdmiReport] = useState('');
  const checkHdmi = async () => {
    setCheckingHdmi(true);
    setHdmiReport('');
    try {
      const report = await app.client.read<{ summary: string }>('display_diagnose');
      setHdmiReport(report.summary);
    } catch (error) {
      app.report(error);
    } finally {
      setCheckingHdmi(false);
    }
  };
  const pro3Sleep = pro3Profile && target?.kind === 'usb' && target.id === '2dc8:310b';
  const bluetoothSleep = target?.kind === 'bluetooth';
  const wakeTest = path === 'wired' ? null : wirelessTest(modelId, !!pro3Sleep);
  const bluetoothSteps = modelId.startsWith('nso-')
    ? 'If the player lights stay on once the PC is asleep, tap SYNC once and wait for them to go dark. Holding it starts pairing.'
    : 'Once the PC is asleep, turn the controller off if needed.';
  const sleepReview = useRef(0);
  useEffect(() => () => { sleepReview.current++; }, [target, pro3Profile]);
  const withTarget = target ? { target } : {};
  const runTrial = async (action: string, params: Data, label: string) => {
    onStart();
    await app.run(action, { ...withTarget, ...params }, label);
    // The saved connection is unavailable while docked. Saving observations
    // reloads its history after the active receiver has returned.
    if (!params.idle_pro3_profile && !params.idle_adapter_profile) await onTrial();
  };
  const reviewSleep = async () => {
    const generation = ++sleepReview.current;
    let idle = false;
    const adapterSleep = adapterProfile && target?.kind === 'usb' && target.id === '2dc8:3106';
    if ((pro3Sleep || adapterSleep) && target?.kind === 'usb') {
      setCheckingSleep(true);
      try {
        const devices = await app.client.read<Devices>('devices');
        if (generation !== sleepReview.current) return;
        const receiver = devices.usb.find(
          (item) => item.target.kind === 'usb' && item.target.port === target.port,
        );
        const name = pro3Sleep ? 'Pro 3' : '8BitDo adapter';
        if (receiver?.target.kind !== 'usb' ||
            (pro3Sleep && receiver.name?.toLowerCase() !== '8bitdo pro 3 receiver')) {
          throw new Error(`Check the saved ${name} port in Connect before testing sleep.`);
        }
        idle = receiver.kind === 'receiver' && Array.isArray(receiver.gamepads) &&
          receiver.gamepads.length === 0 && (pro3Sleep ? receiver.target.id === '2dc8:3109'
            : receiver.target.id === '2dc8:3107' && receiver.name?.toLowerCase() === 'idle');
        if (!idle && receiver.target.id !== target.id)
          throw new Error(`Wait for the ${name} receiver to settle, then try the sleep test again.`);
      } catch (error) {
        app.report(error);
        return;
      } finally {
        setCheckingSleep(false);
      }
    }
    app.confirm({
      title: 'Put this PC to sleep now?',
      description:
        'Save your work and keep a keyboard or the PC’s power button handy. ' +
        (wakeTest ? (bluetoothSleep
          ? `Stay connected until the PC sleeps. ${bluetoothSteps} ${wakeTest.after} `
          : `Check that the controller is off before confirming. ${wakeTest.after} `) : '') +
        'Check whether the PC wakes before touching another device.',
      summary: idle && target?.kind === 'usb'
        ? `Idle ${pro3Sleep ? 'Pro 3' : 'adapter'} on USB ${target.port} · ${pro3Sleep ? '2dc8:3109' : '2dc8:3107'}. Keep the active connection saved as ${target.id}. Reconnect the pad before saving results.`
        : undefined,
      button: 'Save work done — sleep now',
      danger: true,
      onConfirm: async () => runTrial('suspend',
        idle && adapterSleep ? { confirm: true, idle_adapter_profile: adapterProfile } :
          idle ? { confirm: true, idle_pro3_profile: pro3Profile } : { confirm: true },
        'Test sleep and wake'),
    });
  };
  const resume = async () => {
    try {
      const settings = await app.client.read<Settings>('settings_get');
      let review: Plan | null = null;
      if (settings.settings.REFRESH_DISPLAY_MODE === '1')
        review = await app.client.read<Plan>('display_cycle_preview', {
          output: settings.settings.KSCREEN_OUTPUT,
          temporary: settings.settings.KSCREEN_TEMP_MODE,
          ...(settings.settings.KSCREEN_RETURN_MODE
            ? { expected: settings.settings.KSCREEN_RETURN_MODE }
            : {}),
        });
      app.confirm({
        title: 'Test your saved resume routine?',
        description:
          'This runs the current display and Steam routine without putting the PC to sleep.' +
          (review
            ? ` ${settings.hdmi_warning}`
            : ' The display may briefly go dark and HDMI audio may be interrupted.'),
        summary: review?.summary,
        button: review ? 'Accept HDMI risk & test' : 'Run saved resume routine',
        danger: !!review,
        onConfirm: async () =>
          runTrial(
            'resume_test',
            {
              confirm: true,
              revision: settings.settings_revision,
              ...(review ? { display_review: review.review, accept_hdmi_risk: true } : {}),
            },
            'Test saved resume routine',
          ),
      });
    } catch (error) {
      app.report(error);
    }
  };
  return (
    <div className="trial-grid">
      <section className="panel trial-card">
        <Icon name="steam" />
        <h3>Controller input</h3>
        <p>Open Steam and check the buttons, sticks, and player order for your controller.</p>
        <button
          className="button secondary"
          disabled={!app.canChange}
          onClick={() => {
            void runTrial('steam_launch', {}, 'Open Steam Big Picture');
          }}
        >
          Open Steam Big Picture
        </button>
        <button
          className="text-button"
          disabled={!app.canChange}
          onClick={() => {
            void runTrial('steam_controller_settings', {}, 'Open Steam controller settings');
          }}
        >
          Open Steam controller settings
        </button>
      </section>
      <section className="panel trial-card">
        <Icon name="tv" />
        <h3>Picture & sound</h3>
        <p>Check the HDMI connection and the last 15 minutes of local logs without refreshing the screens.</p>
        <button
          className="button secondary"
          disabled={checkingHdmi}
          onClick={() => void checkHdmi()}
        >
          {checkingHdmi ? 'Checking HDMI and audio…' : 'Check HDMI and audio'}
        </button>
        <div role="status" aria-label="HDMI and audio snapshot">
          {hdmiReport && hdmiReport.split('\n').map((line, index) =>
            line && <p key={index}>{line}</p>,
          )}
        </div>
        <p>If you’ve heard a loud pop, isolate the audio equipment before testing a refresh. Mute may not help.</p>
        <button
          className="button secondary"
          disabled={!app.canChange || capabilities.refresh_display === false}
          onClick={() =>
            app.confirm({
              title: 'Briefly refresh your displays?',
              description:
                'All displays may go dark briefly and HDMI audio may be interrupted. Keep a keyboard or the PC’s controls within reach.',
              button: 'Refresh displays',
              onConfirm: async () =>
                runTrial('refresh_display', { confirm: true }, 'Test display refresh'),
            })
          }
        >
          Test display refresh
        </button>
        <button
          className="text-button"
          disabled={!app.canChange}
          onClick={() => {
            void resume();
          }}
        >
          Test saved resume routine
        </button>
        {capabilities.refresh_display === false && (
          <small>Display refresh requires a supported active Plasma Wayland session.</small>
        )}
      </section>
      <section className="panel trial-card">
        <Icon name="power" />
        <h3>Sleep & wake</h3>
        {bluetoothSleep && wakeTest ? (
          <>
            <p>Keep the controller connected when you choose Test sleep &amp; wake so PudgyPad can verify it.</p>
            <p>{bluetoothSteps} {wakeTest.after} Check the PC lights or fans before touching the keyboard.</p>
          </>
        ) : wakeTest ? (
          <>
            <p><strong>Before sleep</strong> — {wakeTest.before} Then choose Test sleep &amp; wake.</p>
            <p>
              <strong>Wake the PC</strong> — {wakeTest.after} Check the PC lights or fans first.
              {pro3Sleep && ' Once awake, wait for a steady light and give the layout a few seconds to reconnect before tapping ♥.'}
            </p>
          </>
        ) : (
          <p>Leave the cable connected. Put the PC to sleep, then try waking it with this controller. Keep another way to wake it nearby.</p>
        )}
        <button
          className="button secondary"
          disabled={!app.canChange || !target || checkingSleep}
          onClick={() => void reviewSleep()}
        >
          {checkingSleep ? 'Checking receiver…' : 'Test sleep & wake'}
        </button>
        {wakeTest && !bluetoothSleep && (
          <small>If the saved connection disappears, use Sleep from the desktop. Reconnect before saving results.</small>
        )}
      </section>
    </div>
  );
}
