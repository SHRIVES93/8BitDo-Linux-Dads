# Local browser application API

The browser sends a versioned JSON request to the [local service](browser-service.md).
The service runs the `web-api` handler in an isolated child process as the
logged-in user. It uses the same Python core as the CLI. Browser clients
cannot supply commands or file paths or write BIOS settings. Decky uses the
[companion API](companion-api.md).

```json
{"api_version":1,"action":"profiles","parameters":{}}
```

Every response is `{api_version:1,ok:true,result:{...}}` or
`{api_version:1,ok:false,error:{code,message}}`. A response may additionally have
`operation:{id,state}`. Requests are at most 16 KiB, must contain precisely the
three envelope keys, and reject duplicate JSON keys and non-finite numbers.
Parameters are strict: unsupported fields, file paths, commands and serialized
plans are rejected. Boolean fields require JSON booleans; settings remain strings.

## Operations and review

Every application mutation below requires an additional `operation_id` containing
a new canonical lowercase UUID. Before the service accepts HTTP 202, it durably
admits the UUID, canonical request fingerprint and action name. It stores no
replayable job or parameters. An already admitted ID is queried, never queued
again automatically, including after a crash before execution began.

The [operation ledger](operation-records.md) records running state before validation or effects
and stores the complete successful or failed envelope. Repeating an executed ID
with the same parameters returns its receipt; changing parameters produces
`operation_conflict`. The service owns queue lifetime.
Poll `operation_status` with `{id}` for
`{operation_id,state,created_at?,updated_at?,result?,error?}`. `result` is the
original complete API envelope. States include `not_found`, `running`,
`completed`, and `outcome_unknown`; the HTTP service also exposes `queued`.
An unknown outcome requires current-state inspection and a deliberate new ID.
It never authorizes automatic replay. Basic malformed requests, invalid IDs,
unsupported API versions and wrong-user requests fail before the ledger.

Use `operation_list` after authenticating, even if this origin has no browser
storage. It returns all unacknowledged admission summaries in stable pages, so a
new localhost port, browser or tab can rediscover requests. An admission without
an execution receipt is `not_found`; that is uncertainty to inspect, never
permission to replay it. The service overlays its locally queued/running state.
The list contains action names and timestamps, never private parameters or saved
result contents. Retrieve a matched complete receipt with `operation_status`.

After reading a completed receipt, acknowledge it with `operation_ack` using
`{id,confirm:true}`. Unknown or not-found outcomes need an explicit current-state
review before acknowledgement. Acknowledgement is idempotent bookkeeping: it has
no operation UUID of its own, no queue admission, and no separate receipt. It
marks the intent reviewed without deleting or changing the original receipt.
Queued/running requests refuse acknowledgement. An acknowledged unstarted ID can
never later begin execution; a deliberate new action needs a new UUID. A local
UUID whose request never reached admission can be acknowledged without writing
any server record, after ruling out an actual running receipt.

Reviewed changes return a `review` SHA-256 fingerprint. Apply sends the original
choice fields plus `review` and `confirm:true`. The server rebuilds the plan from
live state and compares it before applying any changes.
Review includes relevant device identity, topology, settings, package choices,
service state and desktop environment. No client-supplied `Plan` is accepted.
Fingerprint mismatch is `review_changed`; missing review is `review_required`.
The fingerprint checks freshness. The service handles authentication.
Privileged helpers recheck requests after administrator approval.

## Exact connections

A `target` is one of these exact bindings:

```json
{"kind":"usb","port":"1-2.3","id":"2dc8:3106"}
```

```json
{"kind":"bluetooth","adapter":"hci0","address":"AA:BB:CC:DD:EE:FF"}
```

Discovery returns these objects. Use them unchanged. A USB target is rechecked
on that port; identical products on other ports never substitute. A Bluetooth
target identifies the controller on its own radio, independently of other
devices sharing the USB adapter. Use the Bluetooth `target` for `bluetooth_wake`
and the matched USB `wake_target`, when present, for `wake_preview` and
`wake_apply`. A missing or replaced connection returns
`device_changed`. Nicknames and catalog choices never supply hardware identity.

## Reads

Optional parameters are followed by `?`. Omitted parameter objects are `{}`.

