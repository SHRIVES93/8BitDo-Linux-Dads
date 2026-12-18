import {
  Component,
  useCallback,
  useEffect,
  useRef,
  useState,
  useSyncExternalStore,
  type ReactNode,
} from 'react';
import { BrowserClient, type ClientState } from './client.js';
import {
  ColorPicker,
  ColorwayPicker,
  ConfirmDialog,
  Empty,
  Heading,
  Icon,
  Loader,
  ModelImage,
  Notice,
  ProfileCard,
  serviceState,
  statusPart,
  type Confirmation,
} from './components.js';
import { AppContext, type View } from './context.js';
import { installNavigation } from './navigation.js';
import { FirmwarePanel, WakeOptions, Wizard } from './Wizard.js';
import { BluetoothPage, HelpPage, HistoryPage, SettingsPage } from './pages.js';
import {
  dateLabel,
  object,
  text,
  type Catalog,
  type Data,
  type Profile,
  type Profiles,
  type Target,
} from './types.js';

export class ErrorBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  override state = { failed: false };
  static getDerivedStateFromError(): { failed: boolean } {
    return { failed: true };
  }
  override render() {
    return this.state.failed ? (
      <main className="fatal">
        <img src="/assets/8bitdo-linux-icon.png" width="72" alt="" />
        <h1>Let’s reopen PudgyPad.</h1>
        <p>
          The page could not finish displaying. Your saved setup is kept by the local app. Reload to
          check any previous request before trying again.
        </p>
        <button className="button primary" onClick={() => location.reload()}>
          Reload this page
        </button>
      </main>
    ) : (
      this.props.children
    );
  }
}

const nav: { id: View; label: string; icon: string }[] = [
  { id: 'home', label: 'Home', icon: 'home' },
  { id: 'controllers', label: 'My controllers', icon: 'controller' },
  { id: 'bluetooth', label: 'Bluetooth', icon: 'bluetooth' },
  { id: 'settings', label: 'Settings', icon: 'settings' },
  { id: 'history', label: 'Test history', icon: 'history' },
  { id: 'help', label: 'Help & recovery', icon: 'help' },
];
const zoomLevels = ['100', '125', '150', '200'];
const defaultZoom = '200';
function initialZoom(): string {
  try {
    const value = localStorage.getItem('button-buddy.browser.zoom');
    return zoomLevels.includes(value || '') ? value! : defaultZoom;
  } catch {
    return defaultZoom;
  }
}

