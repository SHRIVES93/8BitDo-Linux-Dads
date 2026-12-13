#!/usr/bin/env bash
# Build the Wayland guide as a single-file Flatpak from a Git revision.
set -euo pipefail
cd "$(dirname "$0")/../.."
id=io.github.SHRIVES93.ButtonBuddy.Guide
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p dist "$work/src"
git archive HEAD | tar -x -C "$work/src"
src="$work/src/packaging/flatpak"
version=$(cat "$work/src/VERSION")
date=$(git log -1 --format=%cs)
flatpak build-init "$work/app" "$id" org.gnome.Sdk org.gnome.Platform 50
files="$work/app/files"
install -Dm755 "$src/companion.py" "$files/bin/button-buddy"
install -Dm644 "$work/src/LICENSE" "$files/share/licenses/$id/LICENSE"
desktop-file-validate "$src/$id.desktop"
install -Dm644 "$src/$id.desktop" "$files/share/applications/$id.desktop"
mkdir -p "$files/share/metainfo" "$files/share/icons/hicolor/128x128/apps"
convert "$work/src/assets/8bitdo-linux-icon.png" -resize 128x128 "$files/share/icons/hicolor/128x128/apps/$id.png"
meta=$files/share/metainfo/$id.metainfo.xml
sed "s/@VERSION@/$version/g; s/@DATE@/$date/g" "$src/$id.metainfo.xml" > "$meta"
appstreamcli validate --no-net "$meta"
flatpak build-finish --socket=wayland --command=button-buddy "$work/app"
flatpak build-export "$work/repo" "$work/app" stable
artifact="ButtonBuddy-Guide-$version-$(flatpak --default-arch).flatpak"
flatpak build-bundle --runtime-repo=https://dl.flathub.org/repo/flathub.flatpakrepo \
    "$work/repo" "dist/$artifact" "$id" stable
(cd dist && sha256sum "$artifact" > "$artifact.sha256")
