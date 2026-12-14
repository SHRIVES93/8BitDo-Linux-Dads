import { readFileSync, readdirSync } from "node:fs";
import assert from "node:assert/strict";
import test from "node:test";
import { CompanionClient } from "../src/client.js";
import { CompanionError, type Parameters, type Status, parseStatus, receiverOptions, unpack } from "../src/protocol.js";

function status(revision = "revision-one"): Status {
  return {
    version: "0.21.0", revision,
    settings: { OPEN_STEAM_BIG_PICTURE: "1", START_STEAM: "0", RESUME_DELAY: "3" },
    diagnostics: { distribution: "cachyos", desktop: "Plasma", session: "wayland", guidance: [],
      usb: [{ id: "2dc8:2031", gamepad: true, xpad: true, wake: "enabled" }] },
    services: { listener: { active: true, enabled: true }, receiver: { active: true, enabled: true } },
    receiver: { id: "2dc8:2031", trigger: "xbox" },
    startup: { enabled: true, saved: true, error: null },
    capabilities: { refresh_display: true, open_desktop: true, receiver: true },
    warnings: [],
  };
}
const success = (result: unknown) => ({ api_version: 1, ok: true, result });
const failure = (code: string, message: string) => ({ api_version: 1, ok: false, error: { code, message } });
const operationKey = (id: string) => "button-buddy.pending-operation.v2:" + id;
const operationReceipt = (id: unknown, state: string, result?: unknown) => ({
  operation_id: id, state, created_at: 100, updated_at: 101, ...(result ? { result } : {}),
});
function operationStore() {
  const values = new Map<string, string>();
  const store = { getItem: (key: string) => values.get(key) ?? null,
    setItem: (key: string, value: string) => { values.set(key, value); },
    removeItem: (key: string) => { values.delete(key); },
    key: (index: number) => [...values.keys()][index] ?? null,
    get length() { return values.size; } };
  return { values, store };
}
const trackedStatus = () => ({ ...status(), capabilities: { ...status().capabilities, operations: true } });

test("loads the installed application's state without a mutation", async () => {
  const calls: string[] = [];
  const client = new CompanionClient(async (action) => { calls.push(action); return success(status()); });
  await client.refresh();
  assert.deepEqual(calls, ["status"]);
  assert.equal(client.state.status?.receiver.id, "2dc8:2031");
  assert.equal(client.state.busy, false);
  assert.equal(client.state.error, null);
});

test("unknown protocol versions and malformed responses never become editable state", async () => {
  for (const response of [null, {}, success(null), { api_version: 2, ok: true, result: status() }, success({})]) {
    let calls = 0;
    const client = new CompanionClient(async () => { calls++; return response; });
    await client.refresh();
    await client.run("refresh_display", { confirm: true });
    assert.equal(calls, 1);
    assert.equal(client.state.status, null);
    assert.match(client.state.error ?? "", /incompatible/);
  }
});

test("keeps actionable missing-install guidance and does not execute from the error state", async () => {
  let calls = 0;
  const client = new CompanionClient(async () => {
    calls++;
    return failure("not_installed", "Install Button Buddy on the desktop, then refresh status.");
  });
  await client.refresh();
  await client.setting("START_STEAM", "1");
  assert.equal(calls, 1);
  assert.match(client.state.error ?? "", /Install Button Buddy/);
});

test("rapid repeated presses issue one mutation and one subsequent status read", async () => {
  const calls: string[] = [];
  let release!: (value: unknown) => void;
  const pending = new Promise((resolve) => { release = resolve; });
  const client = new CompanionClient(async (action) => {
    calls.push(action);
    return action === "refresh_display" ? pending : success(status());
  });
  await client.refresh();
  const first = client.run("refresh_display", { confirm: true });
  const second = client.run("refresh_display", { confirm: true });
  await client.refresh();
  assert.equal(client.state.busy, true);
  release(success({ message: "Screens refreshed." }));
  await Promise.all([first, second]);
  assert.deepEqual(calls, ["status", "refresh_display", "status"]);
  assert.equal(client.state.message, "Screens refreshed.");
});

