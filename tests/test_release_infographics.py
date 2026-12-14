"""Optional release manifests must reference valid committed announcement assets."""
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib


CHECKER = Path(__file__).resolve().parents[1] / "tools/release_infographics.py"
MASTER = "assets/releases/templates/release-feature-v1.png"
COPY_TEMPLATE = CHECKER.parents[1] / "assets/releases/templates/copy.template.md"


def png(color=20, width=256, height=320):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))
    pixels = (b"\0" + bytes((color, 100, 150)) * width) * height
    return (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b""))


class ReleaseInfographicTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="button-buddy-infographics-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Release test")
        self.git("config", "user.email", "release-test@example.invalid")
        self.write("VERSION", "0.29.0\n")
        self.write(MASTER, png())
        self.base = self.commit("Existing release before the announcement policy")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root,
                                       stderr=subprocess.PIPE, text=True).strip()

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")

    def commit(self, message):
        self.git("add", "--all")
        self.git("commit", "-qm", message, "--allow-empty")
        return self.git("rev-parse", "HEAD")

    def run_check(self, expected=None, revision_range=None):
        result = subprocess.run([sys.executable, str(CHECKER), "check",
                                 revision_range or self.base + "..HEAD"],
                                cwd=self.root, text=True, capture_output=True)
        if expected is None:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn(expected, result.stderr)
        return result

    def release(self, version="0.30.0", features=("offline-help",)):
        directory = f"assets/releases/v{version}/"
        cards = [{"kind": "release", "image": "release.png", "copy": "release.md",
                  "alt": "Penguin presents the improvements available in this preview."}]
        cards.extend({"kind": "feature", "feature": feature, "image": feature + ".png",
                      "copy": feature + ".md",
                      "alt": "Penguin demonstrates the new feature with clear player actions."}
                     for feature in features)
        manifest = {"schema_version": 1, "template": "button-buddy-release-v1",
                    "version": version, "new_features": list(features), "cards": cards}
        for index, card in enumerate(cards):
            self.write(directory + card["image"], png(40 + index))
            self.write(directory + card["copy"],
                       "# Help from the couch\n\nAvailable in preview. Open Button Buddy and "
                       "press F1 to find help for the current screen.\n")
        self.save_manifest(version, manifest)
        return manifest

    def save_manifest(self, version, manifest):
        self.write(f"assets/releases/v{version}/manifest.json", json.dumps(manifest))

    def test_policy_introduction_does_not_require_historical_backfill(self):
        self.write("README.md", "Contributor documentation only.\n")
        self.commit("Document the policy without a software release")
        self.assertIn("0 manifests", self.run_check().stdout)

    def test_new_version_without_artwork_passes(self):
        self.write("VERSION", "0.30.0\n")
        self.commit("Introduce a new release")
        self.assertIn("0 manifests", self.run_check().stdout)

    def test_version_whitespace_change_does_not_require_backfill(self):
        self.write("VERSION", "0.29.0\n\n")
        self.commit("Change whitespace without introducing a version")
        self.assertIn("0 manifests", self.run_check().stdout)

    def test_complete_feature_release_passes(self):
        self.release()
        self.write("VERSION", "0.30.0\n")
        self.commit("Ship help with its release and feature cards")
        self.assertIn("1 manifests", self.run_check().stdout)

    def test_fix_only_release_without_artwork_passes(self):
        self.write("VERSION", "0.29.1\n")
        self.commit("Publish a fix without a release overview")
        self.assertIn("0 manifests", self.run_check().stdout)

    def test_intermediate_versions_do_not_require_artwork(self):
        self.write("VERSION", "0.30.0\n")
        self.commit("First release in the proposal")
        self.release("0.31.0", ())
        self.write("VERSION", "0.31.0\n")
        self.commit("Second release in the proposal")
        self.assertIn("1 manifests", self.run_check().stdout)

    def test_version_introduced_only_by_merge_resolution_without_artwork_passes(self):
        trunk = self.git("branch", "--show-current")
        self.git("checkout", "-qb", "topic")
        self.write("topic.md", "Feature branch documentation.\n")
        self.commit("Work on the topic")
        self.git("checkout", "-q", trunk)
        self.write("main.md", "Concurrent main documentation.\n")
        main = self.commit("Advance main independently")
        self.git("checkout", "-q", "topic")
        self.git("merge", "--no-ff", "--no-commit", main)
        self.write("VERSION", "0.30.0\n")
        tip = self.commit("Introduce the version while completing the merge")
        self.assertEqual(len(self.git("show", "-s", "--format=%P", tip).split()), 2)
        self.assertIn("0 manifests", self.run_check(revision_range=main + ".." + tip).stdout)

    def test_stale_docs_branch_does_not_backfill_main_newer_version(self):
        trunk = self.git("branch", "--show-current")
        self.git("checkout", "-qb", "topic")
        self.write("topic.md", "Documentation based on the older release.\n")
        tip = self.commit("Write documentation without a release")
        self.git("checkout", "-q", trunk)
        self.write("VERSION", "0.30.0\n")
        main = self.commit("Main publishes a version outside this proposal")
        result = self.run_check(revision_range=main + ".." + tip)
        self.assertIn("0 manifests", result.stdout)

    def test_merging_main_existing_release_does_not_require_backfill(self):
        trunk = self.git("branch", "--show-current")
        self.git("checkout", "-qb", "topic")
        self.write("topic.md", "Documentation on a topic branch.\n")
        self.commit("Write documentation without a release")
        self.git("checkout", "-q", trunk)
        self.write("VERSION", "0.30.0\n")
        main = self.commit("Main publishes a historical release outside this proposal")
        self.git("checkout", "-q", "topic")
        self.git("merge", "--no-ff", "-m", "Import the existing main release", main)
        result = self.run_check(revision_range=main + "..HEAD")
        self.assertIn("0 manifests", result.stdout)

    def test_existing_manifests_are_validated_without_a_version_change(self):
        manifest = self.release()
        manifest["template"] = "unrelated-template"
        self.save_manifest("0.30.0", manifest)
        self.commit("Add a manifest without changing the software version")
        self.run_check("template must be 'button-buddy-release-v1'")

    def test_consolidated_overview_covers_multiple_features(self):
        manifest = self.release(features=("offline-help", "guided-wake"))
        manifest["cards"] = manifest["cards"][:1]
        self.save_manifest("0.30.0", manifest)
        self.commit("Use one overview for several validated features")
        self.run_check()

    def test_duplicate_feature_cards_with_distinct_paths_fail(self):
        manifest = self.release()
        card = dict(manifest["cards"][1], image="duplicate.png", copy="duplicate.md")
        self.write("assets/releases/v0.30.0/duplicate.png", png(120))
        self.write("assets/releases/v0.30.0/duplicate.md",
                   "This second card illustrates the same feature and action again.")
        manifest["cards"].append(card)
        self.save_manifest("0.30.0", manifest)
        self.commit("Duplicate a declared feature using distinct files")
        self.run_check("at most one feature card")

    def test_undeclared_feature_card_fails(self):
        manifest = self.release()
        manifest["cards"][1]["feature"] = "other-feature"
        self.save_manifest("0.30.0", manifest)
        self.commit("Name an undeclared feature")
        self.run_check("slug declared in new_features")

    def test_missing_release_overview_fails(self):
        manifest = self.release()
        manifest["cards"].pop(0)
        self.save_manifest("0.30.0", manifest)
        self.commit("Omit the overview")
        self.run_check("exactly one release overview")

    def test_duplicate_feature_and_reused_paths_fail(self):
        manifest = self.release()
        manifest["cards"].append(dict(manifest["cards"][1]))
        self.save_manifest("0.30.0", manifest)
        self.commit("Reuse one card for two entries")
        self.run_check("unique image and copy paths")

    def test_paths_cannot_escape_the_version_directory(self):
        for unsafe in ("../release.png", "/release.png", "https://example.invalid/a.png",
                       "nested/../../release.png", "nested\\release.png", "./release.png"):
            with self.subTest(path=unsafe):
                manifest = self.release()
                manifest["cards"][0]["image"] = unsafe
                self.save_manifest("0.30.0", manifest)
                self.commit("Reject an unsafe path")
                self.run_check("paths inside assets/releases/v0.30.0/")

    def test_symlink_is_not_a_release_image(self):
        self.release()
        target = self.root / "assets/releases/v0.30.0/release.png"
        target.unlink()
        target.symlink_to("../templates/release-feature-v1.png")
        self.commit("Use a symlink instead of an exported card")
        self.run_check("ordinary file")

    def test_committed_manifest_cannot_reference_untracked_assets(self):
        self.release()
        self.git("add", "assets/releases/v0.30.0/manifest.json")
        self.git("commit", "-qm", "Commit the manifest without its referenced assets")
        self.run_check("release.png: add and commit")

    def test_untracked_replacement_cannot_repair_committed_placeholder(self):
        self.release()
        self.write("assets/releases/v0.30.0/release.png", png())
        self.commit("Commit the blank master as an announcement")
        self.write("assets/releases/v0.30.0/release.png", png(120))
        self.run_check("unchanged blank master")

    def test_missing_image_fails(self):
        self.release()
        (self.root / "assets/releases/v0.30.0/release.png").unlink()
        self.commit("Forget the image")
        self.run_check("release.png: add and commit")

    def test_missing_master_fails(self):
        (self.root / MASTER).unlink()
        self.commit("Remove the design reference")
        self.run_check("release-feature-v1.png: add and commit")

    def test_png_signature_and_minimum_dimensions_are_checked(self):
        for data, error in ((b"not an image", "PNG signature"),
                            (png(45, 1, 1), "at least 256 pixels"),
                            (png(45)[:-10], "truncated")):
            with self.subTest(error=error):
                self.release()
                self.write("assets/releases/v0.30.0/release.png", data)
                self.commit("Commit an invalid export")
                self.run_check(error)

    def test_caption_placeholders_and_short_alt_text_fail(self):
        manifest = self.release()
        manifest["cards"][0]["alt"] = "image"
        self.save_manifest("0.30.0", manifest)
        self.commit("Leave unhelpful alt text")
        self.run_check("meaningful text")
        self.release()
        self.write("assets/releases/v0.30.0/release.md",
                   "# [FEATURE NAME]\n\nThis example needs a useful caption for the actual feature.")
        self.commit("Leave the headline placeholder")
        self.run_check("replace template placeholders")

    def test_markdown_links_and_keyboard_labels_are_allowed(self):
        self.release()
        self.write("assets/releases/v0.30.0/release.md",
                   "# Help from the couch\n\nPress [F1] to open the current guide. "
                   "[Release link](https://github.com/SHRIVES93/button-buddy-95/releases/tag/v0.30.0) "
                   "and [Version](https://example.invalid/guide) provide more details. "
                   "[Describe the next step](https://example.invalid/steps) and "
                   "[Exact release tag](https://example.invalid/tag) remain normal links.\n")
        self.commit("Use normal Markdown links and keyboard notation")
        self.run_check()

    def test_supplied_manifest_alt_placeholders_are_rejected(self):
        placeholders = (
            "[Describe the release overview and useful visual information.]",
            "[Describe this feature, its illustrated action and result.]",
        )
        for index, placeholder in enumerate(placeholders):
            with self.subTest(placeholder=placeholder):
                manifest = self.release()
                manifest["cards"][index]["alt"] = placeholder
                self.save_manifest("0.30.0", manifest)
                self.commit("Leave the supplied manifest alt placeholder")
                self.run_check("replace template placeholders")

    def test_copy_template_with_only_title_and_version_filled_is_rejected(self):
        self.release()
        caption = COPY_TEMPLATE.read_text(encoding="utf-8")
        caption = caption.replace("[Feature or release name]", "Help from the couch")
        caption = caption.replace("vX.Y.Z", "v0.30.0")
        self.write("assets/releases/v0.30.0/release.md", caption)
        self.commit("Fill only the heading and version in the supplied copy template")
        self.run_check("replace template placeholders")

    def test_each_supplied_copy_placeholder_is_rejected_independently(self):
        caption = COPY_TEMPLATE.read_text(encoding="utf-8")
        placeholders = set(re.findall(r"\[[^\]\n]+\](?!\()", caption))
        self.assertTrue(placeholders)
        for placeholder in sorted(placeholders):
            with self.subTest(placeholder=placeholder):
                self.release()
                self.write("assets/releases/v0.30.0/release.md",
                           "This release adds useful help for the current setup screen. " + placeholder)
                self.commit("Leave one supplied copy field unfinished")
                self.run_check("replace template placeholders")

    def test_unfilled_version_and_link_tokens_are_rejected(self):
        for token in ("X.Y.Z", "vX.Y.Z", "RELEASE_URL", "GUIDE_URL", "TODO"):
            with self.subTest(token=token):
                self.release()
                self.write("assets/releases/v0.30.0/release.md",
                           "This release adds useful help for the current setup screen. " + token)
                self.commit("Leave a template token in the caption")
                self.run_check("replace template placeholders")

    def test_manifest_identity_and_feature_slugs_are_checked(self):
        for field, value, error in (("schema_version", True, "schema_version must be 1"),
                                    ("version", "0.31.0", "match directory"),
                                    ("new_features", ["../help"], "feature slugs"),
                                    ("new_features", ["help", "help"], "feature slugs")):
            with self.subTest(field=field, value=value):
                manifest = self.release()
                manifest[field] = value
                self.save_manifest("0.30.0", manifest)
                self.commit("Check manifest identity")
                self.run_check(error)

    def test_explicit_tip_is_used_even_when_worktree_is_newer(self):
        self.release()
        self.write("VERSION", "0.30.0\n")
        complete = self.commit("Complete release")
        self.write("VERSION", "0.31.0\n")
        self.commit("New incomplete release after the selected tip")
        self.run_check(revision_range=self.base + ".." + complete)


if __name__ == "__main__":
    unittest.main()
