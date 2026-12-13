#!/usr/bin/env bash
# Build the optional controller interface without changing the host installation.
set -euo pipefail
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
cd "$repo/plugins/decky"
npm ci
npm test
npm run build
cd "$repo"
python3 -B packaging/decky/package.py
