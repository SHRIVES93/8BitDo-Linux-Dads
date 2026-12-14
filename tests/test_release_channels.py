"""Publication tests: no external network, real tokens, installs or releases."""
import copy
import base64
from datetime import datetime, timezone
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import threading
import unittest
from unittest.mock import patch
import zipfile


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("publish_channels", ROOT / "tools/publish_channels.py")
channels = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(channels)
HEAD, OLD, NEW = "a" * 40, "b" * 40, "c" * 40
NOW = datetime(2026, 12, 14, 6, 17, tzinfo=timezone.utc)
TAG = "nightly-20261214-061700-" + HEAD[:12]
SOURCE = "8bitdo-linux-0.30.0.tar.gz"
PLUGIN = "button-buddy-decky-0.1.0.zip"
APPIMAGE = "ButtonBuddy-Setup-0.30.0-x86_64.AppImage"


def checksum(data):
    return hashlib.sha256(data).hexdigest()


def sums(files):
    return "".join(f"{checksum(data)}  {name}\n" for name, data in files.items()).encode()


def zipped(files):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            entry = zipfile.ZipInfo(name)
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)
    return output.getvalue()


def fixtures(source_sha=HEAD, plugin_api=1, build_sha=None):
    plugin = {"LICENSE": b"MIT copyright fixture\n",
              "main.py": f"API_VERSION = {plugin_api}\n".encode(),
              "package.json": b'{"name":"button-buddy-decky","version":"0.1.0"}',
              "plugin.json": b'{"name":"Button Buddy","flags":[],"api_version":1}',
              "dist/index.js": b"export default {};\n"}
    files = {"VERSION": b"0.30.0\n", "src/button_buddy/api.py": b"API_VERSION = 1\n"}
    if build_sha is not None:
        files["BUILD_COMMIT"] = (build_sha + "\n").encode()
    files.update({"plugins/decky/" + name: data for name, data in plugin.items() if name != "dist/index.js"})
    # Ordinary previews and nightlies have no announcement graphics.
    source = io.BytesIO()
    with tarfile.open(fileobj=source, mode="w:gz", format=tarfile.PAX_FORMAT,
                      pax_headers={"comment": source_sha}) as archive:
        base = tarfile.TarInfo("8bitdo-linux-0.30.0")
        base.type = tarfile.DIRTYPE
        archive.addfile(base)
        for name, data in files.items():
            member = tarfile.TarInfo("8bitdo-linux-0.30.0/" + name)
            member.size = len(data)
            archive.addfile(member, io.BytesIO(data))
    linux = {SOURCE: source.getvalue(), PLUGIN: zipped({"ButtonBuddy/" + k: v for k, v in plugin.items()}),
             "8bitdo-linux_0.30.0-1_all.deb": b"Debian fixture",
             "8bitdo-linux-0.30.0-1-any.pkg.tar.zst": b"Arch fixture",
             "8bitdo-linux-0.30.0-1.fc45.noarch.rpm": b"Fedora fixture",
             "8bitdo-linux-0.30.0-1.fc45.src.rpm": b"Source RPM fixture",
             "8bitdo-linux-0.30.0-aur.tar.gz": b"AUR fixture"}
    linux["SHA256SUMS"] = sums(linux)
    linux[PLUGIN + ".sha256"] = sums({PLUGIN: linux[PLUGIN]})
    portable = {APPIMAGE: b"AppImage fixture: must never be executed"}
    portable[APPIMAGE + ".sha256"] = sums(portable)
    return linux, portable


