"""Run the local CLI in the same interpreter as the desktop app."""
import json
import subprocess
import sys

from .. import ROOT

TOOL = ROOT / "bin/8bitdo-linux"


def command(*args, as_json=False):
    # A wake transaction may be waiting at the desktop authentication prompt.
    # Killing its parent at a generic deadline can orphan a privileged write;
    # the helper bounds its own system operations and reports cancellation.
    timeout = None if args and args[0] == "wake" and "--graphical" in args else 135
    result = subprocess.run([sys.executable, str(TOOL), *args], text=True,
                            errors="replace", capture_output=True, timeout=timeout,
                            stdin=subprocess.DEVNULL)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or "Command failed")
    if as_json:
        return json.loads(result.stdout)
    return (result.stdout + result.stderr).strip()
