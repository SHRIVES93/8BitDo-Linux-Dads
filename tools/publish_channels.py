#!/usr/bin/env python3
"""Publish verified nightly snapshots or point stable at an existing full release.

Only the two discovery tags move. Build artifacts are parsed as data; none of
their programs are executed in this process, which has a publishing token.
"""
import argparse
import ast
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import tarfile
import tempfile
import zipfile
from urllib.parse import urlsplit


REPOSITORY = "SHRIVES93/button-buddy-95"
VERSION = r"[0-9]+\.[0-9]+\.[0-9]+"
NIGHTLY = r"nightly-[0-9]{8}-[0-9]{6}-[0-9a-f]{12}"
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.+-]{0,180}")
SHA = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"sha256:([0-9a-f]{64})")
MAX_FILE = 256 * 1024 * 1024
MAX_ARCHIVE = 1024 * 1024 * 1024
MAX_ACCEPTANCE = 256 * 1024
OUTCOMES = ("installation", "upgrade", "removal", "controller_connection", "controller_wake",
            "controller_input", "big_picture", "tv_refresh", "picture", "audio", "decky")
JOBS = {
    "packages.yml": {"source", "decky / decky", "package (deb)",
                     "package (rpm)", "package (arch)", "bundle"},
    "portable.yml": {"appimage"},
}


class InvalidChannel(RuntimeError):
    pass


class ArtifactUnavailable(InvalidChannel):
    """Retention removed CI bytes; verification errors never use this fallback."""


def require(condition, message):
    if not condition:
        raise InvalidChannel(message)


def digest(path):
    result = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def payloads(directory):
    return {path.name: digest(path) for path in sorted(directory.iterdir())
            if path.is_file() and path.name != "SHA256SUMS" and not path.name.endswith(".sha256")}


def acceptance_draft(tag, sha, directory):
    """Describe candidate bytes without inventing a review or hardware result."""
    return {"schema_version": 1, "release_tag": tag, "source_commit": sha,
            "decision": "pending", "reviewed_by": None, "reviewed_at": None,
            "review_url": None, "assets": payloads(directory), "scopes": []}


