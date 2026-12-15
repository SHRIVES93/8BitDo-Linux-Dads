#!/usr/bin/env bash
# Real package-manager lifecycle; no simulated user manager or hardware claims.
set -euo pipefail
if [[ $EUID != 0 || ! -f /.dockerenv || ${BUTTON_BUDDY_TEST_CONTAINER:-} != 1 ]]; then
    echo "This test requires a disposable Docker container." >&2
    exit 1
fi
if [[ $# != 3 || ! ${BUTTON_BUDDY_EXPECTED_COMMIT:-} =~ ^[0-9a-f]{40}$ ]]; then
    echo "Usage: native-package-smoke.sh deb|rpm|arch CANDIDATE PREVIOUS; set expected source SHA." >&2
    exit 1
fi
target=$1
candidate=$(readlink -f -- "$2")
previous=$(readlink -f -- "$3")
test -f "$candidate" && test -f "$previous"

case "$target" in
    deb)
        candidate_version=$(dpkg-deb -f "$candidate" Version)
        previous_version=$(dpkg-deb -f "$previous" Version)
        dpkg --compare-versions "$candidate_version" gt "$previous_version"
        install_package() { apt-get install -y "$1"; }
        reinstall_package() { apt-get install -y --reinstall "$candidate"; }
        remove_package() { apt-get remove -y 8bitdo-linux; }
        installed_version() { dpkg-query -W -f='${Version}' 8bitdo-linux; }
        owns_file() { dpkg-query -S "$1" | grep -q '^8bitdo-linux: '; }
        ;;
    rpm)
        candidate_version=$(rpm -qp --qf '%{VERSION}-%{RELEASE}' "$candidate")
        previous_version=$(rpm -qp --qf '%{VERSION}-%{RELEASE}' "$previous")
        install_package() { dnf install -y --nogpgcheck "$1"; }
        # Match DNF's allowance for unsigned local CI artifacts; keep RPM's
        # payload digest checks and all installed identity/ownership assertions.
        reinstall_package() { rpm -U --replacepkgs --nosignature "$candidate"; }
        remove_package() { dnf remove -y 8bitdo-linux; }
        installed_version() { rpm -q --qf '%{VERSION}-%{RELEASE}' 8bitdo-linux; }
        owns_file() { test "$(rpm -qf --qf '%{NAME}' "$1")" = 8bitdo-linux; }
        ;;
    arch)
        candidate_version=$(pacman -Qp "$candidate" | awk '{print $2}')
        previous_version=$(pacman -Qp "$previous" | awk '{print $2}')
        test "$(vercmp "$candidate_version" "$previous_version")" -gt 0
        install_package() { pacman -U --noconfirm "$1"; }
        reinstall_package() { pacman -U --noconfirm "$candidate"; }
        remove_package() { pacman -R --noconfirm 8bitdo-linux; }
        installed_version() { pacman -Q 8bitdo-linux | awk '{print $2}'; }
        owns_file() { test "$(pacman -Qoq "$1")" = 8bitdo-linux; }
        ;;
    *) echo "Unknown native target" >&2; exit 1 ;;
esac
test "$candidate_version" != "$previous_version"
useradd --create-home nativebuddy
as_user() {
    runuser -u nativebuddy -- env -i HOME=/home/nativebuddy PATH=/usr/bin:/bin "$@"
}
# An absolute installed executable and an empty environment prevent source-tree
# imports or a prior home installation from accidentally satisfying the check.
cd /home/nativebuddy
install_package "$previous"
test "$(installed_version)" = "$previous_version"
as_user /usr/bin/button-buddy --version
as_user /usr/bin/button-buddy config RESUME_DELAY=17 OPEN_STEAM_BIG_PICTURE=0
as_user bash -euc 'mkdir -p "$HOME/.local/bin"; printf "%s\n" "personal TV script" > "$HOME/.local/bin/refresh-tv.sh"'

check_candidate() {
    test "$(installed_version)" = "$candidate_version"
    as_user /usr/bin/button-buddy --version
    as_user /usr/bin/button-buddy config | grep -qx 'RESUME_DELAY=17'
    as_user /usr/bin/button-buddy config | grep -qx 'OPEN_STEAM_BIG_PICTURE=0'
    test "$(cat /usr/lib/8bitdo-linux/BUILD_COMMIT)" = "$BUTTON_BUDDY_EXPECTED_COMMIT"
    test -f /usr/lib/systemd/user/resume-display.service
    test -x /usr/libexec/button-buddy-wake-helper
    owns_file /usr/bin/pudgypad
    as_user /usr/bin/pudgypad config | grep -qx 'RESUME_DELAY=17'
    owns_file /usr/bin/button-buddy
    owns_file /usr/libexec/button-buddy-wake-helper
    for asset in index.html assets/app.js assets/app.css THIRD_PARTY_LICENSES.txt; do
        test -s "/usr/lib/8bitdo-linux/web/dist/$asset"
        owns_file "/usr/lib/8bitdo-linux/web/dist/$asset"
    done
    as_user /usr/bin/button-buddy gui --help | grep -q -- --native
    as_user /usr/bin/button-buddy web-service --help
    as_user /usr/bin/button-buddy web-api --help
    as_user python3 -I -c 'import sys; sys.path.insert(0, "/usr/lib/8bitdo-linux/src"); from button_buddy.web_dependency import load_waitress; module = load_waitress(); assert "/usr/lib/8bitdo-linux/vendor/python/" in module.__file__; assert callable(module.create_server)'
}
install_package "$candidate"
check_candidate
reinstall_package
check_candidate
remove_package
for path in /usr/bin/pudgypad /usr/bin/button-buddy /usr/bin/8bitdo-linux /usr/lib/8bitdo-linux \
            /usr/libexec/button-buddy-wake-helper /usr/lib/systemd/user/resume-display.service; do
    test ! -e "$path" && test ! -L "$path"
done
grep -qx 'RESUME_DELAY=17' /home/nativebuddy/.config/resume-display/config
grep -qx 'OPEN_STEAM_BIG_PICTURE=0' /home/nativebuddy/.config/resume-display/config
grep -qx 'personal TV script' /home/nativebuddy/.local/bin/refresh-tv.sh
echo "Native $target install, previous-release upgrade, reinstall and removal passed."
echo "User-session activation, reboot/resume and hardware still require separate evidence."