test("setting changes carry the displayed revision and adopt the resulting authoritative state", async () => {
  const calls: [string, Parameters][] = [];
  let revision = "first";
  const client = new CompanionClient(async (action, parameters) => {
    calls.push([action, parameters]);
    if (action === "status") return success(status(revision));
    revision = "second";
    return success({ message: "Preferences saved." });
  });
  await client.refresh();
  await client.setting("RESUME_DELAY", "10");
  assert.deepEqual(calls[1], ["settings", { changes: { RESUME_DELAY: "10" }, revision: "first" }]);
  assert.equal(client.state.status?.revision, "second");
  assert.equal(client.state.status?.settings.RESUME_DELAY, "3");
});

test("a stale revision refreshes state and never replays a write", async () => {
  const calls: string[] = [];
  let revision = "first";
  const client = new CompanionClient(async (action) => {
    calls.push(action);
    if (action === "status") return success(status(revision));
    revision = "desktop-change";
    return failure("conflict", "Settings changed on the desktop. Refresh before trying again.");
  });
  await client.refresh();
  await client.setting("START_STEAM", "1");
  await client.setting("START_STEAM", "1");
  assert.deepEqual(calls, ["status", "settings", "status"]);
  assert.equal(client.state.status?.revision, "desktop-change");
  assert.match(client.state.error ?? "", /changed on the desktop/);
  await client.refresh();
  assert.equal(client.state.error, null);
});

test("a successful action followed by lost status is not repeated", async () => {
  const calls: string[] = [];
  let lost = false;
  const client = new CompanionClient(async (action) => {
    calls.push(action);
    if (action === "status") {
      if (lost) throw new Error("Disconnected");
      return success(status());
    }
    lost = true;
    return success({ message: "Launched." });
  });
  await client.refresh();
  await client.run("open_desktop");
  await client.run("open_desktop");
  assert.deepEqual(calls, ["status", "open_desktop", "status"]);
  assert.match(client.state.error ?? "", /action completed/);
});

test("a transport failure exposes recovery guidance without leaking exception details", async () => {
  const client = new CompanionClient(async () => { throw new Error("private internal traceback"); });
  await client.refresh();
  assert.match(client.state.error ?? "", /Check the desktop installation/);
  assert.doesNotMatch(client.state.error ?? "", /private/);
  assert.equal(client.state.busy, false);
});

test("closing a panel removes state notifications without disabling a service", async () => {
  const calls: string[] = [];
  const client = new CompanionClient(async (action) => { calls.push(action); return success(status()); });
  let updates = 0;
  const unsubscribe = client.subscribe(() => { updates++; });
  unsubscribe();
  await client.refresh();
  assert.equal(updates, 1);
  assert.deepEqual(calls, ["status"]);
});

test("receiver choices retain a disconnected configured pad and exclude unsupported devices", () => {
  const value = status();
  value.receiver.id = "2dc8:6009";
  value.diagnostics.usb?.push({ id: "045e:028e", gamepad: true, xpad: true, wake: "enabled" });
  value.diagnostics.usb?.push({ id: "2dc8:2031", gamepad: true, xpad: true, wake: "enabled" });
  assert.deepEqual(receiverOptions(value).map((option) => option.data), ["2dc8:2031", "2dc8:6009"]);
  assert.match(receiverOptions(value)[1].label, /no controller input/);
  value.diagnostics.usb = null;
  assert.deepEqual(receiverOptions(value).map((option) => option.data), ["2dc8:6009"]);
});

test("invalid status fields fail closed before controls render", () => {
  for (const patch of [
    { settings: { RESUME_DELAY: "99", START_STEAM: "0", OPEN_STEAM_BIG_PICTURE: "1" } },
    { capabilities: { refresh_display: true } },
    { receiver: { id: "invalid", trigger: "connect" } },
    { services: { listener: { active: true, enabled: true }, receiver: { active: "yes", enabled: true } } },
  ]) assert.throws(() => parseStatus({ ...status(), ...patch }), CompanionError);
  assert.throws(() => unpack(failure("confirmation_required", "Confirm screen refresh first.")), /Confirm screen refresh/);
});


test("partial health remains readable without editable default settings", async () => {
  const partial = { ...status(), settings: {}, revision: "",
    health: { settings: { state: "unavailable", reason: "settings_unreadable" } },
    capabilities: { ...status().capabilities, settings: false } };
  assert.deepEqual(parseStatus(partial).settings, {});
  const calls: string[] = [];
  const client = new CompanionClient(async action => { calls.push(action); return success(partial); });
  await client.refresh();
  await client.setting("START_STEAM", "1");
  assert.deepEqual(calls, ["status"]);
  assert.equal(client.state.error, null);
  assert.throws(() => parseStatus({ ...partial, health: undefined }), CompanionError);
  assert.throws(() => parseStatus({ ...partial, settings: status().settings }), CompanionError);
});

