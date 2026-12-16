"""Isolated libCEC worker. With no arguments, check the binding offline."""
import re
import sys


def _error(message):
    print(message, file=sys.stderr)
    return 1


def _send(cec, config, tty):
    target = config.iPhysicalAddress
    adapter = cec.ICECAdapter.Create(config)
    if adapter is None:
        return _error("libCEC could not initialize the adapter.")
    try:
        if not adapter.Open(tty):
            return _error("Cannot open the CEC adapter. Check permissions and other CEC clients.")
        # The first recorder slot can already belong to another device.
        addresses = adapter.GetLogicalAddresses()
        source = next((n for n in (1, 2, 9) if addresses.IsSet(n)), None)
        if source is None:
            return _error("libCEC did not allocate a recorder address.")
        # Broadcast Active Source for the PC, including both routing bytes.
        frame = f"{source:X}F:82:{target >> 8:02X}:{target & 0xff:02X}"
        if not adapter.Transmit(adapter.CommandFromString(frame)):
            return _error("libCEC could not send Active Source.")
        return 0
    finally:
        adapter.Close()


def main(argv):
    target = 0
    if argv:
        if len(argv) != 2 or not re.fullmatch(r"/dev/ttyACM[0-9]+", argv[0]):
            return _error("Invalid CEC adapter arguments.")
        path = argv[1].replace(".", "").lower()
        if (not re.fullmatch(r"[1-9a-fA-F](?:\.[0-9a-fA-F]){3}", argv[1])
                or path == "ffff" or "0" in path.rstrip("0")):
            return _error("Invalid CEC source address.")
        target = int(path, 16)

    try:
        import cec

        config = cec.libcec_configuration()
        config.clientVersion = cec.LIBCEC_VERSION_CURRENT
        config.strDeviceName = "PudgyPad"
        config.bActivateSource = 0
        config.bAutoWakeAVR = 0
        config.wakeDevices.Clear()
        config.powerOffDevices.Clear()
        config.deviceTypes.Add(cec.CEC_DEVICE_TYPE_RECORDING_DEVICE)
        config.iPhysicalAddress = target
        methods = ("Create", "Open", "GetLogicalAddresses", "CommandFromString", "Transmit", "Close")
        if not all(callable(getattr(cec.ICECAdapter, name, None)) for name in methods):
            return _error("Incompatible libCEC Python binding.")
    except Exception:
        return _error("The libCEC Python binding is missing or incompatible.")

    if not argv:
        return 0
    try:
        return _send(cec, config, argv[0])
    except Exception:
        return _error("libCEC failed while requesting the TV input.")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
