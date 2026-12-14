#!/usr/bin/env bash
# Downloads real packages. Invoke only in a disposable CI container.
set -euo pipefail
if [[ $EUID != 0 || ! -f /.dockerenv || ${BUTTON_BUDDY_TEST_CONTAINER:-} != 1 ]]; then
    echo "This test requires a disposable Docker container." >&2
    exit 1
fi
export XDG_CURRENT_DESKTOP=KDE
./bin/dependencies --features gui,bluetooth,usb,display --apply --yes
./bin/8bitdo-linux deps --check
python3 -B - <<'PY'
from src.button_buddy import dependencies
plan = dependencies.check(dependencies.features())
assert plan["ready"] and not plan["packages"], plan
PY

# Simulate only the user manager. The installer, browser bundle and tools are real.
useradd --create-home buddytest
sudo -H -u buddytest -- bash -euo pipefail <<'TEST'
export XDG_CURRENT_DESKTOP=KDE
export PATH="$HOME/.local/bin:$PATH"
mkdir -p "$HOME/.local/bin"
cat >"$HOME/.local/bin/systemctl" <<'STUB'
#!/bin/sh
[ "$1" = --user ] || exit 99
echo "$*" >> "$HOME/systemctl.log"
if [ "$2" = restart ] && [ -f "$HOME/refuse-restart" ]; then
    rm "$HOME/refuse-restart"
    exit 1
fi
if [ "$2" = show ] && [ "$4" = --property=LoadState,ActiveState,UnitFileState ]; then
    echo LoadState=loaded
    echo ActiveState=active
    echo UnitFileState=enabled
fi
STUB
chmod +x "$HOME/.local/bin/systemctl"
if ./install.sh --check --minimal --features gui; then
    echo "Incompatible selections unexpectedly succeeded." >&2
    exit 1
fi
test ! -e "$HOME/systemctl.log"
./install.sh --check
test ! -e "$HOME/.local/bin/8bitdo-linux"
./install.sh
button-buddy --version | grep -F "button-buddy "
8bitdo-linux deps --check
test -f "$HOME/.local/share/applications/8bitdo-linux.desktop"
test -f "$HOME/.config/systemd/user/resume-display.service"
test -s "$HOME/.local/lib/8bitdo-linux/web/dist/index.html"
test -s "$HOME/.local/lib/8bitdo-linux/web/dist/assets/app.js"
8bitdo-linux config OPEN_STEAM_BIG_PICTURE=0
echo "personal TV script" > "$HOME/.local/bin/refresh-tv.sh"
touch "$HOME/refuse-restart"
if ./install.sh --no-deps; then
    echo "Failed service activation unexpectedly succeeded." >&2
    exit 1
fi
grep -q ' rolled-back$' "$HOME/.local/state/button-buddy/install.log"
button-buddy config | grep -q '^OPEN_STEAM_BIG_PICTURE=0$'
./install.sh --no-deps
grep -q '^OPEN_STEAM_BIG_PICTURE=0$' "$HOME/.config/resume-display/config"
grep -q '^--user restart resume-display.service$' "$HOME/systemctl.log"
./uninstall.sh
test ! -L "$HOME/.local/bin/button-buddy"
test ! -e "$HOME/.local/lib/8bitdo-linux"
grep -qx "personal TV script" "$HOME/.local/bin/refresh-tv.sh"
grep -qx "OPEN_STEAM_BIG_PICTURE=0" "$HOME/.config/resume-display/config"
echo "Home installation, failed activation, offline reinstall and removal passed."
TEST
