"""Load only the reviewed server wheel shipped with this application."""
import hashlib
import importlib
import re
import sys

from . import ROOT


def wheel_path(root=ROOT):
    requirements = root / "requirements-web.txt"
    if requirements.is_symlink() or not requirements.is_file():
        raise RuntimeError("The browser server dependency pin is missing. Reinstall Button Buddy.")
    lines = [line.strip() for line in requirements.read_text().splitlines()
             if line.strip() and not line.lstrip().startswith("#")]
    match = re.fullmatch(r"waitress==([0-9]+\.[0-9]+\.[0-9]+) --hash=sha256:([a-f0-9]{64})",
                         lines[0] if len(lines) == 1 else "")
    if match is None:
        raise RuntimeError("The browser server dependency pin is invalid. Reinstall Button Buddy.")
    wheel = root / "vendor/python" / f"waitress-{match[1]}-py3-none-any.whl"
    if wheel.is_symlink() or not wheel.is_file() or wheel.stat().st_size > 1024 * 1024:
        raise RuntimeError("The bundled browser server is missing. Reinstall Button Buddy.")
    if hashlib.sha256(wheel.read_bytes()).hexdigest() != match[2]:
        raise RuntimeError("The bundled browser server failed its integrity check. Reinstall Button Buddy.")
    return wheel


def load_waitress():
    wheel = wheel_path()
    prefix = str(wheel) + "/"
    for name, module in tuple(sys.modules.items()):
        if (name == "waitress" or name.startswith("waitress.")) and not str(
                getattr(module, "__file__", "")).startswith(prefix):
            raise RuntimeError("A different server dependency is already loaded. Restart Button Buddy.")
    sys.path.insert(0, str(wheel))
    try:
        return importlib.import_module("waitress")
    finally:
        sys.path.remove(str(wheel))