def unique_json(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate acceptance field: " + key)
        result[key] = value
    return result


def evidence_url(value):
    require(isinstance(value, str) and len(value) <= 2048, "Missing evidence URL")
    parsed = urlsplit(value)
    require(parsed.scheme == "https" and parsed.hostname and not parsed.username
            and not parsed.password, "Evidence must have an HTTPS URL without credentials")


def acceptance(github, tag, sha, directory):
    """Read a later, reviewed record from protected main, not from the candidate."""
    record_commit = ref_commit(github, "heads/main")
    path = "docs/acceptance/" + tag + ".json"
    item = github.api(f"contents/{path}?ref={record_commit}", missing=True)
    require(item is not None, "Stable requires a reviewed acceptance record: " + path)
    require(item.get("type") == "file" and item.get("encoding") == "base64"
            and isinstance(item.get("size"), int) and 0 < item["size"] <= MAX_ACCEPTANCE,
            "Invalid acceptance record file")
    raw = base64.b64decode("".join(item["content"].split()), validate=True)
    require(len(raw) == item["size"], "Acceptance record size mismatch")
    record = json.loads(raw, object_pairs_hook=unique_json)
    expected = set(acceptance_draft(tag, sha, directory))
    require(isinstance(record, dict) and set(record) == expected
            and record.get("schema_version") == 1, "Unsupported acceptance record structure")
    require(record["release_tag"] == tag and record["source_commit"] == sha,
            "Acceptance must identify the exact release tag and source commit")
    require(record["assets"] == payloads(directory), "Acceptance artifact digests differ from the release")
    require(record["decision"] == "accepted", "Hardware acceptance is still pending")
    require(isinstance(record["reviewed_by"], str) and record["reviewed_by"].strip()
            and len(record["reviewed_by"]) <= 200, "Acceptance needs an identified reviewer")
    require(isinstance(record["reviewed_at"], str), "Acceptance needs a review timestamp")
    reviewed = datetime.fromisoformat(record["reviewed_at"].replace("Z", "+00:00"))
    require(reviewed.tzinfo is not None, "Review timestamp needs an explicit timezone")
    evidence_url(record["review_url"])
    scopes = record["scopes"]
    require(isinstance(scopes, list) and 1 <= len(scopes) <= 30, "Acceptance needs explicit tested scopes")
    accepted_any = False
    for scope in scopes:
        require(isinstance(scope, dict) and set(scope) == {
            "environment", "tested_artifacts", "report_url", "accepted_features", "outcomes", "limitations"},
            "Invalid acceptance scope")
        require(isinstance(scope["environment"], str) and scope["environment"].strip()
                and len(scope["environment"]) <= 2000, "Acceptance needs the actual environment")
        evidence_url(scope["report_url"])
        tested = scope["tested_artifacts"]
        require(isinstance(tested, list) and tested and all(isinstance(name, str) for name in tested)
                and len(set(tested)) == len(tested) and set(tested) <= set(record["assets"]),
                "Tested artifacts must identify actual candidate downloads")
        outcomes = scope["outcomes"]
        require(isinstance(outcomes, dict) and set(outcomes) == set(OUTCOMES)
                and all(value in ("pass", "fail", "uncertain", "untested") for value in outcomes.values()),
                "Record every outcome separately, including failed and untested cases")
        features = scope["accepted_features"]
        require(isinstance(features, list) and all(isinstance(feature, str) for feature in features)
                and len(set(features)) == len(features) and set(features) <= set(OUTCOMES),
                "Invalid accepted features")
        require(all(outcomes[feature] == "pass" for feature in features),
                "Failed, uncertain or untested features cannot be accepted")
        require(not features or outcomes["installation"] == "pass",
                "An accepted scope needs a successful installation")
        require(isinstance(scope["limitations"], str) and scope["limitations"].strip()
                and len(scope["limitations"]) <= 12000, "Record limitations and untested configurations")
        accepted_any = accepted_any or bool(features)
    require(accepted_any, "Acceptance must identify at least one supported feature and environment")
    return {"record_commit": record_commit,
            "record_url": f"https://github.com/{REPOSITORY}/blob/{record_commit}/{path}",
            "review_url": record["review_url"], "scopes": scopes}


def file_name(value):
    require(isinstance(value, str) and NAME.fullmatch(value), "Unsafe asset filename")
    return value


def command_error(result):
    """Keep useful CLI errors without printing credentials or signed URLs."""
    message = result.stderr or ""
    if isinstance(message, bytes):
        message = message.decode("utf-8", errors="replace")
    status = re.search(r"\bHTTP [1-5][0-9]{2}\b", message)
    for variable in ("GH_TOKEN", "GITHUB_TOKEN"):
        token = os.environ.get(variable)
        if token:
            message = message.replace(token, "[redacted token]")
    message = re.sub(r"(?i)https?://\S+", "[redacted URL]", message)
    message = re.sub(r"(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]+", "[redacted token]", message)
    message = re.sub(r"(?im)(authorization\s*:\s*)[^\r\n]+", r"\1[redacted]", message)
    prefix = status[0] + ": " if status else ""
    return prefix + " ".join(message.split())[:500 - len(prefix)] or f"gh exited with code {result.returncode}"


class GitHub:
    """Small gh adapter. Authentication stays in GH_TOKEN, outside argv/logs."""

    def __init__(self):
        require(os.environ.get("GITHUB_REPOSITORY") == REPOSITORY,
                f"GITHUB_REPOSITORY must be {REPOSITORY}")
        self.prefix = "repos/" + REPOSITORY + "/"

    def api(self, path, method="GET", body=None, missing=False):
        args = ["gh", "api", "--method", method, self.prefix + path]
        if body is not None:
            args += ["--input", "-"]
        result = subprocess.run(args, input=json.dumps(body) if body is not None else None,
                                capture_output=True, text=True, check=False)
        if result.returncode:
            if missing and "HTTP 404" in result.stderr:
                return None
            raise InvalidChannel(f"GitHub {method} {path} failed: {command_error(result)}")
        return json.loads(result.stdout) if result.stdout.strip() else None

    def pages(self, path, field=None):
        for page in range(1, 21):
            join = "&" if "?" in path else "?"
            result = self.api(f"{path}{join}per_page=100&page={page}")
            items = result[field] if field else result
            require(isinstance(items, list), "Invalid GitHub collection")
            yield from items
            if len(items) < 100:
                return
        raise InvalidChannel("GitHub collection exceeds the publication review limit")

    def download(self, path, destination):
        # Actions archives use JSON negotiation before redirecting to ZIP bytes.
        # The release-asset API instead needs octet-stream to select its bytes.
        accept = ("application/octet-stream" if path.startswith("releases/assets/")
                  else "application/vnd.github+json")
        with Path(destination).open("xb") as stream:
            result = subprocess.run(["gh", "api", self.prefix + path,
                                     "-H", "Accept: " + accept],
                                    stdout=stream, stderr=subprocess.PIPE, check=False)
        require(result.returncode == 0, f"Download failed for {path}: {command_error(result)}")

    def upload(self, tag, paths):
        result = subprocess.run(["gh", "release", "upload", tag, *map(str, paths),
                                 "--repo", REPOSITORY], capture_output=True, text=True,
                                check=False)
        require(result.returncode == 0, "Release upload failed; the channel pointer was not moved")

    def verify_attestation(self, path, sha, workflow):
        # The CLI checks the signature, subject digest and certificate identity.
        # Signed workflow/source identities are enforced, not an unsigned manifest.
        result = subprocess.run([
            "gh", "attestation", "verify", str(path), "--hostname", "github.com",
            "--repo", REPOSITORY, "--signer-workflow", REPOSITORY + "/.github/workflows/" + workflow,
            "--source-digest", sha, "--signer-digest", sha, "--source-ref", "refs/heads/main",
            "--deny-self-hosted-runners", "--predicate-type", "https://slsa.dev/provenance/v1",
        ], capture_output=True, text=True, check=False, timeout=90)
        require(result.returncode == 0,
                f"Missing or invalid exact-build attestation for {path.name}: {command_error(result)}")


def resolve_object(github, item):
    for _ in range(5):
        require(isinstance(item, dict) and SHA.fullmatch(item.get("sha", "")),
                "Invalid Git object")
        if item.get("type") == "commit":
            return item["sha"]
        require(item.get("type") == "tag", "Tag must resolve to a commit")
        item = github.api("git/tags/" + item["sha"])["object"]
    raise InvalidChannel("Too many nested tags")


def ref_commit(github, ref, missing=False):
    result = github.api("git/ref/" + ref, missing=missing)
    return resolve_object(github, result["object"]) if result else None


def forward(github, older, newer):
    if older == newer:
        return
    require(github.api(f"compare/{older}...{newer}").get("status") == "ahead",
            "Refusing a backward or diverging channel update")


def check_pointer(github, channel, sha):
    main = ref_commit(github, "heads/main")
    forward(github, sha, main)
    previous = ref_commit(github, "tags/" + channel + "-latest", missing=True)
    if previous:
        forward(github, previous, sha)
    return previous


def update_pointer(github, channel, tag, sha, dry_run):
    # Recheck immediately before writing; the workflow serializes publishers.
    previous = check_pointer(github, channel, sha)
    alias = channel + "-latest"
    current = github.api("git/ref/tags/" + alias, missing=True)
    if current and current["object"]["type"] == "tag" and previous == sha:
        old = github.api("git/tags/" + current["object"]["sha"])
        try:
            if json.loads(old.get("message", "")).get("release_tag") == tag:
                return
        except (ValueError, AttributeError):
            pass
    if dry_run:
        return
    message = json.dumps({"schema_version": 1, "channel": channel,
                          "release_tag": tag, "source_commit": sha,
                          "release_url": f"https://github.com/{REPOSITORY}/releases/tag/{tag}"},
                         sort_keys=True)
    annotated = github.api("git/tags", "POST", {
        "tag": alias, "message": message, "object": sha, "type": "commit"})
    if current:
        github.api("git/refs/tags/" + alias, "PATCH",
                   {"sha": annotated["sha"], "force": True})
    else:
        github.api("git/refs", "POST",
                   {"ref": "refs/tags/" + alias, "sha": annotated["sha"]})


def successful_run(github, workflow, sha):
    runs = list(github.pages(f"actions/workflows/{workflow}/runs?event=push&head_sha={sha}",
                             "workflow_runs"))
    require(runs, f"No main push build for {workflow} at {sha}")
    run = max(runs, key=lambda item: item["id"])
    require(run.get("head_sha") == sha and run.get("head_branch") == "main"
            and run.get("event") == "push" and run.get("status") == "completed"
            and run.get("conclusion") == "success", f"Incomplete or failed {workflow} build")
    jobs = list(github.pages(f"actions/runs/{run['id']}/jobs?filter=latest", "jobs"))
    require(JOBS[workflow] <= {job.get("name") for job in jobs},
            f"Missing required jobs in {workflow}")
    require(all(job.get("status") == "completed" and job.get("conclusion") == "success"
                for job in jobs), f"Unsuccessful jobs in {workflow}")
    return run["id"]


def verify_download(path, metadata):
    value = metadata.get("digest")
    checksum = DIGEST.fullmatch(value) if isinstance(value, str) else None
    require(checksum and Path(path).stat().st_size == metadata.get("size_in_bytes", metadata.get("size"))
            and digest(path) == checksum[1], "Downloaded asset or artifact digest mismatch")


def flat_extract(archive, directory):
    directory.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as zipped:
        entries = zipped.infolist()
        require(entries and len(entries) <= 50 and sum(x.file_size for x in entries) <= MAX_ARCHIVE,
                "Unexpected artifact size")
        require(len({x.filename for x in entries}) == len(entries), "Duplicate artifact member")
        for entry in entries:
            name = file_name(entry.filename)
            mode = entry.external_attr >> 16
            require(not entry.is_dir() and stat.S_IFMT(mode) in (0, stat.S_IFREG)
                    and 0 < entry.file_size <= MAX_FILE, "Artifact must contain ordinary flat files")
            with zipped.open(entry) as incoming, (directory / name).open("xb") as outgoing:
                shutil.copyfileobj(incoming, outgoing)


def artifact(github, run_id, name, directory):
    candidates = [item for item in github.pages(f"actions/runs/{run_id}/artifacts", "artifacts")
                  if item.get("name") == name]
    require(len(candidates) <= 1, f"Duplicate {name} artifact")
    if not candidates or candidates[0].get("expired"):
        raise ArtifactUnavailable(f"Missing or expired {name} artifact")
    item = candidates[0]
    require(0 < item.get("size_in_bytes", 0) <= MAX_ARCHIVE, "Artifact size is invalid")
    archive = directory.parent / (name + ".zip")
    github.download(f"actions/artifacts/{item['id']}/zip", archive)
    verify_download(archive, item)
    flat_extract(archive, directory)


def checksums(path, directory, required):
    require(path.is_file() and path.stat().st_size <= 1024 * 1024, "Missing checksum manifest")
    seen = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64}) [ *](.+)", line)
        require(match is not None, "Malformed checksum manifest")
        name = file_name(match[2])
        require(name not in seen and (directory / name).is_file(), "Duplicate or missing checksum file")
        require(digest(directory / name) == match[1], "Internal checksum mismatch: " + name)
        seen.add(name)
    require(set(required) <= seen, "Checksum manifest does not cover required assets")


