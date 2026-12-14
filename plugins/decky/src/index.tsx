import { callable, definePlugin } from "@decky/api";
import {
  ButtonItem, ConfirmModal, DropdownItem, PanelSection, PanelSectionRow,
  ToggleField, showModal,
} from "@decky/ui";
import { useEffect, useMemo, useState } from "react";
import { FaGamepad } from "react-icons/fa";
import { CompanionClient } from "./client.js";
import { type Envelope, type Parameters, receiverKey, receiverOptions } from "./protocol.js";

const request = callable<[action: string, parameters: Parameters], Envelope>("request");
const textStyle = { fontSize: "13px", lineHeight: 1.5, overflowWrap: "anywhere" as const };

function confirm(title: string, description: string, action: () => void): void {
  showModal(<ConfirmModal strTitle={title} strDescription={description}
    strOKButtonText="Continue" strCancelButtonText="Cancel" onOK={action} />);
}

function Content() {
  const client = useMemo(() => new CompanionClient(request), []);
  const [state, setState] = useState(client.state);
  const [receiver, setReceiver] = useState("");
  const [trigger, setTrigger] = useState("xbox");

  useEffect(() => {
    const unsubscribe = client.subscribe(setState);
    void client.refresh();
    return unsubscribe;
  }, [client]);

  useEffect(() => {
    if (!state.status) return;
    const options = receiverOptions(state.status);
    setReceiver(receiverKey(state.status.receiver.id, state.status.receiver.port) || options[0]?.data || "");
    setTrigger(state.status.receiver.trigger === "connect" ? "connect" : "xbox");
  }, [state.status]);

  const status = state.status;
  const disabled = state.busy || !!state.error;
  const settingsDisabled = disabled || status?.capabilities.settings === false;
  const receivers = status ? receiverOptions(status) : [];
  const delayOptions = status && status.capabilities.settings !== false ? [...new Set([0, 1, 2, 3, 5, 10, 15, 30, 60, Number(status.settings.RESUME_DELAY)])]
    .sort((a, b) => a - b).map((seconds) => ({ data: String(seconds), label: `${seconds} seconds` })) : [];
  const changeReceiver = (enabled: boolean) => {
    const [id, port] = receiver.split("|");
    void client.run("receiver", enabled ? { enabled, id, trigger, ...(port ? { port } : {}) } : { enabled });
  };
  const startup = (operation: "enable" | "disable" | "restore") => {
    const descriptions = {
      enable: "Save the current preferences, services, and shortcut for repair at login? This replaces the previous saved setup.",
      disable: "Turn off automatic repair at login? Your current controller and resume services will keep their settings.",
      restore: "Restore your saved preferences and managed services? Current settings may be replaced; the app keeps a backup before restoring changed preferences.",
    };
    confirm(operation === "restore" ? "Restore saved setup?" : operation === "enable" ? "Save for login?" : "Turn off login repair?",
      descriptions[operation], () => void client.run("startup", { operation, confirm: true }));
  };

  return <>
    <PanelSection title="Your setup">
      <PanelSectionRow>
        <div style={textStyle} role="status" aria-live="polite">
          {state.busy ? "Checking or applying your request…" : state.message ?? "Less tinkering. More gaming."}
          {status && <div>Button Buddy {status.version} · {status.diagnostics.desktop} · {status.diagnostics.session}</div>}
        </div>
      </PanelSectionRow>
      {state.error && <PanelSectionRow><div role="alert" style={textStyle}>{state.error}</div></PanelSectionRow>}
      <PanelSectionRow><ButtonItem layout="below" disabled={state.busy} onClick={() => void client.refresh()}>
        Refresh status
      </ButtonItem></PanelSectionRow>
      {!status && <PanelSectionRow><div style={textStyle}>
        Install or update Button Buddy on the desktop, complete setup there, then refresh this panel.
        The desktop application works independently of Decky.
      </div></PanelSectionRow>}
      {status && <PanelSectionRow><div style={textStyle}>
        Controller refresh: {status.services.receiver.state ?? (status.services.receiver.active ? "Running" : "Stopped")}<br />
        Resume actions: {status.services.listener.state ?? (status.services.listener.active ? "Running" : "Stopped")}<br />
        Login repair: {status.startup.enabled ? "On" : "Off"}
      </div></PanelSectionRow>}
    </PanelSection>

    {status && <>
      <PanelSection title="TV recovery">
        <PanelSectionRow><ButtonItem layout="below" disabled={disabled || !status.capabilities.refresh_display}
          description="Briefly turns all screens off and back on. HDMI audio may pause."
          onClick={() => confirm("Refresh all screens?", "All screens will go dark for about two seconds, then turn back on. HDMI audio may pause briefly.",
            () => void client.run("refresh_display", { confirm: true }))}>
          Refresh TV now
        </ButtonItem></PanelSectionRow>
        {!status.capabilities.refresh_display && <PanelSectionRow><div style={textStyle}>
          TV refresh requires the supported Plasma Wayland desktop and display tools. Check setup in the desktop app.
        </div></PanelSectionRow>}
      </PanelSection>

      <PanelSection title="Controller">
        {receivers.length > 0 ? <>
          <PanelSectionRow><DropdownItem label="Receiver" layout="below" selectedOption={receiver}
            rgOptions={receivers} disabled={disabled || !status.capabilities.receiver}
            onChange={(option) => setReceiver(String(option.data))} /></PanelSectionRow>
          <PanelSectionRow><DropdownItem label="Refresh when" layout="below" selectedOption={trigger}
            rgOptions={[{ data: "xbox", label: "First Xbox/Guide/Home tap after connection" }, { data: "connect", label: "Controller reconnects" }]}
            disabled={disabled || !status.capabilities.receiver} onChange={(option) => setTrigger(String(option.data))} /></PanelSectionRow>
          {status.receiver.trigger === "legacy" && <PanelSectionRow><div style={textStyle}>
            An older trigger is installed. Choose a behavior and apply it when you are ready.
          </div></PanelSectionRow>}
          <PanelSectionRow><ButtonItem layout="below" disabled={disabled || !status.capabilities.receiver || !receiver}
            description="Applies the choices above and enables controller TV refresh."
            onClick={() => changeReceiver(true)}>Apply controller settings</ButtonItem></PanelSectionRow>
        </> : <PanelSectionRow><div style={textStyle}>
          No supported receiver found. Connect your receiver and complete setup in the desktop app.
        </div></PanelSectionRow>}
        <PanelSectionRow><ButtonItem layout="below"
          disabled={disabled || (!status.services.receiver.enabled && !status.services.receiver.active)}
          onClick={() => changeReceiver(false)}>Turn off controller TV refresh</ButtonItem></PanelSectionRow>
      </PanelSection>

      <PanelSection title="After resume">
        <PanelSectionRow><ToggleField label="Run actions after resume" checked={status.services.listener.enabled}
          description="Uses the existing login service, even when Steam is closed."
          disabled={disabled || status.capabilities.listener === false} onChange={(enabled) => void client.run("listener", { enabled })} /></PanelSectionRow>
        {status.capabilities.listener === false && client.canStopListener && <PanelSectionRow>
          <ButtonItem layout="below" disabled={disabled}
            description="Stop the resume listener and turn off its start at login."
            onClick={() => void client.stopListener()}>Stop resume actions</ButtonItem>
        </PanelSectionRow>}
        <PanelSectionRow><ToggleField label="Open Steam Big Picture" checked={status.settings.OPEN_STEAM_BIG_PICTURE === "1"}
          disabled={settingsDisabled} onChange={(enabled) => void client.setting("OPEN_STEAM_BIG_PICTURE", enabled ? "1" : "0")} /></PanelSectionRow>
        <PanelSectionRow><ToggleField label="Start Steam if closed" checked={status.settings.START_STEAM === "1"}
          disabled={settingsDisabled} onChange={(enabled) => void client.setting("START_STEAM", enabled ? "1" : "0")} /></PanelSectionRow>
        <PanelSectionRow><DropdownItem label="Wait after resume" layout="below" selectedOption={status.settings.RESUME_DELAY}
          rgOptions={delayOptions} disabled={settingsDisabled}
          onChange={(option) => void client.setting("RESUME_DELAY", String(option.data))} /></PanelSectionRow>
      </PanelSection>

      <PanelSection title="Saved setup">
        {status.startup.error && <PanelSectionRow><div role="alert" style={textStyle}>{status.startup.error}</div></PanelSectionRow>}
        <PanelSectionRow><ButtonItem layout="below" disabled={settingsDisabled || status.capabilities.startup === false} onClick={() => startup("enable")}>
          Save for login
        </ButtonItem></PanelSectionRow>
        <PanelSectionRow><ButtonItem layout="below" disabled={disabled || !status.startup.enabled || !status.startup.saved}
          onClick={() => startup("restore")}>Restore saved setup</ButtonItem></PanelSectionRow>
        <PanelSectionRow><ButtonItem layout="below" disabled={disabled || !status.startup.enabled}
          onClick={() => startup("disable")}>Turn off login repair</ButtonItem></PanelSectionRow>
      </PanelSection>

      <PanelSection title="Help and desktop app">
        <PanelSectionRow><ButtonItem layout="below" disabled={disabled || !status.capabilities.open_desktop}
          description="Open the full settings and offline user guide in your desktop session."
          onClick={() => void client.run("open_desktop")}>Open desktop app</ButtonItem></PanelSectionRow>
        {status.capabilities.open_desktop && typeof SteamClient !== "undefined"
          && typeof SteamClient.UI?.ExitBigPictureMode === "function" && <PanelSectionRow>
          <ButtonItem layout="below" disabled={state.busy}
            description="Return to your existing desktop to see the app window."
            onClick={() => confirm("Leave Big Picture?", "Return to your current desktop session? Button Buddy's background services will keep running.",
              () => SteamClient.UI.ExitBigPictureMode())}>Exit Big Picture</ButtonItem>
        </PanelSectionRow>}
        <PanelSectionRow><div style={textStyle}>
          Turn on the controller and wait for it to connect. With the button trigger enabled, tap Xbox/Guide/Home once to refresh the TV.
          Xbox, Guide and Home are names for the same central system button.
          Physical wake still depends on your receiver and PC firmware.
        </div></PanelSectionRow>
        {[...new Set([...status.warnings, ...status.diagnostics.guidance])].map((tip) =>
          <PanelSectionRow key={tip}><div style={textStyle}>{tip}</div></PanelSectionRow>)}
      </PanelSection>
    </>}
  </>;
}

export default definePlugin(() => ({
  name: "Button Buddy",
  titleView: <>Button Buddy ’95</>,
  content: <Content />,
  icon: <FaGamepad />,
}));
