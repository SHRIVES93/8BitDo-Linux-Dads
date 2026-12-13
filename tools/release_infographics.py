"""Check release graphics in a proposed Git tree, without generating artwork."""
import argparse
import json
import re
import struct
import subprocess
import sys
import zlib


ROOT = "assets/releases/"
MASTER = ROOT + "templates/release-feature-v1.png"
TEMPLATE = "button-buddy-release-v1"
VERSION = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class InvalidRelease(ValueError):
    """A proposed release needs an actionable correction."""


def git(*args):
    result = subprocess.run(["git", *args], stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, check=False)
    if result.returncode:
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise InvalidRelease(f"Git could not read the proposed history: {detail}")
    return result.stdout


def resolve_revision(revision):
    return git("rev-parse", "--verify", "--end-of-options",
               revision + "^{commit}").decode().strip()


class Tree:
    def __init__(self, revision):
        self.revision = revision
        self.files = {}
        for entry in git("ls-tree", "-rz", revision).split(b"\0"):
            if entry:
                metadata, path = entry.split(b"\t", 1)
                mode, kind, sha = metadata.decode().split()
                self.files[path.decode("utf-8", "surrogateescape")] = (mode, kind, sha)

    def read(self, path):
        entry = self.files.get(path)
        if entry is None:
            raise InvalidRelease(f"{path}: add and commit this file; it is missing at TIP")
        mode, kind, sha = entry
        if kind != "blob" or mode not in ("100644", "100755"):
            raise InvalidRelease(f"{path}: use a tracked ordinary file, not a symlink or submodule")
        return git("cat-file", "blob", sha)


def version_text(data, context):
    try:
        version = data.decode("utf-8").strip()
    except UnicodeError as exc:
        raise InvalidRelease(f"{context}: VERSION must be UTF-8 X.Y.Z") from exc
    if not re.fullmatch(VERSION, version):
        raise InvalidRelease(f"{context}: expected a three-part version such as 0.30.0")
    return version


def new_versions(base, tip):
    versions = set()
    for revision in git("rev-list", "--reverse", "--no-merges",
                        f"{base}..{tip}").decode().splitlines():
        changed = git("diff-tree", "--root", "--no-commit-id", "-r",
                      "--name-only", revision, "--", "VERSION")
        if changed:
            value = git("show", f"{revision}:VERSION")
            version = version_text(value, f"{revision[:12]}:VERSION")
            parents = git("show", "-s", "--format=%P", revision).decode().split()
            if parents:
                previous = Tree(parents[0])
                entry = previous.files.get("VERSION")
                if entry and entry[0] in ("100644", "100755"):
                    old = previous.read("VERSION").decode("utf-8", "replace").strip()
                    if old == version:
                        continue
            versions.add(version)
    return versions


def check_png(data, path):
    """Validate PNG framing and header; artwork fidelity still needs review."""
    if not data.startswith(PNG_SIGNATURE):
        raise InvalidRelease(f"{path}: export a PNG image with a valid PNG signature")
    offset, chunks, found_data = 8, 0, False
    while offset + 12 <= len(data):
        length = struct.unpack(">I", data[offset:offset + 4])[0]
        kind = data[offset + 4:offset + 8]
        end = offset + 12 + length
        if end > len(data):
            break
        payload = data[offset + 8:offset + 8 + length]
        checksum = struct.unpack(">I", data[offset + 8 + length:end])[0]
        if zlib.crc32(kind + payload) & 0xFFFFFFFF != checksum:
            raise InvalidRelease(f"{path}: PNG chunk checksum is invalid; export the image again")
        if chunks == 0:
            if kind != b"IHDR" or length != 13:
                raise InvalidRelease(f"{path}: PNG must start with a valid IHDR header")
            width, height, depth, color, compression, filtering, interlace = struct.unpack(
                ">IIBBBBB", payload)
            depths = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8),
                      4: (8, 16), 6: (8, 16)}
            if (depth not in depths.get(color, ()) or compression != 0 or
                    filtering != 0 or interlace not in (0, 1)):
                raise InvalidRelease(f"{path}: PNG has an invalid IHDR format")
            if width < 256 or height < 256:
                raise InvalidRelease(f"{path}: infographic must be at least 256 pixels on each side")
        elif kind == b"IHDR":
            raise InvalidRelease(f"{path}: PNG contains a duplicate IHDR header")
        if kind == b"IDAT" and payload:
            found_data = True
        if kind == b"IEND":
            if length == 0 and found_data and end == len(data):
                return
            break
        chunks += 1
        offset = end
    raise InvalidRelease(f"{path}: PNG is truncated or missing image data/IEND; export it again")