def one_file(directory, pattern):
    matches = [path for path in directory.iterdir() if re.fullmatch(pattern, path.name)]
    require(len(matches) == 1, "Missing or ambiguous release asset: " + pattern)
    return matches[0]


def api_version(data):
    tree = ast.parse(data.decode("utf-8"))
    values = [node.value.value for node in tree.body if isinstance(node, ast.Assign)
              and any(isinstance(target, ast.Name) and target.id == "API_VERSION" for target in node.targets)
              and isinstance(node.value, ast.Constant) and type(node.value.value) is int]
    require(len(values) == 1 and values[0] > 0, "Missing literal host API version")
    return values[0]


def source_contents(path, sha):
    with tarfile.open(path, "r:gz") as archive:
        require(archive.pax_headers.get("comment") == sha, "Source archive commit does not match")
        members = archive.getmembers()
        require(sum(item.size for item in members) <= MAX_ARCHIVE, "Source archive is too large")
        names = [item.name for item in members]
        require(len(names) == len(set(names)), "Duplicate source archive member")
        prefix = path.name.removesuffix(".tar.gz") + "/"
        contents = {}
        for item in members:
            if item.isdir() and item.name == prefix[:-1]:
                continue
            require(item.name.startswith(prefix) and ".." not in PurePosixPath(item.name).parts,
                    "Unsafe source archive path")
            if item.name == prefix + "BUILD_COMMIT":
                require(item.isfile(), "BUILD_COMMIT must be a regular source file")
            if item.isfile():
                require(item.size <= MAX_FILE, "Source archive member is too large")
                contents[item.name[len(prefix):]] = archive.extractfile(item).read()
        if "BUILD_COMMIT" in contents:
            require(contents["BUILD_COMMIT"] == (sha + "\n").encode(),
                    "Installed build identity differs from the source archive commit")
        return contents


