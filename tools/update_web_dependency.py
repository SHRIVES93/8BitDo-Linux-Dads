"""Refresh the reviewed Waitress pin, wheel and license together; never run at install time."""
import argparse
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", help="reviewed X.Y.Z release")
    parser.add_argument("--sha256", required=True, help="reviewed PyPI wheel SHA-256")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", args.version) or not re.fullmatch(r"[a-f0-9]{64}", args.sha256):
        parser.error("Use an X.Y.Z version and a 64-character lowercase wheel checksum.")
    content = ("# Runtime server, bundled as an unmodified wheel for offline installations.\n"
               f"waitress=={args.version} --hash=sha256:{args.sha256}\n")
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        pin = work / "requirements-web.txt"
        pin.write_text(content)
        subprocess.run([sys.executable, "-m", "pip", "download", "--no-deps", "--only-binary=:all:",
                        "--require-hashes", "--dest", str(work), "--requirement", str(pin)], check=True)
        wheel = work / f"waitress-{args.version}-py3-none-any.whl"
        if hashlib.sha256(wheel.read_bytes()).hexdigest() != args.sha256:
            raise ValueError("The downloaded wheel does not match the reviewed checksum.")
        with zipfile.ZipFile(wheel) as archive:
            license_text = archive.read(f"waitress-{args.version}.dist-info/LICENSE.txt")
            metadata = archive.read(f"waitress-{args.version}.dist-info/METADATA").decode()
            if f"\nVersion: {args.version}\n" not in metadata:
                raise ValueError("The wheel metadata disagrees with the requested version.")
        vendor = ROOT / "vendor/python"
        vendor.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(wheel, vendor / wheel.name)
        (vendor / "WAITRESS-LICENSE.txt").write_bytes(license_text)
        (ROOT / pin.name).write_text(content)
        for old in vendor.glob("waitress-*-py3-none-any.whl"):
            if old.name != wheel.name:
                old.unlink()
    print("Updated the Waitress pin, wheel and license. Review the diff and run the browser server tests.")


if __name__ == "__main__":
    main()