export function App({ client, session }: { client: BrowserClient; session: Promise<void> }) {
  const connection = useSyncExternalStore(client.subscribe, client.getSnapshot);
  const [view, setView] = useState<View>('home'),
    [selected, setSelected] = useState<Profile | null>(null),
    [target, setTarget] = useState<Target | null>(null);
  const [catalog, setCatalog] = useState<Catalog | null>(null),
    [profiles, setProfiles] = useState<Profiles>({ profiles: [], revision: '' }),
    [status, setStatus] = useState<Data | null>(null);
  const [starting, setStarting] = useState(true),
    [error, setError] = useState<string | null>(null),
    [message, setMessage] = useState<string | null>(null);
  const [confirmation, setConfirmation] = useState<Confirmation | null>(null),
    [editing, setEditing] = useState<Profile | null>(null),
    [zoom, setZoom] = useState(initialZoom),
    [helpOpen, setHelpOpen] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const back = useRef<() => void>(() => {});
  const pageHasLoaded = useRef(false);
  const report = useCallback((error: unknown) => {
    setError(
      error instanceof Error
        ? error.message
        : 'The app could not complete that request. Refresh the current state and try again.',
    );
  }, []);
  const notify = useCallback((value: string) => {
    setMessage(value);
    setError(null);
  }, []);
  const refreshProfiles = useCallback(async () => {
    const data = await client.read<Profiles>('profiles');
    setProfiles(data);
  }, [client]);
  const refresh = useCallback(async () => {
    setRefreshing(true);
    try {
      const results = await Promise.allSettled([
        client.read('status').then(setStatus),
        client.read<Catalog>('catalog').then(setCatalog),
        refreshProfiles(),
      ]);
      const failure = results.find((result) => result.status === 'rejected');
      if (failure?.status === 'rejected') report(failure.reason);
      else setError(null);
    } finally {
      setRefreshing(false);
    }
  }, [client, refreshProfiles, report]);
  const navigate = useCallback(
    (next: View, profile?: Profile | null) => {
      setView(next);
      setError(null);
      setMessage(null);
      setHelpOpen(false);
      if (profile !== undefined) {
        setSelected(profile);
        if (profile?.binding) setTarget(profile.binding);
      }
      if (next !== view) history.pushState({ view: next }, '', location.pathname + location.search);
      window.scrollTo({ top: 0, behavior: 'instant' });
    },
    [view],
  );
  const run = useCallback(
    async <T = Data,>(
      action: string,
      parameters: Data = {},
      label = 'Update setup',
    ): Promise<T | null> => {
      setError(null);
      setMessage(null);
      try {
        const result = await client.mutate<T>(action, parameters, label);
        if (object(result) && typeof result.message === 'string') setMessage(result.message);
        return result;
      } catch (error) {
        report(error);
        return null;
      }
    },
    [client, report],
  );
  useEffect(() => {
    let mounted = true;
    void session
      .then(async () => {
        if (!mounted) return;
        await refresh();
        const recovered = await client.reconcile();
        if (recovered.some((item) => item.result || item.error)) await refresh();
        if (recovered.some((item) => item.result))
          setMessage('A previous request finished. Review the current setup before continuing.');
        const problem = recovered.find((item) => item.error);
        if (problem?.error) setError(problem.error);
      })
      .catch(report)
      .finally(() => {
        if (mounted) setStarting(false);
      });
    return () => {
      mounted = false;
    };
  }, [client, session, refresh, report, notify]);
  useEffect(() => {
    const listener = (event: StorageEvent) => {
      if (!event.key || event.key.startsWith('button-buddy.browser.operation.'))
        client.reloadPending();
    };
    window.addEventListener('storage', listener);
    return () => window.removeEventListener('storage', listener);
  }, [client]);
  useEffect(() => {
    const pop = (event: PopStateEvent) => {
      const candidate = object(event.state) ? event.state.view : 'home';
      setView(
        nav.some((item) => item.id === candidate) || candidate === 'setup'
          ? (candidate as View)
          : 'home',
      );
    };
    window.addEventListener('popstate', pop);
    return () => window.removeEventListener('popstate', pop);
  }, []);
  useEffect(() => {
    back.current = () => {
      if (view === 'setup') window.dispatchEvent(new Event('button-buddy-back'));
      else if (view !== 'home') navigate('home');
    };
  }, [view, navigate]);
  useEffect(() => installNavigation(() => back.current()), []);
  useEffect(() => {
    const shortcuts = (event: KeyboardEvent) => {
      if (event.key === 'F1') {
        event.preventDefault();
        setHelpOpen(true);
        return;
      }
      if (!event.ctrlKey || !event.shiftKey || event.altKey || event.metaKey) return;
      if (
        ['+', '=', '-', '_', '0'].includes(event.key) ||
        ['Equal', 'Minus', 'Digit0'].includes(event.code)
      ) {
        event.preventDefault();
        setZoom((current) =>
          event.key === '0' || event.code === 'Digit0'
            ? defaultZoom
            : zoomLevels[
                Math.max(
                  0,
                  Math.min(
                    zoomLevels.length - 1,
                    zoomLevels.indexOf(current) +
                      (event.key === '-' || event.key === '_' || event.code === 'Minus' ? -1 : 1),
                  ),
                )
              ]!,
        );
      }
    };
    window.addEventListener('keydown', shortcuts);
    return () => window.removeEventListener('keydown', shortcuts);
  }, [navigate]);
  useEffect(() => {
    document.documentElement.dataset.zoom = zoom;
    try {
      localStorage.setItem('button-buddy.browser.zoom', zoom);
    } catch {
      /* The current page can still zoom. */
    }
  }, [zoom]);
  useEffect(() => {
    if (starting) return;
    // Loading must not steal a control the user already chose with a keyboard or gamepad.
    if (pageHasLoaded.current || document.activeElement === document.body)
      document.querySelector<HTMLElement>('[data-page-heading]')?.focus({ preventScroll: true });
    pageHasLoaded.current = true;
  }, [view, starting]);
  const canChange =
    connection.connection === 'ready' &&
    !connection.pending.length &&
    !connection.storageProblem &&
    !connection.recoveryProblem &&
    !starting;
  const context = {
    client,
    connection,
    canChange,
    catalog,
    profiles,
    status,
    selected,
    target,
    setTarget,
    navigate,
    refresh,
    refreshProfiles,
    run,
    report,
    message: notify,
    confirm: setConfirmation,
  };
  return (
    <AppContext.Provider value={context}>
      <a className="skip-link" href="#main">
        Skip to main content
      </a>
      <div className="app-shell">
        <aside className="sidebar" aria-label="Main navigation">
          <button className="brand" onClick={() => navigate('home')} aria-label="PudgyPad home">
            <img src="/assets/8bitdo-linux-icon.png" width="46" height="46" alt="" />
            <span>
              Pudgy<span className="brand-pad">Pad</span>
            </span>
          </button>
          <div className="nav-label">MAKE YOURSELF AT HOME</div>
          <nav>
            {nav.map((item) => (
              <button
                key={item.id}
                className={`nav-item ${view === item.id || (view === 'setup' && item.id === 'controllers') ? 'selected' : ''}`}
                aria-label={item.label}
                title={item.label}
                aria-current={view === item.id ? 'page' : undefined}
                onClick={() => navigate(item.id)}
              >
                <Icon name={item.icon} />
                <span>{item.label}</span>
                {item.id === 'controllers' && profiles.profiles.length > 0 && (
                  <span className="nav-count">{profiles.profiles.length}</span>
                )}
              </button>
            ))}
          </nav>
          <div className="sidebar-foot">
            <div className="local-mark">
              <Icon name="shield" />
              <span>
                At home on this PC<small>No account. No cloud.</small>
              </span>
            </div>
            <p>
              Less tinkering.
              <br />
              More gaming.
            </p>
            <span className="version">PudgyPad {text(status?.version, '')}</span>
          </div>
        </aside>
        <div className="workspace">
          <div className="topbar">
            <span className={`connection-dot ${connection.connection}`} />
            <span className="connection-label">
              {connection.connection === 'ready'
                ? 'Connected to this PC'
                : connection.connection === 'connecting'
                  ? 'Opening local session'
                  : connection.connection === 'expired'
                    ? 'Session ended'
                    : 'Waiting for this PC'}
            </span>
            <div className="topbar-actions">
              <label className="zoom-control">
                <span>Size</span>
                <select
                  aria-label="Interface size"
                  value={zoom}
                  onChange={(event) => setZoom(event.target.value)}
                >
                  <option value="100">100%</option>
                  <option value="125">125%</option>
                  <option value="150">150%</option>
                  <option value="200">200%</option>
                </select>
              </label>
              <button
                className="icon-button"
                aria-label="Refresh current state"
                disabled={refreshing || starting}
                onClick={() => {
                  void refresh();
                }}
              >
                <Icon name="refresh" className={refreshing ? 'spin' : ''} />
              </button>
            </div>
          </div>
          <main id="main" className="main-content">
            {connection.connection === 'expired' && (
              <Notice tone="warning" title="Reopen PudgyPad from your launcher.">
                This tab’s local session has ended. Your setup and pending request IDs are saved;
                opening the app again reconnects safely.
              </Notice>
            )}
            {error && (
              <div className="alert error" role="alert">
                <Icon name="warning" />
                <span>{error}</span>
                <button
                  className="icon-button"
                  aria-label="Dismiss message"
                  onClick={() => setError(null)}
                >
                  <Icon name="close" />
                </button>
              </div>
            )}
            {message && (
              <div className="alert success" role="status">
                <Icon name="check" />
                <span>{message}</span>
                <button
                  className="icon-button"
                  aria-label="Dismiss success message"
                  onClick={() => setMessage(null)}
                >
                  <Icon name="close" />
                </button>
              </div>
            )}
            {!starting && (
              <PendingRequests
                state={connection}
                client={client}
                refresh={refresh}
                report={report}
              />
            )}
            {starting ? (
              <Loader label="Getting your controllers and settings ready…" />
            ) : view === 'setup' ? (
              <Wizard key={selected?.id || 'new'} />
            ) : view === 'settings' ? (
              <>
                {profiles.profiles.some((item) => item.wake_launch) && (
                  <Notice title="Controller wake is selected">
                    Your resume helper waits for a linked controller with automatic launch turned on.
                    To restore the usual display and Steam routine, turn off automatic launch for
                    each controller in My controllers → Edit → Controller wake &amp; shortcuts.
                  </Notice>
                )}
                <SettingsPage />
              </>
            ) : view === 'bluetooth' ? (
              <BluetoothPage />
            ) : view === 'history' ? (
              <HistoryPage />
            ) : view === 'help' ? (
              <HelpPage />
            ) : view === 'controllers' ? (
              <>
                <Heading
                  eyebrow="YOUR PLAYERS"
                  title="A controller for everyone."
                  actions={
                    <button
                      className="button primary"
                      disabled={!catalog}
                      onClick={() => navigate('setup', null)}
                    >
                      <Icon name="plus" />
                      Add a controller
                    </button>
                  }
                >
                  Make each controller easy to find. Keep its setup and test results together.
                </Heading>
                <ProfileGrid
                  profiles={profiles}
                  catalog={catalog}
                  open={(profile) => navigate('setup', profile)}
                  edit={setEditing}
                />
              </>
            ) : (
              <Home
                status={status}
                profiles={profiles}
                catalog={catalog}
                navigate={navigate}
                edit={setEditing}
              />
            )}
          </main>
          <footer className="page-footer">
            <span>
              <kbd>Tab</kbd> or arrow keys to move <span className="footer-dot">·</span>{' '}
              <kbd>Enter</kbd> to choose
            </span>
            <span>Controller: D-pad · A select · B back</span>
          </footer>
        </div>
      </div>
      {confirmation && (
        <ConfirmDialog
          key={confirmation.title}
          request={confirmation}
          onClose={() => setConfirmation(null)}
        />
      )}
      {editing && (
        <ProfileEditor
          profile={editing}
          update={setEditing}
          catalog={catalog}
          revision={profiles.revision}
          canChange={canChange}
          run={run}
          refresh={refreshProfiles}
          close={() => setEditing(null)}
          confirm={setConfirmation}
        />
      )}
      {helpOpen && <HelpDialog close={() => setHelpOpen(false)} />}
    </AppContext.Provider>
  );
}