def inspect(directory, sha, tag, native=False):
    source = one_file(directory, rf"8bitdo-linux-{VERSION}\.tar\.gz")
    contents = source_contents(source, sha)
    version = contents["VERSION"].decode().strip()
    require(re.fullmatch(VERSION, version) and source.name == f"8bitdo-linux-{version}.tar.gz",
            "Source version does not match filename")
    package = json.loads(contents["plugins/decky/package.json"])
    plugin_version = package.get("version", "")
    require(re.fullmatch(VERSION, plugin_version), "Invalid plugin version")
    plugin = directory / f"button-buddy-decky-{plugin_version}.zip"
    appimage = directory / f"ButtonBuddy-Setup-{version}-x86_64.AppImage"
    require(plugin.is_file() and appimage.is_file(), "Matching host AppImage or Decky ZIP is missing")
    required = {path.name for path in directory.iterdir()
                if path.name.endswith((".tar.gz", ".deb", ".rpm", ".pkg.tar.zst", ".zip"))}
    checksums(directory / "SHA256SUMS", directory, required)
    for path in (plugin, appimage):
        checksums(directory / (path.name + ".sha256"), directory, {path.name})
    with zipfile.ZipFile(plugin) as zipped:
        names = zipped.namelist()
        expected = {"ButtonBuddy/" + name for name in
                    ("LICENSE", "main.py", "package.json", "plugin.json", "dist/index.js")}
        require(len(names) == len(set(names)) and expected <= set(names)
                and set(names) <= expected | {"ButtonBuddy/bridge.py"}
                and sum(item.file_size for item in zipped.infolist()) <= MAX_FILE
                and all(0 < item.file_size <= MAX_FILE
                        and stat.S_IFMT(item.external_attr >> 16) in (0, stat.S_IFREG)
                        for item in zipped.infolist()),
                "Invalid Decky archive layout")
        for name in ("LICENSE", "main.py", "package.json", "plugin.json"):
            require(zipped.read("ButtonBuddy/" + name) == contents["plugins/decky/" + name],
                    "Plugin does not match the source snapshot: " + name)
        require(zipped.testzip() is None and zipped.read("ButtonBuddy/dist/index.js"),
                "Invalid Decky frontend bundle")
        require(json.loads(zipped.read("ButtonBuddy/plugin.json")).get("flags") == [],
                "Plugin must run without privileged flags")
        host_api = api_version(contents["src/button_buddy/api.py"])
        require(api_version(zipped.read("ButtonBuddy/main.py")) == host_api,
                "Host and plugin API versions differ")
    if native:
        literal_version = re.escape(version)
        for pattern in (rf"8bitdo-linux_{literal_version}-1_all\.deb",
                        rf"8bitdo-linux-{literal_version}-1-any\.pkg\.tar\.zst",
                        rf"8bitdo-linux-{literal_version}-1\.[A-Za-z0-9]+\.noarch\.rpm",
                        rf"8bitdo-linux-{literal_version}-1\.[A-Za-z0-9]+\.src\.rpm",
                        rf"8bitdo-linux-{literal_version}-aur\.tar\.gz"):
            one_file(directory, pattern)
    metadata = {"schema_version": 1, "release_tag": tag, "source_commit": sha,
                "host_version": version, "plugin_version": plugin_version,
                "host_api_version": host_api,
                "release_url": f"https://github.com/{REPOSITORY}/releases/tag/{tag}",
                "assets": {}}
    for key, path in (("source", source), ("appimage", appimage), ("decky", plugin)):
        metadata["assets"][key] = {"name": path.name, "sha256": digest(path),
            "url": f"https://github.com/{REPOSITORY}/releases/download/{tag}/{path.name}"}
    return metadata


