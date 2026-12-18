import { useCallback, useEffect, useRef, useState } from 'react';
import {
  Details,
  Empty,
  Heading,
  HistoryList,
  Icon,
  Loader,
  Notice,
  SelectTarget,
  humanSummary,
  serviceState,
  statusPart,
} from './components.js';
import { ConsoleSetup } from './ConsoleSetup.js';
import { QuiverLayout } from './QuiverLayout.js';
import { useApp } from './context.js';
import { exportReport } from './download.js';
import { WakeResearch } from './WakeResearch.js';
import {
  CHECKS,
  dateLabel,
  deviceName,
  object,
  targetKey,
  targetLabel,
  text,
  type Bluetooth,
  type Check,
  type Data,
  type Device,
  type Devices,
  type Plan,
  type SettingField,
  type Settings,
  type Target,
  type Verification,
} from './types.js';

interface Output {
  name: string;
  current: string;
  current_timing: string;
  modes: { id: string; timing: string }[];
}
const descriptions: Record<string, string> = {
  RESUME_DELAY: 'Give the TV a moment to wake before the saved routine runs.',
  OPEN_STEAM_BIG_PICTURE: 'Show Steam’s controller-friendly interface after resume.',
  START_STEAM: 'Allow the resume routine to launch Steam when it is not already running.',
  STEAM_CLIENT:
    'Auto finds an available installation. Choose a specific installation if you use both.',
  WAKE_DISPLAY: 'Ask the desktop to turn screens on after resume.',
  REFRESH_DISPLAY_DPMS:
    'Briefly turn display power off and back on. Cannot combine with screen power-on or mode cycling.',
  REFRESH_DISPLAY_MODE:
    'Advanced fallback. A temporary resolution change can affect HDMI audio, HDR, VRR and multi-display behavior.',
  KSCREEN_OUTPUT: 'The display affected by an optional temporary mode change.',
  KSCREEN_TEMP_MODE:
    'A different, supported timing used briefly before restoring the original mode.',
  KSCREEN_RETURN_MODE: 'Optional guard: only start if the current timing matches this value.',
};

export function SettingsPage() {
  const app = useApp(),
    [settings, setSettings] = useState<Settings | null>(null),
    [values, setValues] = useState<Record<string, string>>({});
  const [outputs, setOutputs] = useState<Output[]>([]),
    [displayError, setDisplayError] = useState(''),
    [loading, setLoading] = useState(true),
    [riskAccepted, setRiskAccepted] = useState(false);
  const load = useCallback(async () => {
    setLoading(true);
    try {
      const data = await app.client.read<Settings>('settings_get');
      setSettings(data);
      setValues(data.settings);
      setRiskAccepted(false);
    } catch (error) {
      app.report(error);
    } finally {
      setLoading(false);
    }
  }, [app.client, app.report]);
  const loadDisplays = useCallback(async () => {
    try {
      const data = await app.client.read<{ outputs: Output[] }>('display_modes');
      setOutputs(data.outputs);
      setDisplayError('');
    } catch (error) {
      setDisplayError(error instanceof Error ? error.message : 'Display modes could not be read.');
    }
  }, [app.client]);
  useEffect(() => {
    void load();
    void loadDisplays();
  }, [load, loadDisplays]);
  const changed = settings
    ? Object.fromEntries(
        Object.entries(values).filter(([key, value]) => value !== settings.settings[key]),
      )
    : {};
  const conflict =
    values.REFRESH_DISPLAY_DPMS === '1' &&
    (values.WAKE_DISPLAY === '1' || values.REFRESH_DISPLAY_MODE === '1');
  const modeRisk = values.REFRESH_DISPLAY_MODE === '1';
  const modeChoices = {
    output: values.KSCREEN_OUTPUT,
    temporary: values.KSCREEN_TEMP_MODE,
    expected: values.KSCREEN_RETURN_MODE || '',
  };
  const preview = async () => app.client.read<Plan>('display_cycle_preview', modeChoices);
  async function save() {
    if (!settings || !Object.keys(changed).length) return;
    try {
      const plan = modeRisk ? await preview() : null;
      app.confirm({
        title: 'Save your preferences?',
        description: modeRisk
          ? settings.hdmi_warning
          : 'These preferences apply to the next resume. The current display and Steam session stay as they are until a routine or test runs.',
        summary:
          plan?.summary ||
          Object.entries(changed)
            .map(
              ([key, value]) =>
                `${settings.fields.find((field) => field.key === key)?.label || key}: ${value === '1' ? 'On' : value === '0' ? 'Off' : value || 'Any current timing'}`,
            )
            .join('\n'),
        button: modeRisk ? 'Accept HDMI risk & save' : 'Save preferences',
        danger: modeRisk,
        onConfirm: async () => {
          const result = await app.run<Settings>(
            'settings_save',
            {
              changes: changed,
              revision: settings.settings_revision,
              ...(plan ? { accept_hdmi_risk: true, display_review: plan.review } : {}),
            },
            'Save preferences',
          );
          if (result) {
            setSettings(result);
            setValues(result.settings);
            setRiskAccepted(false);
            await app.refresh();
          }
        },
      });
    } catch (error) {
      app.report(error);
    }
  }
  async function testMode() {
    if (!settings) return;
    try {
      const plan = await preview();
      app.confirm({
        title: 'Test this temporary display mode?',
        description: settings.hdmi_warning,
        summary: plan.summary,
        danger: true,
        button: 'Accept HDMI risk & test',
        onConfirm: async () => {
          const result = await app.run(
            'display_cycle',
            {
              ...modeChoices,
              review: plan.review,
              confirm: true,
              accept_hdmi_risk: true,
              ...(app.target ? { target: app.target } : {}),
            },
            'Test temporary display mode',
          );
          if (result) await loadDisplays();
        },
      });
    } catch (error) {
      app.report(error);
    }
  }
  return (
    <>
      <Heading
        eyebrow="MAKE IT YOURS"
        title="Your play routine."
        actions={
          <button
            className="button secondary"
            disabled={loading}
            onClick={() => {
              void load();
              void loadDisplays();
            }}
          >
            <Icon name="refresh" />
            Reload settings
          </button>
        }
      >
        Choose what happens when your PC wakes. Your preferences stay on this PC.
      </Heading>
      {loading ? (
        <Loader label="Reading your saved preferences…" />
      ) : settings ? (
        <>
          <div className="settings-grid">
            {[...new Set(settings.fields.map((field) => field.group))].map((group) => (
              <section className="panel settings-group" key={group}>
                <h2>{group}</h2>
                {settings.fields
                  .filter((field) => field.group === group)
                  .map((field) => (
                    <SettingInput
                      key={field.key}
                      field={field}
                      value={values[field.key] || ''}
                      values={values}
                      outputs={outputs}
                      setValue={(value) => {
                        setValues({ ...values, [field.key]: value });
                        setRiskAccepted(false);
                      }}
                    />
                  ))}
              </section>
            ))}
          </div>
          {conflict && (
            <Notice tone="warning" title="Choose one display recovery method.">
              Screen power refresh cannot run together with screen power-on or display mode cycling.
              Turn off the other choices before saving.
            </Notice>
          )}
          {modeRisk && (
            <Notice tone="warning" title="Review the HDMI risk before saving.">
              <p>{settings.hdmi_warning}</p>
              <label className="check-field">
                <input
                  type="checkbox"
                  checked={riskAccepted}
                  onChange={(event) => setRiskAccepted(event.target.checked)}
                />
                <span>I have reviewed this risk and prepared the connected audio equipment.</span>
              </label>
            </Notice>
          )}
          <div className="settings-save">
            <span>
              {Object.keys(changed).length
                ? `${Object.keys(changed).length} unsaved preference${Object.keys(changed).length === 1 ? '' : 's'}`
                : 'Preferences are up to date.'}
            </span>
            <button
              className="button primary"
              disabled={
                !app.canChange ||
                !Object.keys(changed).length ||
                conflict ||
                (modeRisk && !riskAccepted)
              }
              onClick={() => {
                void save();
              }}
            >
              Review & save preferences
            </button>
          </div>
          <details className="details advanced-display">
            <summary>Display modes & a temporary test</summary>
            <p>
              This advanced test changes one output’s timing for two seconds, then attempts to
              restore its original timing. Confirm picture, HDMI audio, HDR, VRR, color, refresh
              rate, and other displays yourself afterward.
            </p>
            {displayError ? (
              <Notice tone="warning">{displayError}</Notice>
            ) : (
              <div className="display-list">
                {outputs.map((output) => (
                  <div key={output.name}>
                    <strong>{output.name}</strong>
                    <span>{output.current_timing}</span>
                    <small>{output.modes.length} available timings</small>
                  </div>
                ))}
              </div>
            )}
            <div className="button-row">
              <button
                className="button secondary"
                onClick={() => {
                  void loadDisplays();
                }}
              >
                Refresh display modes
              </button>
              <button
                className="button secondary"
                disabled={!app.canChange || !outputs.length}
                onClick={() => {
                  void testMode();
                }}
              >
                Review temporary mode test
              </button>
            </div>
          </details>
        </>
      ) : (
        <Notice tone="warning">
          Settings could not be loaded. The saved file is preserved. Use Help & recovery to inspect
          the current state.
        </Notice>
      )}
      <ConsoleSetup />
      <QuiverLayout />
      <AutomationControls />
      <ShortcutTools />
    </>
  );
}

