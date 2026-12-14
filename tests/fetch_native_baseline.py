#!/usr/bin/env python3
"""Fetch the reviewed, digest-pinned previous package for disposable CI only."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile
import urllib.request


MANIFEST = Path(__file__).with_name("native-baseline.json")
RELEASES = "https://github.com/SHRIVES93/button-buddy-95/releases/download/"
MAX_PACKAGE = 64 * 1024 * 1024


def fetch(target, directory, manifest=None):
    manifest = manifest if manifest is not None else json.loads(MANIFEST.read_text())
    tag, entry = manifest["release_tag"], manifest["assets"][target]
    name, size, expected = entry["name"], entry["size"], entry["sha256"]
    if (not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.+-]{0,180}", name)
            or not re.fullmatch(r"[0-9a-f]{64}", expected)
            or type(size) is not int or not 0 < size <= MAX_PACKAGE):
        raise ValueError("Invalid pinned native baseline")
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / name
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=directory, prefix=".download-", delete=False) as stream:
            temporary = Path(stream.name)
            checksum, received = hashlib.sha256(), 0
            with urllib.request.urlopen(RELEASES + tag + "/" + name, timeout=60) as remote:
                while True:
                    chunk = remote.read(1024 * 1024)
                    if not chunk:
                        break
                    received += len(chunk)
                    if received > size:
                        raise ValueError("Native baseline size mismatch")
                    checksum.update(chunk)
                    stream.write(chunk)
        if received != size or checksum.hexdigest() != expected:
            raise ValueError("Native baseline size or SHA-256 mismatch")
        temporary.replace(destination)
        temporary = None
        return destination
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=("deb", "rpm", "arch"))
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print(fetch(args.target, args.directory))
