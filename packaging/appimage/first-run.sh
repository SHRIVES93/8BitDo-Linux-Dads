#!/usr/bin/env bash
# The desktop invokes this from AppRun. Never elevate the installer itself.
set -euo pipefail
cd "$(dirname "$0")/../.."
dialog() {
    local kind=$1 text=$2
    if command -v kdialog >/dev/null; then
        kdialog --title "Button Buddy ’95" "--$kind" "$text"
    elif command -v zenity >/dev/null; then
        [[ $kind != yesno ]] || kind=question
        zenity "--$kind" --no-markup --title="Button Buddy ’95" --text="$text"
    else
        python3 -I - "$kind" "$text" <<'PY'
from tkinter import Tk, messagebox
import sys
root = Tk()
root.withdraw()
if sys.argv[1] == "yesno":
    sys.exit(0 if messagebox.askyesno("Button Buddy ’95", sys.argv[2]) else 1)
messagebox.showerror("Button Buddy ’95", sys.argv[2])
PY
    fi
}
fail() {
    dialog error "$1" || printf '%s\n' "$1" >&2
    exit 1
}
(( EUID != 0 )) || fail "Open the installer as your desktop user."
systemctl --user show-environment >/dev/null || fail "Sign in to a desktop with a systemd user session."
status=0
plan=$(./bin/dependencies --report --check) || status=$?
IFS=$'\t' read -r ready available packages <<< "$plan"
details=$(printf '%s\n' "$plan" | tail -n +2)
if [[ $ready != 1 && ( $status != 1 || $available != 1 || -z $packages ) ]]; then
    fail "Check your installation tools. $details"
fi
dialog yesno "Install Button Buddy ’95 for this account and open automatic setup?

$details

Approve any listed system packages through Linux. You can review controller and login changes in the app." || exit 0
if [[ $ready != 1 ]]; then
    ./bin/dependencies --apply --yes --approved "$packages" || fail "Package installation did not finish. Check your repositories and try again."
fi
./bin/dependencies --check || fail "Tools changed. Reopen the installer to review them."
python3 -IB packaging/home.py stage-desktop || fail "Installation failed. Check the installation log in your Button Buddy state folder."
exec "$HOME/.local/bin/8bitdo-linux" gui