class FakeGitHub:
    """Data-level fake exercising the real publisher, checksums and archives."""

    def __init__(self, source_sha=HEAD, plugin_api=1, build_sha=None):
        self.linux, self.portable = fixtures(source_sha, plugin_api, build_sha)
        self.refs = {"heads/main": {"type": "commit", "sha": HEAD}}
        self.tags, self.releases, self.downloads = {}, {}, {}
        self.mutations, self.uploads = [], []
        self.partial_upload = False
        self.bad_upload_digest = False
        self.on_publish = None
        self.next_id = 200
        self.runs = {
            "packages.yml": {"id": 10, "head_sha": HEAD, "head_branch": "main", "event": "push",
                             "status": "completed", "conclusion": "success"},
            "portable.yml": {"id": 20, "head_sha": HEAD, "head_branch": "main", "event": "push",
                             "status": "completed", "conclusion": "success"},
        }
        self.jobs = {10: ["source", "decky / decky", "package (deb)", "package (rpm)",
                          "package (arch)", "bundle"], 20: ["appimage"]}
        self.reset_artifacts()
        self.acceptance_record = {
            "schema_version": 1, "release_tag": "v0.30.0", "source_commit": HEAD,
            "decision": "accepted", "reviewed_by": "Fixture reviewer",
            "reviewed_at": "2026-12-14T06:00:00Z", "review_url": "https://example.test/review",
            "assets": {name: checksum(data) for name, data in {**self.linux, **self.portable}.items()
                       if name != "SHA256SUMS" and not name.endswith(".sha256")},
            "scopes": [{"environment": "Synthetic test fixture; not a hardware observation",
                        "tested_artifacts": [SOURCE], "report_url": "https://example.test/report",
                        "accepted_features": ["tv_refresh"],
                        "outcomes": {key: ("pass" if key in ("installation", "tv_refresh") else
                                           "fail" if key == "controller_wake" else "untested")
                                     for key in channels.OUTCOMES},
                        "limitations": "Fixture only. Wake failed; all other outcomes remain untested."}],
        }
        self.acceptance_reads = []
        self.attestations, self.attestation_checks = {}, []

    def reset_artifacts(self):
        self.artifacts = {}
        for run, identifier, name, files in ((10, 101, "linux-release", self.linux),
                                             (20, 102, "setup-appimage", self.portable)):
            data = zipped(files)
            self.downloads[f"actions/artifacts/{identifier}/zip"] = data
            self.artifacts[run] = [{"id": identifier, "name": name, "expired": False,
                                    "size_in_bytes": len(data), "digest": "sha256:" + checksum(data)}]

    def add_release(self, tag, files, prerelease=False, draft=False):
        release = {"id": 90, "tag_name": tag, "target_commitish": HEAD,
                   "draft": draft, "prerelease": prerelease, "assets": []}
        self.releases[90] = release
        if not draft:
            self.refs["tags/" + tag] = {"type": "commit", "sha": HEAD}
        for name, data in files.items():
            self.add_asset(release, name, data)
        return release

    def add_asset(self, release, name, data):
        self.next_id += 1
        self.downloads[f"releases/assets/{self.next_id}"] = data
        release["assets"].append({"id": self.next_id, "name": name, "state": "uploaded",
                                  "size": len(data), "digest": "sha256:" + checksum(data)})

    def point(self, channel, sha=OLD, release_tag="older-snapshot"):
        identifier = "e" * 40
        self.tags[identifier] = {"sha": identifier, "object": {"type": "commit", "sha": sha},
                                 "message": json.dumps({"release_tag": release_tag})}
        self.refs["tags/" + channel + "-latest"] = {"type": "tag", "sha": identifier}

    def pages(self, path, field=None):
        if path == "releases":
            return iter(copy.deepcopy(list(self.releases.values())))
        if path.startswith("actions/workflows/"):
            workflow = path.split("/")[2]
            return iter([copy.deepcopy(self.runs[workflow])] if workflow in self.runs else [])
        run = int(path.split("/")[2])
        if "/jobs" in path:
            return iter({"name": name, "status": "completed", "conclusion": "success"}
                        for name in self.jobs[run])
        if path.endswith("/artifacts"):
            return iter(copy.deepcopy(self.artifacts[run]))
        raise AssertionError(path)

    def api(self, path, method="GET", body=None, missing=False):
        if method != "GET":
            self.mutations.append((method, path, copy.deepcopy(body)))
        if method == "GET" and path.startswith("contents/docs/acceptance/"):
            self.acceptance_reads.append(path)
            if self.acceptance_record is None:
                return None
            raw = (self.acceptance_record if isinstance(self.acceptance_record, bytes)
                   else json.dumps(self.acceptance_record).encode())
            return {"type": "file", "encoding": "base64", "size": len(raw),
                    "content": base64.b64encode(raw).decode()}
        if method == "GET" and path.startswith("git/ref/"):
            value = self.refs.get(path.removeprefix("git/ref/"))
            if value:
                return {"object": copy.deepcopy(value)}
            if missing:
                return None
            raise channels.InvalidChannel("Missing fake reference")
        if path.startswith("git/tags/"):
            return copy.deepcopy(self.tags[path.split("/")[-1]])
        if path.startswith("compare/"):
            left, right = path.removeprefix("compare/").split("...")
            order = {OLD: 0, HEAD: 1, NEW: 2}
            return {"status": "ahead" if order[right] > order[left] else "behind"}
        if method == "GET" and path.startswith("releases/tags/"):
            tag = path.removeprefix("releases/tags/")
            result = next((release for release in self.releases.values() if release["tag_name"] == tag), None)
            if result:
                return copy.deepcopy(result)
            if missing:
                return None
            raise channels.InvalidChannel("Missing fake release")
        if path.startswith("releases/") and path.split("/")[1].isdigit():
            release = self.releases[int(path.split("/")[1])]
            if method == "PATCH":
                release.update(body)
                if body.get("draft") is False:
                    self.refs["tags/" + release["tag_name"]] = {"type": "commit", "sha": HEAD}
                    if self.on_publish:
                        self.on_publish()
            return copy.deepcopy(release)
        if path == "releases" and method == "POST":
            release = {"id": 90, "assets": [], **body}
            self.releases[90] = release
            return copy.deepcopy(release)
        if path == "git/tags" and method == "POST":
            identifier = f"{len(self.tags) + 1:040x}"
            result = {"sha": identifier, "object": {"type": body["type"], "sha": body["object"]},
                      "message": body["message"]}
            self.tags[identifier] = result
            return copy.deepcopy(result)
        if path == "git/refs" and method == "POST":
            self.refs[body["ref"].removeprefix("refs/")] = {"type": "tag", "sha": body["sha"]}
            return {}
        if path.startswith("git/refs/") and method == "PATCH":
            self.refs[path.removeprefix("git/refs/")] = {"type": "tag", "sha": body["sha"]}
            return {}
        raise AssertionError((method, path, body))

    def download(self, path, destination):
        Path(destination).write_bytes(self.downloads[path])

    def upload(self, tag, paths):
        self.uploads.append((tag, [path.name for path in paths]))
        release = next(item for item in self.releases.values() if item["tag_name"] == tag)
        for path in (paths[:-1] if self.partial_upload else paths):
            self.add_asset(release, path.name, path.read_bytes())
        if self.bad_upload_digest:
            release["assets"][0]["digest"] = "sha256:" + "0" * 64

    def attest_fixture(self):
        for name, data in {**self.linux, **self.portable}.items():
            workflow = "portable.yml" if name.endswith(".AppImage") else "packages.yml"
            self.attestations[name] = (checksum(data), HEAD, workflow)

    def verify_attestation(self, path, sha, workflow):
        self.attestation_checks.append((path.name, sha, workflow))
        channels.require(self.attestations.get(path.name) == (channels.digest(path), sha, workflow),
                         "Missing or invalid exact-build attestation: " + path.name)


