import { useCallback, useEffect, useId, useRef, useState } from 'react';
import { Icon, Loader, Notice } from './components.js';
import { useApp } from './context.js';
import { downloadSystemReport } from './download.js';
import { readWakeResearch, type WakeResearch as Research } from './wake-research.js';

export function WakeResearch() {
  const app = useApp(),
    [resources, setResources] = useState<Research | null>(null),
    [loading, setLoading] = useState(true),
    [expanded, setExpanded] = useState(false),
    [selectPrompt, setSelectPrompt] = useState(false),
    [copyMessage, setCopyMessage] = useState(''),
    prompt = useRef<HTMLTextAreaElement>(null),
    promptId = useId();

  const load = useCallback(async () => {
    setLoading(true);
    try {
      setResources(await readWakeResearch(app.client));
    } catch (error) {
      app.report(error);
    } finally {
      setLoading(false);
    }
  }, [app.client, app.report]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (selectPrompt && expanded) {
      prompt.current?.focus();
      prompt.current?.select();
      setSelectPrompt(false);
    }
  }, [expanded, selectPrompt]);

  async function copyPrompt() {
    if (!resources) return;
    try {
      if (!navigator.clipboard?.writeText) throw new Error('Clipboard unavailable');
      await navigator.clipboard.writeText(resources.prompt);
      setCopyMessage('Prompt copied. Paste it into the AI tool you choose.');
    } catch {
      setExpanded(true);
      setSelectPrompt(true);
      setCopyMessage('Copy was unavailable. The prompt is selected below; copy it manually.');
    }
  }

  const remoteGuide = resources ? new URL(resources.documentation_url) : null;
  if (remoteGuide) remoteGuide.hash = 'physical-remote-power-button';

  return (
    <section className="panel" aria-labelledby="wake-research-title">
      <h2 id="wake-research-title">Explore wake options</h2>
      <p>
        Interested in Wake-on-LAN? This starting prompt asks an AI to learn your exact motherboard,
        network adapter, BIOS, and Linux setup, then find the relevant manufacturer instructions. It
        keeps packet delivery, wake from sleep, and power-on after shutdown as separate tests.
      </p>
      {loading && !resources ? (
        <Loader label="Loading wake resources…" />
      ) : resources ? (
        <>
          <div className="button-row">
            <button
              className="button secondary"
              onClick={() => {
                void copyPrompt();
              }}
            >
              Copy AI prompt
            </button>
            <a
              href={resources.documentation_url}
              className="text-button"
              target="_blank"
              rel="noreferrer"
            >
              Read the wake guide <Icon name="arrow" />
            </a>
          </div>
          {copyMessage && <p role="status">{copyMessage}</p>}
          <details
            className="details"
            open={expanded}
            onToggle={(event) => setExpanded(event.currentTarget.open)}
          >
            <summary>Read or select the AI prompt</summary>
            <label className="field" htmlFor={promptId}>
              Wake-on-LAN starting prompt
            </label>
            <textarea id={promptId} ref={prompt} readOnly rows={12} value={resources.prompt} />
          </details>
          <p className="subtle">
            The prompt contains no collected hardware details. Button Buddy does not send it to an
            AI service. Review any details you choose to share with that service.
          </p>
          <h3>Share what your whole setup can do</h3>
          <p>
            Download a system report draft and fill in your reviewed hardware models and test
            results. Record Wake-on-LAN, USB standby power, USB wake, and each HDMI-CEC action
            separately, including what failed or remains untested. Include any BIOS changes, OS
            changes, and extra hardware needed on that same build.
          </p>
          <div className="button-row">
            <button
              className="button secondary"
              onClick={() => {
                try {
                  downloadSystemReport(resources.report);
                  app.message(
                    'System report draft downloaded. Fill it in and review before sharing.',
                  );
                } catch (error) {
                  app.report(error);
                }
              }}
            >
              <Icon name="download" />
              Download system report draft
            </button>
            <a
              href={resources.contribution_url}
              className="text-button"
              target="_blank"
              rel="noreferrer"
            >
              How to contribute a result <Icon name="arrow" />
            </a>
          </div>
          <Notice title="Your observations help the next builder.">
            Every feature starts as not tested. Working builds, partial results, and documented
            limitations are all useful. Review the file before sharing it; nothing is uploaded.
          </Notice>
          <h3>A physical remote is another option</h3>
          <p>
            A compatible remote power-button receiver connects to the motherboard’s power-switch
            header and acts like the case button. Check its motherboard connection and standby power
            requirements. This can help when the PC is in another room; a standalone remote does not
            require Home Assistant.
          </p>
          <a href={remoteGuide!.href} target="_blank" rel="noreferrer">
            Read about the remote power-button fallback
          </a>
        </>
      ) : (
        <button
          className="button secondary"
          disabled={loading}
          onClick={() => {
            void load();
          }}
        >
          Try loading wake resources again
        </button>
      )}
    </section>
  );
}
