"""Generated source identity is deterministic and names the archived commit."""
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class SourceIdentityTests(unittest.TestCase):
    def test_source_marker_and_tar_identity_match_without_tracking_generated_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            (repo / "packaging").mkdir()
            shutil.copyfile(ROOT / "packaging/build.sh", repo / "packaging/build.sh")
            (repo / "VERSION").write_text("1.2.3\n")
            env = dict(os.environ, GIT_AUTHOR_DATE="2001-01-01T00:00:00+00:00",
                       GIT_COMMITTER_DATE="2001-01-01T00:00:00+00:00")
            def git(*args):
                return subprocess.check_output(["git", "-c", "user.name=Archive fixture",
                    "-c", "user.email=archive@example.test", *args], cwd=repo, env=env, text=True).strip()
            git("init", "--quiet")
            git("add", "VERSION", "packaging/build.sh")
            git("commit", "--quiet", "-m", "Fixture")
            sha = git("rev-parse", "HEAD")
            archive = repo / "dist/8bitdo-linux-1.2.3.tar.gz"
            def build():
                subprocess.run(["bash", "packaging/build.sh", "source"], cwd=repo,
                               check=True, stdout=subprocess.DEVNULL)
                return archive.read_bytes()
            first = build()
            self.assertEqual(build(), first)
            self.assertFalse((repo / "BUILD_COMMIT").exists())
            with tarfile.open(archive) as source:
                marker = source.getmember("8bitdo-linux-1.2.3/BUILD_COMMIT")
                self.assertEqual(source.pax_headers["comment"], sha)
                self.assertEqual(source.extractfile(marker).read(), (sha + "\n").encode())
                self.assertEqual(marker.mtime, 978307200)
                self.assertTrue(marker.isfile())
