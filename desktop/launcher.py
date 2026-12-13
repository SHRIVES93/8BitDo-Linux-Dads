"""Install a user desktop file with an absolute executable even outside PATH."""
from pathlib import Path
import sys


def desktop_arg(path):
    value = str(path).replace("%", "%%")
    if "\n" in value or "\r" in value:
        raise ValueError("A desktop entry cannot contain a newline in the executable path.")
    value = "".join("\\" + c if c in '"$\\' + chr(96) else c for c in value)
    return '"' + value.replace("\\", "\\\\") + '"'


base, desktop = map(Path, sys.argv[1:])
template = Path(__file__).with_name("8bitdo-linux.desktop").read_text(encoding="utf-8")
cmd = base / "bin/8bitdo-linux"
icon = base / "lib/8bitdo-linux/assets/8bitdo-linux-icon.png"
data = template.replace("Exec=8bitdo-linux gui", f"Exec={desktop_arg(cmd)} gui")
data = data.replace("Icon=8bitdo-linux", "Icon=" + str(icon).replace("\\", "\\\\"))
desktop.parent.mkdir(parents=True, exist_ok=True)
desktop.write_text(data, encoding="utf-8")
