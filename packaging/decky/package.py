"""Create and verify a reproducible Decky ZIP from explicitly selected files."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[2]
PREFIX = "ButtonBuddy/"
REQUIRED = ("LICENSE", "dist/index.js", "main.py", "package.json", "plugin.json")
OPTIONAL = ("bridge.py",)
STAMP = (1980, 1, 1, 0, 0, 0)


def _source(path, source):
    if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(source.resolve()):
        raise ValueError(f"Expected a regular plugin file: {path}")
    data = path.read_bytes()
    if not data:
        raise ValueError(f"Plugin file is empty: {path}")
    return data


def _metadata(files):
    package = json.loads(files["package.json"])
    plugin = json.loads(files["plugin.json"])
    if not isinstance(package, dict) or not isinstance(plugin, dict):
        raise ValueError("Decky package and plugin metadata must be JSON objects.")
    version = package.get("version", "")
    if not isinstance(version, str) or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Decky package version must be X.Y.Z.")
    if not isinstance(plugin.get("name"), str) or not plugin["name"].strip():
        raise ValueError("Decky plugin name is required.")
    if plugin.get("flags") != []:
        raise ValueError("The Button Buddy plugin must run without root flags.")
    return version


def verify(archive):
    """Fail closed on an unexpected member, metadata change or checksum mismatch."""
    archive = Path(archive)
    with zipfile.ZipFile(archive) as zipped:
        names = zipped.namelist()
        expected = {PREFIX + name for name in REQUIRED}
        allowed = expected | {PREFIX + name for name in OPTIONAL}
        if len(names) != len(set(names)) or not expected <= set(names) or not set(names) <= allowed:
            raise ValueError("Unexpected Decky ZIP layout.")
        if names != sorted(names):
            raise ValueError("Decky ZIP entries must be sorted.")
        for info in zipped.infolist():
            if info.date_time != STAMP or info.external_attr >> 16 != 0o100644:
                raise ValueError("Unexpected Decky ZIP entry metadata.")
            if info.file_size == 0:
                raise ValueError("Decky ZIP contains an empty file.")
        if zipped.testzip() is not None:
            raise ValueError("Decky ZIP integrity check failed.")
        _metadata({name: zipped.read(PREFIX + name) for name in ("package.json", "plugin.json")})
    expected_sum = hashlib.sha256(archive.read_bytes()).hexdigest() + "  " + archive.name + "\n"
    if archive.with_suffix(archive.suffix + ".sha256").read_text(encoding="utf-8") != expected_sum:
        raise ValueError("Decky ZIP checksum does not match.")
    return archive


def package(source=ROOT / "plugins/decky", output=ROOT / "dist"):
    source, output = Path(source), Path(output)
    paths = list(REQUIRED) + [name for name in OPTIONAL if os.path.lexists(source / name)]
    files = {name: _source(source / name, source) for name in paths}
    version = _metadata(files)
    output.mkdir(parents=True, exist_ok=True)
    target = output / f"button-buddy-decky-{version}.zip"
    with tempfile.TemporaryDirectory(prefix="decky-package-", dir=output) as tmp:
        staged = Path(tmp) / target.name
        with zipfile.ZipFile(staged, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zipped:
            for name, data in sorted(files.items()):
                info = zipfile.ZipInfo(PREFIX + name, STAMP)
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                zipped.writestr(info, data, compresslevel=9)
        checksum = staged.with_suffix(".zip.sha256")
        checksum.write_text(hashlib.sha256(staged.read_bytes()).hexdigest() + "  " + target.name + "\n",
                            encoding="utf-8")
        verify(staged)
        os.replace(staged, target)
        os.replace(checksum, target.with_suffix(".zip.sha256"))
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", type=Path, metavar="ZIP", help="verify a built ZIP and its checksum")
    args = parser.parse_args()
    try:
        print(verify(args.verify) if args.verify else package())
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"Decky package: {exc}\n")


if __name__ == "__main__":
    main()
