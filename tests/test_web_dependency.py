"""The offline HTTP server pin and bundled wheel must agree before execution."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

from src.button_buddy import ROOT, web_dependency


class BrowserDependencyTests(unittest.TestCase):
    def test_unmodified_wheel_imports_in_an_isolated_offline_interpreter(self):
        code = ("import sys; from pathlib import Path; "
                "sys.path.insert(0, str(Path(sys.argv[1]) / 'src')); "
                "from button_buddy.web_dependency import load_waitress; "
                "module = load_waitress(); "
                "assert callable(module.create_server); print(module.__file__)")
        result = subprocess.run([sys.executable, "-I", "-c", code, str(ROOT)],
                                capture_output=True, text=True, timeout=10, check=True)
        self.assertIn("vendor/python/waitress-", result.stdout)
        self.assertIn(".whl/waitress/__init__.py", result.stdout)
        wheel = web_dependency.wheel_path()
        with zipfile.ZipFile(wheel) as archive:
            name, = [name for name in archive.namelist() if name.endswith(".dist-info/LICENSE.txt")]
            self.assertEqual(archive.read(name), (ROOT / "vendor/python/WAITRESS-LICENSE.txt").read_bytes())

    def test_missing_corrupt_or_symlinked_wheel_cannot_fall_back_to_system_python(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            shutil.copyfile(ROOT / "requirements-web.txt", root / "requirements-web.txt")
            wheel = web_dependency.wheel_path()
            (root / "vendor/python").mkdir(parents=True)
            target = root / "vendor/python" / wheel.name
            self.assertRaises(RuntimeError, web_dependency.wheel_path, root)
            target.write_bytes(wheel.read_bytes() + b"unreviewed")
            self.assertRaises(RuntimeError, web_dependency.wheel_path, root)
            target.unlink()
            target.symlink_to(wheel)
            self.assertRaises(RuntimeError, web_dependency.wheel_path, root)
            target.unlink()
            shutil.copyfile(wheel, target)
            self.assertEqual(web_dependency.wheel_path(root), target)
            with (root / "requirements-web.txt").open("a") as pin:
                pin.write("unexpected-package==1.0.0\n")
            self.assertRaises(RuntimeError, web_dependency.wheel_path, root)
