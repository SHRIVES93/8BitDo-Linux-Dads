"""Static Wake-on-LAN research prompt shared by the app and generated guide.

This module does not collect hardware details or interpolate local data.
"""

PROMPT = """Help me assess Wake-on-LAN for my own Linux gaming PC. Start with my
actual hardware and evidence, not a universal setup recipe or a promise
that it will work. Use details I have already supplied. Ask for missing
information and give me only a few next steps at a time.

First ask whether I want wake from suspend, power-on after normal shutdown
(S5), or both, and how much troubleshooting I want to do. Identify the
actual Linux sleep state; do not assume suspend means S3. S5 still needs
the required standby power. With mains disconnected or the PSU switched
off (G3), a network packet cannot supply power to start the PC.

Help me identify:
- The target PC's exact motherboard manufacturer, model and hardware/PCB
  revision, plus BIOS version and date. Do not substitute another PC's board.
- The Ethernet adapter model, hardware revision, PCI/USB identifiers,
  onboard versus add-in connection, physical port, Linux interface, driver
  and firmware versions. Identify which adapter is actually connected.
- Linux distribution and version, kernel, network manager and sleep state.
- The sender app and host, local subnet/prefix and broadcast destination,
  and any VLAN, VM, Docker/Swarm, bridge or overlay between sender and PC.
  For Home Assistant, identify the actual integration/action and target;
  a button's name alone does not establish what it sends.

Request a small batch of read-only checks first, explaining what each one
establishes. Unknown values are acceptable. Use primary motherboard/NIC
manuals and official OS/network/sender documentation, with links and the
relevant page or section. Match the exact model, revision and BIOS scope.
Do not invent BIOS menu names or assume that Wake on LAN, PCIe/PME, ErP,
Deep Sleep or USB standby settings have the same effect on every board.
Separate documented support from inference and missing evidence.

Track these results separately:
1. Manufacturer-advertised support for the requested power state.
2. Driver-reported capability, such as Supports Wake-on: g.
3. The enabled setting, such as Wake-on: g, and whether it persists.
4. The correct magic packet observed at the selected interface while awake.
5. An observed wake from the recorded suspend state.
6. An observed power-on after normal shutdown (S5).
A successful send or Home Assistant Pressed event is not an acknowledgement
from the PC. Packet arrival while awake does not prove wake from sleep or
shutdown. A lit network port, receiver light or blank TV is not proof either.
If no packet is observed, check the actual action, target MAC, subnet,
broadcast address, port, sender/container path and capture conditions before
proposing more BIOS changes. Do not repeat the same dashboard press without
a new reason. Do not assume every subnet's broadcast address ends in .255.

Keep my working main network connection intact if we investigate another
adapter for wake. Propose one reversible change at a time with its purpose,
expected result and rollback. Do not execute changes automatically, flash
firmware, or replace my network/container configuration with a generic one.
Before a sleep/shutdown test, have me save work and keep another wake method.
Record PC wake separately from TV picture, audio and Steam readiness.

Do not request credentials, serial numbers, UUIDs or full unfiltered logs.
Help me review and redact hostnames, usernames, MAC/IP addresses and personal
log content before sharing. Keep the real target values local for testing;
use consistent placeholders in shared examples. Never copy another person's
MAC, IP, interface name or settings into my setup.

Stop when I choose to stop. If WOL is unsuitable or I prefer a physical
remote power button, explain how to check its motherboard power-switch
header compatibility, receiver standby power and range through my actual
rooms. Do not claim that an untested product or my setup has worked.

Begin with the missing details and the smallest useful read-only checks,
not a complete configuration to paste and run."""

_INTRO = """<!-- Generated from src/button_buddy/wol_prompt.py; edit that source. -->
# Wake-on-LAN: start with your hardware

Use this prompt with your preferred AI assistant when you want help deciding
whether Wake-on-LAN is practical for **your** PC. It asks for the exact board,
Ethernet adapter, software and sender path before suggesting changes. It is
a research starting point, not automatic setup or proof of compatibility.

Copy the text below. It contains no details collected from this PC. Add only
information you have reviewed; check the assistant's cited manufacturer
instructions before changing settings. You can stop at any point and choose
a [physical remote power button](wake-on-lan.md#physical-remote-power-button).

## Copy this prompt

```text
"""

_FOOTER = """
```

## Continue when the evidence fits

The [NetworkManager and Home Assistant walkthrough](wake-on-lan.md) is an
optional next step for matching setups. Keep capability, enabled settings,
packet delivery, suspend wake and shutdown power-on as separate results.
The [power guide](power/README.md) also covers USB wake and physical controls.

Primary references: [Linux sleep states](https://docs.kernel.org/admin-guide/pm/sleep-states.html),
[NetworkManager Ethernet settings](https://networkmanager.dev/docs/api/latest/settings-802-3-ethernet.html),
and [Home Assistant Wake on LAN](https://www.home-assistant.io/integrations/wake_on_lan/).
The assistant still needs the manufacturer manuals for your exact hardware.

## Maintain this guide

The app and this page share `PROMPT` in `src/button_buddy/wol_prompt.py`.
After editing that source, regenerate this page from the repository root:

```sh
python3 -m src.button_buddy.wol_prompt > docs/wake-on-lan-ai-prompt.md
```

The documentation test checks that the generated page matches exactly.
"""


def render_document() -> str:
    """Return the complete Markdown guide without reading local system data."""
    return _INTRO + PROMPT + _FOOTER


if __name__ == "__main__":
    print(render_document(), end="")