| Action | Parameters | Result |
| --- | --- | --- |
| `status` | none | Companion health, settings/revision, services, capabilities and warnings. |
| `operation_status` | `id` | Durable operation receipt described above. |
| `operation_list` | `limit?:integer,cursor?:string` | `{operations:[{operation_id,action,state,created_at,updated_at?}],next_cursor}`. Default limit 100; range 1–200. Timestamps are Unix seconds. Read every page, passing the opaque next cursor unchanged until it is null. |
| `catalog` | `query?,verified?` | `{controllers,unknown,colors}`. Search includes colorways and editions. Omit the boolean filter for all models. Records contain `id,name,family,image,product_url,connections,connection_note,aliases,verified,evidence,evidence_path,colorways`. Each colorway has `id,name,image`. Images are local `/assets/controllers/<id>.png` URLs or null. Use the model photo when a colorway lacks its own. `colors` maps label colors to hex values. |
| `profiles` | none | `{profiles,revision}`. Each record contains `id,model_id,colorway,nickname,color,preferred_player,binding,steam_player,steam_confirmed_at` plus optional `connection_type,wake_launch,shortcuts`. Colorway is a model-specific ID or null. Players are 1–4 or null. Observation dates are UTC or null. |
| `devices` | `all?:boolean` | `{usb,bluetooth,shared_hubs,problems}`. USB records contain `port,id,name,kind,drivers,inputs,gamepads,xpad_candidate,wakeup,parents`, plus `target,wake_policy`. Bluetooth records contain `address,name,adapter,paired,connected,trusted,usb_port?,usb_id?,target,wake_target,wake_allowed`. The controller’s `wake_allowed` is a boolean or `null` if unavailable. Errors appear in `problems` so callers can distinguish a failed source from an empty list. |
| `bluetooth_devices` | `adapter?` | `{adapters,devices,default_adapter}`. Adapters have `adapter,address,name,powered,discovering,is_default,usb_port?,usb_id?`. Devices have `address,name,paired,connected,trusted,adapter,target`. Cached and nearby devices are not hardware certification. |
| `firmware_check` | `id,revision` | Look up a saved profile and check its linked device on demand. Returns `status,version,source`. A `reported` result contains a string and `fwupd` or `bluetooth`. Otherwise both fields are null and status is `unlinked`, `disconnected`, `ambiguous`, `changed` or `unavailable`. No arbitrary target, URL, file or update operation is accepted. |
| `pro3_check` | `target` | Exact USB receiver only. Returns `current,running,source,problem,needs_evdev,choices`. Without an active local desktop, returns saved status and a session problem without opening input or offering changes. On the active desktop each choice has its own summary and review, including off for a saved, disconnected receiver. A reachable running layout can also return `test_review` and `test:{ready,remaining,home,refresh,suspend}`. Remaining time is in seconds. The three detection flags belong to the current relay. |
| `quiver_layout` | `project,connection?,inputs?` | `{ready,message,existing,camera,steps,options}`. Choose `zelda64` or `banjo`. The app selects `bluetooth` initially. This checks one connected hid-nintendo N64 pad and returns both flags without calibration. Omit `inputs` for Bluetooth. For `xinput` (the API default), omit inputs to inspect or send ten unique integers in step order for the mapping. Standard Gamepad buttons 0–11 and right-stick left, right, up and down (16–19) are accepted. Each request rechecks Quiver and hardware. No addresses or existing flags are returned. No files are written. |
| `console_check` | none | `{options:[{id,state,detail,review}]}` for `steam`, `cursor`, `lock` and `login`. States are `available`, `managed`, `already`, `unavailable` or `manual`. No controller required. |
| `plex_check` | `account?:string` | `{accounts,account,running,problem,options:[{id,state,detail,review}]}`. Select one of the returned numeric Steam folder names if several are present. The single-account case uses an empty string. IDs are `install`, `shortcut`, `art` and `layout`. Only `available` and `managed` allow changes. |
| `setup_check` | `target` | `{target,review,ready,checks,actions,blockers,summary,instruction,pro3_layout_saved}`. The wizard skips Steam mapping for a saved Pro 3 layout on this receiver, including while it waits for the controller. Unsupported TV connections return blockers while keeping wake available. |
| `wake_preview` | `target,state,persistent,parents,undo?,receiver_only?` | `{target,review,summary,plan}`. `state` is `enabled` or `disabled`; other choices are booleans. `receiver_only:true` requires a matching Pro 3 receiver with a disabled wake switch and no managed policy. Set `state` to `enabled` and leave `persistent`, `parents` and `undo` false. The helper refuses to replace an existing policy. Use ordinary undo for recovery. Public plan has `action,port,id,state,persistent,parents,topology,recovery,changes`; each change has `port,id,state`. |
| `settings_get` | none | `{settings,settings_revision,revision,fields,hdmi_warning}`. Both revision fields are identical. Metadata is described below. |
| `display_modes` | none | `{outputs:[{name,current,current_timing,modes:[{id,timing}]}]}` for active outputs. |
| `display_diagnose` | none | Manual read returning `{summary,window_minutes,drm,journal}`. HDMI connector states and a bounded summary of selected kernel and user journal events from the last 15 minutes of this boot. Each source reports its availability. Counts and latest local times omit raw messages and device names. No observation is saved. |
| `display_cycle_preview` | `output,temporary,expected?` | `{review,output,temporary,expected,summary}`. The returned `temporary`/`expected` are human-readable timings. Preserve the original choice fields when applying its review. |
| `dependencies_check` | `features?` | `{features,review,ready,can_install,packages,summary}`. The browser offers `core`, `usb`, `bluetooth` and `display`. The Pro 3 layout review requests `pro3` separately. See `browser_api._FEATURES` for accepted values. Omit `features` for desktop defaults. |
| `shortcut_inspect` | `key?` | `{state,key,message,legacy,keys}`. Keys are Ctrl+Alt+Shift plus one uppercase A–Z; default R. |
| `verification_history` | `target` | `{checks,history,latest}`. Checks are `input,trigger,wake,picture,audio`. Each saved record has `id,device,check,answer,date,context,fingerprint`; latest is keyed by check and adds `stale`. |
| `support_report` | `target` | `{report}` using the allowlisted selected-device export. Download this JSON in the browser; no server filename is accepted. |
| `wake_research` | none | `{prompt,report,documentation_url,contribution_url}`. Offline AI starting text and a fresh manual system-capability draft. Requires no selected controller, collects no system identity, runs no wake test, and writes no server file. |
| `system_checks` | none | `{report,repairs:[{label,page}]}` from local diagnostics. |
| `decky_check` | none | `{report,summary}` from the optional Decky Loader/plugin inspection. Explicit and read-only; does not install Loader, scan during normal readiness checks, or establish Steam UI compatibility. |
| `power_on` | none | Read-only motherboard report plus plain `guidance`. Firmware settings and physical shutdown wake remain untested. |
| `recovery_status` | none | `{summary}` for saved setup and login repair. |

