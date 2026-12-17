import { useCallback, useEffect, useId, useRef, useState } from 'react';
import { Icon, Loader, Notice } from './components.js';
import { useApp } from './context.js';
import { PlexSetup } from './PlexSetup.js';

interface Option {
  id: 'steam' | 'cursor' | 'lock' | 'login';
  state: 'available' | 'managed' | 'already' | 'unavailable' | 'manual';
  detail: string;
  review: string;
}

const choices = {
  steam: {
    title: 'Steam Big Picture',
    action: 'Start Big Picture at login',
    restore: 'Remove Big Picture startup',
    description:
      'Steam can start even if you closed it before signing out. Your wake routine stays the same.',
    undo: 'Remove only the startup entry PudgyPad added. Steam can still start through its own settings.',
  },
  cursor: {
    title: 'Hide the idle pointer',
    action: 'Hide the pointer after 5 seconds',
    restore: 'Restore pointer settings',
    description:
      'The pointer hides after five seconds of inactivity across the desktop. Sign out and back in to test it.',
    undo: 'Restore the previous pointer settings in Plasma.',
  },
  lock: {
    title: 'Skip automatic screen locking',
    action: 'Turn off automatic locking',
    restore: 'Restore screen locking',
    description: 'Display power saving stays as it is. Sign out and back in to test this change.',
    undo: 'Restore your previous Plasma lock settings. Check Screen Locking in KDE to see when a password is required.',
    risk: 'Anyone nearby could wake the PC, read your files and use signed-in apps.',
    acknowledgment: 'I understand my desktop can stay unlocked when I walk away.',
  },
  login: {
    title: 'Automatic login',
    action: 'Open KDE Login Screen',
    description:
      'Choose your account and Plasma session. Leave automatic relogin after logout off. Select Apply and approve the change there. To undo, clear automatic login in KDE.',
    risk: 'Anyone who starts this PC could use your account and make purchases. Keep password protection on shared PCs.',
    acknowledgment:
      'I understand automatic login can give others access to my account without a password.',
  },
};

const labels = {
  available: 'Available',
  managed: 'Set by PudgyPad',
  already: 'Already set',
  unavailable: 'Unavailable',
  manual: 'Finish in KDE',
};

export function ConsoleSetup({ wizard = false }: { wizard?: boolean }) {
  const [view, setView] = useState<'prompt' | 'expanded' | 'plex' | 'skipped' | 'closed'>('prompt');
  const expanded = view === 'expanded';
  const toggle = useRef<HTMLButtonElement>(null);
  const title = useId();
  return (
    <section className="panel console-setup" aria-labelledby={title}>
      <div className="section-heading">
        <h2 id={title}>
          <Icon name="tv" />
          Console setup
        </h2>
        <span className="badge">Optional</span>
      </div>
      {view === 'skipped' ? (
        <p>Skipped. You can return to Console setup in Settings.</p>
      ) : (
        <p>
          Start Steam in Big Picture, add Plex HTPC, hide the idle pointer or review sign-in and
          screen locking. You choose and confirm each change separately.
        </p>
      )}
      <div className="button-row">
        <button
          className="button secondary"
          ref={toggle}
          aria-expanded={expanded}
          onClick={() => setView(expanded ? 'closed' : 'expanded')}
        >
          {expanded ? 'Close console options' : 'Review console options'}
        </button>
        <button
          className="button secondary"
          aria-expanded={view === 'plex'}
          onClick={() => setView(view === 'plex' ? 'closed' : 'plex')}
        >
          {view === 'plex' ? 'Close Plex HTPC' : 'Review Plex HTPC'}
        </button>
        {wizard && view === 'prompt' && (
          <button
            className="text-button"
            onClick={() => {
              setView('skipped');
              toggle.current?.focus();
            }}
          >
            Skip for now
          </button>
        )}
      </div>
      {expanded && <ConsoleOptions />}
      {view === 'plex' && <PlexSetup />}
    </section>
  );
}

function ConsoleOptions() {
  const app = useApp();
  const [options, setOptions] = useState<Option[]>([]);
  const [loading, setLoading] = useState(true);
  const [problem, setProblem] = useState('');
  const load = useCallback(async () => {
    setLoading(true);
    try {
      const result = await app.client.read<{ options: Option[] }>('console_check');
      setOptions(result.options);
      setProblem('');
    } catch (error) {
      setOptions([]);
      setProblem(error instanceof Error ? error.message : 'Couldn’t check console options.');
    } finally {
      setLoading(false);
    }
  }, [app.client]);

  useEffect(() => {
    void load();
  }, [load]);

  function review(option: Option) {
    const choice = choices[option.id];
    const undo = option.state === 'managed';
    const button = undo && 'restore' in choice ? choice.restore : choice.action;
    const risk = !undo && 'risk' in choice ? choice.risk : '';
    const description = undo && 'undo' in choice ? choice.undo : choice.description;
    app.confirm({
      title: button + '?',
      description: risk ? risk + ' ' + description : description,
      summary: option.detail,
      danger: !!risk,
      acknowledgment: !undo && 'acknowledgment' in choice ? choice.acknowledgment : undefined,
      button,
      onConfirm: async () => {
        await app.run(
          'console_apply',
          {
            feature: option.id,
            undo,
            review: option.review,
            confirm: true,
            ...(risk ? { accept_risk: true } : {}),
          },
          button,
        );
        await load();
      },
    });
  }

  return (
    <>
      {problem && <Notice tone="warning">{problem}</Notice>}
      {loading && !options.length && <Loader label="Checking desktop settings…" />}
      <div className="settings-grid console-options">
        {options.map((option) => {
          const choice = choices[option.id];
          const undo = option.state === 'managed';
          const enabled = option.state === 'available' || option.state === 'manual' || undo;
          return (
            <section className="console-option" key={option.id}>
              <h3>
                {choice.title} <span className="badge">{labels[option.state]}</span>
              </h3>
              <p>{option.detail}</p>
              {enabled && !undo && <p>{choice.description}</p>}
              {option.state !== 'unavailable' && 'risk' in choice && (
                <p className="console-risk">{choice.risk}</p>
              )}
              {enabled && (
                <button
                  className="button secondary"
                  disabled={!app.canChange || loading || !option.review}
                  onClick={() => review(option)}
                >
                  {undo && 'restore' in choice ? choice.restore : choice.action}
                </button>
              )}
            </section>
          );
        })}
      </div>
      <div className="button-row">
        <button className="text-button" disabled={loading} onClick={() => void load()}>
          <Icon name="refresh" /> Recheck console options
        </button>
      </div>
    </>
  );
}
