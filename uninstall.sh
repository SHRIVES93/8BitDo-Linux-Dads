#!/usr/bin/env bash
set -euo pipefail

if [[ $(uname -s) != Linux || $EUID == 0 ]]; then
  echo "Run as the Linux desktop user who ran install.sh." >&2
  exit 1
fi
conf="${XDG_CONFIG_HOME:-$HOME/.config}"
base="$HOME/.local"
app="$base/lib/8bitdo-linux"
cmd="$base/bin/8bitdo-linux"
unit="$conf/systemd/user/resume-display.service"
desktop="${XDG_DATA_HOME:-$base/share}/applications/8bitdo-linux.desktop"
shortcut="${XDG_DATA_HOME:-$base/share}/kglobalaccel/io.github.SHRIVES93.RefreshTV.desktop"
if [[ -f "$shortcut" && -x "$app/bin/8bitdo-linux" ]] && grep -Fq "$app/bin/8bitdo-linux" "$shortcut"; then
  if ! "$app/bin/8bitdo-linux" shortcut remove --apply; then
    echo "Could not remove the TV shortcut. Check Refresh TV under Plasma System Settings → Shortcuts." >&2
  fi
fi
if [[ -f "$desktop" ]] && grep -Fq '/bin/8bitdo-linux' "$desktop"; then
  rm -f -- "$desktop"
fi
if [[ -f "$unit" ]] && grep -Eq '8bitdo-linux|/resume-display-agent' "$unit"; then
  systemctl --user disable --now resume-display.service
  rm -f -- "$unit"
  systemctl --user daemon-reload
fi
if [[ $(readlink "$cmd" || true) == "$app/bin/8bitdo-linux" ]]; then
  if [[ $(readlink "$base/bin/button-buddy" || true) == 8bitdo-linux ]]; then
    rm -f -- "$base/bin/button-buddy"
  fi
  rm -f -- "$cmd"
fi
if [[ -f "$app/bin/8bitdo-linux" && -f "$app/VERSION" ]]; then
  rm -rf -- "$app"
fi
if [[ -f "$base/bin/resume-display-agent" ]] && grep -Fq 'resume-display/config' "$base/bin/resume-display-agent"; then
  rm -f -- "$base/bin/resume-display-agent"
fi
printf 'Kept settings in %s/resume-display/config.\n' "$conf"
