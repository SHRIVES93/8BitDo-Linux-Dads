"""Ask what happened on the chosen hardware without inferring physical results."""
from tkinter import filedialog, ttk

from .. import verification

from .components import CYAN, INK, MINT, WARN, button, message, row


# These are dated user observations, not journal-proven wake-source reports.
CHECKS = (
    ("input", "Controller input", "Can you control Steam with your selected controller?",
     "Choose Launch Steam Big Picture, then try the controller's buttons and sticks in Steam. "
     "A connected receiver or detected input node does not answer this check.",
     "Check that the controller is powered on, connected to the selected adapter and in the correct mode. "
     "Go Back to TV & Steam and choose Check again to inspect driver and input readiness."),
    ("trigger", "TV trigger while awake", "Does your controller's TV trigger bring the picture back?",
     "Keep the PC awake for this check. Test screen refresh is a separate diagnostic: "
     "it briefly blanks every screen and can interrupt HDMI audio, but cannot confirm the controller trigger.",
     "If Test screen refresh works but the controller trigger does not, reconnect the controller and try the "
     "configured trigger again. An optional Xbox/Guide/Home + X shortcut also needs its Steam Input mapping."),
    ("wake", "Controller wake", "Did this controller wake the PC from suspend?",
     "Save your work. With a USB receiver, leave it plugged in and turn the controller off before each test. "
     "With PC Bluetooth, stay connected until the PC sleeps, then turn the controller off if needed. "
     "To turn off a Nintendo Switch Online controller, tap SYNC once "
     "and release it. Holding it starts pairing. Choose Try suspend and confirm. After 15 seconds asleep "
     "(20 for a docked Pro 3), "
     "turn the controller back on in the same mode. Keep a keyboard or power button available. "
     "If you needed that fallback, answer No. If you did not attempt a controller wake, choose Not tested.",
     "If the PC stayed asleep, use the keyboard or power button to return. Go Back to the USB wake step to "
     "recheck this adapter. If its saved wake settings are on, check USB wake support in your PC's BIOS/UEFI. "
     "PudgyPad cannot change firmware settings or add wake support to a receiver."),
    ("picture", "Picture after resume", "After that suspend test, did the TV picture return?",
     "Check this after the PC resumes, even if you used a keyboard or power button to wake it. "
     "A picture returning does not establish that the controller woke the PC. Choose Not tested if you "
     "did not suspend and resume.",
     "Check the TV's selected input. With the PC awake, try Test screen refresh. If that restores the "
     "picture, go Back to TV & Steam to review the configured trigger. Report PC wake separately."),
    ("audio", "Sound after resume", "After the same test, did sound return through the expected output?",
     "Play a game or another familiar sound after resume. Check the TV or soundbar you intended to use. "
     "Choose Not tested if you did not check audio after suspending and resuming.",
     "Check mute, volume and the selected audio output in your desktop and TV or soundbar. "
     "A working picture does not confirm HDMI audio. Avoid changing display resolution as an automatic repair."),
)
ANSWERS = {None: "Not tested", "yes": "Worked — you confirmed", "no": "Did not work — you reported",
           "skip": "Not tested"}


