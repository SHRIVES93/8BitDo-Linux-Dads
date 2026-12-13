#!/usr/bin/env bash
set -euo pipefail

CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
UNIT_FILE="$CONFIG_HOME/systemd/user/resume-display.service"
AGENT_FILE="$HOME/.local/bin/resume-display-agent"

systemctl --user disable --now resume-display.service 2>/dev/null || true
rm -f "$UNIT_FILE" "$AGENT_FILE"
systemctl --user daemon-reload
systemctl --user reset-failed resume-display.service 2>/dev/null || true

printf 'Removed the user service and agent. Config was kept at %s/resume-display/config.\n' "$CONFIG_HOME"
