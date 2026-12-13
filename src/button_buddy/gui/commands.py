"""Run the local CLI in the same interpreter as the desktop app."""
import json
import subprocess
import sys

from .. import ROOT

TOOL = ROOT / "bin/8bitdo-linux"


def command(*args, as_json=False):
    result = subprocess.run([sys.executable, str(TOOL), *args], text=True,
                            errors="replace", capture_output=True, timeout=135,
                            stdin=subprocess.DEVNULL)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or "Command failed")
    if as_json:
        return json.loads(result.stdout)
    return (result.stdout + result.stderr).strip()
