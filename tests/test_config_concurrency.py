"""Keep desktop and companion edits consistent across processes."""
from contextlib import ExitStack
import json
from pathlib import Path
import select
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from src.button_buddy import config


class SharedSettingsTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        directory = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(patch.object(config, "CONFIG", directory / "config"))

    def test_snapshot_does_not_create_configuration(self):
        values, revision = config.snapshot()
        self.assertEqual(len(revision), 64)
        self.assertEqual(values, config.load())
        self.assertFalse(config.CONFIG.exists())
        self.assertFalse(config.CONFIG.with_name("startup.lock").exists())

    def test_stale_edit_cannot_overwrite_another_window(self):
        before, revision = config.snapshot()
        config.save({"RESUME_DELAY": "19"}, expected_revision=revision)
        with self.assertRaises(config.SettingsConflict):
            config.save({**before, "START_STEAM": "1"}, expected_revision=revision)
        self.assertEqual(config.load()["RESUME_DELAY"], "19")
        self.assertEqual(config.load()["START_STEAM"], before["START_STEAM"])
        _, fresh = config.snapshot()
        config.save({"START_STEAM": "1"}, expected_revision=fresh)
        self.assertEqual(config.load()["RESUME_DELAY"], "19")
        self.assertEqual(config.load()["START_STEAM"], "1")

    def test_nested_login_transaction_blocks_other_process_writes(self):
        script = """
import json, sys
from pathlib import Path
from src.button_buddy import config
config.CONFIG = Path(sys.argv[1])
print('ready', flush=True)
config.save({'START_STEAM': '1'})
print(json.dumps(config.load()), flush=True)
"""
        with config.transaction():
            process = subprocess.Popen([sys.executable, "-c", script, str(config.CONFIG)],
                                       cwd=config.ROOT, text=True, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE)
            self.addCleanup(lambda: process.kill() if process.poll() is None else None)
            self.assertEqual(process.stdout.readline().strip(), "ready")
            self.assertFalse(select.select([process.stdout], [], [], 0.1)[0])
            config.save({"RESUME_DELAY": "23"})
        stdout, stderr = process.communicate(timeout=5)
        self.assertEqual(process.returncode, 0, stderr)
        self.assertEqual(json.loads(stdout)["RESUME_DELAY"], "23")
        self.assertEqual(config.load()["START_STEAM"], "1")


if __name__ == "__main__":
    unittest.main()
