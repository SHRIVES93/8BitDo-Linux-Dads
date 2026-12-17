#!/usr/bin/env bash
# Run from the checkout root as an unprivileged user in the Arch builder.
set -euo pipefail
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
mkdir -m700 "$scratch"/{bin,config,cache,data,runtime,state}
cat > "$scratch/bin/kscreen-doctor" <<'STUB'
#!/bin/sh
echo "$*" >> "$HOME/display.log"
STUB
chmod 755 "$scratch/bin/kscreen-doctor"

# Plasma 6 ships the daemon as a library loaded by KWin. Host the actual
# registration service without starting a window manager or an input loop.
c++ -std=c++20 -fPIC -I/usr/include/KF6/KGlobalAccel -o "$scratch/host" \
    -x c++ - -l:libKGlobalAccelD.so.0 $(pkg-config --cflags --libs Qt6Widgets Qt6DBus) <<'CPP'
#include <QApplication>
#include <KGlobalAccelD/kglobalacceld.h>
int main(int argc, char **argv) {
    QApplication app(argc, argv);
    // Like a compositor, keep the service alive after KIO releases its last job.
    app.setQuitLockEnabled(false);
    app.setQuitOnLastWindowClosed(false);
    KGlobalAccelD daemon;
    return daemon.init() ? app.exec() : 1;
}
CPP

# Discard inherited bus/display variables. The helper sees a dummy
# Wayland socket. No physical display, gamepad or Steam client is involved.
env -i HOME="$scratch" PATH="$scratch/bin:/usr/bin" LANG=C.UTF-8 \
    XDG_CONFIG_HOME="$scratch/config" XDG_CACHE_HOME="$scratch/cache" \
    XDG_DATA_HOME="$scratch/data" XDG_STATE_HOME="$scratch/state" \
    XDG_RUNTIME_DIR="$scratch/runtime" XDG_CURRENT_DESKTOP=KDE KDE_SESSION_VERSION=6 \
    QT_QPA_PLATFORM=xcb xvfb-run -a dbus-run-session -- bash -euo pipefail <<'TEST'
# Exercise the actual KConfig tools against disposable Plasma files. A
# restored setting must inherit later distro changes and retain manual locking.
mkdir "$HOME/defaults"
XDG_CONFIG_DIRS="$HOME/defaults" python3 -B - <<'PYTHON'
from pathlib import Path
from src.button_buddy import console_setup as console

user = Path.home() / "config/kscreenlockerrc"
defaults = Path.home() / "defaults/kscreenlockerrc"
user.write_text("[Daemon]\nLockOnStart=true\nRequirePassword=true\n")
defaults.write_text("[Daemon]\nAutolock=true\n")
plan = console.inspect("lock")
assert plan["state"] == "available", plan
console.apply("lock", plan, False)
assert all(console._read("lock", k) == "false" for k in console._KEYS["lock"])
console.apply("lock", console.inspect("lock"), True)
assert console._read("lock", "LockOnStart") == "true"
assert console._read("lock", "LockOnResume", local=True) is None
defaults.write_text("[Daemon]\nAutolock=false\n")
assert console._read("lock", "Autolock") == "false"
assert "RequirePassword=true" in user.read_text()
PYTHON

start_service() {
    WAYLAND_DISPLAY=wayland-test "$HOME/host" &
    pid=$!
    gdbus wait --session --timeout 15 org.kde.kglobalaccel
}
stop_service() {
    kill "$pid"
    wait "$pid" || [[ $? == 143 ]]
}
shortcut() {
    WAYLAND_DISPLAY=wayland-test XDG_SESSION_TYPE=wayland ./bin/8bitdo-linux shortcut "$@"
}
check_binding() {
    shortcut status | tee "$HOME/status.txt"
    grep -Fq "Plasma has registered $key" "$HOME/status.txt"
}
expect_available() {
    # Ask Plasma independently of the CLI. The Qt code is Ctrl+Alt+Shift+R.
    busctl --user call org.kde.kglobalaccel /kglobalaccel org.kde.KGlobalAccel \
        globalShortcutAvailable '(ai)s' 4 "$((0x0E000052))" 0 0 0 '' | grep -Fx "b $1"
}
start_service
trap 'if kill -0 "$pid" 2>/dev/null; then stop_service; else echo "Shortcut service exited early"; wait "$pid"; fi' EXIT
key=Ctrl+Alt+Shift+R
expect_available true
shortcut install --key "$key" --apply
check_binding
expect_available false

# KGlobalAccelD batches writes. Wait for the binding to reach disk.
for i in {1..100}; do
    if grep -q '^_launch=' "$XDG_CONFIG_HOME/kglobalshortcutsrc" 2>/dev/null; then break; fi
    sleep 0.1
done
grep '^_launch=' "$XDG_CONFIG_HOME/kglobalshortcutsrc"
stop_service
start_service
expect_available false
check_binding
component=$(busctl --user call org.kde.kglobalaccel /kglobalaccel org.kde.KGlobalAccel \
    getComponent s io.github.SHRIVES93.RefreshTV.desktop | cut -d '"' -f2)
busctl --user call org.kde.kglobalaccel "$component" org.kde.kglobalaccel.Component \
    invokeShortcut s _launch
for i in {1..100}; do
    if grep -Fxq -- '--dpms on' "$HOME/display.log" 2>/dev/null; then break; fi
    sleep 0.1
done
diff -u <(printf '%s\n' '--dpms off' '--dpms on') "$HOME/display.log"
check_binding
shortcut remove --apply
expect_available true
sleep 1
stop_service
start_service
expect_available true
TEST
