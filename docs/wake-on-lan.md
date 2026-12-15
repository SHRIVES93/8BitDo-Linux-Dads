# Wake-on-LAN: find a path that fits your PC

Wake-on-LAN (WOL) sends a network message called a magic packet to a compatible
Ethernet adapter. Whether the PC wakes also depends on its motherboard,
firmware, driver, power state and the sender's network path.

**Start with the [hardware-specific AI prompt](wake-on-lan-ai-prompt.md).**
It helps you identify your equipment, research its primary documentation and
choose a small next check. It does not change settings or guarantee support.
You can use the same checklist yourself without an AI assistant.

The maintainer did not get WOL working during troubleshooting and has chosen
a [physical remote power button](#physical-remote-power-button) as the next
approach. **That remote has not been tested.** The unsuccessful WOL attempts
do not establish that the PC can never support it.

## Keep the evidence separate

| Observation | What it establishes |
| --- | --- |
| Manufacturer documentation | Support advertised for the specified model, revision, firmware and power state. |
| `Supports Wake-on: g` | The current driver reports magic-packet capability for this adapter. |
| `Wake-on: g` | That capability is enabled now; check persistence separately. |
| Correct magic packet captured while awake | Delivery to the selected interface during that test. |
| PC resumes from the recorded sleep state | A successful suspend-wake trial. |
| PC starts after normal shutdown | A separate successful S5 power-on trial. |

A Home Assistant **Pressed** event or successful action does not confirm packet
arrival or PC wake. A powered network port is not proof either. Keep TV picture,
audio and Steam readiness separate from the PC's power state.

## Optional walkthrough: NetworkManager and Home Assistant

Continue here when the hardware research fits your setup: wired Ethernet,
NetworkManager on the gaming PC and an always-on Home Assistant sender on the
same LAN. Other network managers, VLANs, VMs and container networks need their
own checks. Keep traffic local; this walkthrough needs no internet port forwarding.

### 1. Identify the target interface

Run this read-only check on the gaming PC:

```sh
nmcli -f DEVICE,TYPE,STATE,CONNECTION device status
```

Identify the physical Ethernet adapter you intend to wake through. Replace
`enp5s0` and `Wired connection 1` below with its DEVICE and CONNECTION. With
multiple adapters, do not assume the first connected row is the right one or
replace your working main connection just to test another adapter.

```sh
nmcli -g GENERAL.HWADDR device show enp5s0
ethtool -i enp5s0
sudo ethtool enp5s0 | grep 'Wake-on'
nmcli -g 802-3-ethernet.wake-on-lan connection show "Wired connection 1"
ip -4 address show dev enp5s0
```

Install `ethtool` and, for the next step, `tcpdump` with your distribution's
package manager if needed. Keep the real MAC address local for configuration.
Record the driver/firmware, current wake setting and profile value for rollback.
The IPv4 output's `brd` value identifies that interface's subnet broadcast where
one is configured; do not assume it ends in `.255`. Review addresses and other
private details before sharing output.

### 2. Check packet delivery while the PC is awake

In Home Assistant, add **Wake on LAN** under **Settings → Devices & services →
Add integration** if it is not already configured. Use the selected adapter's
MAC and the broadcast destination for its LAN.

On the awake gaming PC, start a short, local capture and leave it running:

```sh
sudo tcpdump -ni enp5s0 -s 256 -XX 'udp dst port 9'
```

In Home Assistant, open **Settings → Tools → Actions** (**Developer tools →
Actions** on older versions), select `wake_on_lan.send_magic_packet` and use
**YAML mode**. Replace both placeholders, then select **Perform action** once:

```yaml
action: wake_on_lan.send_magic_packet
data:
  mac: "YOUR_TARGET_ETHERNET_MAC"
  broadcast_address: "YOUR_LAN_BROADCAST_ADDRESS"
  broadcast_port: 9
```

Stop the capture with **Ctrl+C**. Check the timestamp and magic-packet payload
for the intended MAC, not just the presence of any UDP traffic. Match the
capture filter if you deliberately use another port. Do not publish raw
captures containing private addresses.

**No matching packet observed?** Verify the interface, capture filter, actual
action and target values, then the sender's network path. Docker/Swarm bridge
or overlay networking and VLAN boundaries can require different handling.
Keep that diagnosis separate from BIOS settings; repeated dashboard presses
cannot establish delivery. An awake capture also cannot establish that the
adapter remains powered and ready after suspend or shutdown.

### 3. Enable wake only where supported

If `g` is absent from **Supports Wake-on**, investigate the exact adapter,
driver and firmware before attempting to enable it. **Wake-on: d** means wake
is disabled. For a supported adapter, record the previous profile value, then
run from the PC's local terminal; reactivation can briefly disconnect it:

```sh
sudo nmcli connection modify "Wired connection 1" 802-3-ethernet.wake-on-lan magic
sudo nmcli connection up "Wired connection 1"
sudo ethtool enp5s0 | grep 'Wake-on'
```

Check **Wake-on: g** now and after a reboot. To undo, restore the recorded
profile value and reactivate the profile.

Apply only the BIOS/UEFI steps documented for your exact motherboard revision,
BIOS and adapter. Some manuals use names such as **Power On By PCI-E** or
**Resume by PME**. Their scope, and the effect of **ErP** or **Deep Sleep**,
vary. Note original values and change one relevant setting at a time.

### 4. Put the working action on the dashboard

Edit the Home Assistant dashboard, add a **Button** card and select the button
created by the **Wake on LAN integration**. Set its tap action to **Perform
action → Button: Press** (`button.press`) targeting that button entity, then
save. A helper merely named “Wake PC” is not enough. Check that this dashboard
tap produces the same packet as the direct action before relying on it.

### 5. Test the power states you need

Save your work, keep another wake method available and start with suspend.
Record the selected state (`cat /sys/power/mem_sleep` shows the current choice
in brackets), wait for sleep to finish, then send one packet. Check the PC's
power indicator and resume log independently of the TV.

- **PC wakes, TV stays blank:** check the TV input, then use the
  [controller trigger](reconnect.md) or configured
  [Xbox/Guide/Home + X shortcut](user-guide.md#repeat-the-refresh-with-xboxguidehome--x).
- **PC stays asleep:** record the failed trial and the evidence already
  established. Continue with one targeted check, or choose the remote below.
- **Suspend works:** test normal shutdown separately only if you need S5
  power-on and the hardware documentation supports it. Keep mains connected
  and the PSU on. A cold boot may need login before Steam is ready.

WOL cannot supply operating power to a PC with mains disconnected or its PSU
switched off (G3). A successful suspend trial does not establish S5 support.

## Physical remote power button

The maintainer's PC is in the basement, with a long HDMI cable carrying its
picture to the living-room TV. After unsuccessful WOL troubleshooting, the
maintainer chose a physical remote power button to avoid a trip to the PC.
**Installation, range and successful power-on are still untested.** This is
the chosen fallback, not a product recommendation or a confirmed result.

A compatible receiver connects to the motherboard's **power-switch header**
and acts like the case button. A remote that communicates directly with its
receiver needs no Home Assistant or WOL. Before choosing or installing one:

- Check the exact motherboard header and the remote manufacturer's wiring
  instructions. Preserve the case button with a supported splitter if needed.
  Disconnect mains before installing internal hardware.
- Check how that receiver gets power while the PC is shut down. Follow its
  specified PCIe, USB or other supply arrangement; do not assume two supply
  connections may be used together. Any required standby/ErP setting must
  come from the matching product and motherboard manuals.
- Test reception from the actual couch through the actual floor. An
  advertised open-space range does not confirm this layout, and the HDMI
  cable does not establish the remote's radio range.
- Check behavior while the PC is already on as well as startup after normal
  shutdown. Short and held presses can have different effects. Test those
  behaviors before mounting the remote in its intended hidden location.

The PC still needs mains power and its PSU switched on. Once it is awake,
Button Buddy can handle the separately configured controller and display
actions. Record the exact remote and observed outcomes after testing.

For the maintainer's board, the power-switch contacts are documented under
**F_PANEL** in the [Gigabyte Z390 AORUS MASTER manual](https://download.gigabyte.com/FileList/Manual/mb_manual_z390-aorus-master_1001_190219_e.pdf).
Use your own motherboard and receiver manuals when checking compatibility.

References: [Home Assistant Wake on LAN](https://www.home-assistant.io/integrations/wake_on_lan/),
[Send magic packet action](https://www.home-assistant.io/actions/wake_on_lan.send_magic_packet/),
[NetworkManager Ethernet settings](https://networkmanager.dev/docs/api/latest/settings-802-3-ethernet.html),
and [Linux sleep states](https://docs.kernel.org/admin-guide/pm/sleep-states.html).
