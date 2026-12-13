<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="8BitDo Linux home"></a>
</p>

# Publishing plan

There is no single marketplace that publishes one Linux utility everywhere. Maintain one source repository and build native packages from tagged releases.

## Suggested sequence

1. The repository is public as `SHRIVES93/resume-display-helper`; the README presents the project as **8BitDo Linux**. Decide later whether to rename the GitHub repository to match.
2. The project uses the MIT License.
3. Validate the D-Bus listener and Steam action on multiple systemd distributions and desktops.
4. Keep the KDE mode cycle optional and off by default until its audio/display behavior is documented on more hardware.
5. Publish a tagged source release and install script.
6. Add distro-native packages after the service API stabilizes: Arch/AUR first for CachyOS users, then Debian/Ubuntu and Fedora/openSUSE packages through their normal build/review channels.
7. Consider Flatpak/Snap only if they can receive the system sleep signal and access the required desktop services without broad sandbox exceptions. An AppImage alone does not install or enable a user systemd service.

## Marketplace caveats

- AUR is a community build recipe, not a universal Linux store.
- Flathub and Snap use sandboxing and need explicit permissions for logind/D-Bus monitoring and desktop integration.
- AppImage distributes an executable but does not provide package-managed service installation.
- COPR, OBS, Launchpad, and distro repositories each have separate metadata, review, signing, and maintenance work.

## Release checklist

- Add a contributor contact if one is desired; the repository currently has no contact address.
- Keep the README clone URL aligned if the repository is renamed.
- Document supported systemd, D-Bus, PipeWire/WirePlumber, KDE, and Steam versions.
- Validate install, uninstall, logging, suspend/resume behavior, and behavior when Steam is absent.
- Confirm no root service or privilege escalation is required by the default configuration.
- Add CI for shell linting and packaging checks; do not promise behavior on untested hardware.