function SettingInput({
  field,
  value,
  values,
  outputs,
  setValue,
}: {
  field: SettingField;
  value: string;
  values: Record<string, string>;
  outputs: Output[];
  setValue: (value: string) => void;
}) {
  const id = `setting-${field.key}`;
  if (field.type === 'boolean')
    return (
      <div className="setting-row">
        <label htmlFor={id}>
          <strong>{field.label}</strong>
          <small>{descriptions[field.key]}</small>
        </label>
        <input
          className="switch"
          type="checkbox"
          role="switch"
          id={id}
          checked={value === '1'}
          onChange={(event) => setValue(event.target.checked ? '1' : '0')}
        />
      </div>
    );
  const output = outputs.find((output) => output.name === values.KSCREEN_OUTPUT);
  let options = field.options;
  if (field.key === 'KSCREEN_OUTPUT' && outputs.length)
    options = outputs.map((output) => ({
      value: output.name,
      label: `${output.name} · ${output.current_timing}`,
    }));
  else if (['KSCREEN_TEMP_MODE', 'KSCREEN_RETURN_MODE'].includes(field.key) && output)
    options = [
      ...(field.key === 'KSCREEN_RETURN_MODE' ? [{ value: '', label: 'Any current timing' }] : []),
      ...output.modes.map((mode) => ({
        value: mode.timing,
        label: mode.timing + (mode.id === output.current ? ' · current' : ''),
      })),
    ];
  if (options && !options.some((option) => option.value === value))
    options = [{ value, label: value ? `${value} · saved value` : 'Choose a value' }, ...options];
  return (
    <label className="field" htmlFor={id}>
      <span>{field.label}</span>
      {options ? (
        <select id={id} value={value} onChange={(event) => setValue(event.target.value)}>
          {options.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      ) : (
        <input
          id={id}
          type={field.type === 'integer' ? 'number' : 'text'}
          min={field.minimum}
          max={field.maximum}
          maxLength={80}
          value={value}
          onChange={(event) => setValue(event.target.value)}
        />
      )}
      <small>{descriptions[field.key]}</small>
    </label>
  );
}

export function AutomationControls() {
  const app = useApp(),
    listener = serviceState(app.status, 'listener'),
    receiver = serviceState(app.status, 'receiver'),
    startup = statusPart(app.status, 'startup');
  const [devices, setDevices] = useState<Device[]>([]),
    [choice, setChoice] = useState(''),
    [trigger, setTrigger] = useState('xbox');
  const [recovery, setRecovery] = useState('');
  const load = useCallback(async () => {
    const results = await Promise.allSettled([
      app.client
        .read<Devices>('devices')
        .then((data) =>
          setDevices(
            data.usb.filter(
              (device) => device.target.kind === 'usb' && device.target.id.startsWith('2dc8:'),
            ),
          ),
        ),
      app.client.read('recovery_status').then((data) => setRecovery(text(data.summary))),
    ]);
    for (const result of results) if (result.status === 'rejected') app.report(result.reason);
  }, [app.client, app.report]);
  useEffect(() => {
    void load();
  }, [load]);
  const serviceAction = (
    title: string,
    description: string,
    action: string,
    parameters: Data,
    button: string,
  ) =>
    app.confirm({
      title,
      description,
      button,
      onConfirm: async () => {
        const result = await app.run(action, parameters, button);
        if (result) {
          await app.refresh();
          await load();
        }
      },
    });
  return (
    <section className="panel automation">
      <div className="section-heading">
        <div>
          <p className="eyebrow">READY NEXT TIME</p>
          <h2>Background helpers & recovery</h2>
        </div>
        <Icon name="shield" />
      </div>
      <p>These helpers belong to your desktop session and continue when this browser tab closes.</p>
      <div className="service-rows">
        <div className="service-row">
          <div>
            <strong>Resume helper</strong>
            <small>
              {listener.active ? 'Running' : listener.state} ·{' '}
              {listener.enabled ? 'Starts at login' : 'Not enabled for login'}
            </small>
          </div>
          <button
            className="button secondary small"
            disabled={!app.canChange}
            onClick={() =>
              serviceAction(
                listener.active || listener.enabled
                  ? 'Stop the resume helper?'
                  : 'Enable the resume helper?',
                listener.active || listener.enabled
                  ? 'Automatic display and Steam actions will stop until you enable the helper again.'
                  : 'Run the saved display and Steam routine when this desktop resumes. The app checks for conflicting existing hooks.',
                'listener',
                { enabled: !(listener.active || listener.enabled) },
                listener.active || listener.enabled ? 'Stop resume helper' : 'Enable resume helper',
              )
            }
          >
            {listener.active || listener.enabled ? 'Stop helper' : 'Enable helper'}
          </button>
        </div>
        <div className="service-row">
          <div>
            <strong>Controller TV shortcut</strong>
            <small>
              {receiver.active ? 'Watching the chosen receiver' : receiver.state} ·{' '}
              {receiver.enabled ? 'Starts at login' : 'Not enabled for login'}
            </small>
          </div>
          {(receiver.active || receiver.enabled) && (
            <button
              className="button secondary small"
              disabled={!app.canChange}
              onClick={() =>
                serviceAction(
                  'Stop the controller TV shortcut?',
                  'Stop watching the receiver. Its USB wake settings and personal label will be preserved.',
                  'receiver',
                  { enabled: false },
                  'Stop controller shortcut',
                )
              }
            >
              Stop shortcut
            </button>
          )}
        </div>
      </div>
      <details className="details">
        <summary>Choose the receiver shortcut manually</summary>
        <p>
          Guided setup checks the recommended trigger. Use these controls when deliberately choosing
          another detected receiver or trigger.
        </p>
        <label className="field">
          <span>Receiver</span>
          <select value={choice} onChange={(event) => setChoice(event.target.value)}>
            <option value="">Choose a detected receiver</option>
            {devices.map((device) => (
              <option value={targetKey(device.target)} key={targetKey(device.target)}>
                {deviceName(device)} · {targetLabel(device.target)}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span>When to refresh the TV</span>
          <select value={trigger} onChange={(event) => setTrigger(event.target.value)}>
            <option value="xbox">First Xbox/Guide/Home tap after connection</option>
            <option value="connect">When the controller connects</option>
          </select>
        </label>
        <button
          className="button secondary"
          disabled={!app.canChange || !choice}
          onClick={() => {
            const device = devices.find((device) => targetKey(device.target) === choice);
            if (device?.target.kind === 'usb')
              serviceAction(
                'Enable this controller TV shortcut?',
                `Watch ${targetLabel(device.target)} and request a TV refresh ${trigger === 'xbox' ? 'on the first standalone Xbox/Guide/Home tap after connection' : 'when the controller connects'}. Every screen goes off for two seconds and HDMI audio may briefly cut out. Check the physical result after applying.`,
                'receiver',
                { enabled: true, id: device.target.id, port: device.target.port, trigger },
                'Enable controller shortcut',
              );
          }}
        >
          Review receiver shortcut
        </button>
      </details>
      <div className="recovery-box">
        <h3>Keep this setup after login</h3>
        <p>
          {startup.enabled === true
            ? 'Login recovery is enabled.'
            : 'Save the current managed setup so it can be restored when you sign in.'}
        </p>
        {!!startup.error && <Notice tone="warning">{text(startup.error)}</Notice>}
        <div className="button-row">
          <button
            className="button secondary"
            disabled={!app.canChange}
            onClick={() =>
              serviceAction(
                'Save this setup for next login?',
                'Save the current managed settings and helpers for login recovery. Later managed changes will keep the saved setup in sync.',
                'startup',
                { operation: 'enable', confirm: true },
                'Save setup for login',
              )
            }
          >
            Save setup for login
          </button>
          <button
            className="button secondary"
            disabled={!app.canChange || startup.saved === false}
            onClick={() =>
              serviceAction(
                'Restore the saved setup?',
                'Reapply the last saved managed settings and helpers after checking their current state. Review the saved summary below first.',
                'startup',
                { operation: 'restore', confirm: true },
                'Restore saved setup',
              )
            }
          >
            Restore saved setup
          </button>
          {startup.enabled === true && (
            <button
              className="text-button"
              disabled={!app.canChange}
              onClick={() =>
                serviceAction(
                  'Turn off login recovery?',
                  'Stop automatic repair at login. This does not remove the controller label or its test history.',
                  'startup',
                  { operation: 'disable', confirm: true },
                  'Disable login recovery',
                )
              }
            >
              Disable login recovery
            </button>
          )}
        </div>
        {recovery && <Details title="Saved setup details" value={recovery} />}
      </div>
    </section>
  );
}

const COMMUNITY_KEY = 'Ctrl+Alt+Shift+R';

export function ShortcutTools({
  compact = false,
  onStart,
}: {
  compact?: boolean;
  onStart?: () => void;
}) {
  const app = useApp(),
    [key, setKey] = useState(COMMUNITY_KEY),
    [data, setData] = useState<Data | null>(null),
    [loading, setLoading] = useState(false),
    [mappingOpen, setMappingOpen] = useState(false);
  const inspection = useRef(0);
  const remember = useCallback((result: Data) => {
    setData(result);
    if (result.state === 'installed' && /^Ctrl\+Alt\+Shift\+[A-Z]$/.test(text(result.key)))
      setKey(text(result.key));
  }, []);
  const inspect = useCallback(async () => {
    const request = ++inspection.current;
    setLoading(true);
    try {
      const result = await app.client.read('shortcut_inspect', { key });
      if (request !== inspection.current) return null;
      remember(result);
      return result;
    } catch (error) {
      if (request === inspection.current) app.report(error);
      return null;
    } finally {
      if (request === inspection.current) setLoading(false);
    }
  }, [app.client, app.report, key, remember]);
  useEffect(() => {
    if (!compact) void inspect();
    return () => {
      inspection.current++;
    };
  }, [compact, inspect]);
  const prepare = async (route: 'community' | 'manual') => {
    // Recheck the live binding before review, even if the panel is already open.
    const current = await inspect();
    if (!current || !['available', 'installed'].includes(text(current.state))) return;
    const reviewedKey = text(current.key);
    if (!/^Ctrl\+Alt\+Shift\+[A-Z]$/.test(reviewedKey)) {
      app.report(
        new Error('The desktop shortcut could not be confirmed. Check its current state.'),
      );
      return;
    }
    const community = route === 'community';
    if (community && reviewedKey !== COMMUNITY_KEY) {
      app.report(new Error(`Plasma uses ${reviewedKey}. Set up this shortcut manually in Steam.`));
      return;
    }
    const reviewedTarget = app.target ? { ...app.target } : null;
    const installed = current.state === 'installed';
    const desktop = installed
      ? `${reviewedKey} is already registered in Plasma.`
      : `Register ${reviewedKey} in Plasma.`;
    app.confirm({
      title: community
        ? 'Preview the PudgyPad layout in Steam?'
        : 'Set up the TV shortcut manually?',
      description: community
        ? `${desktop} Ask Steam to preview the layout. Applying it replaces your entire Guide Button Chord Layout. Save any custom chords first. Check the controller and bindings before choosing Apply Layout in Steam.`
        : `${desktop} Open Steam’s settings. You will still assign Xbox/Guide/Home + X to those keys and save the layout in Steam.`,
      button: community
        ? 'Open community layout'
        : installed
          ? 'Open Steam'
          : 'Prepare shortcut & open Steam',
      onConfirm: async () => {
        // A late inspection must not erase an installed shortcut or its
        // partial-success message while the Steam request is in progress.
        inspection.current++;
        setLoading(false);
        onStart?.();
        const result = await app.run(
          'shortcut_prepare',
          {
            key: reviewedKey,
            confirm: true,
            ...(community ? { community_layout: true } : {}),
            ...(reviewedTarget ? { target: reviewedTarget } : {}),
          },
          'Prepare TV shortcut and open Steam',
        );
        if (result) {
          remember(result);
          if (result.state === 'installed') setMappingOpen(!community);
        } else {
          await inspect();
        }
      },
    });
  };
  const install = () =>
    app.confirm({
      title: 'Add the TV refresh shortcut?',
      description: `Register ${key} in Plasma so you can refresh the TV again without reconnecting the controller. This creates the keyboard shortcut; the Xbox/Guide/Home + X assignment is completed in Steam.`,
      button: 'Install desktop shortcut',
      onConfirm: async () => {
        inspection.current++;
        setLoading(false);
        onStart?.();
        const result = await app.run(
          'shortcut_install',
          { key, confirm: true },
          'Install TV refresh shortcut',
        );
        if (result) remember(result);
      },
    });
  const offerLayout = key === COMMUNITY_KEY;
  const disabled =
    !app.canChange ||
    loading ||
    (data !== null && !['available', 'installed'].includes(text(data.state)));
  const content = (
    <>
      <p>
        Hold your controller’s center button (Xbox/Guide/Home) and tap X to refresh the TV again
        without reconnecting. The first Guide tap after connecting still works on its own with the
        default helper.
      </p>
      {!compact && (
        <p className="subtle">
          Using a PudgyPad Pro 3 layout? Skip this step. Home + X already refreshes the TV.
        </p>
      )}
      <p className="subtle">
        Keep the PC awake. By default, the shortcut turns all screens off for two seconds and back
        on. HDMI audio can briefly pause.
      </p>
      <p className="subtle">
        <strong>Want to switch TV inputs?</strong> Optional HDMI Slap requires a separate
        Pulse-Eight USB-CEC adapter. In a terminal, run <code>pudgypad cec status</code> to check
        requirements and <code>pudgypad cec setup</code> to try it. Only enable it if the TV
        switches to the PC.
      </p>
      <div className="shortcut-layout">
        <label className="field">
          <span>Keyboard shortcut</span>
          <select
            value={key}
            disabled={loading || data?.state === 'installed'}
            onChange={(event) => {
              setKey(event.target.value);
              setData(null);
            }}
          >
            {Array.from('ABCDEFGHIJKLMNOPQRSTUVWXYZ').map((letter) => (
              <option key={letter} value={`Ctrl+Alt+Shift+${letter}`}>
                Ctrl + Alt + Shift + {letter}
              </option>
            ))}
          </select>
        </label>
        <button
          className="button secondary"
          disabled={loading || !app.canChange}
          onClick={() => {
            void inspect();
          }}
        >
          {loading ? 'Checking…' : 'Check again'}
        </button>
      </div>
      {data && (
        <Notice
          tone={
            (data.state === 'installed' || data.state === 'available') &&
            data.steam_requested !== false
              ? 'info'
              : 'warning'
          }
        >
          {text(data.message)}
        </Notice>
      )}
      {offerLayout ? (
        <p>
          The <strong>PudgyPad community layout</strong> maps Guide + X to the default keys. Enable
          Guide Button Chords in Steam Settings → Controller. Save your current Guide Button Chord
          Layout first. Applying the preset in Steam replaces all its chords. To keep your other
          chords, choose <strong>Set up manually</strong>.
        </p>
      ) : (
        <p className="subtle">
          The community layout uses R. Map your chosen letter manually in Steam.
        </p>
      )}
      <div className="button-row">
        {offerLayout && (
          <button
            className="button primary"
            disabled={disabled}
            onClick={() => void prepare('community')}
          >
            Open PudgyPad layout in Steam
          </button>
        )}
        <button
          className={offerLayout ? 'button secondary' : 'button primary'}
          disabled={disabled}
          onClick={() => void prepare('manual')}
        >
          {offerLayout
            ? 'Set up manually'
            : data?.steam_requested === false
              ? 'Try opening Steam again'
              : data?.state === 'installed'
                ? 'Open Steam to map Xbox/Guide/Home + X'
                : 'Prepare shortcut & open Steam'}
        </button>
      </div>
      {data?.state === 'installed' && (
        <>
          <p>
            <strong>Desktop shortcut ready.</strong> Remove it before choosing another key.
          </p>
          <details className="details">
            <summary>Test shortcut</summary>
            <p>
              Keep the PC awake. Press <kbd>{key.split('+').join(' + ')}</kbd> on the keyboard. Once
              the picture returns, hold Xbox/Guide/Home and tap X with Steam running. Check that the
              same TV action happens once and audio returns.
              {compact && ' Record the result under Controller shortcut in Test & finish.'}
            </p>
            <p>
              If only the keyboard works, turn on{' '}
              <strong>Enable Guide Button Chords for controllers</strong> in Steam Settings →
              Controller. Check the layout for the connected controller or use the manual steps
              below.
            </p>
          </details>
        </>
      )}
      <details
        className="details steam-mapping"
        open={mappingOpen}
        onToggle={(event) => setMappingOpen(event.currentTarget.open)}
      >
        <summary>Manual setup in Steam</summary>
        <p>
          After preparing the desktop shortcut above, map Xbox/Guide/Home + X to{' '}
          <kbd>{key.split('+').join(' + ')}</kbd> in Steam. If you stop here, the installed keyboard
          shortcut still works by itself.
        </p>
        <ol>
          <li>
            In Steam Settings, choose <strong>Controller</strong> and scroll down.
            <img
              src="/assets/steam-controller.webp"
              alt="Steam Settings with Controller selected in the sidebar"
              loading="lazy"
              width="100%"
            />
          </li>
          <li>
            Turn on <strong>Enable Guide Button Chords for controllers</strong>. Under Non-Game
            Controller Layouts, choose <strong>Edit</strong> beside Guide Button Chord Layout.
            <img
              src="/assets/steam-chords.webp"
              alt="Guide Button Chords enabled and Edit beside Guide Button Chord Layout"
              loading="lazy"
              width="100%"
            />
          </li>
          <li>
            Open <strong>Edit Layout → Buttons</strong>. Check X first. If you want to keep its
            action, use an unused button instead. Choose Keyboard → Right Shift for Command 1.
          </li>
          <li>
            Open the gear beside Command 1. Choose <strong>Add sub command</strong> directly below
            Add extra command. Select the new row and choose Keyboard → Alt.
            <img
              src="/assets/steam-menu.webp"
              alt="X gear menu with Add sub command directly below Add extra command"
              loading="lazy"
              width="100%"
            />
          </li>
          <li>
            Return to the same gear twice more. Add Control, then <kbd>{key.slice(-1)}</kbd>. If
            Right Shift disappears, restore it and select the new row. Leave Cycle Commands off.
            Expand X and check for one Command 1 and three indented Sub Command rows. The example
            shows R. Use the letter shown above for your shortcut.
            <img
              src="/assets/steam-binding.webp"
              alt="X expanded with Right Shift, Alt, Control and R under Command 1"
              loading="lazy"
              width="100%"
            />
          </li>
          <li>
            This refreshes the picture after the PC wakes. Set up USB wake separately. Save the
            layout. With Steam running, hold <strong>Xbox/Guide/Home</strong> and tap{' '}
            <strong>X</strong> (or your chosen button), then record whether the TV picture recovered
            in the setup wizard.
          </li>
        </ol>
        <p>
          PudgyPad prepares the desktop shortcut. Assigning and saving the controller buttons is a
          separate step in Steam. Steam’s wording and available controls may vary by installation
          and controller.
        </p>
      </details>
      <details className="details">
        <summary>Desktop shortcut options</summary>
        <p>Set up the keyboard shortcut on its own, or remove PudgyPad’s desktop assignment.</p>
        <div className="button-row">
          <button
            className="button secondary"
            disabled={!app.canChange || loading || !data || data.state !== 'available'}
            onClick={install}
          >
            Install desktop shortcut
          </button>
          {data?.state === 'installed' && (
            <button
              className="text-button danger-text"
              disabled={!app.canChange || loading}
              onClick={() =>
                app.confirm({
                  title: 'Remove the TV refresh shortcut?',
                  description:
                    'Remove PudgyPad’s managed Plasma shortcut. Any Steam Input chord you assigned remains yours to edit in Steam.',
                  button: 'Remove shortcut',
                  onConfirm: async () => {
                    inspection.current++;
                    setLoading(false);
                    onStart?.();
                    const result = await app.run(
                      'shortcut_remove',
                      { confirm: true },
                      'Remove TV refresh shortcut',
                    );
                    if (result) {
                      remember(result);
                      setMappingOpen(false);
                    }
                  },
                })
              }
            >
              Remove shortcut
            </button>
          )}
        </div>
      </details>
    </>
  );
  return compact ? (
    <details
      className="details shortcut-section"
      onToggle={(event) => {
        if (event.target === event.currentTarget && event.currentTarget.open && !data && !loading)
          void inspect();
      }}
    >
      <summary>Optional: repeat TV refresh with Xbox/Guide/Home + X</summary>
      {content}
    </details>
  ) : (
    <section className="panel shortcut-section">
      <h2>TV refresh shortcut</h2>
      {content}
    </section>
  );
}

interface BluetoothPanelProps {
  modelId: string;
  initialAdapter?: string;
  onAdapterChange: (adapter: string) => void;
  onConnected: (target: Target) => Promise<void>;
  onRefresh?: () => Promise<void>;
}

export function BluetoothPanel(props: BluetoothPanelProps) {
  return (
    <section className="bluetooth-pairing" aria-label="Bluetooth pairing">
      <BluetoothPairing wizard={props} />
    </section>
  );
}

function BluetoothPairing({ wizard }: { wizard?: BluetoothPanelProps }) {
  const app = useApp(),
    [data, setData] = useState<Bluetooth | null>(null),
    [choice, setChoice] = useState(wizard?.initialAdapter || ''),
    [loading, setLoading] = useState(true),
    [scanned, setScanned] = useState(false),
    [trust, setTrust] = useState(false);
  const generation = useRef(0),
    reported = useRef<string | null>(null);
  const read = useCallback(
    async (radio?: string) => {
      const request = ++generation.current;
      setLoading(true);
      setScanned(false);
      try {
        const result = await app.client.read<Bluetooth>(
          'bluetooth_devices',
          radio ? { adapter: radio } : {},
        );
        if (request !== generation.current) return;
        setData(result);
        // Never silently switch radios if the chosen one disappears.
        setChoice(
          (current) =>
            current ||
            result.adapters.find((item) => item.is_default)?.adapter ||
            result.adapters[0]?.adapter ||
            '',
        );
      } catch (error) {
        if (request !== generation.current) return;
        setData(null);
        app.report(error);
      } finally {
        if (request === generation.current) setLoading(false);
      }
    },
    [app.client, app.report],
  );
  useEffect(() => {
    void read();
    return () => {
      generation.current++;
    };
  }, [read]);
  const selectedAdapter = data?.adapters.find((item) => item.adapter === choice);
  const adapter = selectedAdapter?.adapter || '';
  useEffect(() => {
    if (!wizard || (loading && !data) || reported.current === adapter) return;
    reported.current = adapter;
    wizard.onAdapterChange(adapter);
  }, [adapter, data, loading, wizard]);
  const busy = loading || app.connection.pending.length > 0;
  const powerOn = () => {
    if (!selectedAdapter || selectedAdapter.powered) return;
    const request = generation.current;
    const { address, name } = selectedAdapter;
    app.confirm({
      title: 'Turn on Bluetooth?',
      description: 'Other paired devices may reconnect. You can turn this radio off in desktop Bluetooth settings.',
      summary: [name, adapter, address].filter(Boolean).join(' · '),
      button: 'Turn on Bluetooth',
      onConfirm: async () => {
        if (generation.current !== request) return;
        await app.run(
          'bluetooth_power_on',
          { adapter, address, confirm: true },
          'Turn on Bluetooth',
        );
        if (generation.current === request) await Promise.all([read(), wizard?.onRefresh?.()]);
      },
    });
  };
  const scan = async () => {
    const request = ++generation.current;
    const result = await app.run<Bluetooth>(
      'bluetooth_scan',
      { adapter, seconds: 10 },
      'Look for Bluetooth controllers',
    );
    if (result && request === generation.current) {
      setData(result);
      setScanned(true);
    }
  };
  const connect = (device: Device) => {
    const pair = !device.paired;
    const request = generation.current;
    app.confirm({
      title: `${pair ? 'Pair' : device.connected ? 'Update trust for' : 'Connect'} ${deviceName(device)}?`,
      description: `${targetLabel(device.target)}. ${pair ? 'Keep the controller in pairing mode and follow any approval shown by your desktop.' : 'Use this exact Bluetooth controller and adapter.'}${trust ? ' Mark it trusted so this PC can reconnect to it.' : ' Its existing trust setting will be kept.'}`,
      button: pair
        ? 'Pair & connect'
        : device.connected
          ? 'Apply trust choice'
          : 'Connect controller',
      onConfirm: async () => {
        if (request !== generation.current) return;
        const result = await app.run<{ device: Device }>(
          'bluetooth_connect',
          { adapter, address: device.address, pair, trust, confirm: true },
          pair ? 'Pair Bluetooth controller' : 'Connect Bluetooth controller',
        );
        if (!result || request !== generation.current) return;
        const connected = result.device;
        if (
          !connected?.paired ||
          !connected.connected ||
          targetKey(connected.target) !== targetKey(device.target)
        ) {
          app.report(
            new Error(
              'Could not confirm this controller on the selected adapter. Refresh Bluetooth and try again.',
            ),
          );
          return;
        }
        if (wizard) {
          setTrust(false);
          await Promise.all([read(adapter), wizard.onConnected(connected.target)]);
        } else {
          app.setTarget(connected.target);
          await read(adapter);
        }
      },
    });
  };
  const refresh = (
    <button
      className="button secondary"
      disabled={busy}
      onClick={() => {
        void read();
        void wizard?.onRefresh?.();
      }}
    >
      <Icon name="refresh" />
      {wizard ? 'Refresh Bluetooth' : 'Refresh'}
    </button>
  );
  // Guided setup shows connected gamepads separately after Linux verifies the input type.
  const devices = data?.devices.filter(
    (device) =>
      device.adapter === adapter &&
      (!wizard || !device.connected || !device.paired || (trust && !device.trusted)),
  );
  return (
    <>
      {!wizard && (
        <Heading eyebrow="A LITTLE LESS CABLE" title="Go wireless." actions={refresh}>
          Put your controller in pairing mode, look for it below, and pair the exact device you
          recognize.
        </Heading>
      )}
      <div className="bluetooth-toolbar panel">
        <label className="field">
          <span>Bluetooth adapter</span>
          <select
            aria-label="Bluetooth adapter"
            value={adapter}
            onChange={(event) => {
              const radio = event.target.value;
              setChoice(radio);
              setTrust(false);
              void read(radio);
            }}
            disabled={busy || !data?.adapters.length}
          >
            <option value="" disabled>
              Choose an adapter
            </option>
            {data?.adapters.map((item) => (
              <option key={item.adapter} value={item.adapter}>
                {item.name ? item.name + ' · ' : ''}
                {item.adapter}
                {item.is_default ? ' · default' : ''}
              </option>
            ))}
          </select>
          {selectedAdapter?.usb_port && selectedAdapter.usb_id && (
            <small>
              USB {selectedAdapter.usb_port} · {selectedAdapter.usb_id}
            </small>
          )}
        </label>
        <div>
          {selectedAdapter && (
            <span className={`badge ${selectedAdapter.powered ? 'good' : 'warn'}`}>
              {selectedAdapter.powered ? 'Bluetooth is on' : 'Bluetooth is off'}
            </span>
          )}
          {selectedAdapter && !selectedAdapter.powered ? (
            <button className="button primary" disabled={busy || !app.canChange} onClick={powerOn}>
              <Icon name="power" /> Turn on Bluetooth
            </button>
          ) : (
            <button
              className="button primary"
              disabled={
                busy || !app.canChange || !selectedAdapter?.powered || !selectedAdapter.is_default
              }
              onClick={() => {
                void scan();
              }}
            >
              <Icon name="search" />
              Look for controllers
            </button>
          )}
        </div>
        {wizard && refresh}
      </div>
      {!loading && !selectedAdapter && (
        <Notice tone="warning">
          {!data
            ? 'Could not read Bluetooth devices.'
            : data.adapters.length
              ? 'That adapter is unavailable. Choose another adapter or reconnect it.'
              : 'No Bluetooth adapter found.'}{' '}
          Check Bluetooth in desktop settings or open Help &amp; recovery, then refresh.
        </Notice>
      )}
      {selectedAdapter && !selectedAdapter.is_default && (
        <Notice>
          To scan or start a new connection on this radio, make it the default in your desktop’s
          Bluetooth settings first. Connected devices on this radio can still be managed.
        </Notice>
      )}
      {wizard && selectedAdapter?.powered && selectedAdapter.is_default && (
        <p className="subtle">
          {wizard.modelId === 'nso-n64'
            ? 'To pair your N64 controller, unplug its 8BitDo receiver if connected. Hold SYNC until the player lights flash.'
            : 'To pair a new controller, put it in Bluetooth pairing mode.'}{' '}
          Choose <strong>Look for controllers</strong> and check the address before pairing.
        </p>
      )}
      {(!wizard || selectedAdapter?.powered) && (
        <label className="check-field">
          <input
            type="checkbox"
            disabled={busy}
            checked={trust}
            onChange={(event) => setTrust(event.target.checked)}
          />
          <span>
            Trust the controller I choose
            <small>
              Allow this PC to reconnect to it later. Only select devices you recognize.
            </small>
          </span>
        </label>
      )}
      {loading ? (
        <Loader label="Reading Bluetooth devices…" />
      ) : devices?.length ? (
        <div className="bluetooth-devices">
          {devices.map((device) => (
            <article className="panel bluetooth-device" key={targetKey(device.target)}>
              <div className="device-icon">
                <Icon name="bluetooth" />
              </div>
              <div>
                <h2>{deviceName(device)}</h2>
                <p className="subtle">
                  {device.address} · {device.adapter}
                </p>
                <div className="badge-row">
                  <span className={`badge ${device.connected ? 'good' : ''}`}>
                    {device.connected ? 'Connected' : device.paired ? 'Paired' : 'Nearby'}
                  </span>
                  {device.trusted && <span className="badge">Trusted</span>}
                </div>
              </div>
              <button
                className="button secondary"
                disabled={
                  busy ||
                  !app.canChange ||
                  !selectedAdapter?.powered ||
                  ((!device.connected || !device.paired) && !selectedAdapter.is_default) ||
                  (device.connected && device.paired && (!trust || device.trusted))
                }
                onClick={() => connect(device)}
              >
                {!device.paired ? 'Pair & connect' : device.connected ? 'Trust device' : 'Connect'}
              </button>
            </article>
          ))}
        </div>
      ) : !wizard ? (
        <Empty icon="bluetooth" title="Ready when your controller is.">
          Turn on pairing mode, then choose Look for controllers. If no adapter is available, open
          Help & recovery to check the Bluetooth tools.
        </Empty>
      ) : scanned && !data?.devices.length ? (
        <Notice>No devices found. Restart pairing mode and look for controllers again.</Notice>
      ) : null}
    </>
  );
}

export function BluetoothPage() {
  const app = useApp();
  return (
    <>
      <BluetoothPairing />
      <div className="panel next-step">
        <Icon name="controller" />
        <div>
          <h2>Connected? Give it a home.</h2>
          <p>Add a controller label, then choose its Bluetooth connection in guided setup.</p>
        </div>
        <button className="button primary" onClick={() => app.navigate('setup', null)}>
          Set up a controller <Icon name="arrow" />
        </button>
      </div>
      <details className="details">
        <summary>Pairing tips</summary>
        <p>
          Check the mode switch and the pairing instructions printed for your exact controller.
          Models can expose different input modes; a familiar name alone does not establish gamepad
          or wake support. If another device is already connected to it, disconnect that device
          before pairing here.
        </p>
        <p>
          The browser page does not speak to Bluetooth hardware directly. Your PC’s existing
          Bluetooth service owns pairing, and any authorization prompt appears on the desktop.
        </p>
      </details>
    </>
  );
}

export function HistoryPage() {
  const app = useApp(),
    [data, setData] = useState<Verification | null>(null),
    [loading, setLoading] = useState(false);
  const generation = useRef(0),
    currentTarget = useRef(targetKey(app.target));
  currentTarget.current = targetKey(app.target);
  const load = useCallback(async () => {
    const request = ++generation.current,
      key = targetKey(app.target);
    if (!app.target) {
      setData(null);
      setLoading(false);
      return;
    }
    setLoading(true);
    setData(null);
    try {
      const result = await app.client.read<Verification>('verification_history', {
        target: app.target,
      });
      if (generation.current === request && currentTarget.current === key) setData(result);
    } catch (error) {
      if (generation.current === request && currentTarget.current === key) app.report(error);
    } finally {
      if (generation.current === request && currentTarget.current === key) setLoading(false);
    }
  }, [app.target, app.client, app.report]);
  useEffect(() => {
    void load();
  }, [load]);
  return (
    <>
      <Heading
        eyebrow="WHAT ACTUALLY WORKED"
        title="Your test history."
        actions={
          <button
            className="button secondary"
            disabled={!app.target || loading}
            onClick={() => {
              void load();
            }}
          >
            <Icon name="refresh" />
            Refresh context
          </button>
        }
      >
        Dated observations for one connection at a time. If relevant settings or system context
        change, earlier results ask for a recheck.
      </Heading>
      <div className="panel history-selector">
        <SelectTarget
          profiles={app.profiles.profiles}
          target={app.target}
          onChange={app.setTarget}
        />
        {app.target && (
          <button
            className="button secondary"
            onClick={() => {
              void exportReport(app.client, app.target!)
                .then(() =>
                  app.message(
                    'Your report was downloaded. Review it before sharing; nothing was uploaded.',
                  ),
                )
                .catch(app.report);
            }}
          >
            <Icon name="download" />
            Download support report
          </button>
        )}
      </div>
      {loading ? (
        <Loader label="Checking recorded results against this setup…" />
      ) : !app.target ? (
        <Empty icon="history" title="Choose a controller to look back.">
          Link a detected connection in guided setup, then record the results you observe.
        </Empty>
      ) : data?.history.length ? (
        <>
          <section className="panel">
            <h2>Latest observations</h2>
            <div className="result-grid">
              {(Object.keys(CHECKS) as Check[]).map((check) => {
                const item = data.latest[check];
                return (
                  <div className="result-card" key={check}>
                    <Icon
                      name={
                        check === 'wake'
                          ? 'power'
                          : check === 'picture' || check === 'audio'
                            ? 'tv'
                            : 'controller'
                      }
                    />
                    <strong>{CHECKS[check]}</strong>
                    <span
                      className={`badge ${item?.answer === 'yes' && !item.stale ? 'good' : item?.answer === 'no' || item?.stale ? 'warn' : ''}`}
                    >
                      {item?.stale
                        ? 'Recheck after changes'
                        : item?.answer === 'yes'
                          ? 'Worked'
                          : item?.answer === 'no'
                            ? 'Needs attention'
                            : 'Not tested'}
                    </span>
                    <small>{dateLabel(item?.date)}</small>
                  </div>
                );
              })}
            </div>
          </section>
          <section className="panel">
            <h2>All recorded tests</h2>
            <HistoryList items={data.history} />
          </section>
        </>
      ) : (
        <Empty icon="history" title="A clean page for your next test.">
          No test observations have been saved for this connection yet. Open your controller’s setup
          to try input, wake, picture, and audio.
        </Empty>
      )}
      <Notice title="A report you control.">
        The downloaded JSON includes an allowlisted summary for the selected connection. It does not
        upload itself or include all nearby Bluetooth devices. Review it locally before sharing.
      </Notice>
    </>
  );
}

export function HelpPage() {
  const app = useApp(),
    [checks, setChecks] = useState<Data | null>(null),
    [dependencies, setDependencies] = useState<Plan | null>(null),
    [power, setPower] = useState<Data | null>(null),
    [decky, setDecky] = useState<Data | null>(null),
    [checkingDecky, setCheckingDecky] = useState(false),
    [loading, setLoading] = useState(true),
    [features, setFeatures] = useState(['core', 'usb', 'bluetooth', 'display']);
  const load = useCallback(async () => {
    setLoading(true);
    const results = await Promise.allSettled([
      app.client.read('system_checks').then(setChecks),
      app.client.read('power_on').then(setPower),
    ]);
    for (const result of results) if (result.status === 'rejected') app.report(result.reason);
    setLoading(false);
  }, [app.client, app.report]);
  useEffect(() => {
    void load();
  }, [load]);
  const checkDependencies = async () => {
    try {
      setDependencies(await app.client.read<Plan>('dependencies_check', { features }));
    } catch (error) {
      app.report(error);
    }
  };
  const report =
    checks && object(checks.report) ? checks.report : statusPart(app.status, 'diagnostics');
  const guidance = Array.isArray(report.guidance)
    ? report.guidance.filter((value): value is string => typeof value === 'string')
    : [];
  return (
    <>
      <Heading
        eyebrow="LET’S GET YOU BACK TO PLAY"
        title="A little help, right here."
        actions={
          <button
            className="button secondary"
            disabled={loading}
            onClick={() => {
              void load();
              void app.refresh();
            }}
          >
            <Icon name="refresh" />
            Run checks again
          </button>
        }
      >
        Start with the current state. Review a repair before changing anything.
      </Heading>
      {loading && !checks ? (
        <Loader label="Checking this PC…" />
      ) : (
        <section className="panel diagnostics">
          <div className="section-heading">
            <h2>This PC, at a glance</h2>
            <span className="badge">Local checks</span>
          </div>
          <dl className="system-facts">
            <div>
              <dt>System</dt>
              <dd>{text(report.distribution, 'Unknown')}</dd>
            </div>
            <div>
              <dt>Desktop</dt>
              <dd>
                {text(report.desktop, 'Unknown')} · {text(report.session, 'unknown')}
              </dd>
            </div>
            <div>
              <dt>Bluetooth service</dt>
              <dd>{text(report.bluez, 'Unknown')}</dd>
            </div>
            <div>
              <dt>Steam</dt>
              <dd>
                {report.native_steam
                  ? 'Native available'
                  : report.flatpak_steam
                    ? 'Flatpak available'
                    : 'Check installation'}
              </dd>
            </div>
          </dl>
          {guidance.length ? (
            <div className="guidance-list">
              {guidance.map((item) => (
                <Notice key={item}>{item}</Notice>
              ))}
            </div>
          ) : (
            <p className="subtle">
              No additional guidance was returned. Confirm hardware behavior with a real test.
            </p>
          )}
          <Details title="Detailed local diagnostics" value={report} />
        </section>
      )}
      <section className="panel dependencies">
        <h2>Check the tools this PC needs</h2>
        <p>
          Choose the features you use. PudgyPad will show missing packages and supported
          installation steps before asking for administrator approval.
        </p>
        <fieldset className="feature-choices">
          <legend>Features to check</legend>
          {[
            { value: 'core', label: 'Background helpers' },
            { value: 'usb', label: 'USB controllers' },
            { value: 'bluetooth', label: 'Bluetooth' },
            { value: 'display', label: 'Plasma TV tools' },
          ].map((feature) => (
            <label className="check-field" key={feature.value}>
              <input
                type="checkbox"
                checked={features.includes(feature.value)}
                onChange={(event) => {
                  setFeatures(
                    event.target.checked
                      ? [...features, feature.value]
                      : features.filter((item) => item !== feature.value),
                  );
                  setDependencies(null);
                }}
              />
              <span>{feature.label}</span>
            </label>
          ))}
        </fieldset>
        <button
          className="button secondary"
          disabled={!features.length}
          onClick={() => {
            void checkDependencies();
          }}
        >
          Check selected tools
        </button>
        {dependencies && (
          <div className="dependency-result">
            <Notice
              tone={dependencies.ready ? 'success' : 'info'}
              title={
                dependencies.ready ? 'These tools are available.' : 'Review the missing tools.'
              }
            >
              {dependencies.summary}
            </Notice>
            {!dependencies.ready && dependencies.can_install && (
              <button
                className="button primary"
                disabled={!app.canChange}
                onClick={() =>
                  app.confirm({
                    title: 'Install the reviewed tools?',
                    description:
                      'Your desktop may ask for administrator approval. Package choices are rechecked against the current PC before installation.',
                    summary: dependencies.summary,
                    button: 'Install reviewed tools',
                    onConfirm: async () => {
                      const result = await app.run<Plan>(
                        'dependencies_install',
                        {
                          features: dependencies.features || features,
                          review: dependencies.review,
                          confirm: true,
                        },
                        'Install missing tools',
                      );
                      if (result) {
                        setDependencies(result);
                        await load();
                      }
                    },
                  })
                }
              >
                Review & install tools
              </button>
            )}
          </div>
        )}
      </section>
      <AutomationControls />
      <section className="panel troubleshooting">
        <h2>Common questions</h2>
        <details open>
          <summary>The controller appears, but buttons do nothing.</summary>
          <p>
            Check the model’s mode switch, turn the controller on, and verify its exact connection
            in My controllers. A receiver can be present before controller input is available. Test
            in Steam and record the observed input result separately from USB detection.
          </p>
          <button className="text-button" onClick={() => app.navigate('controllers')}>
            Open my controllers <Icon name="arrow" />
          </button>
        </details>
        <details>
          <summary>Can I set up my controller over RDP or SSH?</summary>
          <p>
            Use the TV or monitor you’ll play on for setup and testing. Remote Desktop (RDP)
            can leave the PC at the sign-in screen, which may have control of the gamepad.
            An SSH session may also lack access. If you see “Permission denied,” unlock your
            desktop at the PC, reopen PudgyPad there and select the receiver again.
          </p>
        </details>
        <details>
          <summary>The PC wakes, but the TV stays black.</summary>
          <p>
            Wake, picture, and audio are separate tests. Check that the TV is on the correct input,
            then try a reviewed display refresh from your controller’s setup. Automatic TV refresh
            requires the supported Plasma Wayland session and display tools. Inspect the saved
            routine before trying advanced display mode changes.
          </p>
          <button className="text-button" onClick={() => app.navigate('settings')}>
            Review display preferences <Icon name="arrow" />
          </button>
        </details>
        <details>
          <summary>Steam opens twice after wake.</summary>
          <p>
            Another existing Steam sleep hook may also open Big Picture. Review the local
            diagnostics and choose one source for that action. Turn off PudgyPad’s Open Steam
            Big Picture preference if your existing hook already handles it.
          </p>
        </details>
        <details>
          <summary>The page disconnects or an action is interrupted.</summary>
          <p>
            Reopen PudgyPad from the desktop launcher. The page checks saved request IDs and
            never automatically repeats a change. If a result remains unknown, inspect the actual
            current state and acknowledge the request before deliberately starting another action.
          </p>
          <p>
            If the page reports an unreadable saved request ID, preserve the current setup and use
            the browser’s site-data tools for this local PudgyPad address only. After reviewing
            that no operation is still running, clear the damaged local site data and reopen the
            launcher. Clearing data is not a way to cancel a running action.
          </p>
        </details>
        <details>
          <summary>How do I move around the app?</summary>
          <p>
            Choose Size at the top for a larger interface. Tab and arrow keys move between controls;
            Enter activates them. A connected standard-mapped gamepad can use the D-pad or left
            stick to move, A to choose, and B to go back. Press a controller button while this page
            is active if the browser has not exposed it yet. Keyboard and pointer controls remain
            available.
          </p>
        </details>
        <details>
          <summary>Can I close this tab?</summary>
          <p>
            Yes. Applied settings, device labels, and test history belong to the local app.
            Background helpers do not depend on the page staying open. A submitted change keeps its
            own request ID; reopen the app to check its outcome.
          </p>
        </details>
      </section>
      <WakeResearch />
      <section className="panel">
        <h2>Starting the PC from full shutdown</h2>
        <p>
          Sleep wake and power-on from shutdown are different capabilities. Motherboard firmware,
          USB standby power, and the connection determine what can work.
        </p>
        {power && (
          <Details
            title="Read this PC’s motherboard guidance"
            value={text(power.guidance) || humanSummary(power)}
          />
        )}
        <p className="subtle">
          PudgyPad reports guidance and does not change firmware settings. A software check
          cannot establish physical shutdown wake.
        </p>
      </section>
      <section className="panel">
        <h2>Optional: Decky companion</h2>
        <p>
          Check an existing Decky Loader and PudgyPad plugin installation when you use that
          companion. This optional check is separate from your controller setup.
        </p>
        <button
          className="button secondary"
          disabled={checkingDecky}
          onClick={async () => {
            setCheckingDecky(true);
            try {
              setDecky(await app.client.read('decky_check'));
            } catch (error) {
              app.report(error);
            } finally {
              setCheckingDecky(false);
            }
          }}
        >
          {checkingDecky ? 'Checking Decky…' : 'Check Decky'}
        </button>
        {decky && (
          <>
            <Notice>{text(decky.summary)}</Notice>
            <Details title="Optional companion details" value={decky.report} />
          </>
        )}
      </section>
      <section className="panel">
        <h2>Share a focused support report</h2>
        <p>
          Choose a controller to export its allowed diagnostic fields and recorded observations.
          Review the JSON before sharing it with anyone.
        </p>
        <SelectTarget
          profiles={app.profiles.profiles}
          target={app.target}
          onChange={app.setTarget}
        />
        <button
          className="button secondary"
          disabled={!app.target}
          onClick={() => {
            if (app.target)
              void exportReport(app.client, app.target)
                .then(() => app.message('Report downloaded locally. Nothing was uploaded.'))
                .catch(app.report);
          }}
        >
          <Icon name="download" />
          Download support report
        </button>
      </section>
    </>
  );
}
