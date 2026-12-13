"""Bounded, read-only systemd queries shared by setup and diagnostics."""
import subprocess


UNIT_PROPERTIES = ("LoadState", "UnitFileState", "ActiveState", "FragmentPath", "DropInPaths")
MAX_OUTPUT = 65536


def unit_state(name, *, user=False, properties=UNIT_PROPERTIES):
    """Return requested properties, or None when the manager cannot be queried.

    Missing units are evidence, not a bus failure: systemctl can return 1 or 4
    along with LoadState=not-found. Always request that property to distinguish
    the two cases. Callers decide which states permit their own operations.
    """
    properties = tuple(dict.fromkeys(("LoadState", *properties)))
    args = ("systemctl", *(("--user",) if user else ()), "--no-pager", "show", name,
            "--property=" + ",".join(properties))
    try:
        proc = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, text=True, errors="replace", timeout=3)
    except (OSError, subprocess.SubprocessError):
        return None
    if len(proc.stdout) > MAX_OUTPUT:
        return None
    fields = dict(line.split("=", 1) for line in proc.stdout.splitlines() if "=" in line)
    fields = {key: value for key, value in fields.items() if key in properties}
    if proc.returncode and not (proc.returncode in (1, 4) and fields.get("LoadState") == "not-found"):
        return None
    return fields or None
