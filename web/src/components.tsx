import { useEffect, useId, useRef, useState, type ReactNode } from 'react';
import {
  dateLabel,
  object,
  text,
  targetKey,
  type ConnectionType,
  type Data,
  type Model,
  type Profile,
  type Target,
} from './types.js';

const paths: Record<string, ReactNode> = {
  home: (
    <>
      <path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z" />
    </>
  ),
  controller: (
    <>
      <path d="M7 7h10c3 0 4 3 4 7s-2 5-4 2l-1-1H8l-1 1c-2 3-4 2-4-2s1-7 4-7Z" />
      <path d="M7 10v4m-2-2h4m6-1h.01m3 2h.01" />
    </>
  ),
  settings: (
    <>
      <path d="M4 7h16M4 17h16M8 4v6m8 4v6" />
    </>
  ),
  bluetooth: (
    <>
      <path d="m7 7 10 10-5 4V3l5 4L7 17" />
    </>
  ),
  check: <path d="m5 12 4 4L19 6" />,
  chevron: <path d="m9 5 7 7-7 7" />,
  arrow: (
    <>
      <path d="M4 12h16m-6-6 6 6-6 6" />
    </>
  ),
  back: (
    <>
      <path d="M20 12H4m6-6-6 6 6 6" />
    </>
  ),
  refresh: (
    <>
      <path d="M20 7v5h-5M4 17v-5h5" />
      <path d="M6 6a8 8 0 0 1 13 2M5 16a8 8 0 0 0 13 2" />
    </>
  ),
  history: (
    <>
      <path d="M3 4v5h5" />
      <path d="M4 8a9 9 0 1 1-1 7m9-9v6l4 2" />
    </>
  ),
  help: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M9.5 8a2.5 2.5 0 1 1 4 2c-1 .7-1.5 1-1.5 3m0 3h.01" />
    </>
  ),
  tv: (
    <>
      <rect x="3" y="4" width="18" height="13" rx="2" />
      <path d="M8 21h8m-4-4v4" />
    </>
  ),
  power: (
    <>
      <path d="M12 2v9m-5-7a9 9 0 1 0 10 0" />
    </>
  ),
  usb: (
    <>
      <path d="M12 21V3m-3 3 3-3 3 3M12 16l-5-4V8m5 5 5-4V6" />
      <circle cx="7" cy="7" r="1" />
      <path d="M16 4h2v2h-2z" />
    </>
  ),
  shield: (
    <>
      <path d="m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6z" />
      <path d="m8 12 3 3 5-6" />
    </>
  ),
  warning: (
    <>
      <path d="m12 3 10 18H2z" />
      <path d="M12 9v5m0 3h.01" />
    </>
  ),
  download: (
    <>
      <path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5" />
    </>
  ),
  plus: <path d="M12 5v14M5 12h14" />,
  close: <path d="m6 6 12 12M18 6 6 18" />,
  steam: (
    <>
      <circle cx="16" cy="8" r="4" />
      <circle cx="7" cy="17" r="3" />
      <path d="m3 14 5 2 6-6m-4 7 6-5" />
    </>
  ),
  search: (
    <>
      <circle cx="10" cy="10" r="6" />
      <path d="m15 15 6 6" />
    </>
  ),
};
export function Icon({ name, className = '' }: { name: string; className?: string }) {
  return (
    <svg
      className={`icon ${className}`}
      width="24"
      height="24"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {paths[name] || paths.controller}
    </svg>
  );
}
export function Heading({
  eyebrow,
  title,
  children,
  actions,
}: {
  eyebrow?: string;
  title: string;
  children?: ReactNode;
  actions?: ReactNode;
}) {
  return (
    <header className="page-heading">
      <div>
        {eyebrow && <p className="eyebrow">{eyebrow}</p>}
        <h1 tabIndex={-1} data-page-heading>
          {title}
        </h1>
        {children && <div className="lede">{children}</div>}
      </div>
      {actions && <div className="heading-actions">{actions}</div>}
    </header>
  );
}
export function Notice({
  tone = 'info',
  title,
  children,
}: {
  tone?: 'info' | 'warning' | 'success';
  title?: string;
  children: ReactNode;
}) {
  return (
    <div className={`notice ${tone}`}>
      <Icon name={tone === 'warning' ? 'warning' : tone === 'success' ? 'check' : 'help'} />
      <div>
        {title && <strong>{title}</strong>}
        <div>{children}</div>
      </div>
    </div>
  );
}
export function Empty({
  icon = 'controller',
  title,
  children,
}: {
  icon?: string;
  title: string;
  children: ReactNode;
}) {
  return (
    <div className="empty-state">
      <div className="empty-icon">
        <Icon name={icon} />
      </div>
      <h3>{title}</h3>
      <div>{children}</div>
    </div>
  );
}
export function Loader({ label = 'Checking the local app…' }: { label?: string }) {
  return (
    <div className="loading" role="status">
      <span className="spinner" />
      {label}
    </div>
  );
}
export function ModelImage({
  model,
  colorway,
  className = '',
}: {
  model?: Model;
  colorway?: string | null;
  className?: string;
}) {
  const finish = model?.colorways.find((item) => item.id === colorway);
  const source = finish?.image || model?.image;
  return (
    <div className={`model-image ${className}`}>
      {model && source && /^\/?assets\/controllers\/[a-z0-9-]+\.png$/.test(source) ? (
        <img
          src={'/' + source.replace(/^\//, '')}
          alt={finish?.image ? `${model.name} · ${finish.name}` : model.name}
          loading="lazy"
          width="220"
          height="165"
        />
      ) : (
        <Icon name="controller" />
      )}
    </div>
  );
}
export const connectionNames: Record<ConnectionType, string> = {
  auto: 'Use detected connection',
  receiver: '2.4 GHz receiver',
  adapter: '8BitDo USB Wireless Adapter',
  adapter2: '8BitDo USB Wireless Adapter 2',
  bluetooth: 'PC Bluetooth',
  wired: 'USB cable',
};
export function VerifiedBadge({ model }: { model?: Model }) {
  return model?.verified ? (
    <span className="badge good verified-model" title={model.evidence}>
      <Icon name="check" /> <span>Verified</span> · 2.4 GHz
    </span>
  ) : null;
}
export function ColorwayPicker({
  model,
  value,
  onChange,
}: {
  model?: Model;
  value: string;
  onChange: (value: string) => void;
}) {
  if (!model?.colorways.length) return null;
  return (
    <label className="field">
      <span>Colorway</span>
      <select value={value} onChange={(event) => onChange(event.target.value)}>
        <option value="">Not listed / not sure</option>
        {model.colorways.map((item) => (
          <option key={item.id} value={item.id}>
            {item.name}
          </option>
        ))}
      </select>
    </label>
  );
}
export function ColorPicker({
  colors,
  value,
  onChange,
}: {
  colors: Record<string, string>;
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <fieldset className="color-picker">
      <legend>Label color</legend>
      <div>
        {Object.keys(colors).map((color) => (
          <label className={`color-option color-${color}`} key={color}>
            <input
              type="radio"
              name="controller-color"
              value={color}
              checked={value === color}
              onChange={() => onChange(color)}
            />
            <span className="swatch">
              <Icon name="check" />
            </span>
            <span className="sr-only">{color}</span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}
export function ProfileCard({
  profile,
  model,
  onOpen,
  onEdit,
}: {
  profile: Profile;
  model?: Model;
  onOpen: () => void;
  onEdit: () => void;
}) {
  const finish = model?.colorways.find((item) => item.id === profile.colorway);
  const path = profile.connection_type || 'auto';
  const tested = model?.verified && (path === 'receiver' || path === 'auto') &&
    profile.binding?.kind !== 'bluetooth';
  return (
    <article className={`profile-card color-${profile.color}`}>
      <button className="profile-main" onClick={onOpen}>
        <ModelImage model={model} colorway={profile.colorway} />
        <span className="profile-copy">
          <span className="profile-tag">
            <span className="color-dot" />
            {profile.preferred_player
              ? `Preferred Player ${profile.preferred_player}`
              : 'Your controller'}
          </span>
          <strong>{profile.nickname}</strong>
          <span className="subtle">
            {model?.name.replace(/^8BitDo /, '') || 'Another controller'}
            {finish && ` · ${finish.name}`}
          </span>
          {tested && <VerifiedBadge model={model} />}
          {profile.wake_launch && <span className="subtle">Auto-launch on reconnect after sleep</span>}
        </span>
        <Icon name="chevron" />
      </button>
      <div className="profile-bottom">
        <span>
          {profile.binding && path !== 'auto'
            ? connectionNames[path]
            : profile.binding
            ? profile.binding.kind === 'usb'
              ? 'USB connection linked'
              : 'Bluetooth linked'
            : 'Choose a connection'}
        </span>
        <button className="text-button" onClick={onEdit} aria-label={`Edit ${profile.nickname}`}>
          Edit
        </button>
      </div>
    </article>
  );
}
export function Details({
  title = 'Technical details',
  value,
}: {
  title?: string;
  value: unknown;
}) {
  return (
    <details className="details">
      <summary>{title}</summary>
      <pre>{typeof value === 'string' ? value : JSON.stringify(value, null, 2)}</pre>
    </details>
  );
}
export interface Confirmation {
  title: string;
  description: string;
  summary?: string;
  button: string;
  danger?: boolean;
  acknowledgment?: string;
  onConfirm: () => Promise<void>;
}
export function ConfirmDialog({
  request,
  onClose,
}: {
  request: Confirmation;
  onClose: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null),
    title = useId(),
    description = useId();
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState('');
  const [acknowledged, setAcknowledged] = useState(false);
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
      className="confirm-dialog"
      aria-labelledby={title}
      aria-describedby={description}
      onCancel={(event) => {
        event.preventDefault();
        if (!busy) onClose();
      }}
    >
      <div className={`dialog-icon ${request.danger ? 'warning' : ''}`}>
        <Icon name={request.danger ? 'warning' : 'shield'} />
      </div>
      <h2 id={title}>{request.title}</h2>
      <p id={description}>{request.description}</p>
      {request.summary && <div className="plan-summary">{request.summary}</div>}
      {request.acknowledgment && (
        <label className="check-field">
          <input
            type="checkbox"
            checked={acknowledged}
            disabled={busy}
            onChange={(event) => setAcknowledged(event.target.checked)}
          />
          <span>{request.acknowledgment}</span>
        </label>
      )}
      {failure && (
        <p role="alert" className="danger-text">
          {failure}
        </p>
      )}
      <div className="dialog-actions">
        <button autoFocus className="button secondary" disabled={busy} onClick={onClose}>
          Cancel
        </button>
        <button
          className={`button ${request.danger ? 'danger' : 'primary'}`}
          disabled={busy || (!!request.acknowledgment && !acknowledged)}
          onClick={async () => {
            setBusy(true);
            setFailure('');
            try {
              await request.onConfirm();
              onClose();
            } catch (error) {
              setFailure(
                error instanceof Error
                  ? error.message
                  : 'The action could not be completed. Check the current state before trying again.',
              );
            } finally {
              setBusy(false);
            }
          }}
        >
          {busy ? (
            <>
              <span className="spinner" />
              Working…
            </>
          ) : (
            request.button
          )}
        </button>
      </div>
    </dialog>
  );
}
export function HistoryList({
  items,
}: {
  items: { check: string; answer: string; date: string; stale?: boolean; id: string }[];
}) {
  return (
    <div className="history-list">
      {items
        .slice()
        .reverse()
        .map((item) => (
          <div className="history-row" key={item.id}>
            <span className={`result-dot ${item.answer}`} />
            <div>
              <strong>
                {(
                  {
                    input: 'Controller input',
                    trigger: 'Controller shortcut',
                    wake: 'Wake from sleep',
                    picture: 'TV picture',
                    audio: 'TV audio',
                  } as Record<string, string>
                )[item.check] || item.check}
              </strong>
              <span>{dateLabel(item.date)}</span>
            </div>
            <span
              className={`badge ${item.answer === 'yes' ? 'good' : item.answer === 'no' ? 'warn' : ''}`}
            >
              {item.answer === 'yes'
                ? 'Worked'
                : item.answer === 'no'
                  ? 'Needs attention'
                  : 'Not tested'}
            </span>
            {item.stale && <span className="badge warn">Recheck after changes</span>}
          </div>
        ))}
    </div>
  );
}
export function SelectTarget({
  profiles,
  target,
  onChange,
}: {
  profiles: Profile[];
  target: Target | null;
  onChange: (target: Target | null) => void;
}) {
  const key = targetKey;
  return (
    <label className="field">
      <span>Controller connection</span>
      <select
        value={key(target)}
        onChange={(event) =>
          onChange(
            profiles.find((item) => key(item.binding) === event.target.value)?.binding || null,
          )
        }
      >
        <option value="">Choose a linked controller</option>
        {profiles
          .filter((item) => item.binding)
          .map((item) => (
            <option key={item.id} value={key(item.binding)}>
              {item.nickname}
            </option>
          ))}
      </select>
    </label>
  );
}
export function humanSummary(value: Data): string {
  if (typeof value.summary === 'string') return value.summary;
  if (typeof value.message === 'string') return value.message;
  return Object.entries(value)
    .filter(([, item]) => typeof item === 'string')
    .map(([key, item]) => `${key.replaceAll('_', ' ')}: ${item}`)
    .join('\n');
}
export function statusPart(status: Data | null, key: string): Data {
  return status && object(status[key]) ? status[key] : {};
}
export function serviceState(
  status: Data | null,
  key: string,
): { active: boolean; enabled: boolean; state: string } {
  const value = statusPart(statusPart(status, 'services'), key);
  return {
    active: value.active === true,
    enabled: value.enabled === true,
    state: text(value.state, 'unknown'),
  };
}
