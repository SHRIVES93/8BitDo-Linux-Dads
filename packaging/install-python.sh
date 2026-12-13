#!/usr/bin/env bash
# Shared by home and native installs. Run at the source root.
set -euo pipefail
root=${1:?Provide the installation directory}
copy_modules() {
    local dir=$1 item
    install -d "$root/$dir"
    for item in "$dir"/*.py; do
        [[ -f $item && ! -L $item ]] || continue
        install -m 644 "$item" "$root/$item"
    done
    for item in "$dir"/*; do
        if [[ -d $item && ! -L $item && -f $item/__init__.py ]]; then
            copy_modules "$item"
        fi
    done
}
[[ -f src/button_buddy/__init__.py ]]
copy_modules src/button_buddy
