# Real user service recovery check

## Problem

The user-service smoke test isolated XDG_RUNTIME_DIR but manager commands use
the private socket beneath that directory. A DBUS_SESSION_BUS_ADDRESS alone
does not provide the normal systemctl/systemd-run connection when the runtime
path is set. The test also treated queue state as proof of child execution,
which could race the worker's build check before it opened a durable receipt.

## Decision

Expose only the existing user-manager control socket through a symlink in the
private fixture runtime. Wait for the actual operation ledger to report a
running child before replacing the fixture build identity. After the idle
restart, discover the prior request through operation_list, acknowledge it,
and confirm its completed receipt remains queryable.

## Affected paths

tests/user-service-smoke.py and its scope description in packaging/README.md.

## Constraints

Keep production launcher, server and graphical-session guards unchanged. Use
the actual installed backend and real systemd manager with a uniquely named
unit; retain private runtime/config/state and one harmless settings mutation.
Never simulate a real manager or claim a desktop/browser/hardware result.

## Verification

python3 -m py_compile tests/user-service-smoke.py passes. Both documentation
checks and git diff --check pass. Reviewed the current service queue and durable
admission/receipt implementation to place the execution wait after admission
and before the build change. The private-socket behavior matches upstream
systemd's bus_connect_user_systemd and bus_connect_transport_systemd in
https://github.com/systemd/systemd/blob/main/src/shared/bus-util.c.

This executor still cannot connect to a real user manager. The actual lifecycle
check remains a required booted-host CI step, not a locally passed result.
