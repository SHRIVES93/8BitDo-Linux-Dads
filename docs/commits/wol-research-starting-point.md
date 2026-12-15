# Wol research starting point

## Problem

The existing wake guidance recommended Wake-on-LAN before establishing the
capabilities and network path of the reader's own hardware. In the maintainer's
investigation, configured wake flags and a captured packet did not produce an
observed suspend wake. Readers need a bounded starting point and a practical
alternative when they choose to stop troubleshooting.

## Decision

Provide a copyable prompt that asks an AI assistant to identify exact hardware,
firmware, sleep states and the sender path, research primary documentation, and
propose a few reversible steps at a time. Separate advertised capability,
enabled settings, awake delivery, suspend wake and shutdown power-on. Keep one
canonical static prompt in a Python module and generate its Markdown page.

Make the existing NetworkManager/Home Assistant walkthrough conditional on
that research and verify packet delivery before adding dashboard interactions.
Explain a compatible physical remote receiver connected to the motherboard
power-switch header, including standby power and range in the actual rooms.
Record the maintainer's basement PC/long HDMI layout and chosen remote as
untested rather than a confirmed product result.

## Affected paths

`src/button_buddy/wol_prompt.py`, its generated prompt page and consistency
tests; the canonical WOL walkthrough, power index and USB wake guide.

## Constraints

No hardware collection, AI-service integration, settings changes, automatic
network commands, firmware flashing, product endorsement or physical success
claim. Examples must use reader-supplied interfaces and addresses. Manufacturer
BIOS names and power-state support remain model dependent. Preserve the user's
choice to stop and keep PC wake, picture, audio and Steam readiness separate.

## Verification

`python3 -B -m unittest tests.test_wol_prompt tests.test_documentation -v`
passed all four checks. The shared prompt matches its generated page exactly,
including clean module output. Active documentation links resolve locally and
`git diff --check` passes. The integrated Python suite also passed with 799
tests collected and 61 environment-dependent skips. No hardware wake or remote
button test was performed by this change.