function HelpDialog({ close }: { close: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const active = document.activeElement as HTMLElement | null;
    dialog.current?.showModal();
    return () => {
      dialog.current?.close();
      active?.focus();
    };
  }, []);
  return (
    <dialog
      ref={dialog}
      className="help-dialog"
      aria-label="Help & recovery"
      onCancel={(event) => {
        event.preventDefault();
        close();
      }}
    >
      <div className="help-dialog-top">
        <strong>Help & recovery</strong>
        <button className="button secondary small" autoFocus onClick={close}>
          Close help <Icon name="close" />
        </button>
      </div>
      <p>
        For built-in Bluetooth, choose Connect → PC Bluetooth in setup. Pair the controller
        there, then check its wake permission and the radio’s USB wake setting separately.
      </p>
      <p>
        With a USB receiver, turn the controller off before each wake test and leave the receiver plugged in.
        With PC Bluetooth, keep the controller connected until the PC sleeps, then turn it off if needed.
        On Nintendo Switch Online controllers, tap SYNC once and release it. Holding it starts pairing.
        Once the PC is asleep, turn the controller back on in the same mode.
      </p>
      <p>
        To use a controller without Home, try Start to reconnect. In My controllers, choose
        Edit → Controller wake &amp; shortcuts to review launch options. Open Firmware &amp; updates to check a linked device. Only the PC and
        adapter can wake the system. The shortcuts work while Linux is awake.
      </p>
      <p>
        To repeat a TV refresh, open TV &amp; Steam or Settings → TV refresh shortcut. Preview
        the PudgyPad community layout for Ctrl+Alt+Shift+R, or set up one button manually to
        keep your other Guide chords. An active Pro 3 layout already handles Home + X.
      </p>
      <p>
        In TV &amp; Steam or Settings, choose Console setup to review or undo startup, pointer and
        screen lock changes. Manage automatic login in KDE Login Screen. Keep login and locking
        protection on shared PCs.
      </p>
      <p>
        To use Plex in Big Picture, choose Review Plex HTPC in Console setup. Exit Steam before
        changing the shortcut, artwork or controls. Select the Plex template in Steam to use it.
      </p>
      <p>
        In Settings → Quiver layouts, choose the game and how your NSO Nintendo 64 controller
        connects. For Bluetooth, pair it with the PC first. Choose Check Quiver. An 8BitDo adapter
        in XInput mode also needs you to follow the button prompts. Copy the flags into the game’s
        launch options in Quiver. Remove the copied flags to undo the layout.
      </p>
      <HelpPage />
    </dialog>
  );
}

