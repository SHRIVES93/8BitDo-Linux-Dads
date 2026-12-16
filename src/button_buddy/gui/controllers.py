"""Visual controller labels with an explicit handoff to hardware setup."""
import tkinter as tk
from tkinter import messagebox, ttk

from .. import ROOT, controller_catalog as catalog, controller_profiles as profiles
from .components import CYAN, INK, MINT, MUTED, PANEL, WARN, ScrollablePage, button, message, row
from .quick_setup import QuickSetup


PLAYERS = ("No preference", "Player 1", "Player 2", "Player 3", "Player 4")
FILTERS = {"All": None, "Verified": True, "Unverified": False}


def _finish(model, colorway):
    return next((option for option in model["colorways"] if option["id"] == colorway), {})


class ControllerHome:
    """Keep names and colors separate from connection identity and Steam order."""

    def __init__(self, app):
        self.app = app
        self.phase = "catalog"
        self.records, self.revision = [], None
        self.active_id = self.editing_id = None
        self.model_id = "unknown"
        self.binding = None
        self.images = {}
        self.controls = []
        self.cards = {}
        self.page_number = 0
        self.query = tk.StringVar(master=app.root)
        self.filter = tk.StringVar(master=app.root, value="All")
        self.colorway = tk.StringVar(master=app.root)
        self.nickname = tk.StringVar(master=app.root)
        self.color = tk.StringVar(master=app.root, value="mint")
        self.player = tk.StringVar(master=app.root, value=PLAYERS[0])
        self.steam_player = tk.StringVar(master=app.root, value=PLAYERS[1])
        self.pane = ttk.Frame(app.home)
        self.pane.pack(fill="both", expand=True)
        self.heading_area = ttk.Frame(self.pane)
        self.heading_area.pack(fill="x")
        self.eyebrow = ttk.Label(self.heading_area, foreground=CYAN, font=("sans", 10, "bold"))
        self.eyebrow.pack(anchor="w", pady=(4, 12))
        self.heading = ttk.Label(self.heading_area, font=("sans", 22, "bold"), wraplength=650)
        self.heading.pack(fill="x")
        self.heading.bind("<Configure>", lambda e: self.heading.configure(wraplength=max(160, e.width - 4)))
        self.subtitle = ttk.Label(self.heading_area, foreground=MUTED, wraplength=650)
        self.subtitle.pack(fill="x", pady=(12, 16))
        self.subtitle.bind("<Configure>", lambda e: self.subtitle.configure(wraplength=max(160, e.width - 4)))
        self.footer = ttk.Frame(self.pane)
        self.footer.pack(side="bottom", fill="x", pady=(14, 0))
        self.back = button(self.footer, "Back", self.go_back)
        self.next = ttk.Button(self.footer, style="Primary.TButton", command=self.forward)
        self.next.pack(side="right")
        self.problem = ttk.Label(self.pane, foreground=WARN, wraplength=650, justify="left")
        self.reload_button = ttk.Button(self.pane, text="Reload controller labels (discard edits)", command=self.reload)
        self.content = ScrollablePage(self.pane, padding=(0, 4))
        self.content.pack(fill="both", expand=True)
        self.body = self.content.content
        self.setup_area = ttk.Frame(self.pane)
        self.quick = QuickSetup(app, parent=self.setup_area, on_target=self.link_target,
                                on_home=self.show_library, on_back=self.show_library,
                                on_open=self.open_setup)
        self.quick.pane.pack(fill="both", expand=True)
        self.query.trace_add("write", self._search_changed)
        self.filter.trace_add("write", self._search_changed)
        self.colorway.trace_add("write", self._finish_changed)
        self.content.canvas.bind("<Configure>", self._catalog_size, add="+")
        self.reload()

    def _error(self, error):
        self.problem.configure(text=str(error))
        self.problem.pack(fill="x", before=self.content, pady=5)
        self.reload_button.pack(anchor="w", before=self.content, pady=5)
        self.app.notice("Controller labels were not changed. Review the message or reload to try again.")
        self.app.zoom.collect(self.pane)

    def _clear_error(self):
        self.problem.pack_forget()
        self.reload_button.pack_forget()

    def reload(self):
        if self.app.busy:
            return
        try:
            self.records, self.revision = profiles.snapshot()
        except (ValueError, OSError) as exc:
            self.records, self.revision = [], None
            self.new_controller()
            self._error(exc)
            return
        self._clear_error()
        self.active_id = self.editing_id = None
        if self.records:
            self.show_library()
        else:
            self.new_controller()

    def _remember_saved(self, saved, revision):
        """Use the committed result; a failed second read must not repeat a write."""
        self.revision = revision
        if any(item["id"] == saved["id"] for item in self.records):
            self.records = [saved if item["id"] == saved["id"] else item for item in self.records]
        else:
            self.records.append(saved)

    def _record(self, identity=None):
        return next((item for item in self.records if item["id"] == (identity or self.active_id)), None)

    def _screen(self, phase, eyebrow, heading, subtitle):
        self.phase = phase
        self.setup_area.pack_forget()
        self.content.pack(fill="both", expand=True)
        self.heading_area.pack(fill="x", before=self.content)
        self.footer.pack(side="bottom", fill="x", pady=(14, 0))
        self.eyebrow.configure(text=eyebrow)
        self.heading.configure(text=heading)
        self.subtitle.configure(text=subtitle)
        for child in self.body.winfo_children():
            child.destroy()
        self.controls = []
        self.cards = {}
        self.content.canvas.yview_moveto(0)
        self.content.canvas.xview_moveto(0)

    def _ready(self):
        self.app.zoom.collect(self.pane)
        self.navigation()
        self.content.schedule_layout()

    def navigation(self):
        if self.phase == "setup":
            self.quick.navigation()
            return
        self.next.configure(text={"catalog": "Continue", "identity": "Save changes" if self.editing_id else "Save & connect",
                                  "library": "Add a controller", "steam": "Done"}[self.phase])
        self.back.state(["disabled" if self.app.busy or self.phase == "library" or
                         (self.phase == "catalog" and not self.records and not self.editing_id) else "!disabled"])
        ready = self.phase != "catalog" or bool(self.model_id)
        if self.phase == "identity" and self.revision is None:
            ready = False
        self.next.state(["!disabled" if ready and not self.app.busy else "disabled"])
        self.reload_button.state(["disabled" if self.app.busy else "!disabled"])
        for control in self.controls:
            if control.winfo_exists():
                control.state(["disabled" if self.app.busy else "!disabled"])
        for card in self.cards.values():
            card.state(["disabled" if self.app.busy else "!disabled"])

    def _button(self, parent, title, action, primary=False):
        control = button(parent, title, action, primary)
        self.controls.append(control)
        return control

    def picture(self, model_id, colorway=None, *, small=False):
        item = catalog.get(model_id)
        photo = _finish(item, colorway).get("image") or item["image"]
        key = (photo, small)
        if key in self.images:
            return self.images[key]
        if not photo:
            return self.app.poses["setup"]
        try:
            image = tk.PhotoImage(master=self.app.root, file=str(ROOT / photo))
            if small:
                image = image.subsample(2)
        except (tk.TclError, OSError):
            return self.app.poses["setup"]
        self.images[key] = image
        self.app.zoom.register_images((image,))
        return image

    @staticmethod
    def suggested_name(model_id):
        return catalog.get(model_id)["name"].removeprefix("8BitDo ")[:80]

    def new_controller(self):
        if self.app.busy:
            return
        self.editing_id = self.active_id = None
        self.binding = None
        self.model_id = ""
        self.nickname.set("")
        self.colorway.set("")
        self.color.set("mint")
        self.player.set(PLAYERS[0])
        self.query.set("")
        self.filter.set("All")
        self.page_number = 0
        self.show_catalog()

    def show_catalog(self):
        if self.app.busy:
            return
        self._screen("catalog", "1 · YOUR CONTROLLER", "Which controller do you have?",
                     "Verified models have a recorded hardware test. Check your own connection during setup.")
        search = row(self.body)
        ttk.Label(search, text="Find your model").pack(side="left", padx=(0, 16))
        self.search_entry = ttk.Entry(search, textvariable=self.query)
        self.search_entry.pack(side="left", fill="x", expand=True)
        self.controls.append(self.search_entry)
        self.filter_menu = ttk.Combobox(search, values=tuple(FILTERS), textvariable=self.filter,
                                        state="readonly", width=13)
        self.filter_menu.pack(side="left", padx=(12, 0))
        self.controls.append(self.filter_menu)
        self.card_area = ttk.Frame(self.body)
        self.card_area.pack(fill="x")
        self.card_area.columnconfigure((0, 1), weight=1, uniform="controller")
        pager = row(self.body)
        self.previous_page = self._button(pager, "Previous models", lambda: self.turn_page(-1))
        self.page_label = ttk.Label(pager, foreground=MUTED)
        self.page_label.pack(side="left", padx=8)
        self.more_page = self._button(pager, "More models", lambda: self.turn_page(1))
        self._button(row(self.body), "I’m not sure / another controller", lambda: self.choose_model("unknown"))
        self.model_details = ttk.Label(self.body, foreground=MUTED, wraplength=650, justify="left")
        self.model_details.pack(fill="x", pady=8)
        self.model_details.bind("<Configure>", lambda e: self.model_details.configure(wraplength=max(160, e.width - 4)))
        self.draw_cards()

    def _search_changed(self, *_args):
        self.page_number = 0
        if self.phase == "catalog" and hasattr(self, "card_area") and self.card_area.winfo_exists():
            self.draw_cards()

    def turn_page(self, delta):
        if self.app.busy:
            return
        self.page_number += delta
        self.draw_cards()
        self.content.canvas.yview_moveto(0)

    def draw_cards(self):
        if self.phase != "catalog":
            return
        for child in self.card_area.winfo_children():
            child.destroy()
        self.cards = {}
        items = catalog.search(self.query.get(), verified=FILTERS[self.filter.get()])
        pages = max(1, (len(items) + 5) // 6)
        self.page_number = max(0, min(pages - 1, self.page_number))
        compact = self.content.canvas.winfo_height() < self.app.zoom.scaled(340)
        for index, item in enumerate(items[self.page_number * 6:self.page_number * 6 + 6]):
            identity = item["id"]
            chosen = identity == self.model_id
            title = ("Selected · " if chosen else "") + item["name"]
            if item["verified"]:
                title += "\n✓ Verified"
            card = ttk.Button(self.card_area, text=title,
                              image=self.picture(identity, small=compact), compound="top", width=-27,
                              style="Selected.Card.TButton" if chosen else "Card.TButton",
                              command=lambda key=identity: self.choose_model(key))
            card.grid(row=index // 2, column=index % 2, sticky="nsew", padx=(0, 10), pady=(0, 12))
            self.cards[identity] = card
        if not items:
            message(self.card_area, "No matching model. Try another name or switch the filter to All.")
        self.page_label.configure(text=f"{self.page_number + 1} of {pages} · {len(items)} models")
        self.previous_page.state(["!disabled" if self.page_number and not self.app.busy else "disabled"])
        self.more_page.state(["!disabled" if self.page_number < pages - 1 and not self.app.busy else "disabled"])
        self._selected_details()
        self._ready()
        # navigation deliberately does not override a pager's boundary.
        self.previous_page.state(["!disabled" if self.page_number and not self.app.busy else "disabled"])
        self.more_page.state(["!disabled" if self.page_number < pages - 1 and not self.app.busy else "disabled"])

    def _catalog_size(self, _event=None):
        if self.phase != "catalog":
            return
        compact = self.content.canvas.winfo_height() < self.app.zoom.scaled(340)
        style = ttk.Style(self.app.root)
        style.configure("Card.TButton", wraplength=self.app.zoom.scaled(270))
        for key, card in self.cards.items():
            card.configure(image=self.picture(key, small=compact))

    def _selected_details(self):
        item = catalog.get(self.model_id)
        text = ""
        if self.model_id:
            text = f"{item['name']}\n{item.get('connection_note', '')}\n{item.get('evidence', 'Not personally tested')}"
        self.model_details.configure(text=text)

    def choose_model(self, identity):
        if self.app.busy:
            return
        old = self.suggested_name(self.model_id) if self.model_id else ""
        model = catalog.get(identity)["id"]
        if model != self.model_id:
            self.colorway.set("")
        self.model_id = model
        if not self.nickname.get() or self.nickname.get() == old:
            self.nickname.set(self.suggested_name(self.model_id))
        self.draw_cards()
        self.app.notice("Controller selected. Continue to give it a name and color.")

    def _finish_changed(self, *_args):
        if self.phase == "identity":
            self.preview.configure(image=self.picture(self.model_id, self.colorway.get(), small=True))

    def show_identity(self):
        self._screen("identity", "2 · MAKE IT YOURS", "Make it yours.",
                     "A familiar name and color make every controller easy to find.")
        header = row(self.body)
        model = catalog.get(self.model_id)
        self.preview = ttk.Label(header, image=self.picture(self.model_id, self.colorway.get(), small=True))
        self.preview.pack(side="left", padx=(0, 20))
        ttk.Label(header, text=model["name"], font=("sans", 12, "bold"),
                  wraplength=540, justify="left").pack(side="left", fill="x", expand=True)
        if model["colorways"]:
            ttk.Label(self.body, text="Colorway or edition (optional)", font=("sans", 11, "bold")).pack(
                anchor="w", pady=(12, 6))
            finishes = ttk.Frame(self.body)
            finishes.pack(anchor="w")
            for index, option in enumerate(({"id": "", "name": "Unspecified"}, *model["colorways"])):
                choice = ttk.Radiobutton(finishes, text=option["name"], value=option["id"], variable=self.colorway)
                choice.grid(row=index // 2, column=index % 2, sticky="w", padx=(0, 18), pady=4)
                self.controls.append(choice)
        ttk.Label(self.body, text="Name", font=("sans", 11, "bold")).pack(anchor="w", pady=(18, 8))
        self.name_entry = ttk.Entry(self.body, textvariable=self.nickname)
        self.name_entry.pack(fill="x")
        self.controls.append(self.name_entry)
        ttk.Label(self.body, text="Color in PudgyPad", font=("sans", 11, "bold")).pack(anchor="w", pady=(18, 8))
        colors = ttk.Frame(self.body)
        colors.pack(anchor="w")
        for index, (name, color) in enumerate(profiles.COLORS.items()):
            group = ttk.Frame(colors)
            group.grid(row=index // 3, column=index % 3, sticky="w", padx=(0, 20), pady=6)
            ttk.Label(group, text="●", foreground=color, font=("sans", 20)).pack(side="left", padx=(0, 6))
            choice = ttk.Radiobutton(group, text=name.title(), value=name, variable=self.color)
            choice.pack(side="left")
            self.controls.append(choice)
        message(self.body, "This color labels the controller in the app. It does not change its lights.")
        ttk.Label(self.body, text="Preferred player", font=("sans", 11, "bold")).pack(anchor="w", pady=(12, 8))
        self.player_menu = ttk.Combobox(self.body, values=PLAYERS, textvariable=self.player, state="readonly", width=22)
        self.player_menu.pack(anchor="w")
        self.controls.append(self.player_menu)
        message(self.body, "Steam decides the actual controller order. After saving, you can check it in Steam "
                "and record which player this controller uses.")
        bar = row(self.body)
        self._button(bar, "Change model", self.show_catalog)
        if self.editing_id:
            self._button(bar, "Forget linked connection", self.forget_binding)
            self._button(row(self.body), "Remove controller label", self.remove)
        if self.binding:
            message(self.body, "A connection is linked to this label. USB links identify a receiver at a port, "
                    "not a unique physical controller. Choose Set up connection to link a different device.")
        self._ready()

    def edit(self, identity):
        if self.app.busy:
            return
        item = self._record(identity)
        if item is None:
            return
        self.active_id = self.editing_id = identity
        self.model_id, self.binding = item["model_id"], item["binding"]
        self.colorway.set(item["colorway"] or "")
        self.nickname.set(item["nickname"])
        self.color.set(item["color"])
        self.player.set(PLAYERS[item["preferred_player"] or 0])
        self.show_identity()

    def save(self):
        if self.app.busy or self.revision is None:
            return
        changes = dict(model_id=self.model_id, colorway=self.colorway.get() or None,
                       nickname=self.nickname.get().strip(), color=self.color.get(),
                       preferred_player=PLAYERS.index(self.player.get()) or None, binding=self.binding)
        editing = bool(self.editing_id)
        try:
            saved, revision = profiles.save(changes, profile_id=self.editing_id,
                                             expected_revision=self.revision, blocking=False)
        except (ValueError, OSError) as exc:
            self._error(exc)
            return
        self._remember_saved(saved, revision)
        self.active_id = self.editing_id = saved["id"]
        self._clear_error()
        self.app.notice("Controller label saved. No hardware settings changed.")
        if editing:
            self.show_library()
        else:
            self.start_setup(saved["id"])

    def forget_binding(self):
        if self.app.busy:
            return
        self.binding = None
        self.show_identity()
        self.app.notice("Connection will be forgotten when you save. Hardware settings are unchanged.")

    def remove(self):
        if self.app.busy or not self.editing_id or not messagebox.askyesno(
                "Remove this controller label?", "Remove its name, color and player observations? "
                "This leaves hardware and Steam settings unchanged.", parent=self.app.root, default="no"):
            return
        try:
            self.revision = profiles.delete(self.editing_id, expected_revision=self.revision, blocking=False)
        except (ValueError, OSError) as exc:
            self._error(exc)
            return
        self.records = [item for item in self.records if item["id"] != self.editing_id]
        self.active_id = self.editing_id = None
        self._clear_error()
        self.show_library()

    def show_library(self):
        if self.app.busy:
            return
        if not self.records:
            self.new_controller()
            return
        self._screen("library", "YOUR CONTROLLERS", "Pick up. Play.", "Your controllers, just the way you know them.")
        for item in self.records:
            card = ttk.Frame(self.body, style="Card.TFrame", padding=16)
            card.pack(fill="x", pady=(0, 12))
            top = ttk.Frame(card, style="Card.TFrame")
            top.pack(fill="x")
            model = catalog.get(item["model_id"])
            finish = _finish(model, item["colorway"])
            photo = self.picture(item["model_id"], item["colorway"])
            ttk.Label(top, image=photo, background=PANEL).pack(side="left", padx=(0, 20))
            details = ttk.Frame(top, style="Card.TFrame")
            details.pack(side="left", fill="x", expand=True)
            ttk.Label(details, text="● " + item["nickname"], background=PANEL,
                      foreground=profiles.COLORS[item["color"]], font=("sans", 16, "bold"),
                      wraplength=480).pack(anchor="w")
            title = model["name"] + (" · " + finish["name"] if finish else "")
            if model["verified"]:
                title += "\n✓ Verified"
            ttk.Label(details, text=title, background=PANEL,
                      wraplength=480, justify="left").pack(anchor="w", pady=(10, 6))
            player = f"Player {item['preferred_player']} preferred" if item["preferred_player"] else "No player preference"
            ttk.Label(details, text=f"{item['color'].title()} · {player}", background=PANEL,
                      foreground=MUTED).pack(anchor="w")
            steam = "Steam player · Not checked"
            if item["steam_player"]:
                steam = (f"Steam player · Last checked as Player {item['steam_player']}\n"
                         f"Confirmed by you · {item['steam_confirmed_at']} (UTC)")
            ttk.Label(details, text=steam, background=PANEL, foreground=MUTED,
                      wraplength=480, justify="left").pack(anchor="w", pady=8)
            bar = ttk.Frame(card, style="Card.TFrame")
            bar.pack(fill="x", pady=(12, 0))
            key = item["id"]
            self._button(bar, "Set up connection", lambda key=key: self.start_setup(key), True)
            self._button(bar, "Edit", lambda key=key: self.edit(key))
            self._button(bar, "Steam player", lambda key=key: self.show_steam(key))
        self._button(row(self.body), "Open Steam Big Picture", self.quick.launch)
        self._button(row(self.body), "Reload controller labels", self.reload)
        message(self.body, "Need to tinker? Customize has individual settings. Troubleshoot has device details, "
                "system checks and recovery tools.")
        self._ready()

    def show_steam(self, identity):
        if self.app.busy:
            return
        item = self._record(identity)
        if item is None:
            return
        self.active_id = identity
        self._screen("steam", "STEAM PLAYER", "Check your player in Steam.", item["nickname"])
        message(self.body, "PudgyPad cannot read or change Steam’s live controller order. A preferred player "
                "is your own label. The check below records what you observe, with a date.")
        self._button(row(self.body), "Open Steam Big Picture", self.quick.launch, True)
        message(self.body, "In Steam’s Controller settings, identify this controller by testing its buttons. "
                "For a game, check Reorder Controllers in the Steam overlay when that option is available. "
                "The order can change after reconnecting or starting another game.")
        self.steam_player.set(PLAYERS[item["steam_player"] or item["preferred_player"] or 1])
        menu = ttk.Combobox(self.body, values=PLAYERS[1:], textvariable=self.steam_player, state="readonly", width=22)
        menu.pack(anchor="w", pady=12)
        self.controls.append(menu)
        self._button(row(self.body), "I checked this in Steam", self.confirm_player, True)
        self._button(row(self.body), "Clear previous check", lambda: self.confirm_player(clear=True))
        self.steam_status = ttk.Label(self.body, foreground=MUTED, wraplength=600)
        self.steam_status.pack(fill="x", pady=12)
        self._steam_status()
        self._ready()

    def _steam_status(self):
        item = self._record()
        text = "Not checked in Steam."
        if item and item["steam_player"]:
            text = f"Last checked as Player {item['steam_player']} · Confirmed by you · {item['steam_confirmed_at']} (UTC)"
        self.steam_status.configure(text=text)

    def confirm_player(self, clear=False):
        if self.app.busy or self.revision is None:
            return
        try:
            player = None if clear else PLAYERS.index(self.steam_player.get())
            saved, revision = profiles.confirm_steam_player(self.active_id, player,
                                                             expected_revision=self.revision, blocking=False)
        except (ValueError, OSError) as exc:
            self._error(exc)
            return
        self._remember_saved(saved, revision)
        self._clear_error()
        self._steam_status()
        self.app.notice("Steam observation cleared." if clear else "Your Steam observation was saved. Steam settings were not changed.")

    def open_setup(self, *, clear=False):
        """Show an explicit Customize entry without reusing a previous label."""
        if clear or self.phase != "setup":
            self.active_id = None
        self.phase = "setup"
        for widget in (self.heading_area, self.content, self.footer, self.problem, self.reload_button):
            widget.pack_forget()
        self.setup_area.pack(fill="both", expand=True)
        self.app.zoom.collect(self.setup_area)

    def start_setup(self, identity):
        if self.app.busy:
            return
        self.open_setup()
        self.active_id = identity
        self.quick.reset_selection()
        self.quick.go(0, check=self.app.worker is not None)

    def link_target(self, target):
        if not self.active_id:
            return True  # Customize can use the hardware guide without a label.
        device = self.quick.devices.get(target["key"], {})
        binding = profiles.binding_for(device)
        if binding is None:
            self.quick.device_info.configure(text="This connection has no reliable identity. "
                                              "Use Customize to inspect it, or choose another device.")
            return False
        try:
            saved, revision = profiles.save({"binding": binding}, profile_id=self.active_id,
                                             expected_revision=self.revision, blocking=False)
        except (ValueError, OSError) as exc:
            self.quick.device_info.configure(text=str(exc) + " Return to your controllers and reload before retrying.")
            self.app.notice("Connection was not linked. No setup action was started.")
            return False
        self._remember_saved(saved, revision)
        return True

    def go_back(self):
        if self.app.busy:
            return
        if self.phase == "identity" and not self.editing_id:
            self.show_catalog()
        elif self.phase in ("catalog", "identity", "steam"):
            self.show_library()

    def forward(self):
        if self.app.busy:
            return
        if self.phase == "catalog" and self.model_id:
            self.show_identity()
        elif self.phase == "identity":
            self.save()
        elif self.phase == "library":
            self.new_controller()
        elif self.phase == "steam":
            self.show_library()

    def check(self):
        if self.phase == "setup":
            self.quick.check()
