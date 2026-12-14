# Wake your gaming PC from Home Assistant

Set up a **Wake gaming PC** button on your phone so you can stay on the couch even if your controller cannot wake the PC. Home Assistant sends a small network message called a magic packet. Button Buddy and Steam can take over once Linux resumes.

## 1. Prepare the PC

- Connect the gaming PC by Ethernet. Use an always-on Home Assistant host on the same local network. This walkthrough assumes wired Ethernet and NetworkManager on the PC.
- Restart into BIOS/UEFI and enable **Wake on LAN**. Some boards label this **Power On By PCI-E** or **Resume by PME**. Check the board manual for your onboard Ethernet adapter. Save and reboot.
- Start with **suspend**. Powering on after a normal shutdown also requires firmware, adapter and driver support for soft-off (S5). Check whether ErP cuts standby power in that state. The PC must stay plugged in with the power supply switched on. A cold boot may require login before Steam starts.

## 2. Enable magic packets in Linux

Run these commands on the gaming PC. Install `ethtool` if missing (`sudo pacman -S --needed ethtool` on CachyOS or Arch, `sudo apt install ethtool` on Debian or Ubuntu, or `sudo dnf install ethtool` on Fedora).

```sh
nmcli -f DEVICE,TYPE,STATE,CONNECTION device status
```

Find the connected **ethernet** row. Replace `enp5s0` with its DEVICE and `Wired connection 1` with its CONNECTION name throughout this guide.

```sh
nmcli -g GENERAL.HWADDR device show enp5s0
sudo ethtool enp5s0 | grep 'Wake-on'
nmcli -g 802-3-ethernet.wake-on-lan connection show "Wired connection 1"
```

Copy the Ethernet MAC address for Home Assistant and record the current profile setting for rollback. Look for `g` in **Supports Wake-on**. If it is missing, check the adapter, driver and firmware before continuing. **Wake-on: d** means wake is currently disabled.

Save the setting in the connection profile and activate it from the PC's local terminal. Reactivating the connection can briefly disconnect you.

```sh
sudo nmcli connection modify "Wired connection 1" 802-3-ethernet.wake-on-lan magic
sudo nmcli connection up "Wired connection 1"
sudo ethtool enp5s0 | grep 'Wake-on'
```

Confirm **Wake-on: g** now and again after a reboot. To undo, replace `magic` with the previous setting (often `default`) and reactivate the profile.

## 3. Add a wake button

1. In Home Assistant, open **Settings → Devices & services → Add integration** and select **Wake on LAN**.
2. Enter the wired MAC address from step 2. Start with the default broadcast settings. Name the resulting button **Wake gaming PC**.
3. Edit your dashboard, add a **Button** card, select the new button entity and save. Press the integration's button directly to test it.

## 4. Use the action in a script or automation

For a reusable script, open **Settings → Automations & scenes → Scripts**, create a new script, open **Edit in YAML** from the menu and paste the following. Replace the example MAC with your PC's Ethernet MAC, then save. You can also use just the action under `sequence` in an existing automation.

```yaml
alias: Wake gaming PC
sequence:
  - action: wake_on_lan.send_magic_packet
    data:
      mac: "00:11:22:33:44:55"
      broadcast_port: 9
mode: single
```

## 5. Test from the couch

Save your work, leave Steam running and suspend the PC. Wait until it sleeps, then run the script or press the button once. Check the PC's power indicator. The button sends a packet without confirming the result.

- **PC wakes, TV stays blank** — Turn on the controller, wait for the receiver connection, then tap Xbox/Guide/Home alone once with the [default controller trigger](reconnect.md). If you need another refresh during the same connection, use the optional [Xbox/Guide/Home + X shortcut](user-guide.md#repeat-the-refresh-with-xboxguidehome--x) when configured. Check the TV's selected input separately.
- **PC stays asleep** — Recheck the wired MAC and wake flag. If Home Assistant runs in a container or on another VLAN, check whether broadcasts reach the PC's LAN. Keep the wake traffic local. No router port forwarding is needed.
- **Suspend works, shutdown fails** — Check S5 support separately. Suspend is enough for the usual couch setup.

References: [Home Assistant Wake on LAN](https://www.home-assistant.io/integrations/wake_on_lan/) · [NetworkManager Ethernet settings](https://networkmanager.dev/docs/api/latest/settings-802-3-ethernet.html)
