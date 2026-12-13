# Canonical player guide

## Problem

Players could begin with several independently written setup procedures, and active guides still described the retired step-by-step tour, Service and Dependencies navigation. The Wake-on-LAN path led with the optional Steam chord instead of the default Xbox tap. Copying instructions and screenshots made routine changes expensive and left older labels in current guidance.

## Decision

Make the illustrated user guide the canonical first-game and daily-use path. Keep setup.md as a short stable entry and quick-setup.md as the changes, preservation and undo reference. Match the consolidated source-preview screens, point downloaded v0.29.0 users to their tagged guide, and keep the optional Decky scan separate. Trim repeated procedures and roadmap bullets, standardize public command examples and add a small local document/image path test. Remove obsolete screenshots from current prose while retaining all artwork files and using the existing controller illustrations.

## Affected paths

README.md; docs/README.md, user-guide.md, setup.md, quick-setup.md, reconnect.md, display.md, dependencies.md, diagnostics.md, decky.md, controllers.md, usb.md, wake.md, wake-on-lan.md and hardware-notes.md; getting-started, customization and power guides; tests/test_documentation.py.

## Constraints

Keep Steam Flatpak support, package IDs, the legacy executable and installed paths unchanged. Leave charity and personal AI-disclosure content intact. Preserve original hardware observations in hardware-notes.md with a link to the old power guide. Retain historical notes and release artwork. This documents maintenance of existing behavior; there is no new feature, version change or release announcement requiring new artwork. The root integration supplies the GUI changes and the retired Flatpak checklist's migration page.

## Verification

python3 -B -m unittest discover -s tests -p test_documentation.py passed two tests, checking active README, contributing, packaging and docs links while skipping external URLs, fragments and historical notes. python3 -B -m unittest discover -s tests -p 'test_hardware*.py' passed 11 tests. python3 tools/hardware_docs.py check passed. An additional local Python/Pandoc AST scan checked 244 Markdown local links, images and heading fragments with no failures. git diff --check passed. Verified v0.29.0 guide paths with git cat-file/git show and compared new labels with the interface worktree. No physical hardware behavior was tested.
