#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
if [[ ${1:-} == --help || ${1:-} == -h ]]; then
  echo "Usage: ./install.sh [--check | --no-deps | --yes] [--minimal | --features LIST] [--with-steam]"
  echo "       ./install.sh --recover"
  echo "Without --check the installer also copies the app and enables the user service."
  echo "--no-deps checks core requirements only and never installs packages."
  echo "--recover finishes an interrupted home installation without installing a new version."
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
    --no-deps|--check|--recover)
      [[ $mode == install ]] || { echo "Choose --check, --no-deps or --recover." >&2; exit 1; }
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
if [[ $mode == --recover ]]; then
  [[ ${#extra[@]} == 0 && -z $selection ]] || { echo "Use --recover on its own." >&2; exit 1; }
  exec python3 -IB packaging/home.py recover
fi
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

exec python3 -IB packaging/home.py install
