#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
if [[ ${1:-} == --help || ${1:-} == -h ]]; then
  echo "Usage: ./install.sh [--check | --no-deps | --yes] [--minimal | --features LIST] [--with-steam]"
  echo "Without --check the installer also copies the app and enables the user service."
  echo "--no-deps checks core requirements only and never installs packages."
  exec ./bin/dependencies --help
fi
if [[ $(uname -s) != Linux || $EUID == 0 ]]; then
  echo "Install from a Linux desktop terminal as your regular user." >&2
  exit 1
fi
mode=install
features=auto
selection=
extra=()
while (($#)); do
  case $1 in
    --no-deps|--check)
      [[ $mode == install ]] || { echo "Choose --check or --no-deps." >&2; exit 1; }
      mode=$1 ;;
    --minimal|--features)
      [[ -z $selection ]] || { echo "Choose either --minimal or --features once." >&2; exit 1; }
      selection=$1
      if [[ $1 == --minimal ]]; then
        features=core
      else
        shift
        features=${1:?Missing feature list}
      fi ;;
    --with-steam|--yes) extra+=("$1") ;;
    *) echo "Unknown option $1. Try ./install.sh --help." >&2; exit 1 ;;
  esac
  shift
done
if [[ $mode == --check ]]; then
  exec ./bin/dependencies --check --features "$features" "${extra[@]}"
fi
check_session() {
  if ! systemctl --user show-environment >/dev/null; then
    echo "Sign in to a Linux desktop with a running systemd user manager and retry." >&2
    exit 1
  fi
}
# Avoid package downloads for a session that cannot start the service.
have_manager=0
if command -v systemctl >/dev/null; then check_session; have_manager=1; fi
if [[ $mode == --no-deps ]]; then
  [[ ${#extra[@]} == 0 && -z $selection ]] || { echo "Use --no-deps on its own." >&2; exit 1; }
  ./bin/dependencies --check --minimal
else
  ./bin/dependencies --apply --features "$features" "${extra[@]}"
fi
if (( !have_manager )); then check_session; fi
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
alias_path="$base/bin/button-buddy"
if [[ -e $alias_path || -L $alias_path ]] && [[ $(readlink "$alias_path" || true) != 8bitdo-linux ]]; then
  echo "A different program already exists at $alias_path." >&2
  exit 1
fi
mkdir -p "$base/bin" "$app/bin" "$app/config" "$conf/systemd/user" "$conf/resume-display"
install -m 755 bin/8bitdo-linux bin/dependencies "$app/bin/"
bash packaging/install-python.sh "$app"
install -m 644 VERSION LICENSE "$app/"
install -m 644 config/resume-display.conf.example "$app/config/"
mkdir -p "$app/assets"
install -m 644 assets/8bitdo-linux-icon.png "$app/assets/"
if [[ ! -e "$settings" ]]; then
  install -m 600 config/resume-display.conf.example "$settings"
fi
ln -sfn "$app/bin/8bitdo-linux" "$cmd"
ln -sfn 8bitdo-linux "$alias_path"
sed 's|@BIN@|%h/.local/bin/8bitdo-linux|' systemd/user/resume-display.service.in > "$unit"
"$cmd" enable
desktop="${XDG_DATA_HOME:-$base/share}/applications/8bitdo-linux.desktop"
if python3 -I -c 'import tkinter' 2>/dev/null; then
  python3 desktop/launcher.py "$base" "$desktop"
  printf 'Open Button Buddy ’95 from your applications menu or run %s gui\n' "$cmd"
else
  echo "For a desktop launcher, rerun ./install.sh --features gui."
fi
printf 'Installed Button Buddy ’95. Run %s status\nSettings: %s\n' "$cmd" "$settings"
