"""Plex setup through the authenticated client's action boundary, using disposable Steam data."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from src.button_buddy import browser_api as web, config, plex, plex_art, plex_shortcut, session, steam


class PlexTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.home = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        stack.enter_context(patch.dict(os.environ, HOME=str(self.home)))
        stack.enter_context(patch.object(config, "CONFIG", self.home / "settings/config"))
        self.session = stack.enter_context(patch.object(session, "desktop_problem", return_value=None))
        self.active = stack.enter_context(patch.object(steam, "running_steam", return_value=None))
        self.which = stack.enter_context(patch.object(plex.shutil, "which", side_effect=lambda n: n))
        self.run = stack.enter_context(patch.object(plex.subprocess, "run", side_effect=self.command))
        self.root = self.home / ".local/share/Steam"
        self.folder = self.root / "userdata/1234/config"
        self.folder.mkdir(parents=True)
        self.templates = self.root / "controller_base/templates"
        self.templates.mkdir(parents=True)
        self.vdf = self.folder / "shortcuts.vdf"
        self.installed = True
        self.downloads = 0
        self.flathub = "flathub\thttps://dl.flathub.org/repo/\n"

    def command(self, argv, **kwargs):
        self.assertEqual(argv[0], "/usr/bin/flatpak")
        if argv[1] == "list":
            value = "tv.plex.PlexDesktop\tstable\tuser\n"
            if self.installed:
                value += "tv.plex.PlexHTPC\tstable\tsystem\n"
        elif argv[1] == "remotes":
            self.assertIn("--user", argv)
            value = self.flathub
        else:
            target = (("--app", "flathub", "tv.plex.PlexHTPC//stable") if self.flathub else
                      ("--from", "https://dl.flathub.org/repo/appstream/tv.plex.PlexHTPC.flatpakref"))
            self.assertEqual(tuple(argv[1:]), ("install", "--user", "--noninteractive", "--assumeyes", *target))
            self.assertEqual(kwargs["stdin"], subprocess.DEVNULL)
            self.assertLess(kwargs["timeout"], 600)
            self.assertTrue(kwargs["check"])
            self.downloads += 1
            self.installed = True
            value = ""
        return subprocess.CompletedProcess(argv, 0, value, "")

    def request(self, action="plex_check", **params):
        if action == "plex_apply":
            params.setdefault("operation_id", str(uuid4()))
        return web.respond(dict(api_version=1, action=action, parameters=params))

    def options(self, account=""):
        reply = self.request(account=account)
        self.assertTrue(reply["ok"], reply)
        return {item["id"]: item for item in reply["result"]["options"]}

    def change(self, feature, *, account="", undo=False, review=None, **params):
        if review is None:
            review = self.options(account)[feature]["review"]
        args = dict(feature=feature, undo=undo, review=review, account=account, confirm=True)
        return self.request("plex_apply", **{**args, **params})

    def test_read_only_single_user_and_fresh_install_with_receipt(self):
        self.installed = False
        preview = self.request()
        self.assertNotIn(str(self.folder), json.dumps(preview))
        self.assertEqual(preview["result"]["accounts"], [])
        self.assertEqual(self.options()["shortcut"]["state"], "unavailable")
        self.assertFalse(self.vdf.exists() or self.downloads or config.CONFIG.parent.exists())
        operation = dict(operation_id=str(uuid4()), review=self.options()["install"]["review"])
        self.assertTrue(self.change("install", **operation)["ok"])
        self.assertTrue(self.change("install", **operation)["ok"])
        self.assertEqual(self.downloads, 1)
        self.assertEqual(self.options()["install"]["state"], "already")
        self.assertFalse(self.change("install", undo=True)["ok"])
        self.assertFalse(self.vdf.exists())

    def test_shortcut_artwork_and_templates_are_independent(self):
        self.assertTrue(self.change("shortcut")["ok"])
        saved = self.vdf.read_bytes()
        self.assertIn(b"run tv.plex.PlexHTPC", saved)
        self.assertFalse(list(self.templates.iterdir()))
        icon = plex_art.icon(self.folder, plex_shortcut.APPID)
        self.assertTrue(icon.is_file())
        self.assertEqual(len(list(icon.parent.iterdir())), 4)
        self.assertTrue(self.change("art", undo=True)["ok"])
        self.assertEqual(list(icon.parent.iterdir()), [icon])
        self.assertTrue(self.change("art")["ok"])
        self.assertTrue(self.change("layout")["ok"])
        self.assertEqual(len(list(self.templates.iterdir())), 2)
        self.assertEqual(self.vdf.read_bytes(), saved)
        self.assertTrue(self.change("shortcut", undo=True)["ok"])
        self.assertFalse(list(icon.parent.iterdir()))
        self.assertTrue(self.change("layout", undo=True)["ok"])
        self.assertFalse(list(self.templates.iterdir()))
        self.assertTrue(self.installed)
        self.assertEqual(self.downloads, 0)

    def test_existing_shortcut_preserved_when_filling_missing_art(self):
        original = (b'\x00shortcuts\x00\x000\x00\x02appid\x00\x01\x00\x00\x80\x01appname\x00My Plex\x00'
                    b'\x01Exe\x00"/usr/bin/flatpak"\x00\x01LaunchOptions\x00"run" "tv.plex.PlexHTPC"\x00\x08\x08\x08')
        self.vdf.write_bytes(original)
        self.assertEqual(self.options()["shortcut"]["state"], "already")
        self.assertFalse(self.change("shortcut", undo=True)["ok"])
        self.assertTrue(self.change("art")["ok"])
        self.assertTrue((self.folder / "grid/2147483649p.png").is_file())
        self.assertTrue(self.change("art", undo=True)["ok"])
        self.assertEqual(self.vdf.read_bytes(), original)

    def test_rejects_wrong_target_extra_commands_or_unconfirmed_changes(self):
        for args in (dict(account="../config"), dict(account=1234), dict(path="/tmp/steam")):
            self.assertEqual(self.request(**args)["error"]["code"], "invalid_request")
        for args in (dict(confirm=False), dict(undo="false"), dict(command="anything"),
                     dict(account="9999"), dict(review=""), dict(review=self.options()["layout"]["review"])):
            self.assertFalse(self.change("shortcut", **args)["ok"])
        self.assertFalse(self.vdf.exists())
        self.assertFalse(self.downloads)

    def test_steam_running_changed_or_inactive_session_blocks_writes(self):
        review = self.options()["shortcut"]["review"]
        self.active.return_value = "native"
        self.assertEqual(self.change("shortcut", review=review)["error"]["code"], "review_changed")
        self.assertFalse(self.change("shortcut")["ok"])
        self.assertFalse(self.change("layout")["ok"])
        self.active.return_value = None
        self.session.return_value = "Use the active desktop."
        self.assertEqual(self.request()["result"]["options"], [])
        self.assertEqual(self.change("shortcut", review=review)["error"]["code"], "session_unavailable")
        self.session.return_value = None
        self.active.side_effect = [None, "native"]
        self.assertFalse(self.change("shortcut", review=review)["ok"])
        self.assertFalse(self.vdf.exists() or list(self.templates.iterdir()))

    def test_multiple_accounts_require_exact_selection_and_recheck(self):
        first = self.options()["shortcut"]["review"]
        second = self.root / "userdata/6789/config"
        second.mkdir(parents=True)
        self.assertEqual(self.request()["result"]["accounts"], ["1234", "6789"])
        self.assertNotIn("shortcut", self.options())
        self.assertEqual(self.change("shortcut", review=first)["error"]["code"], "review_changed")
        other = self.options("6789")["shortcut"]["review"]
        self.assertFalse(self.change("shortcut", account="1234", review=other)["ok"])
        self.assertTrue(self.change("shortcut", account="6789", review=other)["ok"])
        self.assertTrue((second / "shortcuts.vdf").exists())
        self.assertFalse(self.vdf.exists())

    def test_new_flathub_source_requires_a_new_review(self):
        self.installed = False
        previous = self.options()["install"]["review"]
        self.flathub = ""
        self.assertIn("software source", self.options()["install"]["detail"])
        self.assertEqual(self.change("install", review=previous)["error"]["code"], "review_changed")
        self.assertFalse(self.downloads)
        self.assertTrue(self.change("install")["ok"])
        self.assertEqual(self.downloads, 1)

    def test_untrusted_or_disabled_install_source_blocks_download(self):
        self.installed = False
        for remote in ("flathub\thttps://dl.flathub.org/repo\tdisabled",
                       "flathub\thttps://example.org/repo", "flathub\thttps://flathub.org/repo\tno-gpg-verify"):
            self.flathub = remote
            self.assertEqual(self.options()["install"]["state"], "unavailable")
            self.assertFalse(self.change("install")["ok"])
        self.which.side_effect = None
        self.which.return_value = None
        self.assertEqual(self.options()["install"]["state"], "unavailable")
        self.assertFalse(self.downloads)

    def test_download_error_or_missing_app_never_creates_shortcut(self):
        self.installed = False
        self.run.side_effect = lambda cmd, **kw: (subprocess.CompletedProcess(cmd, 0, "", "")
                                                 if cmd[1] == "install" else self.command(cmd, **kw))
        self.assertEqual(self.change("install")["error"]["code"], "action_failed")
        self.assertEqual(self.options()["shortcut"]["state"], "unavailable")
        self.assertFalse(self.vdf.exists())

    def test_flatpak_steam_or_redirected_library_blocks_edits(self):
        self.active.return_value = "flatpak"
        self.assertEqual(set(self.options()), {"install"})
        self.active.return_value = None
        original = self.folder.rename(self.home / "other")
        self.folder.symlink_to(original)
        self.assertEqual(set(self.options()), {"install"})
        self.assertFalse(self.vdf.exists())

    def test_declines_stale_steam_install_and_symlinked_art(self):
        active = self.home / ".steam/root"
        active.parent.mkdir()
        active.symlink_to(self.home / "different-install")
        self.assertNotIn("shortcut", self.options())
        active.unlink()
        active.symlink_to(self.root)
        self.assertEqual(self.options()["shortcut"]["state"], "available")
        (self.folder / "grid").symlink_to(self.home)
        self.assertEqual(self.options()["shortcut"]["state"], "unavailable")
        self.assertFalse(self.change("shortcut")["ok"])
        self.assertFalse(self.vdf.exists())

    def test_readding_manually_deleted_shortcut_restores_missing_icon(self):
        self.assertTrue(self.change("shortcut")["ok"])
        icon = plex_art.icon(self.folder, plex_shortcut.APPID)
        self.vdf.unlink()
        icon.unlink()
        before = {path: path.stat().st_ino for path in icon.parent.iterdir()}
        self.assertTrue(self.change("shortcut")["ok"])
        self.assertTrue(icon.is_file())
        self.assertEqual({p: p.stat().st_ino for p in before}, before)