def release_assets(github, release, directory):
    items = release.get("assets", [])
    require(items and len(items) <= 30 and len({x["name"] for x in items}) == len(items),
            "Missing or duplicate release assets")
    directory.mkdir(parents=True, exist_ok=True)
    for item in items:
        name = file_name(item["name"])
        require(item.get("state") == "uploaded" and 0 < item.get("size", 0) <= MAX_FILE,
                "Release asset upload is incomplete")
        github.download(f"releases/assets/{item['id']}", directory / name)
        verify_download(directory / name, item)


def verify_remote_assets(release, files):
    assets = release.get("assets", [])
    require(len(assets) == len(files) and {a["name"] for a in assets} == set(files),
            "Release upload is incomplete or contains unexpected files")
    for asset in assets:
        path = files[asset["name"]]
        require(asset.get("state") == "uploaded" and asset.get("size") == path.stat().st_size
                and asset.get("digest") == "sha256:" + digest(path), "Uploaded release digest mismatch")


def nightly_names(metadata):
    names = {item["name"] for item in metadata["assets"].values()}
    names.update(metadata["assets"][key]["name"] + ".sha256" for key in ("appimage", "decky"))
    return names | {"SHA256SUMS", "channel.json"}


def nightly(github, directory, dry_run=False, now=None):
    sha = ref_commit(github, "heads/main")
    check_pointer(github, "nightly", sha)
    existing = [release for release in github.pages("releases")
                if re.fullmatch(NIGHTLY, release.get("tag_name", ""))
                and release["tag_name"].endswith("-" + sha[:12])]
    existing.sort(key=lambda item: item["id"], reverse=True)
    release = next((item for item in existing if not item.get("draft")), None)
    runs = {"packages": successful_run(github, "packages.yml", sha),
            "appimage": successful_run(github, "portable.yml", sha)}
    if release:
        require(release.get("prerelease") is True, "Nightly snapshot must remain a prerelease")
        tag = release["tag_name"]
        require(ref_commit(github, "tags/" + tag) == sha, "Existing nightly tag has moved")
        release_assets(github, release, directory / "published")
        metadata = inspect(directory / "published", sha, tag)
        recorded = json.loads((directory / "published/channel.json").read_text())
        require(all(recorded.get(key) == value for key, value in metadata.items())
                and recorded.get("channel") == "nightly" and recorded.get("build_runs") == runs
                and {item["name"] for item in release["assets"]} == nightly_names(metadata),
                "Published nightly metadata is inconsistent")
        update_pointer(github, "nightly", tag, sha, dry_run)
        return {"result": "verified existing snapshot", "dry_run": dry_run, **recorded}

    release = next(iter(existing), None)
    tag = release["tag_name"] if release else (
        "nightly-" + (now or datetime.now(timezone.utc)).strftime("%Y%m%d-%H%M%S") + "-" + sha[:12])
    require(not release or (release.get("draft") and release.get("prerelease")
            and release.get("target_commitish") == sha), "Conflicting nightly draft")
    combined = directory / "build"
    artifact(github, runs["packages"], "linux-release", combined)
    artifact(github, runs["appimage"], "setup-appimage", combined)
    metadata = inspect(combined, sha, tag)
    metadata.update(channel="nightly", build_runs=runs)
    publish = directory / "publish"
    publish.mkdir()
    for item in metadata["assets"].values():
        path = combined / item["name"]
        shutil.copyfile(path, publish / path.name)
        sidecar = combined / (path.name + ".sha256")
        if sidecar.is_file():
            shutil.copyfile(sidecar, publish / sidecar.name)
    (publish / "SHA256SUMS").write_text("".join(
        f"{item['sha256']}  {item['name']}\n" for item in metadata["assets"].values()), encoding="utf-8")
    (publish / "channel.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    inspect(publish, sha, tag)
    require({path.name for path in publish.iterdir()} == nightly_names(metadata), "Invalid nightly asset set")
    if dry_run:
        return {"result": "verified publication candidate", "dry_run": True, **metadata}
    if not release:
        require(github.api("releases/tags/" + tag, missing=True) is None
                and github.api("git/ref/tags/" + tag, missing=True) is None,
                "Nightly snapshot name already exists")
        notes = (f"Automated nightly snapshot of `{sha}`. Host {metadata['host_version']}, "
                 f"Decky plugin {metadata['plugin_version']}, host API {metadata['host_api_version']}.\n\n"
                 "Experimental: automated checks do not establish physical hardware compatibility. "
                 "Use the matching source/home installer, Setup AppImage and optional Decky ZIP. "
                 "Native packages and AUR recipes are not distributed through the nightly channel. "
                 "A nightly snapshot does not imply new features or additional hardware testing.")
        release = github.api("releases", "POST", {"tag_name": tag, "target_commitish": sha,
            "name": "Nightly " + tag.removeprefix("nightly-"), "body": notes,
            "draft": True, "prerelease": True, "make_latest": "false"})
    files = {path.name: path for path in publish.iterdir()}
    uploaded = {item["name"]: item for item in release.get("assets", [])}
    require(set(uploaded) <= set(files), "Draft has unexpected assets")
    for name, item in uploaded.items():
        verify_remote_assets({"assets": [item]}, {name: files[name]})
    missing = [path for name, path in files.items() if name not in uploaded]
    if missing:
        github.upload(tag, missing)
    verify_remote_assets(github.api(f"releases/{release['id']}"), files)
    github.api(f"releases/{release['id']}", "PATCH",
               {"draft": False, "prerelease": True, "make_latest": "false"})
    published = github.api(f"releases/{release['id']}")
    require(not published.get("draft") and published.get("prerelease") is True,
            "Nightly publication did not complete")
    verify_remote_assets(published, files)
    require(ref_commit(github, "tags/" + tag) == sha, "Published snapshot tag does not match its build")
    update_pointer(github, "nightly", tag, sha, False)
    return {"result": "published", "dry_run": False, **metadata}


def stable(github, directory, tag, dry_run=False):
    require(isinstance(tag, str) and re.fullmatch("v" + VERSION, tag), "Select an existing vX.Y.Z release")
    release = github.api("releases/tags/" + tag)
    require(release.get("tag_name") == tag and release.get("draft") is False
            and release.get("prerelease") is False, "Stable only accepts an already published full release")
    sha = ref_commit(github, "tags/" + tag)
    check_pointer(github, "stable", sha)
    runs = {"packages": successful_run(github, "packages.yml", sha),
            "appimage": successful_run(github, "portable.yml", sha)}
    release_assets(github, release, directory / "published")
    metadata = inspect(directory / "published", sha, tag, native=True)
    require(tag == "v" + metadata["host_version"], "Stable tag and host version differ")
    combined = directory / "build"
    try:
        artifact(github, runs["packages"], "linux-release", combined)
        artifact(github, runs["appimage"], "setup-appimage", combined)
    except ArtifactUnavailable:
        # Retention is not a reason to rebuild or trust self-published checksums.
        # Older unsigned releases still fail closed if their CI bytes are gone.
        for name in payloads(directory / "published"):
            workflow = "portable.yml" if name.endswith(".AppImage") else "packages.yml"
            github.verify_attestation(directory / "published" / name, sha, workflow)
        metadata["build_evidence"] = {"method": "verified-attestations", "build_runs": runs}
    else:
        inspect(combined, sha, tag, native=True)
        for path in combined.iterdir():
            if path.name == "SHA256SUMS" or path.name.endswith(".sha256"):
                continue
            published = directory / "published" / path.name
            require(published.is_file() and digest(published) == digest(path),
                    "Stable release payload differs from its exact-commit CI build: " + path.name)
        metadata["build_evidence"] = {"method": "retained-ci-artifacts", "build_runs": runs}
    metadata["acceptance"] = acceptance(github, tag, sha, directory / "published")
    check_pointer(github, "stable", sha)
    if not dry_run:
        github.api(f"releases/{release['id']}", "PATCH", {"make_latest": "true"})
    update_pointer(github, "stable", tag, sha, dry_run)
    return {"result": "verified stable release" if dry_run else "stable pointer synchronized",
            "dry_run": dry_run, "channel": "stable", **metadata}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("channel", choices=("nightly", "stable", "acceptance"))
    parser.add_argument("--tag", help="Existing published non-prerelease vX.Y.Z for stable")
    parser.add_argument("--dry-run", action="store_true", help="Verify candidates without any GitHub writes")
    args = parser.parse_args(argv)
    try:
        require(args.channel != "nightly" or args.tag is None, "Nightly tags are selected automatically")
        github = GitHub()
        with tempfile.TemporaryDirectory(prefix="button-buddy-channels-") as temporary:
            directory = Path(temporary)
            if args.channel == "acceptance":
                require(isinstance(args.tag, str) and re.fullmatch("v" + VERSION, args.tag),
                        "Select an existing vX.Y.Z candidate")
                release = github.api("releases/tags/" + args.tag)
                require(release.get("draft") is False, "Test an already published candidate")
                sha = ref_commit(github, "tags/" + args.tag)
                release_assets(github, release, directory / "published")
                inspect(directory / "published", sha, args.tag, native=True)
                result = acceptance_draft(args.tag, sha, directory / "published")
            else:
                result = (nightly(github, directory, args.dry_run) if args.channel == "nightly"
                          else stable(github, directory, args.tag, args.dry_run))
        print(json.dumps(result, indent=2))
    except (InvalidChannel, OSError, ValueError, KeyError, SyntaxError, tarfile.TarError,
            zipfile.BadZipFile, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Release channels: {exc}\n")


if __name__ == "__main__":
    main()