test("unreadable settings still allow stopping a known resume listener", async () => {
  const partial = { ...status(), settings: {}, revision: "",
    health: { settings: { state: "unavailable", reason: "settings_unreadable" } },
    capabilities: { ...status().capabilities, settings: false, listener: false } };
  const calls: [string, Parameters][] = [];
  const client = new CompanionClient(async (action, parameters) => {
    calls.push([action, parameters]);
    return success(action === "status" ? partial : { message: "Resume listener disabled." });
  });
  await client.refresh();
  assert.equal(client.canStopListener, true);
  await client.stopListener();
  assert.deepEqual(calls, [["status", {}], ["listener", { enabled: false }], ["status", {}]]);
  assert.equal(client.state.error, null);
  assert.equal(client.state.message, "Resume listener disabled.");
  assert.deepEqual(client.state.status?.settings, {});
});

test("stop controls need observed running or known enabled state", async () => {
  for (const [listener, allowed] of [
    [{ active: false, enabled: false, enablement_known: false, state: "unknown" }, false],
    [{ active: false, enabled: true, enablement_known: false }, false],
    [{ active: false, enabled: true, enablement_known: true }, true],
    [{ active: true, enabled: false, enablement_known: false }, true],
  ] as const) {
    const value = { ...status(), services: { ...status().services, listener: { ...listener } } };
    const actions: string[] = [];
    const client = new CompanionClient(async action => {
      actions.push(action);
      return success(action === "status" ? value : {});
    });
    await client.refresh();
    assert.equal(client.canStopListener, allowed);
    await client.stopListener();
    assert.equal(actions.includes("listener"), allowed);
  }
});


test("identical receivers remain distinct choices by physical port", () => {
  const value = status();
  value.diagnostics.usb = [
    { id: "2dc8:2031", port: "1-2", gamepad: true, xpad: true, wake: "enabled" },
    { id: "2dc8:2031", port: "1-3", gamepad: true, xpad: true, wake: "enabled" },
  ];
  value.receiver.port = "1-2";
  assert.deepEqual(receiverOptions(value).map(item => item.data), ["2dc8:2031|1-2", "2dc8:2031|1-3"]);
});


test("shared API 1 legacy and recovery fixtures stay readable", () => {
  for (const name of readdirSync("../../protocol/fixtures")) {
    const value = JSON.parse(readFileSync("../../protocol/fixtures/" + name, "utf8"));
    assert.doesNotThrow(() => parseStatus(value), name);
  }
});


test("a reopened panel queries an interrupted operation without replay", async () => {
  const { values, store } = operationStore();
  const live = trackedStatus();
  const calls: string[] = [];
  const transport = async (action: string, parameters: Parameters) => {
    calls.push(action);
    if (action === "status") return success(live);
    if (action === "operation_status") return success(operationReceipt(parameters.id, "outcome_unknown"));
    throw new Error("connection lost after request");
  };
  const first = new CompanionClient(transport, store);
  await first.refresh();
  await first.run("refresh_display", { confirm: true });
  assert.equal(values.size, 1);
  const reopened = new CompanionClient(transport, store);
  await reopened.refresh();
  assert.equal(calls.filter(action => action === "refresh_display").length, 1);
  assert.equal(calls.filter(action => action === "operation_status").length, 1);
  assert.match(reopened.state.error ?? "", /not repeated/);
  assert.equal(values.size, 0);
});

