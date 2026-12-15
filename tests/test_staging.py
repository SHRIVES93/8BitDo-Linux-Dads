"""Exercise the installed CLI away from the source tree."""
import importlib.util
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[1]


class PackageLayoutTests(unittest.TestCase):
    def test_user_service_fixture_imports_from_literal_dollar_path(self):
        spec = importlib.util.spec_from_file_location("browser_service_smoke", ROOT / "tests/user-service-smoke.py")
        smoke = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(smoke)
        with tempfile.TemporaryDirectory(prefix="button-buddy-fixture-") as temporary:
            work = Path(temporary) / "button buddy $service path"
            work.mkdir()
            app = smoke.stage_app(work)
            self.assertIn("$service", str(app))
            self.assertTrue((app / "src/button_buddy/__init__.py").is_file())
            code = ("import sys; from pathlib import Path; "
                    "sys.path.insert(0, str(Path(sys.argv[1]) / 'src')); "
                    "from button_buddy import ROOT, browser_launch, config, operations; "
                    "assert ROOT == Path(sys.argv[1]).resolve()")
            subprocess.run([sys.executable, "-I", "-c", code, str(app)], cwd=temporary,
                           check=True, timeout=10)

    def test_native_staging(self):
        with tempfile.TemporaryDirectory(prefix="button buddy ") as tmp:
            env = dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp, PYTHONPATH="")
            subprocess.run(["make", "install", "DESTDIR=" + tmp], cwd=ROOT, env=env,
                           check=True, stdout=subprocess.DEVNULL)
            usr = Path(tmp) / "usr"
            app = usr / "lib/8bitdo-linux"
            helper = usr / "libexec/button-buddy-wake-helper"
            self.assertFalse(helper.is_symlink())
            self.assertEqual(stat.S_IMODE(helper.stat().st_mode), 0o755)
            self.assertEqual(helper.read_bytes(), (ROOT / "src/button_buddy/wake_helper.py").read_bytes())
            modules = {p.relative_to(ROOT) for p in (ROOT / "src/button_buddy").rglob("*.py")}
            self.assertTrue(modules)
            self.assertEqual(modules, {p.relative_to(app) for p in (app / "src").rglob("*.py")})
            for name in modules:
                self.assertEqual((ROOT / name).read_bytes(), (app / name).read_bytes())
            photos = ROOT / "assets/controllers"
            installed_photos = app / "assets/controllers"
            sources = {path.relative_to(photos): path.read_bytes() for path in photos.rglob("*") if path.is_file()}
            self.assertTrue(any(path.suffix == ".png" for path in sources))
            self.assertIn(Path("manifest.json"), sources)
            self.assertIn(Path("README.md"), sources)
            self.assertEqual(sources, {path.relative_to(installed_photos): path.read_bytes()
                                      for path in installed_photos.rglob("*") if path.is_file()})
            for path in installed_photos.rglob("*"):
                if path.is_file():
                    self.assertFalse(path.is_symlink())
                    self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o644)
            documentation = usr / "share/doc/8bitdo-linux"
            for asset in ("controllers/pro-3.png", "guides/pro3-views.png", "guides/README.md"):
                with self.subTest(asset=asset):
                    installed = documentation / "assets" / asset
                    self.assertEqual(installed.read_bytes(), (ROOT / "assets" / asset).read_bytes())
            for source in (ROOT / "docs").rglob("*.md"):
                relative = source.relative_to(ROOT)
                if relative.parts[1] in ("commits", "history"):
                    continue
                installed = documentation / relative
                self.assertTrue(installed.is_file(), f"Missing installed documentation: {relative}")
                self.assertEqual(source.read_bytes(), installed.read_bytes())
            exe = str(usr / "bin/8bitdo-linux")
            def run(*args):
                return subprocess.check_output([exe, *args], env=env, cwd=tmp, text=True)
            self.assertIn((ROOT / "VERSION").read_text().strip(), run("--version"))
            alias = usr / "bin/button-buddy"
            self.assertTrue(alias.samefile(exe))
            def alias_run(*args):
                return subprocess.check_output([str(alias), *args], env=env, cwd=tmp, text=True)
            self.assertEqual(alias_run("--version"), run("--version").replace("8bitdo-linux", "button-buddy"))
            self.assertEqual(alias_run("config"), run("config"))
            alias = usr / "bin/pudgypad"
            self.assertTrue(alias.samefile(exe))
            self.assertEqual(alias_run("--version"), run("--version").replace("8bitdo-linux", "pudgypad"))
            self.assertEqual(alias_run("config"), run("config"))
            report = Path(tmp) / "controller.json"
            alias_run("hardware", "new", str(report))
            self.assertTrue(report.exists())
            self.assertFalse(report.stat().st_mode & 0o077)
            self.assertIn((ROOT / "VERSION").read_text().strip(), report.read_text())
            system_report = Path(tmp) / "system.json"
            alias_run("hardware", "system-new", str(system_report))
            self.assertTrue(system_report.exists())
            self.assertFalse(system_report.stat().st_mode & 0o077)
            alias_run("hardware", "system-check", str(system_report))
            meta = ElementTree.parse(usr / "share/metainfo/io.github.SHRIVES93.ButtonBuddy.metainfo.xml")
            self.assertEqual(meta.findtext("id"), "io.github.SHRIVES93.ButtonBuddy")
            self.assertTrue((usr / "share/applications" / meta.findtext("launchable")).is_file())
            self.assertIn("--port", alias_run("setup", "--help"))
            self.assertIn("Preview only", alias_run("reconnect", "enable", "--id", "2dc8:2031"))
            self.assertFalse((Path(tmp) / "systemd/user/button-buddy-reconnect.service").exists())
            self.assertIn("OPEN_STEAM_BIG_PICTURE", run("config"))
            self.assertIn("Preview only", run("display", "refresh"))
            self.assertTrue(os.access(app / "bin/dependencies", os.X_OK))
            self.assertTrue((app / "assets/8bitdo-linux-icon.png").is_file())
            self.assertEqual((app / "assets/mascot/dad.png").read_bytes(), (ROOT / "assets/mascot/dad.png").read_bytes())
            bundle = ROOT / "web/dist"
            self.assertTrue((bundle / "index.html").is_file())
            web_files = {path.relative_to(bundle): path.read_bytes()
                         for path in bundle.rglob("*") if path.is_file()}
            self.assertEqual(web_files, {path.relative_to(app / "web/dist"): path.read_bytes()
                                        for path in (app / "web/dist").rglob("*") if path.is_file()})
            self.assertTrue({Path("index.html"), Path("assets/app.js"), Path("assets/app.css"),
                             Path("THIRD_PARTY_LICENSES.txt")} <= set(web_files))
            self.assertIn("--native", alias_run("gui", "--help"))
            self.assertIn("web-service", alias_run("--help"))
            import_code = ("import sys; sys.path.insert(0, sys.argv[1]); "
                           "from button_buddy.web_dependency import load_waitress; "
                           "module = load_waitress(); assert callable(module.create_server); print(module.__file__)")
            imported = subprocess.check_output(["python3", "-I", "-c", import_code, str(app / "src")],
                                               env=env, cwd=tmp, text=True)
            self.assertIn(str(app / "vendor/python"), imported)
