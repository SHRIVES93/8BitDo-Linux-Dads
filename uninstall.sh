#!/usr/bin/env bash
set -euo pipefail

if [[ $(uname -s) != Linux || $EUID == 0 ]]; then
  echo "Run as the Linux desktop user who ran install.sh." >&2
  exit 1
fi
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
exec python3 -IB packaging/home.py remove