`wake_policy` contains `state,saved_state,persistent,managed,manageable,reason,
parents,include_parents,managed_identity`. Parent entries add `editable` and
`managed_by` to the actual USB ancestry. Device policies leave root hubs unchanged.

`shared_hubs` lists eligible direct Pro 3 and USB Wireless Adapter roots and previously managed roots.
Each record has `key,hub,state,original,managed,ports`. Use the returned
`key` as `shared_hub`. The hub name can change across boots. The list of
eligible receiver ports can be empty after unplugging.

For the separate [shared hub setting](../wake.md#shared-hub-wake-for-8bitdo-usb-adapters),
send only `{shared_hub,target}` to `wake_preview` to enable it, or only
`{shared_hub,undo:true}` to restore. The result contains `review,summary,plan`.
Warn that other devices on the hub could wake the PC, even after reboot
or receiver removal. For `wake_apply`, add `review,confirm:true,operation_id`
to the same choices. The result contains `message,verified,plan`. A verified
result confirms the live flag and rule on the reviewed controller. Test
physical wake separately.

### Controller wake preferences

A profile may specify `connection_type` as `auto` (default), `receiver`, `adapter`,
`adapter2`, `wired` or `bluetooth` (direct BlueZ only). USB adapters use USB
bindings. The boolean `wake_launch` and all three shortcuts default to off.
Send `shortcuts` as a complete object. Distinct `steam` and `refresh` choices
are `start-select`, `select-a` and `select-b`. Either may be `off`. The
`sleep` choice is `off` or `start-select-b`. Sending enabled actions requires
a linked profile and top-level `confirm:true` in the action parameters.
Changes to model, method or binding clear omitted actions. Saving the profile
leaves service enablement and wake flags alone.

## Mutations

Add `operation_id` to every row's parameters. Confirmation fields describe a
specific UI review; the server never infers consent from navigation.

| Action | Parameters other than operation ID | Result / behavior |
| --- | --- | --- |
| `profile_save` | `changes,revision,id?,confirm?` | `{profile,revision,message}`. Omit ID to create. Editable fields are `model_id,colorway,nickname,color,preferred_player,binding,connection_type,wake_launch,shortcuts`. Null binding unlinks. A non-null binding must resolve to a detected connection. Changing model resets the finish unless a valid new one is supplied. Colorway and label color edits preserve the dated Steam observation. Verification comes from the catalog and cannot be set here. |
| `profile_delete` | `id,revision,confirm:true` | `{revision,message}`; removes the label and its controller actions. |
| `profile_steam_player` | `id,player,revision,confirm:true` | `{profile,revision,message}`. Player 1–4 records the user's dated observation; null clears it. Never changes or discovers Steam's actual player order. |
| `pro3_apply` | `target,layout,review,confirm:true` | Rechecks the selected layout (`switch`, `xinput` or `off`) and service under the settings lock. Returns fresh `pro3_check` data. |
| `pro3_test` | `target,review,confirm:true` | Use the single-use `test_review` from `pro3_check`. Only the same user's idle input relay for this receiver, device and layout can start the 20-second test. Returns `message,test,test_review` with a new review. A receipt may be stale. Poll `pro3_check` for matching live status before prompting for input. Stop prompts on loss, completion or five seconds remaining. No verification results are saved. |
| `console_apply` | `feature,undo,review,confirm:true,accept_risk?` | One [console setting](../quick-setup.md#console-settings) per request. Set `undo:true` only for `managed`. Require `accept_risk:true` for disabling automatic locking or opening KDE Login Screen and omit it otherwise. Only `login` uses `manual`. KDE handles approval and undo. Returns `{message}`. Recheck after each request. |
| `plex_apply` | `feature,account,undo,review,confirm:true` | One [Plex option](../quick-setup.md#plex-htpc) per request. Send the reviewed account and option ID. Use `undo:true` only for `managed`. Rechecks local session, account, Steam state and plan. Only the fixed per-user Flatpak install can run with Steam open. Returns `{message}`. Recheck after each change. |
| `setup_apply` | `target,review,confirm:true` | Same shape as `setup_check`, freshly read after the setup transaction. |
| `wake_apply` | Same wake preview choices plus `review,confirm:true` | `{message,verified,device,plan}`. `verified` means wake flags/saved policy were checked, never physical wake. Restore can verify removal without a currently connected original device. |
| `settings_save` | `changes,revision,accept_hdmi_risk?,display_review?` | Settings result plus `message`; exact optimistic revision required. Mode-cycle settings require explicit HDMI acceptance and a current display review. |
| `display_cycle` | Original preview choices plus `review,confirm:true,accept_hdmi_risk:true,target?` | `{message,outputs}`. The temporary display test always attempts to restore the original timing. |
| `bluetooth_power_on` | `adapter,address,confirm:true` | `{adapter,powered:true,message}` after checking the adapter’s own address and reading back `Adapter1.Powered`. Never starts discovery, changes the default or powers a radio off. |
| `bluetooth_scan` | `adapter?,seconds?` | Same shape as `bluetooth_devices`; 1–60 seconds, default 10. Discovery is a mutation because it starts a temporary BlueZ session. |
| `bluetooth_connect` | `adapter,address,pair:boolean,trust:boolean,confirm:true` | `{device,message}` after rereading exact device state. Pair=false requires an already paired device. Trust is a separate explicit choice. |
| `bluetooth_wake` | `target,enabled:boolean,confirm:true` | `{target,wake_allowed,verified:true,message}` after rereading BlueZ `Device1.WakeAllowed` for the paired, connected gamepad on the selected radio. This leaves pairing, trust and USB policy unchanged. Verification confirms permission only. |
| `dependencies_install` | `features,review,confirm:true` | Same shape as check. Server rederives package IDs; package commands and client-supplied lists are never accepted. |
| `shortcut_install` | `key?,confirm:true` | `{state,key,message,legacy}`. Does not edit Steam Input mappings. |
| `shortcut_prepare` | `key?,confirm:true,target?,community_layout?:boolean` | `{state,key,message,legacy,steam_requested}`. Installs or reuses the matching owned Plasma shortcut before requesting Steam settings. With `community_layout:true` and the default `Ctrl+Alt+Shift+R`, requests the fixed PudgyPad Guide Button Chord Layout (`steam://controllerconfig/443510/3857532588`) instead. Other keys require manual mapping. Registration failures stop before Steam. An unconfirmed launch returns `state:"installed"` and `steam_requested:false` for a deliberate retry. A timeout can occur even if Steam opens. True confirms only the launch request. The user still applies or saves the layout in Steam and tests it. Providing a target invalidates its input observation before preparation. |
| `shortcut_remove` | `confirm:true` | Returns the shortcut report. Refuses modified or foreign assignments. |
| `steam_launch` | `target?` | `{message}`; launches requested Big Picture using the selected Steam installation. |
| `steam_controller_settings` | `target?` | `{message}`; opens Steam settings for manual Controller / Guide Button Chord Layout work. |
| `suspend` | `confirm:true,target?,idle_pro3_profile?,idle_adapter_profile?` | `{message}` after requesting suspend. Tell the user to save work and retain a keyboard or power button. For a reviewed, docked Pro 3 or 3106 USB adapter, supply the saved active target and exactly one matching profile UUID. Recheck the idle product, ID and port before suspend. Keep the active binding. |
| `resume_test` | `confirm:true,revision,target?,accept_hdmi_risk?,display_review?` | Runs a captured, revision-checked saved configuration; mode cycle requires the same risk and review fields as settings save. |
| `verification_record` | `target,answers` | `{observations,latest,message}`. Answers is a non-empty subset of five check names to `yes`, `no`, or `skip`. |
| `listener` | `enabled:boolean` | Enables or disables the resume listener. |
| `receiver` | `enabled:boolean,id?,port?,trigger?` | Controls one receiver. Enabling requires ID, explicit port and the `xbox` or `connect` trigger. |
| `startup` | `operation,confirm:true` | Use `enable`, `restore` or `disable` for login repair. Recovery remains possible with unreadable settings where supported. |
| `refresh_display` | `confirm:true,target?` | Runs the DPMS refresh. It briefly blanks all displays and may interrupt HDMI audio. |
| `settings` | `changes,revision` | Saves only the preferences in the [companion settings contract](companion-api.md#operations). |
| `open_desktop` | none | Requests the browser app in the desktop session. |

The separate `BOOKKEEPING_ACTIONS` set contains `operation_ack`. Its parameters
are exactly `{id,confirm:true}` and its result is
`{operation_id,acknowledged:true,state}`. It does not accept its own `operation_id`.
`READ_ACTIONS`, `MUTATION_ACTIONS` and `BOOKKEEPING_ACTIONS` are disjoint exports.

When a trial includes `target`, the server first rechecks the selected connection
and atomically records `skip` for that trial's earlier answers. Steam actions
invalidate input; display refresh/cycle invalidate trigger, picture and audio;
suspend invalidates wake, picture and audio; resume test invalidates picture and
audio. A failed or completed command never records `yes`. If observations cannot
be saved, the trial does not start. Users explicitly answer after testing.

The BlueZ scanner follows the desktop's default adapter. The API exposes
all radios and cached devices, but refuses scanning or initiating an unconnected
device on another radio with `adapter_changed`; select that radio in desktop
settings first. Already connected devices can be trusted on their exact radio.
Neither a default change nor an identical address on another adapter substitutes
for the user's selected connection.

## Settings metadata and display review

Each `fields` item has `key,label,group,type`; type is `boolean`, `integer`,
`select` or `text`. Boolean/select metadata adds `options:[{value,label}]`.
Resume delay adds `minimum:0,maximum:60`. Values submitted to configuration
remain strings (`"1"`, `"0"`, `"5"`, etc.). All fields in the validated
configuration are available. No environment variables or script paths can be
written through settings.

DPMS refresh cannot combine with wake-display or mode-cycle flags. Mode cycling
requires a listed active output, a different temporary timing, and optionally an
expected current timing. Use those exact three fields for
`display_cycle_preview`, then send its review with settings values and
`accept_hdmi_risk:true`. Recheck after any output/mode change. Choosing the risky
mode must display `hdmi_warning`; a general Save confirmation is insufficient.

## Safety and verification limits

Local labels and reads can operate without a graphical session. Desktop and
hardware changes require the active local session described in the
[session rules](companion-api.md#shared-state-and-sessions). The browser launcher
and `open_desktop` can open in an inactive, logged-in local session, such as
KDE’s virtual display. Home explains which actions remain unavailable.
Opening the app never activates or unlocks the session.

Privileged wake, package and driver changes use the OS administrator prompt
and dedicated helpers. The browser never receives passwords. A disconnect
must leave accepted work running, including any privileged transaction.

Automated adapter tests exercise validation, stale reviews, receipts, exact
targets, confirmations, configuration revisions and backend call boundaries.
They cannot establish physical wake, controller input, HDMI audio, TV recovery,
firmware support, or a real desktop authorization dialog. Those results require
separate user hardware observations on the exact build and connection.
