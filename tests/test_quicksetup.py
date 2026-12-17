"""Simulate USB hardware and systemd while exercising real settings and unit files."""
from contextlib import ExitStack
import os
from pathlib import Path
import select
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from src.button_buddy import cli, config, dependencies, display, quicksetup as setup, reconnect, session, usb


class SetupTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.home = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(patch.dict(os.environ, XDG_RUNTIME_DIR=str(self.home),
                                      WAYLAND_DISPLAY="wayland-0", XDG_CURRENT_DESKTOP="KDE"))
        def mock(obj, key, *args, **kwargs):
            return stack.enter_context(patch.object(obj, key, *args, **kwargs))
        mock(os, "geteuid", return_value=1000)
        mock(config, "CONFIG", self.home / "resume-display/config")
        config.CONFIG.parent.mkdir()
        mock(setup.startup.shortcut, "_owned_key", return_value=None)
        mock(reconnect, "DIRECTORY", self.home)
        mock(session, "STEAM_HOOK", self.home / "steam-bigpicture")
        self.tools = mock(setup.shutil, "which", side_effect=lambda name, **kw: "/usr/bin/" + name)
        mock(setup.doctor, "_query", return_value="")
        self.deps = mock(dependencies, "check", return_value={"ready": True})
        self.install = mock(dependencies, "install")
        self.active = mock(session, "active_desktop", return_value=True)
        self.output = mock(display, "snapshot", return_value={"HDMI-A-1": {}})
        self.refresh = mock(display, "dpms_refresh")
        self.pad = dict(port="1-11.2", id="2dc8:2031", wakeup="unsupported", parents=[],
                        gamepads=["event13"], drivers=["xpad"], xpad_candidate=False)
        self.devices = mock(usb, "discover", return_value=[self.pad])
        self.guide = mock(reconnect, "check_guide")
        self.inputs = mock(reconnect, "identities", return_value={"/devices/pci/usb1/1-11/1-11.2/input/input92"})
        self.target = self.home / reconnect.UNIT
        self.states = {session.UNIT: dict(LoadState="loaded", UnitFileState="disabled", ActiveState="inactive"),
                       reconnect.UNIT: dict(LoadState="not-found")}
        self.unit = mock(setup, "_unit", side_effect=lambda name: self.states[name].copy())
        self.manager = mock(reconnect, "manager", side_effect=self.manage)
        self.service = mock(session, "service", side_effect=lambda action: self.manage("restart", session.UNIT))

    def manage(self, action, *args):
        if (action == "daemon-reload" and self.target.exists()
                and self.states[reconnect.UNIT]["LoadState"] == "not-found"):
            self.states[reconnect.UNIT].update(LoadState="loaded", UnitFileState="disabled",
                                               ActiveState="inactive", FragmentPath=str(self.target))
        elif action == "restart":
            self.states[args[0]].update(LoadState="loaded", UnitFileState="enabled", ActiveState="active")
        elif action == "disable":
            self.states[args[-1]].update(UnitFileState="disabled")

    def test_preview_then_apply_twice(self):
        args = cli.parser().parse_args(["setup"])
        self.assertFalse(args.apply)
        self.assertEqual(args.handler(args), 0)
        self.assertEqual(list(self.home.iterdir()), [config.CONFIG.parent])
        self.assertFalse(list(config.CONFIG.parent.iterdir()))
        self.manager.assert_not_called()
        plan = setup.check()
        self.assertTrue(plan.watcher and plan.listener)
        self.assertTrue(setup.apply(plan).ready)
        self.assertEqual(self.target.read_text(), reconnect.unit_text("2dc8:2031", port=self.pad["port"]))
        self.manager.reset_mock()
        self.assertTrue(setup.apply(setup.check()).ready)
        self.manager.assert_not_called()
        self.service.assert_called_once_with("enable")
        self.install.assert_not_called()
        self.refresh.assert_not_called()

    def test_setup_protects_verified_settings_and_keeps_opt_out(self):
        plan = setup.check()
        self.assertIn(setup.PROTECT, plan.actions)
        self.assertFalse(setup.startup.profile().exists())
        self.assertTrue(setup.apply(plan).ready)
        data = setup.startup.read_profile()
        self.assertEqual(data["receiver"], [self.pad["id"], "xbox", self.pad["port"]])
        self.assertEqual(data["version"], 2)
        self.assertTrue(data["listener"])
        self.assertTrue(setup.startup.enabled())
        setup.startup.disable()
        self.assertTrue(setup.check().ready)
        self.assertFalse(setup.startup.enabled())

    def test_no_profile_or_launcher_if_saving_fails(self):
        with patch.object(setup.startup, "_save", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                setup.apply(setup.check())
        self.assertFalse(setup.startup.enabled())
        self.assertFalse(setup.startup.profile().exists())
        self.assertFalse(self.target.exists())
        self.manager.assert_any_call("disable", session.UNIT)
        self.manager.assert_any_call("stop", session.UNIT)

    def test_invalid_saved_profile_blocks_setup_before_live_changes(self):
        setup.apply(setup.check())
        setup.startup.profile().write_text('{"invalid": true}\n')
        self.states[reconnect.UNIT]["ActiveState"] = "inactive"
        self.manager.reset_mock()
        self.service.reset_mock()
        with self.assertRaisesRegex(ValueError, "Invalid login profile"):
            setup.apply(setup.check())
        self.manager.assert_not_called()
        self.service.assert_not_called()

    def test_failed_profile_commit_rolls_back_setup_settings(self):
        setup.apply(setup.check())
        before = setup.startup.profile().read_bytes()
        settings = config.load()
        present = config.CONFIG.exists()
        session.STEAM_HOOK.touch(mode=0o700)
        replace = os.replace

        def commit(source, target):
            if Path(target) == setup.startup.profile():
                raise OSError("profile rename failed")
            return replace(source, target)

        with patch.object(setup.os, "replace", side_effect=commit):
            with self.assertRaisesRegex(RuntimeError, "login repair could not save"):
                setup.apply(setup.check())
        self.assertEqual(config.load(), settings)
        self.assertEqual(config.CONFIG.exists(), present)
        self.assertEqual(setup.startup.profile().read_bytes(), before)

    def test_upgrade_review_and_restore_previous_trigger(self):
        self.states[reconnect.UNIT].update(LoadState="loaded", UnitFileState="enabled", ActiveState="active")
        for old in ("legacy", "xbox", "connect"):
            previous = reconnect.unit_text(self.pad["id"], old)
            self.target.write_text(previous)
            plan = setup.check()
            self.assertEqual(plan.previous_trigger, old)
            self.assertTrue(plan.watcher)
            self.assertIn("Limit the existing watcher", plan.summary())
            self.assertEqual(self.target.read_text(), previous)
            with patch.object(setup, "check", side_effect=[plan, plan, setup.Plan(blockers=["failed"])]):
                with self.assertRaisesRegex(RuntimeError, "Post-install"):
                    setup.apply(plan)
            self.assertEqual(self.target.read_text(), previous)
            self.assertTrue(setup.apply(setup.check()).ready)
            self.assertIn(f"--port {self.pad['port']} --trigger {plan.trigger} --apply", self.target.read_text())

    def test_unavailable_guide_does_not_enable_automatic_fallback(self):
        self.guide.side_effect = ValueError("Xbox/Guide/Home button unavailable")
        plan = setup.check()
        self.assertTrue(plan.blockers)
        with self.assertRaisesRegex(ValueError, "Xbox/Guide/Home button unavailable"):
            setup.apply(plan)
        self.manager.assert_not_called()

    def test_pro3_layout_keeps_the_rare_watcher_and_login_repair(self):
        previous = reconnect.unit_text(self.pad["id"], "xbox", "1-11.3")
        self.target.write_text(previous)
        self.states[reconnect.UNIT].update(LoadState="loaded", UnitFileState="enabled", ActiveState="active")
        self.pad.update(id="2dc8:310b", name="8BitDo Pro 3 Receiver")
        layout = setup.pro3.unit_text(self.pad["port"], self.pad["id"], "xinput")
        setup.pro3.path(self.pad["port"]).write_text(layout)
        live = {"current": "xinput", "active": True, "enabled": True, "status": "Mapping xinput"}
        with patch.object(setup.pro3, "inspect", return_value={**live, "active": False}):
            inactive = setup.check(self.pad["port"], expected_id=self.pad["id"])
            self.assertEqual(inactive.pro3_layout, "xinput")
            self.assertIn("layout is inactive", inactive.summary())
        with patch.object(setup.pro3, "inspect", return_value=live):
            plan = setup.check(self.pad["port"], expected_id=self.pad["id"])
            self.assertEqual(plan.pro3_layout, "xinput")
            self.assertFalse(plan.watcher)
            self.assertTrue(setup.apply(plan).ready)
        self.guide.assert_not_called()
        self.assertEqual(self.target.read_text(), previous)
        self.assertEqual(setup.startup.read_profile()["receiver"], ["2dc8:2031", "xbox", "1-11.3"])

    def test_direct_pro3_setup_describes_shared_wake_without_changing_it(self):
        root = {"port": "usb1", "kind": "root", "wakeup": "enabled"}
        self.pad.update(id="2dc8:310b", name="8BitDo Pro 3 Receiver", port="1-1",
                        wakeup="unavailable", parents=[root])
        self.inputs.return_value = {"/devices/pci/usb1/1-1/input/input92"}
        with patch.object(setup.wake, "shared_root") as shared, patch.object(setup.wake, "_authorize") as auth:
            for state, managed, detail in (("enabled", True, "saved for reboots"),
                                           ("enabled", False, "no saved PudgyPad rule"),
                                           ("disabled", True, "saved but disabled"),
                                           ("disabled", False, "optional setting")):
                with self.subTest(state=state, managed=managed):
                    root["wakeup"] = state
                    shared.return_value = {"hub": "usb1", "state": state, "managed": managed}
                    plan = setup.check(self.pad["port"], expected_id=self.pad["id"])
                    self.assertFalse(plan.blockers)
                    self.assertIn("Receiver wake unavailable", plan.summary())
                    self.assertIn("Shared hub wake", plan.summary())
                    self.assertIn(detail, plan.summary())
                    self.assertNotIn("Wake Linux first", plan.summary())
                    self.assertNotIn("observe only", plan.summary())
                    if state == "enabled":
                        self.assertIn("Other devices on this hub", plan.summary())
            shared.side_effect = ValueError("Modified rule")
            self.assertIn("Could not verify shared hub wake", setup.check().summary())
            auth.assert_not_called()
            self.manager.assert_not_called()

    def test_multiple_pads_and_no_auto_selection_of_steam(self):
        self.devices.return_value += [dict(self.pad, port="1-9"), dict(self.pad, id="28de:1304", port="1-3")]
        self.assertTrue(setup.check().blockers)
        self.assertFalse(setup.check("1-11.2").blockers)
        self.assertTrue(setup.check("1-9").blockers)
        self.assertTrue(setup.check("1-3").blockers)

    def test_selected_receiver_is_persisted_when_identical_receivers_are_connected(self):
        self.devices.return_value.append(dict(self.pad, port="1-11.3"))
        result = setup.apply(setup.check(self.pad["port"], expected_id=self.pad["id"]))
        self.assertTrue(result.ready)
        self.assertEqual(reconnect.managed_receiver(), [self.pad["id"], "xbox", self.pad["port"]])
        self.assertEqual(setup.startup.read_profile()["receiver"], reconnect.managed_receiver())
        self.inputs.assert_called_with(self.pad["id"], self.pad["port"])

    def test_guided_setup_requires_review_before_retargeting_an_identical_receiver(self):
        previous = reconnect.unit_text(self.pad["id"], "connect", "1-11.3")
        self.target.write_text(previous)
        self.states[reconnect.UNIT].update(LoadState="loaded", UnitFileState="enabled", ActiveState="active")
        plan = setup.check(self.pad["port"], expected_id=self.pad["id"])
        with self.assertRaisesRegex(ValueError, "different reconnect service"):
            setup.apply(plan)
        self.assertEqual(self.target.read_text(), previous)
        self.manager.assert_not_called()

    def test_guided_selection_requires_a_port_and_the_original_identity(self):
        for port, identity, message in (("", self.pad["id"], "Choose your controller"),
                                        (self.pad["port"], "2dc8:3109", "different device")):
            with self.subTest(port=port, identity=identity):
                plan = setup.check(port, expected_id=identity)
                self.assertTrue(plan.blockers)
                self.assertIn(message, plan.summary())
                with self.assertRaises(ValueError):
                    setup.apply(plan)
        self.manager.assert_not_called()
        self.service.assert_not_called()
        self.install.assert_not_called()

    def test_guided_identity_stays_with_the_verified_result(self):
        plan = setup.check(self.pad["port"], expected_id=self.pad["id"])
        result = setup.apply(plan)
        self.assertTrue(result.ready)
        self.assertEqual((result.port, result.identity, result.expected_id),
                         (self.pad["port"], self.pad["id"], self.pad["id"]))

    def test_guided_selection_never_falls_back_to_another_receiver(self):
        plan = setup.check(self.pad["port"], expected_id=self.pad["id"])
        self.devices.return_value = [dict(self.pad, port="1-9")]
        missing = setup.check(self.pad["port"], expected_id=self.pad["id"])
        self.assertIn("no longer connected", missing.summary())
        self.assertFalse(missing.identity)
        with self.assertRaisesRegex(RuntimeError, "changed"):
            setup.apply(plan)
        self.manager.assert_not_called()
        self.service.assert_not_called()
        self.install.assert_not_called()

    def test_guided_bluetooth_adapter_does_not_select_an_8bitdo_receiver(self):
        adapter = dict(self.pad, port="1-4", id="0bda:8771", kind="bluetooth", gamepads=[])
        self.devices.return_value = [self.pad, adapter]
        plan = setup.check(adapter["port"], expected_id=adapter["id"])
        self.assertTrue(plan.blockers)
        self.assertIn("Continue to testing for this adapter", plan.summary())
        self.assertEqual(plan.port, adapter["port"])
        self.assertFalse(plan.identity)
        with self.assertRaises(ValueError):
            setup.apply(plan)
        self.manager.assert_not_called()

    def test_invalid_guided_identity_is_rejected_before_discovery(self):
        with self.assertRaisesRegex(ValueError, "identity is invalid"):
            setup.check(self.pad["port"], expected_id="2dc8:2031 --apply")
        self.devices.assert_not_called()
        self.install.assert_not_called()

    def test_hook_and_settings_backup(self):
        session.STEAM_HOOK.touch(mode=0o700)
        old = "# my preferences\nRESUME_DELAY=8\nREFRESH_DISPLAY_DPMS=1\n"
        config.CONFIG.write_text(old)
        self.assertTrue(setup.apply(setup.check()).ready)
        self.assertEqual(next(config.CONFIG.parent.glob("config.before-setup-*")).read_text(), old)
        self.assertEqual(config.load()["OPEN_STEAM_BIG_PICTURE"], "0")
        self.assertEqual(config.load()["REFRESH_DISPLAY_DPMS"], "1")
        self.assertEqual(config.load()["RESUME_DELAY"], "8")
        self.service.assert_not_called()

    def test_missing_steam_and_user_opt_out(self):
        self.tools.side_effect = lambda name, **kw: None if name == "steam" else name
        self.assertFalse(setup.check().listener)
        self.tools.side_effect = None
        config.save({"OPEN_STEAM_BIG_PICTURE": "0"})
        self.assertFalse(setup.check().listener)

    def test_changed_device_and_foreign_unit_block_changes(self):
        plan = setup.check()
        self.pad["id"] = "2dc8:3109"
        with self.assertRaisesRegex(RuntimeError, "changed"):
            setup.apply(plan)
        self.target.write_text("personal service")
        with self.assertRaisesRegex(ValueError, "different reconnect"):
            setup.apply(setup.check())
        self.assertEqual(self.target.read_text(), "personal service")
        self.service.assert_not_called()

    def test_locally_edited_generated_watcher_requires_manual_review(self):
        content = reconnect.unit_text(self.pad["id"]) + "# local changes\n"
        self.target.write_text(content)
        with self.assertRaisesRegex(ValueError, "different reconnect"):
            setup.apply(setup.check())
        self.assertEqual(self.target.read_text(), content)
        self.service.assert_not_called()
        self.manager.assert_not_called()

    def test_known_saved_watcher_is_registered_as_part_of_reviewed_setup(self):
        previous = reconnect.unit_text(self.pad["id"])
        self.target.write_text(previous)
        plan = setup.check(self.pad["port"], expected_id=self.pad["id"])
        self.assertFalse(plan.blockers)
        self.assertTrue(plan.reload)
        self.assertIn(setup.RELOAD, plan.actions)
        self.manager.assert_not_called()
        result = setup.apply(plan)
        self.assertTrue(result.ready)
        self.assertFalse(result.reload)
        self.assertEqual(self.target.read_text(), reconnect.unit_text(self.pad["id"], port=self.pad["port"]))
        self.assertEqual(self.manager.call_args_list[0].args, ("daemon-reload",))
        self.assertEqual(result.units[reconnect.UNIT]["FragmentPath"], str(self.target))

    def test_unknown_or_transitional_registration_cannot_be_reloaded_by_setup(self):
        previous = reconnect.unit_text(self.pad["id"])
        cases = ((previous + "# keep my changes\n", {}),
                 (reconnect.unit_text("2dc8:3109"), {}),
                 (previous, {"DropInPaths": "local.conf"}),
                 (previous, {"FragmentPath": "/other/controller.service"}),
                 (previous, {"ActiveState": "active"}),
                 (previous, {"ActiveState": "activating"}),
                 (previous, {"UnitFileState": "masked"}),
                 (previous, {"LoadState": "error"}))
        for content, changes in cases:
            with self.subTest(changes=changes, content=content):
                self.target.write_text(content)
                self.states[reconnect.UNIT] = {"LoadState": "not-found", **changes}
                plan = setup.check(self.pad["port"], expected_id=self.pad["id"])
                self.assertTrue(plan.blockers)
                self.assertFalse(plan.reload)
                with self.assertRaises(ValueError):
                    setup.apply(plan)
                self.assertEqual(self.target.read_text(), content)
        self.manager.assert_not_called()
        self.service.assert_not_called()

    def test_missing_file_cannot_be_adopted_from_cached_service_state(self):
        self.states[reconnect.UNIT].update(LoadState="loaded", UnitFileState="disabled", ActiveState="inactive")
        plan = setup.check(self.pad["port"], expected_id=self.pad["id"])
        self.assertTrue(plan.blockers)
        self.assertFalse(plan.reload)
        with self.assertRaises(ValueError):
            setup.apply(plan)
        self.manager.assert_not_called()
        self.service.assert_not_called()

    def test_unverified_reload_stops_before_starting_or_saving(self):
        previous = reconnect.unit_text(self.pad["id"])
        self.target.write_text(previous)
        plan = setup.check(self.pad["port"], expected_id=self.pad["id"])
        self.manager.side_effect = None
        with self.assertRaisesRegex(RuntimeError, "could not be verified after reloading"):
            setup.apply(plan)
        self.manager.assert_called_once_with("daemon-reload")
        self.service.assert_not_called()
        self.assertEqual(self.target.read_text(), previous)
        self.assertFalse(setup.startup.profile().exists())

    def test_service_edits_during_reload_are_left_untouched(self):
        previous = reconnect.unit_text(self.pad["id"])
        self.target.write_text(previous)
        plan = setup.check(self.pad["port"], expected_id=self.pad["id"])
        edited = previous + "# edited while reload was in progress\n"

        def reload(action, *args):
            self.manage(action, *args)
            self.target.write_text(edited)

        self.manager.side_effect = reload
        with self.assertRaisesRegex(RuntimeError, "setup changed while service registrations"):
            setup.apply(plan)
        self.manager.assert_called_once_with("daemon-reload")
        self.service.assert_not_called()
        self.assertEqual(self.target.read_text(), edited)
        self.assertFalse(setup.startup.profile().exists())

    def test_reload_requires_unchanged_other_service_state(self):
        self.target.write_text(reconnect.unit_text(self.pad["id"]))
        plan = setup.check(self.pad["port"], expected_id=self.pad["id"])

        def reload(action, *args):
            self.manage(action, *args)
            self.states[session.UNIT]["ActiveState"] = "active"

        self.manager.side_effect = reload
        with self.assertRaisesRegex(RuntimeError, "setup changed while service registrations"):
            setup.apply(plan)
        self.manager.assert_called_once_with("daemon-reload")
        self.service.assert_not_called()
        self.assertFalse(setup.startup.profile().exists())

    def test_failed_configuration_keeps_the_preexisting_reloaded_watcher(self):
        previous = reconnect.unit_text(self.pad["id"])
        self.target.write_text(previous)

        def fail_to_start(action, *args):
            if action != "restart":
                self.manage(action, *args)

        self.manager.side_effect = fail_to_start
        with self.assertRaisesRegex(RuntimeError, "Post-install"):
            setup.apply(setup.check(self.pad["port"], expected_id=self.pad["id"]))
        self.assertEqual(self.target.read_text(), previous)
        self.assertFalse(setup.startup.profile().exists())
        self.manager.assert_any_call("disable", reconnect.UNIT)
        self.manager.assert_any_call("stop", reconnect.UNIT)

    def test_rollback_leaves_a_replaced_registered_watcher_untouched(self):
        self.target.write_text(reconnect.unit_text(self.pad["id"]))
        replacement = "[Unit]\nDescription=Changed outside setup\n[Service]\nExecStart=/bin/true\n"

        def replace_during_start(action, *args):
            self.manage(action, *args)
            if action == "restart" and args == (reconnect.UNIT,):
                self.target.write_text(replacement)

        self.manager.side_effect = replace_during_start
        with self.assertRaisesRegex(RuntimeError, "Recovery incomplete.*controller service changed"):
            setup.apply(setup.check(self.pad["port"], expected_id=self.pad["id"]))
        self.assertEqual(self.target.read_text(), replacement)
        for call in self.manager.call_args_list:
            self.assertNotIn(call.args, (("disable", reconnect.UNIT), ("stop", reconnect.UNIT)))
        self.assertEqual(self.states[reconnect.UNIT]["ActiveState"], "active")
        self.assertFalse(setup.startup.profile().exists())

    def test_rollback_leaves_a_customized_service_registration_untouched(self):
        previous = reconnect.unit_text(self.pad["id"])
        for changes in ({"DropInPaths": "user-customization.conf"},
                        {"FragmentPath": "/other/controller.service"}):
            with self.subTest(changes=changes):
                self.target.write_text(previous)
                self.states[reconnect.UNIT] = {"LoadState": "not-found"}
                self.states[session.UNIT] = dict(LoadState="loaded", UnitFileState="disabled", ActiveState="inactive")
                self.manager.reset_mock()

                def customize_during_start(action, *args):
                    self.manage(action, *args)
                    if action == "restart" and args == (reconnect.UNIT,):
                        self.states[reconnect.UNIT].update(changes)

                self.manager.side_effect = customize_during_start
                with self.assertRaisesRegex(RuntimeError, "Recovery incomplete.*service registration changed"):
                    setup.apply(setup.check(self.pad["port"], expected_id=self.pad["id"]))
                self.assertEqual(self.target.read_text(), reconnect.unit_text(self.pad["id"], port=self.pad["port"]))
                for call in self.manager.call_args_list:
                    self.assertNotIn(call.args, (("disable", reconnect.UNIT), ("stop", reconnect.UNIT)))
                self.assertEqual(self.states[reconnect.UNIT]["ActiveState"], "active")
                self.assertFalse(setup.startup.profile().exists())

    def test_environment_and_input_block_before_install(self):
        self.deps.return_value = dict(ready=False, can_install=True, packages=("kscreen",))
        self.inputs.return_value = set()
        self.active.return_value = False
        with self.assertRaisesRegex(ValueError, "Wayland"):
            setup.apply(setup.check())
        self.install.assert_not_called()
        self.manager.assert_not_called()

    def test_recheck_after_packages(self):
        self.deps.return_value = dict(ready=False, can_install=True, packages=("kscreen",))
        def install(*args):
            self.deps.return_value = {"ready": True}
            return self.deps.return_value
        self.install.side_effect = install
        self.assertTrue(setup.apply(setup.check()).ready)
        self.install.assert_called_once_with(setup.FEATURES, ("kscreen",))

    def test_guided_identity_is_checked_again_after_package_approval(self):
        self.deps.return_value = dict(ready=False, can_install=True, packages=("kscreen",))
        plan = setup.check(self.pad["port"], expected_id=self.pad["id"])

        def install(*_args):
            self.deps.return_value = {"ready": True}
            self.pad["id"] = "2dc8:3109"
            return self.deps.return_value

        self.install.side_effect = install
        with self.assertRaisesRegex(RuntimeError, "different device"):
            setup.apply(plan)
        self.install.assert_called_once_with(setup.FEATURES, ("kscreen",))
        self.service.assert_not_called()
        self.manager.assert_not_called()
        self.assertFalse(self.target.exists())

    def test_unavailable_graphical_install_has_plain_language_recovery(self):
        self.deps.return_value = dict(ready=False, can_install=False, packages=("polkit",),
                                     summary="Use the terminal command below.", command="unused --apply")
        self.pad.update(xpad_candidate=True, gamepads=[], drivers=[])
        self.tools.side_effect = lambda name, **_kw: None if name == "pkexec" else "/usr/bin/" + name
        plan = setup.check(self.pad["port"], expected_id=self.pad["id"])
        self.assertIn("software tools: polkit", plan.summary())
        self.assertIn("authentication agent", plan.summary())
        self.assertNotIn("terminal", plan.summary())
        self.assertNotIn("--apply", plan.summary())
        with self.assertRaises(ValueError):
            setup.apply(plan)
        self.install.assert_not_called()
        self.manager.assert_not_called()

    def test_stale_packages_or_unverified_install_stop_before_services(self):
        self.deps.return_value = dict(ready=False, can_install=True, packages=("kscreen",))
        plan = setup.check()
        self.deps.return_value["packages"] = ("other",)
        with self.assertRaisesRegex(RuntimeError, "changed"):
            setup.apply(plan)
        self.install.assert_not_called()
        self.install.return_value = {"ready": False}
        with self.assertRaisesRegex(RuntimeError, "still missing"):
            setup.apply(setup.check())
        self.manager.assert_not_called()

    def test_load_xpad_only_for_an_unbound_interface(self):
        self.pad.update(xpad_candidate=True, gamepads=[], drivers=[])
        def bind(*args, **kwargs):
            self.pad.update(xpad_candidate=False, gamepads=["event13"], drivers=["xpad"])
        with patch.object(subprocess, "run", side_effect=bind) as run:
            self.assertTrue(setup.apply(setup.check()).ready)
            run.assert_called_once_with(["/usr/bin/pkexec", "/usr/bin/modprobe", "xpad"],
                                        check=True, stdin=subprocess.DEVNULL)

    def test_failed_verification_restores_prior_configuration_and_services(self):
        old = "WAKE_DISPLAY=1\n"
        config.CONFIG.write_text(old)
        self.manager.side_effect = None  # New unit never reaches active.
        with self.assertRaisesRegex(RuntimeError, "Post-install"):
            setup.apply(setup.check())
        self.assertFalse(self.target.exists())
        self.assertEqual(config.CONFIG.read_text(), old)
        self.manager.assert_any_call("disable", session.UNIT)
        self.manager.assert_any_call("stop", session.UNIT)

    def test_rollback_finishes_before_a_companion_save_can_write(self):
        config.CONFIG.write_text("WAKE_DISPLAY=1\n")
        session.STEAM_HOOK.touch(mode=0o700)  # Setup must change the Steam preference.
        self.manager.side_effect = None  # Force rollback after configuration.
        processes = []
        replace = os.replace
        script = """
from pathlib import Path
import sys
from src.button_buddy import config
config.CONFIG = Path(sys.argv[1])
print('ready', flush=True)
config.save({'RESUME_DELAY': '29'})
print('saved', flush=True)
"""

        def during_rollback(source, destination):
            if Path(source).name.startswith("config.before-setup-"):
                process = subprocess.Popen([sys.executable, "-c", script, str(config.CONFIG)],
                                           cwd=config.ROOT, text=True,
                                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                processes.append(process)
                self.addCleanup(lambda: process.kill() if process.poll() is None else None)
                self.assertEqual(process.stdout.readline().strip(), "ready")
                self.assertFalse(select.select([process.stdout], [], [], 0.1)[0],
                                 "A companion wrote settings before setup rollback completed")
            return replace(source, destination)

        with patch.object(setup.os, "replace", side_effect=during_rollback):
            with self.assertRaisesRegex(RuntimeError, "Post-install"):
                setup.apply(setup.check())
        self.assertEqual(len(processes), 1)
        stdout, stderr = processes[0].communicate(timeout=5)
        self.assertEqual(processes[0].returncode, 0, stderr)
        self.assertEqual(stdout.strip(), "saved")
        self.assertEqual(config.load()["WAKE_DISPLAY"], "1")
        self.assertEqual(config.load()["RESUME_DELAY"], "29")

    def test_nonzero_systemctl_with_missing_unit_is_distinct_from_no_manager(self):
        self.unit.side_effect = None
        with patch.object(subprocess, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 4, stdout="LoadState=not-found\n")
            self.assertEqual(self.real_unit("x"), {"LoadState": "not-found"})
            run.return_value = subprocess.CompletedProcess([], 1, stdout="")
            self.assertEqual(self.real_unit("x"), {})

    real_unit = staticmethod(setup._unit)

    def test_repair_preserves_explicit_connect_even_without_guide(self):
        self.states[reconnect.UNIT].update(LoadState="loaded", UnitFileState="disabled", ActiveState="inactive")
        previous = reconnect.unit_text(self.pad["id"], "connect")
        self.target.write_text(previous)
        self.guide.side_effect = ValueError("No Guide")
        plan = setup.check()
        self.assertEqual(plan.trigger, "connect")
        result = setup.apply(plan)
        self.assertTrue(result.ready)
        self.assertIn("automatic TV refresh", result.summary())
        self.assertEqual(self.target.read_text(), reconnect.unit_text(self.pad["id"], "connect", self.pad["port"]))
        self.guide.assert_not_called()
        self.assertFalse(setup.check().watcher)

    def test_stale_preferences_require_another_review(self):
        plan = setup.check()
        config.save({"RESUME_DELAY": "9"})
        with self.assertRaisesRegex(RuntimeError, "changed"):
            setup.apply(plan)
        self.manager.assert_not_called()

    def test_never_activate_saved_mode_cycle_during_repair(self):
        config.CONFIG.write_text("REFRESH_DISPLAY_MODE=1\n")
        self.assertIn("soundbar", setup.check().summary())
        self.assertTrue(setup.check().blockers)
        self.service.assert_not_called()