function PendingRequests({
  state,
  client,
  refresh,
  report,
}: {
  state: ClientState;
  client: BrowserClient;
  refresh: () => Promise<void>;
  report: (error: unknown) => void;
}) {
  const [checking, setChecking] = useState(false);
  const check = async () => {
    setChecking(true);
    try {
      const outcomes = await client.reconcile();
      const problem = outcomes.find((item) => item.error);
      await refresh();
      if (problem?.error) report(new Error(problem.error));
    } catch (error) {
      report(error);
    } finally {
      setChecking(false);
    }
  };
  if (!state.pending.length && !state.storageProblem && !state.recoveryProblem) return null;
  return (
    <section className="pending-panel" aria-label="Requests awaiting confirmation">
      <div className="section-heading">
        <h2>
          <Icon name="history" />
          Let’s check where we left off.
        </h2>
        <button
          className="button secondary small"
          disabled={checking || state.connection === 'expired'}
          onClick={() => {
            void check();
          }}
        >
          {checking ? 'Checking…' : 'Check request status'}
        </button>
      </div>
      {state.recoveryProblem && (
        <p role="alert">
          The local request history needs another check before changes can be made. Choose Check
          request status to reconnect safely.
        </p>
      )}
      {state.storageProblem && (
        <p role="alert">
          A saved request ID could not be read. Your settings have been preserved. Review this
          browser’s site storage with the troubleshooting guide before sending another change.
        </p>
      )}
      {state.pending.map((item) => (
        <div className="pending-row" key={item.id}>
          <div>
            <strong>{item.label}</strong>
            <p>
              {item.state === 'queued'
                ? 'Waiting for the app…'
                : item.state === 'running'
                  ? 'Working on this PC…'
                  : item.state === 'checking'
                    ? 'Checking a previous request. It will not be repeated.'
                    : 'The outcome is unknown. Review the current setup before making another change.'}
            </p>
            {item.message && <p>{item.message}</p>}
            <details>
              <summary>Request details</summary>
              <code>{item.id}</code>
            </details>
          </div>
          {['outcome_unknown', 'not_found'].includes(item.state) && (
            <button
              className="button secondary small"
              onClick={async () => {
                try {
                  await refresh();
                  await client.acknowledge(item.id);
                } catch (error) {
                  report(error);
                }
              }}
            >
              I reviewed the current setup
            </button>
          )}
        </div>
      ))}
    </section>
  );
}

