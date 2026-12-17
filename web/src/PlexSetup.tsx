import { useCallback, useEffect, useState } from 'react';
import { Icon, Loader, Notice } from './components.js';
import { useApp } from './context.js';

const choices = {
  install: {
    title: 'Plex HTPC',
    action: 'Install Plex HTPC',
    description:
      'This download may take several minutes. To remove Plex later, use your software center.',
  },
  shortcut: {
    title: 'Big Picture shortcut',
    action: 'Add Plex to Steam',
    description:
      'Back up existing shortcuts, then add Plex HTPC and missing artwork to the native Steam library. Keep Steam closed until this finishes.',
    remove: 'Remove Plex shortcut',
    undo: 'Remove the shortcut and unchanged artwork added by PudgyPad. Plex HTPC stays installed.',
  },
  art: {
    title: 'Library artwork',
    action: 'Add Plex artwork',
    description: 'Fill empty artwork slots for this shortcut. Your custom images stay in place.',
    remove: 'Remove Plex artwork',
    undo: 'Remove only unchanged artwork created by PudgyPad. Keep the Steam shortcut.',
  },
  layout: {
    title: 'Controller templates',
    action: 'Install Plex controls',
    description:
      'Make the XInput templates available to all Steam accounts on this desktop. Your current layout stays active until you apply a template in Steam.',
    remove: 'Remove Plex controls',
    undo: 'Remove the local templates for all Steam accounts on this desktop. To switch away from an active layout, select another in Steam.',
  },
};

const labels = {
  available: 'Available',
  managed: 'Set by PudgyPad',
  already: 'Already set',
  unavailable: 'Unavailable',
};

interface Option {
  id: keyof typeof choices;
  state: keyof typeof labels;
  detail: string;
  review: string;
}

interface Review {
  accounts: string[];
  account: string;
  running: boolean;
  problem: string;
  options: Option[];
}

const controls = [
  ['D-pad', 'Navigate', 'Arrow keys'],
  ['A', 'Select', 'Enter'],
  ['B', 'Go back', 'Esc'],
  ['X', 'Play or pause', 'Space'],
  ['Y', 'Toggle subtitles', 'S'],
  ['LB / RB', 'Rewind / fast-forward', 'R / F'],
  ['Start', 'Show information', 'I'],
  ['Select', 'Plex home', 'H'],
  ['Hold Select', 'Exit Plex', 'E'],
];

export function PlexSetup() {
  const app = useApp();
  const [review, setReview] = useState<Review | null>(null);
  const [loading, setLoading] = useState(true);
  const [problem, setProblem] = useState('');
  const load = useCallback(
    async (account = '') => {
      setLoading(true);
      try {
        const result = await app.client.read<Review>('plex_check', account ? { account } : {});
        setReview(result);
        setProblem(result.problem);
      } catch (error) {
        setReview(null);
        setProblem(error instanceof Error ? error.message : 'Couldn’t check Plex HTPC.');
      } finally {
        setLoading(false);
      }
    },
    [app.client],
  );

  useEffect(() => {
    void load();
  }, [load]);

  const account = review?.account || '';
  const installed = review?.options.some(
    (item) => item.id === 'install' && item.state === 'already',
  );
  const hasShortcut = review?.options.some(
    (item) => item.id === 'shortcut' && (item.state === 'managed' || item.state === 'already'),
  );
  return (
    <section aria-label="Plex HTPC setup" aria-busy={loading}>
      <div className="button-row">
        <h3>Plex in Big Picture</h3>
        <button className="text-button" disabled={loading} onClick={() => void load(account)}>
          <Icon name="refresh" /> Recheck Plex
        </button>
      </div>
      {loading && !review && <Loader label="Checking Plex HTPC and Steam…" />}
      {problem && <Notice tone="warning">{problem}</Notice>}
      {review?.running && !problem && (
        <Notice>
          Choose Steam → Exit, then Recheck Plex before changing your Steam library or controls.
        </Notice>
      )}
      {review && review.accounts.length > 1 && (
        <fieldset className="button-row" disabled={loading}>
          <legend>Choose the Steam account for the shortcut and artwork.</legend>
          {review.accounts.map((id) => (
            <button
              className={id === account ? 'button primary' : 'button secondary'}
              key={id}
              aria-pressed={id === account}
              onClick={() => void load(id)}
            >
              Steam account {id}
            </button>
          ))}
        </fieldset>
      )}
      <div className="settings-grid console-options">
        {review?.options.map((option) => {
          const choice = choices[option.id];
          const undo = option.state === 'managed';
          const button = undo && 'remove' in choice ? choice.remove : choice.action;
          const description = undo && 'undo' in choice ? choice.undo : choice.description;
          const perAccount = option.id === 'shortcut' || option.id === 'art';
          const blocked =
            (review.running && option.id !== 'install') ||
            (perAccount && review.accounts.length > 1 && !account);
          function confirm() {
            app.confirm({
              title: button + '?',
              description,
              summary:
                account && perAccount
                  ? 'Steam account ' + account + ' · ' + option.detail
                  : option.detail,
              button,
              onConfirm: async () => {
                await app.run(
                  'plex_apply',
                  { feature: option.id, account, undo, review: option.review, confirm: true },
                  button,
                );
                await load(account);
              },
            });
          }
          return (
            <section className="console-option" key={option.id}>
              <h3>
                {choice.title} <span className="badge">{labels[option.state]}</span>
              </h3>
              <p>{option.detail}</p>
              {(option.state === 'available' || undo) && (
                <button
                  className="button secondary"
                  disabled={!app.canChange || loading || blocked || !option.review}
                  onClick={confirm}
                >
                  {button}
                </button>
              )}
            </section>
          );
        })}
      </div>
      {hasShortcut && installed && (
        <Notice title="Finish in Steam">
          Choose Plex HTPC in Big Picture. If you installed the templates, enable Steam Input for
          Plex and select Controller Layout → current layout → Templates → PudgyPad Plex HTPC →
          Apply Layout. Launch Plex and sign in the first time.
          {!review?.running && (
            <div className="button-row">
              <button
                className="button secondary"
                disabled={!app.canChange || loading}
                onClick={async () => {
                  await app.run('steam_launch', {}, 'Open Steam Big Picture');
                  await load(account);
                }}
              >
                <Icon name="steam" /> Open Steam Big Picture
              </button>
            </div>
          )}
        </Notice>
      )}
      <details className="details">
        <summary>Plex controller buttons</summary>
        <p>
          Hold Select for one second to exit Plex. To set up the buttons manually in Steam, use the
          keys shown here.
        </p>
        <dl className="fact-list">
          {controls.map(([input, action, key]) => (
            <div key={input}>
              <dt>{input}</dt>
              <dd>
                {action} <kbd>{key}</kbd>
              </dd>
            </div>
          ))}
        </dl>
      </details>
    </section>
  );
}
