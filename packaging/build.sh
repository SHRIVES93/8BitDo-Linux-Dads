#!/usr/bin/env bash
# Build from a committed tree, or package the same release archive on each distro.
set -euo pipefail
umask 022

die() {
    printf '%s\n' "$*" >&2
    exit 1
}

repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
dist="$repo/dist"
version=$(<"$repo/VERSION")
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || die "Expected X.Y.Z in VERSION"
stem="8bitdo-linux-$version"
archive="${2:-$dist/$stem.tar.gz}"
format=${1:-}
case "$format" in
    source|arch|aur|deb|rpm) ;;
    *) die "Usage: bash packaging/build.sh source|arch|aur|deb|rpm [path/to/release.tar.gz]" ;;
esac
mkdir -p "$dist"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT

if [[ $format == source ]]; then
    [[ $# == 1 ]] || die "The source target builds the current commit and takes no archive argument."
    commit=$(git -C "$repo" rev-parse HEAD)
    printf '%s\n' "$commit" > "$work/BUILD_COMMIT"
    git -C "$repo" archive --format=tar --prefix="$stem/" \
        --add-file="$work/BUILD_COMMIT" "$commit" | gzip -n > "$work/source.tar.gz"
    mv "$work/source.tar.gz" "$archive"
fi

[[ -f $archive ]] || die "Missing $archive. Supply a release archive or run bash packaging/build.sh source first."
actual=$(tar -xOzf "$archive" "$stem/VERSION")
[[ $actual == "$version" ]] || die "Archive version and checkout VERSION disagree."
if [[ $format == source ]]; then
    printf '%s\n' "$archive"
    exit 0
fi

# Use the recipes inside the release archive, including during a rebuild.
tar -xzf "$archive" -C "$work"
source_dir="$work/$stem"
case "$format" in
    arch|aur)
        (( EUID != 0 )) || die "Run makepkg as an unprivileged user."
        checksum=$(sha256sum < "$archive")
        checksum=${checksum%% *}
        mkdir "$work/aur"
        cp "$archive" "$work/aur/$stem.tar.gz"
        cd "$work/aur"
        sed -e "s/@VERSION@/$version/g" -e "s/@SHA256@/$checksum/g" \
            "$source_dir/packaging/arch/PKGBUILD.in" > PKGBUILD
        export SRCDEST="$work/aur" PKGDEST="$dist" PKGEXT=.pkg.tar.zst
        makepkg --printsrcinfo > .SRCINFO
        tar -czf "$dist/$stem-aur.tar.gz" PKGBUILD .SRCINFO
        if [[ $format == arch ]]; then
            makepkg --force --cleanbuild --noconfirm
        fi
        ;;
    deb)
        root="$work/deb"
        make -C "$source_dir" install DESTDIR="$root" PREFIX=/usr
        install -d "$root/DEBIAN"
        sed "s/@VERSION@/$version/g" "$source_dir/packaging/debian/control.in" > "$root/DEBIAN/control"
        dpkg-deb --root-owner-group -Zxz --build "$root" "$dist/8bitdo-linux_${version}-1_all.deb"
        ;;
    rpm)
        top="$work/rpm"
        mkdir -p "$top"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS}
        cp "$archive" "$top/SOURCES/$stem.tar.gz"
        spec="$top/SPECS/8bitdo-linux.spec"
        sed "s/@VERSION@/$version/g" "$source_dir/packaging/rpm/8bitdo-linux.spec.in" > "$spec"
        rpmbuild --define "_topdir $top" -ba "$spec"
        cp "$top/RPMS/noarch/"*.rpm "$top/SRPMS/"*.src.rpm "$dist/"
        ;;
esac