function ProfileGrid({
  profiles,
  catalog,
  open,
  edit,
}: {
  profiles: Profiles;
  catalog: Catalog | null;
  open: (profile: Profile) => void;
  edit: (profile: Profile) => void;
}) {
  return profiles.profiles.length ? (
    <div className="profile-grid">
      {profiles.profiles.map((profile) => (
        <ProfileCard
          key={profile.id}
          profile={profile}
          model={catalog?.controllers.find((item) => item.id === profile.model_id)}
          onOpen={() => open(profile)}
          onEdit={() => edit(profile)}
        />
      ))}
    </div>
  ) : (
    <Empty title="Your next game starts here.">
      Add a controller to give it a name, find its connection, and set up the way you play.
    </Empty>
  );
}
function Home({
  status,
  profiles,
  catalog,
  navigate,
  edit,
}: {
  status: Data | null;
  profiles: Profiles;
  catalog: Catalog | null;
  navigate: (view: View, profile?: Profile | null) => void;
  edit: (profile: Profile) => void;
}) {
  const listener = serviceState(status, 'listener'),
    receiver = serviceState(status, 'receiver'),
    startup = statusPart(status, 'startup');
  return (
    <>
      <section className="hero">
        <div className="hero-copy">
          <p className="eyebrow">GOOD TO BE HOME</p>
          <h1 tabIndex={-1} data-page-heading>
            Your couch.
            <br />
            Your controller.
            <br />
            <span>Your way.</span>
          </h1>
          <p>A few simple steps to make your Linux gaming PC feel right at home.</p>
          <button
            className="button primary large"
            disabled={!catalog}
            onClick={() => navigate('setup', null)}
          >
            Set up a controller <Icon name="arrow" />
          </button>
          <span className="hero-note">Your setup stays on this PC.</span>
        </div>
        <div className="hero-art">
          <div className="hero-halo" />
          <div className="mascot-frame">
            <img
              src="/assets/mascot/dad.png"
              alt="Pudgy holding his controller"
              width="1774"
              height="887"
            />
          </div>
          <div className="hero-caption">
            <span className="sparkle">✦</span> Less tinkering. More gaming.
          </div>
        </div>
      </section>
      <div className="health-strip">
        <div>
          <span className={`status-orb ${receiver.active ? 'good' : ''}`} />
          <span>
            <strong>Controller shortcut</strong>
            <small>{receiver.active ? 'Running in the background' : 'Ready to set up'}</small>
          </span>
        </div>
        <div>
          <span className={`status-orb ${listener.active ? 'good' : ''}`} />
          <span>
            <strong>Resume helper</strong>
            <small>{listener.active ? 'Listening for wake' : 'Not running'}</small>
          </span>
        </div>
        <div>
          <Icon name="shield" />
          <span>
            <strong>Saved for next time</strong>
            <small>
              {startup.enabled === true ? 'Login recovery enabled' : 'Set up when you’re ready'}
            </small>
          </span>
        </div>
      </div>
      {Array.isArray(status?.warnings) && status.warnings.length > 0 && (
        <Notice tone="warning" title="Something needs a look.">
          <p>{status.warnings.filter((value) => typeof value === 'string').join(' ')}</p>
          <button className="text-button" onClick={() => navigate('help')}>
            Open help & recovery <Icon name="arrow" />
          </button>
        </Notice>
      )}
      <section>
        <div className="section-heading">
          <div>
            <p className="eyebrow">PICK UP AND PLAY</p>
            <h2>Your controllers</h2>
          </div>
          <button className="text-button" onClick={() => navigate('controllers')}>
            See all <Icon name="chevron" />
          </button>
        </div>
        <ProfileGrid
          profiles={{ ...profiles, profiles: profiles.profiles.slice(0, 4) }}
          catalog={catalog}
          open={(profile) => navigate('setup', profile)}
          edit={edit}
        />
      </section>
      <div className="tool-grid">
        {[
          {
            view: 'bluetooth' as const,
            icon: 'bluetooth',
            title: 'Go wireless',
            body: 'Find and pair a Bluetooth controller.',
          },
          {
            view: 'settings' as const,
            icon: 'tv',
            title: 'Make it yours',
            body: 'Steam, TV, and your preferred routine.',
          },
          {
            view: 'help' as const,
            icon: 'help',
            title: 'A little help?',
            body: 'Check your setup and get back to play.',
          },
        ].map((tool) => (
          <button className="tool-card" key={tool.view} onClick={() => navigate(tool.view)}>
            <span className="tool-icon">
              <Icon name={tool.icon} />
            </span>
            <strong>{tool.title}</strong>
            <span>{tool.body}</span>
            <Icon name="arrow" />
          </button>
        ))}
      </div>
    </>
  );
}

