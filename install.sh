#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
BIN_DIR="$HOME/.local/bin"
UNIT_DIR="$CONFIG_HOME/systemd/user"
APP_CONFIG_DIR="$CONFIG_HOME/resume-display"

if [[ "$(uname -s)" != Linux ]]; then
  printf 'This installer supports Linux only.\n' >&2
  exit 1
fi

for required in systemctl dbus-monitor install sed; do
  if ! command -v "$required" >/dev/null 2>&1; then
    printf 'Missing required command: %s\n' "$required" >&2
    exit 1
  fi
done

mkdir -p "$BIN_DIR" "$UNIT_DIR" "$APP_CONFIG_DIR"
install -m 0755 "$ROOT_DIR/bin/resume-display-agent" "$BIN_DIR/resume-display-agent"
sed "s|@BIN@|$BIN_DIR/resume-display-agent|g" \
  "$ROOT_DIR/systemd/user/resume-display.service.in" \
  > "$UNIT_DIR/resume-display.service"

if [[ ! -e "$APP_CONFIG_DIR/config" ]]; then
  install -m 0644 "$ROOT_DIR/config/resume-display.conf.example" "$APP_CONFIG_DIR/config"
fi

systemctl --user daemon-reload
systemctl --user enable --now resume-display.service

printf 'Installed and enabled resume-display.service for %s.\n' "$USER"
printf 'Config: %s/config\n' "$APP_CONFIG_DIR"
printf 'Logs:   journalctl --user -u resume-display.service -f\n'