class SetupOutcomes:
    """A short question sequence, scoped to one explicit device and setup attempt."""

    def __init__(self, quick, parent):
        self.quick, self.app = quick, quick.app
        self.target = None
        self.saved = {}
        self.storage_notice = ""
        self.answers = dict.fromkeys(key for key, *_ in CHECKS)
        self.index = 0
        self.completed = False
        self._poll = None
        self._history_poll = None
        self._history_job = None
        self._history_mutation = False
        self._generation = 0
        self._unsaved = set()
        self.pane = ttk.Frame(parent)
        self.pane.pack(fill="both", expand=True)
        self.pane.bind("<Destroy>", self._destroy)
        self.pane.bind("<Map>", self._shown)
        message(self.pane, "Run these tests on the TV or monitor you’ll play on. Check the picture and sound "
                "there, then record what happened. You can correct an answer or leave a check untested.")
        self.context = self._label(CYAN)
        actions = row(self.pane)
        self.play = button(actions, "Launch Steam Big Picture", lambda: self.run_action("input"), True)
        self.refresh_button = button(actions, "Test screen refresh", lambda: self.run_action("display"))
        self.suspend_button = button(actions, "Try suspend", lambda: self.run_action("suspend"))
        self.export_button = button(row(self.pane), "Save selected diagnostics", self.export_report)
        self.progress = self._label(CYAN)
        self.question = self._label(INK)
        self.question.configure(font=("sans", 13, "bold"))
        self.instructions = self._label(INK)
        answers = row(self.pane)
        self.yes = button(answers, "Yes, it worked", lambda: self.answer("yes"), True)
        self.no = button(answers, "No, it didn't", lambda: self.answer("no"))
        self.untested = button(answers, "Not tested", lambda: self.answer("skip"))
        self.feedback = self._label(MINT)
        navigation = row(self.pane)
        self.previous = button(navigation, "Previous check", lambda: self.move(-1))
        self.next = button(navigation, "Next check", lambda: self.move(1))
        self.summary = self._label(CYAN)
        message(self.pane, "Your dated observations are saved privately on this PC. Relevant setup changes require a retest. "
                "These are separate from a formal hardware report and do not certify a firmware wake source.")
        self.refresh()

    def _label(self, color):
        label = ttk.Label(self.pane, wraplength=650, justify="left", foreground=color)
        label.pack(fill="x", pady=5)
        label.bind("<Configure>", lambda event: label.configure(wraplength=max(160, event.width - 4)))
        return label

    def reset(self, target):
        self._cancel_history()
        self._generation += 1
        self.target = dict(target) if target else None
        self.answers = dict.fromkeys(key for key, *_ in CHECKS)
        self.index = 0
        self.completed = False
        self.storage_notice = ""
        self.saved = {}
        self._unsaved = set()
        self.refresh()
        self.recheck()

    def _shown(self, event):
        if event.widget == self.pane:
            self.recheck()

    def recheck(self):
        """Refresh live context on entry or after a trial, never on every redraw."""
        if self.target and self._history_job is None:
            target = self.target.copy()
            self._history(lambda: verification.latest(target), self._adopt_history)

    def _adopt_history(self, records):
        self.saved = records.copy()
        if not self._unsaved:
            self.storage_notice = ""
        for key in self.answers:
            if key not in self._unsaved:
                item = records.get(key)
                self.answers[key] = item["answer"] if item and not item["stale"] else None

    def _history(self, work, done, *, mutation=False):
        # Passive widget previews deliberately have no worker and must not scan
        # the host or write preferences. The launched app always supplies one.
        if self.app.worker is None:
            return False
        generation = self._generation
        future = self.app.worker.submit(work)
        self._history_job = future
        self._history_mutation = mutation
        self._controls()

        def finish():
            self._history_poll = None
            if generation != self._generation or self._history_job is not future:
                return
            if not future.done():
                self._history_poll = self.app.root.after(100, finish)
                return
            self._history_job = None
            self._history_mutation = False
            try:
                done(future.result())
            except (OSError, ValueError, RuntimeError) as exc:
                self.storage_notice = "Saved observations could not be checked or updated: " + str(exc)
                # A previously fresh record cannot remain current after an
                # unavailable probe. Keep its date and history for review.
                self.saved = {key: {**item, "stale": True} for key, item in self.saved.items()}
                for key in self.answers:
                    if key not in self._unsaved:
                        self.answers[key] = None
            self.refresh()

        finish()
        return True

    def _cancel_history(self):
        if self._history_job is not None:
            if not self._history_mutation:
                self._history_job.cancel()
            self._history_job = None
            self._history_mutation = False
        if self._history_poll is not None:
            self.app.root.after_cancel(self._history_poll)
            self._history_poll = None

    def refresh(self):
        target = self.target
        if target:
            location = ("USB " + target["port"]) if target.get("port") else target.get("adapter", "")
            self.context.configure(text=f"Testing: {target['name']}" + (f" · {location}" if location else ""))
            if not self._available():
                self.context.configure(text=f"{target['name']} is not currently available for this setup. "
                                       "Return to Devices and refresh or choose another device.")
        else:
            self.context.configure(text="Choose a device at the start of Home to record its test results.")
        key, title, question, instructions, advice = CHECKS[self.index]
        self.progress.configure(text=f"Check {self.index + 1} of {len(CHECKS)} · {title}")
        self.question.configure(text=question)
        if key == "trigger":
            plan = self.quick.plan
            if plan and plan.ready:
                instructions = plan.instruction + "\n\n" + instructions
            else:
                instructions = ("A controller TV trigger has not been verified by this setup. Go Back to TV & Steam "
                                "to configure it, or choose Not tested. If you already use a separate shortcut, "
                                "test that shortcut yourself.\n\n" + instructions)
        self.instructions.configure(text=instructions)
        answer = self.answers[key]
        feedback = "Choose an answer after you try this check." if answer is None else "Your answer: " + ANSWERS[answer] + "."
        if answer == "no":
            feedback += "\n\n" + advice
        elif key == "wake" and answer == "yes":
            feedback += " This records your observation; it does not identify the wake source in system logs."
        saved = self.saved.get(key)
        if saved:
            feedback += "\nRecorded " + saved["date"][:19].replace("T", " ") + " UTC."
            if saved["stale"]:
                feedback += " Relevant setup changed or could not be verified; retest this check. The earlier result remains in history."
        if self._history_job is not None:
            feedback += "\nChecking or saving the selected connection's observations…"
        if self.storage_notice:
            feedback += "\nHistory: " + self.storage_notice
        self.feedback.configure(text=feedback, foreground=WARN if answer == "no" else MINT)
        lines = ["Setup guide finished. Your observations:" if self.completed else "Your observations so far:"]
        lines.extend(f"{title}: {ANSWERS[self.answers[key]]}" for key, title, *_ in CHECKS)
        if self.quick.wake_failure:
            lines.append("Last wake setup attempt: " + self.quick.wake_failure)
        lines.append("Finish setup applies no further changes and does not turn untested checks into passes.")
        self.summary.configure(text="\n".join(lines))
        self._controls()

    def _available(self):
        current = self.quick.target
        return bool(self.target and current and self.quick.target_connected and all(
            self.target.get(key) == current.get(key) for key in ("key", "port", "id", "adapter", "hubs")))

    def _controls(self):
        idle = not self.app.busy and self._history_job is None
        enabled = self._available() and idle
        for control in (self.play, self.refresh_button, self.suspend_button, self.yes, self.no, self.untested):
            control.state(["!disabled" if enabled else "disabled"])
        self.previous.state(["!disabled" if enabled and self.index > 0 else "disabled"])
        self.next.state(["!disabled" if enabled and self.index < len(CHECKS) - 1 else "disabled"])
        self.export_button.state(["!disabled" if self.target and idle else "disabled"])

    def answer(self, value):
        if self.app.busy or self._history_job is not None or not self._available():
            return
        if value not in ("yes", "no", "skip"):
            raise ValueError("Choose Yes, No or Not tested.")
        key = CHECKS[self.index][0]
        self.answers[key] = value
        self._save_answers({key: value})
        self.completed = False
        self.refresh()

    def _save_answers(self, answers):
        self._unsaved.update(answers)
        target = self.target.copy()

        def saved(items):
            for item in items:
                self.saved[item["check"]] = {**item, "stale": not item["context"]["complete"]}
                self._unsaved.discard(item["check"])
            self.storage_notice = ""

        if not self._history(lambda: verification.record_many(target, answers), saved, mutation=True):
            self.storage_notice = "This answer was not saved: the background worker is unavailable."

    def export_report(self):
        if self.app.busy or self._history_job is not None or not self.target:
            return
        path = filedialog.asksaveasfilename(parent=self.app.root, title="Save selected diagnostics for review",
                                           initialfile="button-buddy-support.json", defaultextension=".json")
        if path:
            target = self.target.copy()
            self.app.run("Saving selected diagnostics", lambda: verification.write_report(target, path),
                         lambda _: self.app.notice("Saved locally. Review the file before sharing; nothing was uploaded."))
            self._watch_action()

    def move(self, offset):
        if self.app.busy or self._history_job is not None or not self._available():
            return
        self.index = max(0, min(len(CHECKS) - 1, self.index + offset))
        self.refresh()

    def finish(self):
        self.completed = True
        self.refresh()

    def run_action(self, action):
        if self.app.busy or self._history_job is not None or not self._available():
            return
        operation = {"input": self.quick.launch, "display": self.app.test_refresh,
                     "suspend": self.app.try_suspend}[action]
        if not operation():
            return
        # Starting a new trial invalidates earlier observations for that trial.
        # A command completing, failing or returning after suspend never sets Yes.
        keys = {"input": ("input",), "display": ("trigger", "picture", "audio"),
                "suspend": ("wake", "picture", "audio")}[action]
        for key in keys:
            self.answers[key] = None
        self._save_answers(dict.fromkeys(keys, "skip"))
        self.completed = False
        self.refresh()
        if self._poll is not None:
            self.app.root.after_cancel(self._poll)
        self._watch_action()

    def _watch_action(self):
        self._poll = None
        self._controls()
        if self.app.busy:
            self._poll = self.app.root.after(100, self._watch_action)

    def _destroy(self, event):
        if event.widget == self.pane:
            self._generation += 1
            self._cancel_history()
            if self._poll is not None:
                self.app.root.after_cancel(self._poll)
                self._poll = None