class PublicationTests(unittest.TestCase):
    def execute(self, github, channel="nightly", **kwargs):
        with tempfile.TemporaryDirectory() as temporary:
            if channel == "nightly":
                return channels.nightly(github, Path(temporary), now=NOW, **kwargs)
            return channels.stable(github, Path(temporary), "v0.30.0", **kwargs)

    def test_nightly_publishes_verified_snapshot_then_moves_annotated_alias(self):
        github = FakeGitHub()
        github.point("nightly")
        result = self.execute(github)
        self.assertEqual(result["source_commit"], HEAD)
        self.assertEqual(result["build_runs"], {"packages": 10, "appimage": 20})
        release = github.releases[90]
        self.assertFalse(release["draft"])
        self.assertTrue(release["prerelease"])
        self.assertEqual(release["make_latest"], "false")
        self.assertEqual({item["name"] for item in release["assets"]},
                         {SOURCE, PLUGIN, APPIMAGE, PLUGIN + ".sha256", APPIMAGE + ".sha256",
                          "SHA256SUMS", "channel.json"})
        self.assertIn("Automated nightly snapshot", release["body"])
        self.assertIn("do not establish physical hardware compatibility", release["body"])
        self.assertNotIn("assets/releases/", release["body"])
        self.assertEqual(channels.ref_commit(github, "tags/nightly-latest"), HEAD)
        self.assertEqual(github.mutations[-1][1], "git/refs/tags/nightly-latest")
        self.assertLess(next(i for i, item in enumerate(github.mutations)
                             if item[1] == "releases/90" and item[0] == "PATCH"), len(github.mutations) - 1)
        self.assertTrue(all(not path.startswith("git/refs/tags/nightly-2026")
                            for _, path, _ in github.mutations))

    def test_dry_run_performs_no_github_writes(self):
        github = FakeGitHub()
        result = self.execute(github, dry_run=True)
        self.assertTrue(result["dry_run"])
        self.assertEqual(github.mutations, [])
        self.assertEqual(github.uploads, [])
        self.assertNotIn("tags/nightly-latest", github.refs)

    def test_complete_snapshot_is_idempotent_without_replacing_assets(self):
        github = FakeGitHub()
        self.execute(github)
        previous = copy.deepcopy(github.mutations)
        uploads = copy.deepcopy(github.uploads)
        result = self.execute(github)
        self.assertEqual(result["result"], "verified existing snapshot")
        self.assertEqual(github.mutations, previous)
        self.assertEqual(github.uploads, uploads)

    def test_missing_appimage_build_blocks_publication(self):
        github = FakeGitHub()
        del github.runs["portable.yml"]
        with self.assertRaisesRegex(channels.InvalidChannel, "portable.yml"):
            self.execute(github)
        self.assertEqual(github.mutations, [])

    def test_run_sha_and_required_jobs_must_match(self):
        for defect in ("sha", "job", "failure"):
            with self.subTest(defect=defect):
                github = FakeGitHub()
                if defect == "sha":
                    github.runs["packages.yml"]["head_sha"] = OLD
                elif defect == "job":
                    github.jobs[10].remove("decky / decky")
                else:
                    github.runs["packages.yml"]["conclusion"] = "failure"
                with self.assertRaises(channels.InvalidChannel):
                    self.execute(github)
                self.assertEqual(github.mutations, [])

    def test_outer_and_inner_checksum_failures_block_publication(self):
        for outer in (True, False):
            with self.subTest(outer=outer):
                github = FakeGitHub()
                if outer:
                    github.artifacts[10][0]["digest"] = "sha256:" + "0" * 64
                else:
                    github.linux[PLUGIN + ".sha256"] = ("0" * 64 + "  " + PLUGIN + "\n").encode()
                    github.reset_artifacts()
                with self.assertRaisesRegex(channels.InvalidChannel, "[Dd]igest|checksum"):
                    self.execute(github)
                self.assertEqual(github.mutations, [])

    def test_source_commit_and_host_plugin_api_must_match(self):
        for github in (FakeGitHub(source_sha=OLD), FakeGitHub(plugin_api=2)):
            with self.assertRaisesRegex(channels.InvalidChannel, "commit|API"):
                self.execute(github)
            self.assertEqual(github.mutations, [])

    def test_safe_extraction_rejects_paths_and_symlinks(self):
        for name, mode in (("../escape", 0o100644), ("folder/file", 0o100644),
                           ("safe-name", 0o120777)):
            with self.subTest(name=name, mode=mode), tempfile.TemporaryDirectory() as temporary:
                archive = Path(temporary) / "artifact.zip"
                with zipfile.ZipFile(archive, "w") as zipped_file:
                    entry = zipfile.ZipInfo(name)
                    entry.external_attr = mode << 16
                    zipped_file.writestr(entry, b"outside")
                with self.assertRaises(channels.InvalidChannel):
                    channels.flat_extract(archive, Path(temporary) / "extracted")
                self.assertFalse((Path(temporary) / "escape").exists())

    def test_partial_or_bad_upload_never_publishes_or_moves_pointer(self):
        for defect in ("partial_upload", "bad_upload_digest"):
            with self.subTest(defect=defect):
                github = FakeGitHub()
                github.point("nightly")
                setattr(github, defect, True)
                with self.assertRaisesRegex(channels.InvalidChannel, "upload|digest"):
                    self.execute(github)
                self.assertTrue(github.releases[90]["draft"])
                self.assertEqual(channels.ref_commit(github, "tags/nightly-latest"), OLD)
                self.assertFalse(any(path.startswith("git/refs") for _, path, _ in github.mutations))

    def test_stale_pointer_is_rejected_before_writes(self):
        github = FakeGitHub()
        github.point("nightly", NEW)
        with self.assertRaisesRegex(channels.InvalidChannel, "backward"):
            self.execute(github)
        self.assertEqual(github.mutations, [])

    def test_pointer_is_rechecked_after_snapshot_publication(self):
        github = FakeGitHub()
        github.point("nightly")
        def advance():
            github.refs["heads/main"] = {"type": "commit", "sha": NEW}
            github.point("nightly", NEW)
        github.on_publish = advance
        with self.assertRaisesRegex(channels.InvalidChannel, "backward"):
            self.execute(github)
        self.assertFalse(github.releases[90]["draft"])
        self.assertEqual(channels.ref_commit(github, "tags/nightly-latest"), NEW)

    def test_stable_never_recategorizes_a_preview(self):
        github = FakeGitHub()
        github.add_release("v0.30.0", {**github.linux, **github.portable}, prerelease=True)
        with self.assertRaisesRegex(channels.InvalidChannel, "already published full release"):
            self.execute(github, "stable")
        self.assertEqual(github.mutations, [])

    def test_stable_only_moves_its_alias_after_full_payload_verification(self):
        github = FakeGitHub()
        github.add_release("v0.30.0", {**github.linux, **github.portable})
        github.point("stable", OLD, "v0.29.0")
        canonical = copy.deepcopy(github.refs["tags/v0.30.0"])
        release_before = copy.deepcopy(github.releases[90])
        result = self.execute(github, "stable")
        self.assertEqual(result["host_version"], "0.30.0")
        self.assertEqual(github.refs["tags/v0.30.0"], canonical)
        self.assertEqual(github.releases[90], {**release_before, "make_latest": "true"})
        self.assertEqual([path for _, path, _ in github.mutations],
                         ["releases/90", "git/tags", "git/refs/tags/stable-latest"])
        self.assertEqual(github.mutations[0], ("PATCH", "releases/90", {"make_latest": "true"}))

    def test_stable_same_version_wrong_commit_appimage_is_rejected(self):
        github = FakeGitHub()
        files = {**github.linux, **github.portable}
        files[APPIMAGE] = b"Different AppImage built from another commit with the same version"
        files[APPIMAGE + ".sha256"] = sums({APPIMAGE: files[APPIMAGE]})
        github.add_release("v0.30.0", files)
        with self.assertRaisesRegex(channels.InvalidChannel, "exact-commit CI build"):
            self.execute(github, "stable")
        self.assertEqual(github.mutations, [])

    def test_stable_expired_ci_evidence_prevents_alias_or_latest_changes(self):
        github = FakeGitHub()
        github.add_release("v0.30.0", {**github.linux, **github.portable})
        github.artifacts[20][0]["expired"] = True
        with self.assertRaisesRegex(channels.InvalidChannel, "attestation"):
            self.execute(github, "stable")
        self.assertEqual(github.mutations, [])

    def test_expired_ci_can_use_every_exact_build_attestation(self):
        github = FakeGitHub()
        github.add_release("v0.30.0", {**github.linux, **github.portable})
        github.artifacts[10][0]["expired"] = True
        github.artifacts[20] = []
        github.attest_fixture()
        result = self.execute(github, "stable", dry_run=True)
        self.assertEqual(result["build_evidence"]["method"], "verified-attestations")
        expected = set(github.acceptance_record["assets"])
        self.assertEqual({name for name, _, _ in github.attestation_checks}, expected)
        self.assertIn((APPIMAGE, HEAD, "portable.yml"), github.attestation_checks)
        self.assertIn((SOURCE, HEAD, "packages.yml"), github.attestation_checks)
        self.assertEqual(github.mutations, [])

    def test_untrusted_attestation_never_replaces_expired_ci(self):
        for defect in ("missing", "wrong_commit", "wrong_workflow", "wrong_bytes"):
            with self.subTest(defect=defect):
                github = FakeGitHub()
                github.add_release("v0.30.0", {**github.linux, **github.portable})
                github.artifacts[20][0]["expired"] = True
                github.attest_fixture()
                digest, sha, workflow = github.attestations[APPIMAGE]
                if defect == "missing":
                    del github.attestations[APPIMAGE]
                else:
                    github.attestations[APPIMAGE] = (
                        "0" * 64 if defect == "wrong_bytes" else digest,
                        OLD if defect == "wrong_commit" else sha,
                        "unreviewed.yml" if defect == "wrong_workflow" else workflow)
                with self.assertRaisesRegex(channels.InvalidChannel, "attestation"):
                    self.execute(github, "stable")
                self.assertEqual(github.mutations, [])

    def test_ci_integrity_failure_never_falls_back_to_attestations(self):
        github = FakeGitHub()
        github.add_release("v0.30.0", {**github.linux, **github.portable})
        github.attest_fixture()
        github.artifacts[10][0]["digest"] = "sha256:" + "0" * 64
        with self.assertRaisesRegex(channels.InvalidChannel, "digest mismatch"):
            self.execute(github, "stable")
        self.assertEqual(github.attestation_checks, [])
        self.assertEqual(github.mutations, [])

    def test_missing_digest_is_a_clear_validation_error(self):
        github = FakeGitHub()
        github.artifacts[10][0]["digest"] = None
        with self.assertRaisesRegex(channels.InvalidChannel, "digest mismatch"):
            self.execute(github)
        self.assertEqual(github.mutations, [])

    def test_stable_missing_native_asset_and_corrupted_asset_fail_closed(self):
        for defect in ("missing", "corrupt"):
            with self.subTest(defect=defect):
                github = FakeGitHub()
                files = {**github.linux, **github.portable}
                if defect == "missing":
                    del files["8bitdo-linux_0.30.0-1_all.deb"]
                release = github.add_release("v0.30.0", files)
                if defect == "corrupt":
                    asset = release["assets"][0]
                    github.downloads[f"releases/assets/{asset['id']}"] += b"corruption"
                with self.assertRaises(channels.InvalidChannel):
                    self.execute(github, "stable")
                self.assertEqual(github.mutations, [])

    def test_stable_dry_run_keeps_alias_absent(self):
        github = FakeGitHub()
        github.add_release("v0.30.0", {**github.linux, **github.portable})
        result = self.execute(github, "stable", dry_run=True)
        self.assertTrue(result["dry_run"])
        self.assertEqual(github.mutations, [])

    def test_stable_requires_reviewed_record_for_exact_candidate(self):
        for defect in ("missing", "pending", "wrong_commit", "wrong_digest", "no_review", "no_scopes",
                       "failed_feature", "untested_feature", "missing_outcome", "duplicate_key"):
            with self.subTest(defect=defect):
                github = FakeGitHub()
                github.add_release("v0.30.0", {**github.linux, **github.portable})
                record = github.acceptance_record
                if defect == "missing":
                    github.acceptance_record = None
                elif defect == "pending":
                    record["decision"] = "pending"
                elif defect == "wrong_commit":
                    record["source_commit"] = OLD
                elif defect == "wrong_digest":
                    record["assets"][SOURCE] = "0" * 64
                elif defect == "no_review":
                    record["reviewed_by"] = None
                elif defect == "no_scopes":
                    record["scopes"] = []
                elif defect == "failed_feature":
                    record["scopes"][0]["accepted_features"].append("controller_wake")
                elif defect == "untested_feature":
                    record["scopes"][0]["accepted_features"].append("decky")
                elif defect == "missing_outcome":
                    del record["scopes"][0]["outcomes"]["audio"]
                else:
                    github.acceptance_record = b'{"decision":"pending","decision":"accepted"}'
                with self.assertRaises(channels.InvalidChannel):
                    self.execute(github, "stable")
                self.assertEqual(github.mutations, [])

    def test_acceptance_can_be_later_than_candidate_and_preserves_limits(self):
        github = FakeGitHub()
        github.add_release("v0.30.0", {**github.linux, **github.portable})
        github.refs["heads/main"]["sha"] = NEW
        result = self.execute(github, "stable", dry_run=True)
        self.assertEqual(github.acceptance_reads, [f"contents/docs/acceptance/v0.30.0.json?ref={NEW}"])
        self.assertEqual(result["acceptance"]["record_commit"], NEW)
        scope = result["acceptance"]["scopes"][0]
        self.assertEqual(scope["outcomes"]["controller_wake"], "fail")
        self.assertEqual(scope["outcomes"]["decky"], "untested")
        self.assertEqual(scope["accepted_features"], ["tv_refresh"])

    def test_acceptance_draft_does_not_invent_human_results(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            (directory / SOURCE).write_bytes(b"fixture")
            draft = channels.acceptance_draft("v0.30.0", HEAD, directory)
        self.assertEqual(draft["decision"], "pending")
        self.assertIsNone(draft["reviewed_by"])
        self.assertIsNone(draft["reviewed_at"])
        self.assertIsNone(draft["review_url"])
        self.assertEqual(draft["scopes"], [])
        self.assertEqual(draft["assets"], {SOURCE: checksum(b"fixture")})

    def test_installed_build_identity_must_match_archived_commit_when_present(self):
        self.execute(FakeGitHub(build_sha=HEAD), dry_run=True)
        github = FakeGitHub(build_sha=OLD)
        with self.assertRaisesRegex(channels.InvalidChannel, "Installed build identity"):
            self.execute(github)
        self.assertEqual(github.mutations, [])

    def test_write_transport_requires_canonical_repository_environment(self):
        with patch.dict(os.environ, {"GITHUB_REPOSITORY": "someone/else"}):
            with self.assertRaisesRegex(channels.InvalidChannel, "GITHUB_REPOSITORY"):
                channels.GitHub()


class AttestationCommandTests(unittest.TestCase):
    def test_cli_enforces_signed_identity_and_source_not_only_repo(self):
        with patch.dict(os.environ, {"GITHUB_REPOSITORY": channels.REPOSITORY}):
            github = channels.GitHub()
        with patch.object(channels.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)) as run:
            github.verify_attestation(Path("candidate.AppImage"), HEAD, "portable.yml")
        argv = run.call_args.args[0]
        for flag, value in (("--repo", channels.REPOSITORY),
                            ("--signer-workflow", channels.REPOSITORY + "/.github/workflows/portable.yml"),
                            ("--source-digest", HEAD), ("--signer-digest", HEAD),
                            ("--source-ref", "refs/heads/main"),
                            ("--predicate-type", "https://slsa.dev/provenance/v1")):
            self.assertEqual(argv[argv.index(flag) + 1], value)
        self.assertIn("--deny-self-hosted-runners", argv)
        self.assertEqual(run.call_args.kwargs["timeout"], 90)

    def test_cli_failure_is_not_optional(self):
        with patch.dict(os.environ, {"GITHUB_REPOSITORY": channels.REPOSITORY}):
            github = channels.GitHub()
        failure = subprocess.CompletedProcess([], 1, stderr="unknown command attestation")
        with patch.object(channels.subprocess, "run", return_value=failure):
            with self.assertRaisesRegex(channels.InvalidChannel, "Missing or invalid exact-build attestation"):
                github.verify_attestation(Path("candidate.AppImage"), HEAD, "portable.yml")


