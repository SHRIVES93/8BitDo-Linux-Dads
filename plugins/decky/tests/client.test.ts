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
  const values = new Map<string, string>();
  const store = { getItem: (key: string) => values.get(key) ?? null,
    setItem: (key: string, value: string) => { values.set(key, value); },
    removeItem: (key: string) => { values.delete(key); } };
  const live = { ...status(), capabilities: { ...status().capabilities, operations: true } };
  const calls: string[] = [];
  const transport = async (action: string) => {
    calls.push(action);
    if (action === "status") return success(live);
    if (action === "operation_status") return success({ state: "outcome_unknown" });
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
