import { useLayoutEffect, useRef, useState } from 'react';
import { Notice } from './components.js';
import { useApp } from './context.js';
import { captureGamepad } from './navigation.js';
import { inputNames, N64Reader } from './quiver-input.js';

const projects = { zelda64: 'Zelda 64: Recompiled', banjo: 'Banjo: Recompiled' };
type Project = keyof typeof projects;
type Connection = 'bluetooth' | 'xinput';
interface Layout {
  ready: boolean;
  message: string;
  existing: boolean;
  camera: boolean;
  steps: { button: string; output: string }[];
  options: string;
}

function Learn({
  steps,
  finish,
  cancel,
}: {
  steps: Layout['steps'];
  finish: (inputs: number[]) => void;
  cancel: () => void;
}) {
  const [inputs, setInputs] = useState<number[]>([]);
  const [hint, setHint] = useState('');
  const [reader, setReader] = useState(() => new N64Reader());
  useLayoutEffect(() => {
    return captureGamepad((pads) => {
      const input = reader.sample(pads, inputs);
      if (reader.hint !== hint) setHint(reader.hint);
      if (input === undefined) return;
      const next = [...inputs, input];
      if (next.length === steps.length) finish(next);
      else setInputs(next);
    });
  }, [inputs, reader, hint, steps, finish]);

  function retry(keep: number[]) {
    setInputs(keep);
    setHint('');
    setReader(new N64Reader());
  }

  return (
    <>
      <div role="status">
        <p className="eyebrow">
          Button {inputs.length + 1} of {steps.length}
        </p>
        <h3>Press {steps[inputs.length]?.button}</h3>
        <p>{hint || 'Press and release just this button on the N64 controller.'}</p>
        {inputs.length > 0 && (
          <p className="subtle">
            Last press · {steps[inputs.length - 1]?.button} → {inputNames[inputs.at(-1)!]}
          </p>
        )}
      </div>
      <div className="button-row">
        <button
          className="button secondary"
          disabled={!inputs.length}
          onClick={() => retry(inputs.slice(0, -1))}
        >
          Undo last press
        </button>
        <button className="button secondary" onClick={() => retry([])}>
          Start over
        </button>
        <button className="text-button" onClick={cancel}>
          Cancel learning
        </button>
      </div>
    </>
  );
}

function Flags({ game, layout, direct }: { game: string; layout: Layout; direct: boolean }) {
  const text = useRef<HTMLTextAreaElement>(null);
  const [status, setStatus] = useState('');
  async function copy() {
    try {
      await navigator.clipboard.writeText(layout.options);
      setStatus('Copied. Paste the flags into ' + game + ' in Quiver.');
    } catch {
      text.current?.focus();
      text.current?.select();
      setStatus('Copy the selected launch flags with Ctrl+C.');
    }
  }
  return (
    <>
      <h3>Use this layout for {game}</h3>
      {direct && (
        <p>
          Copy both settings together. One lets Linux handle Nintendo Classic controllers in this
          game only. The other maps the N64 buttons, including ZR to open the game menu.
        </p>
      )}
      <label className="field">
        <span>Launch flags</span>
        <textarea readOnly ref={text} rows={4} value={layout.options} />
      </label>
      <button className="button primary" onClick={() => void copy()}>
        Copy launch flags
      </button>
      <p role="status">{status}</p>
      <ol className="action-list">
        <li>
          Open this game in Quiver and choose{' '}
          <strong>Manage → Setup → Launch options → Launch flags</strong>.
        </li>
        <li>
          Paste the flags at the start.{' '}
          {layout.existing && <strong>Keep your existing flags after one space. </strong>}Save the
          changes.
        </li>
        <li>
          Start the game in Quiver and test A, B, Z, R and all four C buttons. If Steam changes the
          inputs, use the game’s own Quiver shortcut in Steam and disable Steam Input for that
          shortcut only.
        </li>
      </ol>
      <p className="subtle">
        Other pads with the same device ID may use this layout in this game too. To undo, remove{' '}
        {direct ? 'both copied settings' : 'the copied flag'} from Launch flags and restore any
        Steam Input setting you changed on the shortcut.
      </p>
    </>
  );
}