@unittest.skipUnless(shutil.which("gh"), "GitHub CLI is needed for local HTTP transport tests")
class DownloadTransportTests(unittest.TestCase):
    """Exercise the actual gh subprocess against a credential-free local API."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.environment = patch.dict(os.environ, {
            "GITHUB_REPOSITORY": channels.REPOSITORY,
            "GH_TOKEN": "local-fixture-token", "GITHUB_TOKEN": "other-fixture-token",
            "GH_HOST": "github.com", "GH_CONFIG_DIR": temporary.name,
            "GH_DEBUG": "", "GH_PROMPT_DISABLED": "1", "NO_PROXY": "127.0.0.1,localhost",
        })
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.payload = zipped({"binary.dat": b"\x00\xff\xfe\r\nfixture bytes"})
        payload, seen = self.payload, []
        self.requests = seen

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def do_GET(self):
                seen.append((self.path, self.headers.get("Accept")))
                if self.path == "/storage/archive.zip?sig=local-signed-fixture":
                    status, body, content_type, redirect = 200, payload, "application/zip", None
                elif self.path.endswith("/actions/artifacts/999/zip"):
                    status, content_type, redirect = 403, "application/json", None
                    body = json.dumps({"message": (
                        "Denied local-fixture-token other-fixture-token ghp_exampleCredential "
                        "https://storage.invalid/archive.zip?sig=private-signature " + "details " * 100)
                    }).encode()
                else:
                    expected = ("application/vnd.github+json" if "/actions/artifacts/" in self.path
                                else "application/octet-stream")
                    status = 302 if self.headers.get("Accept") == expected else 415
                    body = json.dumps({"message": "Unsupported Accept header"}).encode() if status == 415 else b""
                    content_type = "application/json"
                    redirect = "/storage/archive.zip?sig=local-signed-fixture" if status == 302 else None
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                if redirect:
                    self.send_header("Location", redirect)
                self.end_headers()
                self.wfile.write(body)

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(lambda: thread.join(timeout=2))
        self.addCleanup(server.shutdown)
        self.github = channels.GitHub()
        self.github.prefix = f"http://127.0.0.1:{server.server_port}/repos/{channels.REPOSITORY}/"

    def test_actions_download_negotiates_json_then_follows_binary_redirect(self):
        destination = self.directory / "artifact.zip"
        self.github.download("actions/artifacts/101/zip", destination)
        self.assertEqual(destination.read_bytes(), self.payload)
        self.assertEqual(self.requests[0][1], "application/vnd.github+json")
        self.assertEqual(len(self.requests), 2)
        channels.verify_download(destination, {"size_in_bytes": len(self.payload),
                                               "digest": "sha256:" + checksum(self.payload)})

    def test_release_asset_download_preserves_octet_stream_negotiation(self):
        destination = self.directory / "release.zip"
        self.github.download("releases/assets/201", destination)
        self.assertEqual(destination.read_bytes(), self.payload)
        self.assertEqual(self.requests[0][1], "application/octet-stream")
        self.assertEqual(len(self.requests), 2)

    def test_http_failure_is_bounded_and_redacts_credentials_and_signed_url(self):
        with self.assertRaisesRegex(channels.InvalidChannel, "HTTP 403") as raised:
            self.github.download("actions/artifacts/999/zip", self.directory / "failed.zip")
        message = str(raised.exception)
        self.assertLessEqual(len(message), 560)
        for secret in ("local-fixture-token", "other-fixture-token", "ghp_exampleCredential",
                       "storage.invalid", "private-signature", "https://"):
            self.assertNotIn(secret, message)


if __name__ == "__main__":
    unittest.main()