function ProfileEditor({
  profile,
  update,
  catalog,
  revision,
  canChange,
  run,
  refresh,
  close,
  confirm,
}: {
  profile: Profile;
  update: (profile: Profile) => void;
  catalog: Catalog | null;
  revision: string;
  canChange: boolean;
  run: <T = Data>(action: string, params?: Data, label?: string) => Promise<T | null>;
  refresh: () => Promise<void>;
  close: () => void;
  confirm: (request: Confirmation) => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null),
    [nickname, setNickname] = useState(profile.nickname),
    [colorway, setColorway] = useState(profile.colorway || ''),
    [color, setColor] = useState(profile.color),
    [player, setPlayer] = useState(profile.preferred_player?.toString() || ''),
    [observed, setObserved] = useState(profile.steam_player?.toString() || '');
  const model = catalog?.controllers.find((item) => item.id === profile.model_id);
  useEffect(() => {
    const active = document.activeElement as HTMLElement;
    dialog.current?.showModal();
    return () => active?.focus();
  }, []);
  const save = async () => {
    const result = await run(
      'profile_save',
      {
        id: profile.id,
        revision,
        changes: {
          nickname: nickname.trim(),
          colorway: colorway || null,
          color,
          preferred_player: player ? Number(player) : null,
        },
      },
      'Save controller label',
    );
    if (result) {
      await refresh();
      close();
    }
  };
  return (
    <dialog
      ref={dialog}
      className="profile-dialog"
      aria-labelledby="edit-controller-title"
      onCancel={(event) => {
        event.preventDefault();
        close();
      }}
    >
      <div className="section-heading">
        <h2 id="edit-controller-title">Make it yours.</h2>
        <button className="icon-button" aria-label="Close controller editor" onClick={close}>
          <Icon name="close" />
        </button>
      </div>
      <ModelImage model={model} colorway={colorway} />
      <p className="subtle">{model?.name || 'Another controller'}</p>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          void save();
        }}
      >
        <ColorwayPicker model={model} value={colorway} onChange={setColorway} />
        <label className="field">
          <span>Controller name</span>
          <input
            value={nickname}
            onChange={(event) => setNickname(event.target.value)}
            maxLength={80}
            required
          />
        </label>
        <ColorPicker
          colors={catalog?.colors || { mint: '#4dd6b6' }}
          value={color}
          onChange={setColor}
        />
        <label className="field">
          <span>Preferred player</span>
          <select value={player} onChange={(event) => setPlayer(event.target.value)}>
            <option value="">No preference</option>
            {[1, 2, 3, 4].map((number) => (
              <option key={number} value={number}>
                Player {number}
              </option>
            ))}
          </select>
          <small>A personal label. Steam manages its own player order.</small>
        </label>
        <div className="button-row">
          <button type="button" className="button secondary" onClick={close}>
            Cancel
          </button>
          <button
            type="submit"
            className="button primary"
            disabled={!canChange || !nickname.trim()}
          >
            Save label
          </button>
        </div>
      </form>
      <details className="details">
        <summary>Controller wake & shortcuts</summary>
        <WakeOptions profile={profile} onSaved={update} editor />
      </details>
      <FirmwarePanel key={revision} profile={profile} />
      <details className="details">
        <summary>Steam player & connection</summary>
        <p>After checking Steam’s controller order, record what you saw.</p>
        <label className="field">
          <span>Player shown in Steam</span>
          <select value={observed} onChange={(event) => setObserved(event.target.value)}>
            <option value="">Not checked / clear check</option>
            {[1, 2, 3, 4].map((number) => (
              <option key={number} value={number}>
                Player {number}
              </option>
            ))}
          </select>
        </label>
        <p className="subtle">Last check: {dateLabel(profile.steam_confirmed_at)}</p>
        <button
          className="button secondary small"
          disabled={!canChange}
          onClick={async () => {
            const result = await run(
              'profile_steam_player',
              {
                id: profile.id,
                player: observed ? Number(observed) : null,
                revision,
                confirm: true,
              },
              'Record Steam player',
            );
            if (result) {
              await refresh();
              close();
            }
          }}
        >
          Record my Steam check
        </button>
        {profile.binding && (
          <button
            className="text-button"
            disabled={!canChange}
            onClick={async () => {
              const result = await run(
                'profile_save',
                { id: profile.id, revision, changes: { binding: null } },
                'Unlink controller label',
              );
              if (result) {
                await refresh();
                close();
              }
            }}
          >
            Forget linked connection
          </button>
        )}
      </details>
      <button
        className="text-button danger-text"
        disabled={!canChange}
        onClick={() => {
          close();
          confirm({
            title: `Remove ${profile.nickname}?`,
            description:
              'This removes the label, its link, automatic launch and button shortcuts. Hardware settings and test history are kept.',
            button: 'Remove label',
            danger: true,
            onConfirm: async () => {
              const result = await run(
                'profile_delete',
                { id: profile.id, revision, confirm: true },
                'Remove controller label',
              );
              if (result) await refresh();
            },
          });
        }}
      >
        Remove this label
      </button>
    </dialog>
  );
}