export function QuiverLayout() {
  const app = useApp();
  const [project, setProject] = useState<Project>('zelda64');
  const [connection, setConnection] = useState<Connection>('bluetooth');
  const direct = connection === 'bluetooth';
  const [layout, setLayout] = useState<Layout | null>(null);
  const [inputs, setInputs] = useState<number[]>([]);
  const [loading, setLoading] = useState(false);
  const [learning, setLearning] = useState(false);

  async function check(learned: number[]) {
    setLearning(false);
    setLoading(true);
    setLayout(null);
    setInputs(learned);
    try {
      const params =
        !direct && learned.length
          ? { project, connection, inputs: learned }
          : { project, connection };
      setLayout(await app.client.read<Layout>('quiver_layout', params));
    } catch (error) {
      app.report(error);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="panel" aria-labelledby="quiver-title">
      <h2 id="quiver-title">Quiver layouts</h2>
      <p>
        Try the original controls with a Nintendo Switch Online (NSO) N64 controller. Save the
        launch flags in Quiver to apply the layout to one game. Checking a layout does not change
        wake settings or test whether the controller can wake your PC.
      </p>
      <div className="shortcut-layout">
        <label className="field">
          <span>Quiver project</span>
          <select
            disabled={loading || learning}
            value={project}
            onChange={(event) => {
              setProject(event.target.value as Project);
              setLayout(null);
            }}
          >
            {Object.entries(projects).map(([value, name]) => (
              <option key={value} value={value}>
                {name}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span>Controller connection</span>
          <select
            disabled={loading || learning}
            value={connection}
            onChange={(event) => {
              setConnection(event.target.value as Connection);
              setInputs([]);
              setLayout(null);
            }}
          >
            <option value="bluetooth">Direct Bluetooth</option>
            <option value="xinput">8BitDo adapter (XInput)</option>
          </select>
        </label>
        <button
          className="button secondary"
          disabled={loading || learning}
          onClick={() => void check(inputs)}
        >
          {loading ? 'Checking…' : 'Check Quiver'}
        </button>
      </div>
      {!layout && !loading && !inputs.length && (
        <p className="subtle">
          {direct
            ? 'Pair the controller directly with your PC in Bluetooth settings and connect it before checking. No button learning is needed.'
            : 'Connect the controller through one 8BitDo USB adapter in XInput mode before checking.'}
        </p>
      )}
      {!layout && inputs.length > 0 && !loading && (
        <p className="subtle">
          Check Quiver to reuse the buttons learned on this page with the same adapter.
        </p>
      )}
      {layout && (
        <>
          <Notice tone={layout.ready ? 'info' : 'warning'}>{layout.message}</Notice>
          {layout.camera && (
            <p className="subtle">
              Dual-analog camera is on. These assignments send C presses as buttons so they won’t
              move the camera.
            </p>
          )}
          {learning ? (
            <Learn
              steps={layout.steps}
              finish={(learned) => void check(learned)}
              cancel={() => setLearning(false)}
            />
          ) : (
            <>
              {layout.ready && layout.options && (
                <Flags game={projects[project]} layout={layout} direct={direct} />
              )}
              {layout.ready && !direct && (
                <>
                  <p className="subtle">
                    Connect only this controller. Gamepad navigation pauses while learning. Use a
                    keyboard or mouse to retry or cancel.
                  </p>
                  <button className="button secondary" onClick={() => setLearning(true)}>
                    {inputs.length ? 'Relearn buttons' : 'Learn buttons'}
                  </button>
                </>
              )}
              <details className="details" open={!layout.ready || !!layout.options}>
                <summary>
                  {layout.options ? 'Review button assignments' : 'Manual Steam Input layout'}
                </summary>
                <p>
                  These outputs assume the game’s default controls. Check any custom bindings first.
                  For manual setup, skip the Quiver flags, enable Steam Input on the game’s own
                  shortcut and assign the matching outputs there.
                </p>
                <dl className="fact-list">
                  {layout.steps.map(({ button, output }, index) => (
                    <div key={button}>
                      <dt>
                        {button}
                        {inputs[index] !== undefined && ' · adapter ' + inputNames[inputs[index]]}
                      </dt>
                      <dd>{output}</dd>
                    </div>
                  ))}
                </dl>
                <p>
                  The D-pad, left stick and Guide keep their usual inputs.{' '}
                  {!direct &&
                    'If two buttons send the same signal, check your adapter mode. PudgyPad needs ten distinct inputs.'}
                </p>
              </details>
            </>
          )}
        </>
      )}
    </section>
  );
}