def local_path(value, suffix, directory, context):
    if not isinstance(value, str):
        raise InvalidRelease(f"{context}: provide a relative {suffix} filename")
    parts = value.split("/")
    if (not value.endswith(suffix) or
            any(not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", part) for part in parts)):
        raise InvalidRelease(f"{context}: use lowercase relative {suffix} paths inside {directory}; "
                             "absolute paths, traversal, backslashes and URLs are not allowed")
    return directory + value


def check_text(value, context, minimum_words):
    if not isinstance(value, str) or len(re.findall(r"\w+", value)) < minimum_words:
        raise InvalidRelease(f"{context}: write meaningful text of at least {minimum_words} words")
    placeholders = (
        r"\b(?:TODO|TBD|FIXME|RELEASE_URL|GUIDE_URL)\b",
        r"(?i)\blorem ipsum\b|\bv?X\.Y\.Z\b|\{\{[^}]+\}\}",
        r"(?i)\[(?:feature name|feature or release name|version|status|release link|"
        r"set up|take action|enjoy|one[^\]\n]*sentence[^\]\n]*|"
        r"what the player[^\]\n]*|the button[^\]\n]*|how to tell[^\]\n]*|"
        r"hardware\s*[,/][^\]\n]*|setup\s*/[^\]\n]*|"
        r"first action[^\]\n]*|second action[^\]\n]*|expected result[^\]\n]*|"
        r"actual availability[^\]\n]*|describe\b[^\]\n]*|exact\b[^\]\n]*|"
        r"two to six words|activity illustrating[^\]\n]*|title and short detail[^\]\n]*|"
        r"material limitation[^\]\n]*|requirements\.?|limitations or compatibility\.?|"
        r"(?:preview|available|how to use it|get the update)\s*/[^\]\n]*)\](?!\()",
    )
    if any(re.search(pattern, value) for pattern in placeholders):
        raise InvalidRelease(f"{context}: replace template placeholders with final announcement text")


def check_manifest(tree, path, expected_version, master):
    try:
        manifest = json.loads(tree.read(path))
    except (ValueError, UnicodeError) as exc:
        if isinstance(exc, InvalidRelease):
            raise
        raise InvalidRelease(f"{path}: provide valid UTF-8 JSON") from exc
    if not isinstance(manifest, dict):
        raise InvalidRelease(f"{path}: the manifest must be a JSON object")
    if type(manifest.get("schema_version")) is not int or manifest["schema_version"] != 1:
        raise InvalidRelease(f"{path}: schema_version must be 1")
    if manifest.get("template") != TEMPLATE:
        raise InvalidRelease(f"{path}: template must be {TEMPLATE!r}")
    if manifest.get("version") != expected_version:
        raise InvalidRelease(f"{path}: version must match directory version {expected_version}")
    features = manifest.get("new_features")
    if (not isinstance(features, list) or
            any(not isinstance(item, str) or not re.fullmatch(SLUG, item) for item in features) or
            len(set(features)) != len(features)):
        raise InvalidRelease(f"{path}: new_features must be a unique list of lowercase feature slugs")
    cards = manifest.get("cards")
    if not isinstance(cards, list) or not cards:
        raise InvalidRelease(f"{path}: cards must contain a release overview and declared feature cards")
    releases, covered, used_paths = 0, [], set()
    directory = path.rsplit("/", 1)[0] + "/"
    for index, card in enumerate(cards, 1):
        context = f"{path}: card {index}"
        if not isinstance(card, dict):
            raise InvalidRelease(f"{context}: each card must be a JSON object")
        if card.get("kind") == "release":
            releases += 1
            if "feature" in card:
                raise InvalidRelease(f"{context}: only feature cards may name a feature")
        elif card.get("kind") == "feature":
            feature = card.get("feature")
            if not isinstance(feature, str) or feature not in features:
                raise InvalidRelease(f"{context}: feature must name a slug declared in new_features")
            covered.append(feature)
        else:
            raise InvalidRelease(f"{context}: kind must be release or feature")
        image = local_path(card.get("image"), ".png", directory, context + " image")
        copy = local_path(card.get("copy"), ".md", directory, context + " copy")
        if image in used_paths or copy in used_paths:
            raise InvalidRelease(f"{context}: each card needs unique image and copy paths")
        used_paths.update((image, copy))
        check_text(card.get("alt"), context + " alt", 4)
        data = tree.read(image)
        check_png(data, image)
        if data == master:
            raise InvalidRelease(f"{image}: replace the unchanged blank master with a completed infographic")
        try:
            caption = tree.read(copy).decode("utf-8")
        except UnicodeError as exc:
            raise InvalidRelease(f"{copy}: the caption must be UTF-8 Markdown") from exc
        check_text(caption, copy, 8)
    if releases != 1:
        raise InvalidRelease(f"{path}: require exactly one release overview card (found {releases})")
    if sorted(covered) != sorted(features):
        raise InvalidRelease(f"{path}: require exactly one feature card for every new_features slug")


def check(revision_range):
    if revision_range.count("..") != 1 or "..." in revision_range:
        raise InvalidRelease("Use an explicit BASE..TIP Git revision range")
    base_ref, tip_ref = revision_range.split("..")
    if not base_ref or not tip_ref:
        raise InvalidRelease("Use nonempty BASE and TIP revisions")
    base, tip = resolve_revision(base_ref), resolve_revision(tip_ref)
    tree = Tree(tip)
    master = tree.read(MASTER)
    check_png(master, MASTER)
    required = new_versions(base, tip)
    # A merge resolution can introduce VERSION without a non-merge commit.
    # Compare the common ancestor so stale branches and imported main releases
    # do not acquire a historical backfill requirement.
    merge_base = git("merge-base", base, tip).decode().strip()
    baseline = Tree(merge_base)
    baseline_version = (baseline.read("VERSION").decode("utf-8", "replace").strip()
                        if "VERSION" in baseline.files else None)
    final_version = version_text(tree.read("VERSION"), "TIP:VERSION")
    if final_version != baseline_version:
        required.add(final_version)
    manifests = {}
    for path in tree.files:
        match = re.fullmatch(re.escape(ROOT) + r"v([^/]+)/manifest\.json", path)
        if match:
            version = match.group(1)
            if not re.fullmatch(VERSION, version):
                raise InvalidRelease(f"{path}: version directory must use vX.Y.Z")
            manifests[version] = path
    for version in sorted(required):
        if version not in manifests:
            raise InvalidRelease(f"Version {version} needs {ROOT}v{version}/manifest.json at TIP; "
                                 "prepare its release overview and new feature cards before merging")
    for version, path in sorted(manifests.items()):
        check_manifest(tree, path, version, master)
    return len(required), len(manifests)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check"])
    parser.add_argument("revision_range", help="explicit BASE..TIP Git revision range")
    args = parser.parse_args()
    try:
        required, total = check(args.revision_range)
    except InvalidRelease as exc:
        print(f"Release infographics: {exc}", file=sys.stderr)
        return 1
    print(f"Release infographics OK: {required} new versions covered; "
          f"template and {total} manifests validated at TIP")
    return 0


if __name__ == "__main__":
    sys.exit(main())