test("one panel finishing cannot erase another panel's pending request", async () => {
  const { values, store } = operationStore();
  const releases: ((value: unknown) => void)[] = [], ids: string[] = [], queries: string[] = [];
  const transport = async (action: string, parameters: Parameters) => {
    if (action === "status") return success(trackedStatus());
    if (action === "operation_status") {
      queries.push(String(parameters.id));
      return success(operationReceipt(parameters.id, "running"));
    }
    ids.push(String(parameters.operation_id));
    return new Promise(resolve => releases.push(resolve));
  };
  const first = new CompanionClient(transport, store), second = new CompanionClient(transport, store);
  const observer = new CompanionClient(transport, store);
  await first.refresh(); await second.refresh();
  const a = first.run("refresh_display", { confirm: true });
  const b = second.run("refresh_display", { confirm: true });
  assert.equal(ids.length, 2);
  assert.equal(values.size, 2);
  releases[0](success({ message: "First finished." }));
  await a;
  assert.deepEqual([...values.values()], [ids[1]]);
  assert.equal(second.state.busy, true);
  await observer.refresh();
  assert.deepEqual(queries, [ids[1]]);
  assert.match(observer.state.error ?? "", /still running/);
  releases[1](success({ message: "Second finished." }));
  await b;
  assert.equal(values.size, 0);
});

test("legacy interrupted IDs survive a newer panel's successful request", async () => {
  const { values, store } = operationStore();
  const legacyId = "c348a9de-5a33-4763-a662-8a02c4b1cedc";
  let release!: (value: unknown) => void;
  let legacyFinished = false;
  const transport = async (action: string, parameters: Parameters) => {
    if (action === "status") return success(trackedStatus());
    if (action === "operation_status") return success(operationReceipt(parameters.id,
      parameters.id === legacyId && legacyFinished ? "completed" : "running", success({ message: "Older request finished." })));
    return new Promise(resolve => { release = resolve; });
  };
  const active = new CompanionClient(transport, store);
  await active.refresh();
  store.setItem("button-buddy.pending-operation.v1", legacyId);
  const newer = active.run("open_desktop");
  const reopened = new CompanionClient(transport, store);
  await reopened.refresh();
  release(success({ message: "Newer request finished." }));
  await newer;
  assert.equal(values.get("button-buddy.pending-operation.v1"), legacyId);
  assert.equal(values.get(operationKey(legacyId)), legacyId);
  legacyFinished = true;
  await reopened.refresh();
  assert.match(reopened.state.message ?? "", /Older request finished/);
  assert.equal(values.has(operationKey(legacyId)), false);
  assert.equal(values.has("button-buddy.pending-operation.v1"), false);
});

test("completed API failures display the saved message and settle only their receipt", async () => {
  const { values, store } = operationStore();
  const id = "c348a9de-5a33-4763-a662-8a02c4b1cedc";
  store.setItem(operationKey(id), id);
  const saved = failure("settings_conflict", "Settings changed in another window. Reload settings and try again.");
  const calls: string[] = [];
  const client = new CompanionClient(async action => {
    calls.push(action);
    return success(action === "status" ? trackedStatus() : operationReceipt(id, "completed", saved));
  }, store);
  await client.refresh();
  assert.equal(client.state.error, saved.error.message);
  assert.equal(values.size, 0);
  await client.refresh();
  assert.equal(client.state.error, null);
  assert.deepEqual(calls, ["status", "operation_status", "status"]);
});

test("a mismatched or malformed receipt cannot discard a pending ID", async () => {
  const id = "c348a9de-5a33-4763-a662-8a02c4b1cedc";
  for (const receipt of [
    operationReceipt("e8e5f318-0923-4a1b-8518-b74a94f6c72b", "completed", success({})),
    operationReceipt(id, "completed", {}),
    operationReceipt(id, "unexpected"),
    { operation_id: id, state: "running" },
    { ...operationReceipt(id, "running"), state: ["running"] },
  ]) {
    const { values, store } = operationStore();
    store.setItem(operationKey(id), id);
    const client = new CompanionClient(async action => success(action === "status" ? trackedStatus() : receipt), store);
    await client.refresh();
    assert.match(client.state.error ?? "", /incompatible response/);
    assert.equal(values.get(operationKey(id)), id);
  }
});

test("an invalid stored ID requires review without locking the panel forever", async () => {
  const { values, store } = operationStore();
  store.setItem("button-buddy.pending-operation.v1", "broken request ID");
  const calls: string[] = [];
  const client = new CompanionClient(async action => { calls.push(action); return success(trackedStatus()); }, store);
  await client.refresh();
  assert.match(client.state.error ?? "", /saved request ID was unreadable/);
  assert.equal(values.size, 0);
  await client.refresh();
  assert.equal(client.state.error, null);
  assert.deepEqual(calls, ["status", "status"]);
});
