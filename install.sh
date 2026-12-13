#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
if [[ $(uname -s) != Linux || $EUID == 0 ]]; then
  echo "Install from a Linux desktop terminal as your regular user." >&2
  exit 1
fi
for program in python3 systemctl loginctl systemd-run gdbus install sed; do
  command -v "$program" >/dev/null || { echo "Missing $program" >&2; exit 1; }
done
systemctl --user show-environment >/dev/null
# Validate existing settings before touching a running installation.
./bin/8bitdo-linux config >/dev/null

base="$HOME/.local"
app="$base/lib/8bitdo-linux"
cmd="$base/bin/8bitdo-linux"
conf="${XDG_CONFIG_HOME:-$HOME/.config}"
unit="$conf/systemd/user/resume-display.service"
settings="$conf/resume-display/config"
if [[ -e "$cmd" || -L "$cmd" ]] && [[ $(readlink "$cmd" || true) != "$app/bin/8bitdo-linux" ]]; then
  echo "A different program already exists at $cmd." >&2
  exit 1
fi
mkdir -p "$base/bin" "$app/bin" "$app/config" "$app/bitdo" "$conf/systemd/user" "$conf/resume-display"
install -m 755 bin/8bitdo-linux "$app/bin/"
install -m 644 bitdo/*.py "$app/bitdo/"
install -m 644 VERSION LICENSE "$app/"
install -m 644 config/resume-display.conf.example "$app/config/"
mkdir -p "$app/assets"
install -m 644 assets/8bitdo-linux-icon.png "$app/assets/"
if [[ ! -e "$settings" ]]; then
  install -m 600 config/resume-display.conf.example "$settings"
fi
ln -sfn "$app/bin/8bitdo-linux" "$cmd"
sed 's|@BIN@|%h/.local/bin/8bitdo-linux|' systemd/user/resume-display.service.in > "$unit"
"$cmd" enable
desktop="${XDG_DATA_HOME:-$base/share}/applications/8bitdo-linux.desktop"
if python3 -c 'import tkinter' 2>/dev/null; then
  python3 desktop/launcher.py "$base" "$desktop"
  printf 'Open Button Buddy ’95 from your applications menu or run %s gui\n' "$cmd"
else
  echo "For a desktop launcher, install Python Tk support and rerun ./install.sh."
fi
printf 'Installed Button Buddy ’95. Run %s status\nSettings: %s\n' "$cmd" "$settings"
