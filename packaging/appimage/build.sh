#!/usr/bin/env bash
# Assemble a type 2 image using the upstream runtime and a SquashFS filesystem.
set -euo pipefail
cd "$(dirname "$0")/../.."
[[ $(uname -sm) == "Linux x86_64" ]] || { echo 'Use an x86_64 Linux builder.' >&2; exit 1; }
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
id=io.github.SHRIVES93.ButtonBuddy
app=$work/AppDir
mkdir -p "$app/payload" "$app/usr/bin" dist
commit=$(git rev-parse HEAD)
git archive "$commit" | tar -x -C "$app/payload"
printf '%s\n' "$commit" > "$app/payload/BUILD_COMMIT"
for asset in index.html assets/app.js assets/app.css THIRD_PARTY_LICENSES.txt; do
    test -s "$app/payload/web/dist/$asset" || { echo 'Committed browser bundle is missing.' >&2; exit 1; }
done
source_dir="$app/payload/packaging/appimage"
install -m755 "$source_dir/AppRun" "$app/AppRun"
ln -s ../../AppRun "$app/usr/bin/button-buddy"
install -m644 "$source_dir/$id.desktop" "$app/"
desktop-file-validate "$app/$id.desktop"
install -m644 "$app/payload/assets/8bitdo-linux-icon.png" "$app/$id.png"
ln -s "$id.png" "$app/.DirIcon"
artifact="ButtonBuddy-Setup-$(cat "$app/payload/VERSION")-x86_64.AppImage"
curl --fail --silent --show-error --location --retry 3 \
    https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-x86_64 \
    -o "$work/runtime"
echo "2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d  $work/runtime" | sha256sum -c -
mksquashfs "$app" "$work/payload.squashfs" -noappend -all-root -comp gzip -no-progress
cat "$work/runtime" "$work/payload.squashfs" > "$work/$artifact"
chmod +x "$work/$artifact"
"$work/$artifact" --appimage-extract-and-run --version | grep -F "$(cat "$app/payload/VERSION")"
"$work/$artifact" --appimage-extract-and-run --install --help | grep -F -- --check
install -m755 "$work/$artifact" dist/
(cd dist && sha256sum "$artifact" > "$artifact.sha256")
