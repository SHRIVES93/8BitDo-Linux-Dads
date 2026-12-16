"""Offline model registrations, cosmetic variants and hands-on evidence.

Model selection never supplies USB IDs, Bluetooth addresses or wake settings.
The next setup step must discover and verify the actual connection separately.
Product pictures and source records live in assets/controllers/manifest.json.
"""
from copy import deepcopy
import re


# Stable profile keys. A finish belongs to a specific hardware model.
ULTIMATE_3 = "ultimate-3-mode"
LEGACY_RARE = "ultimate-3-mode-rare"
RARE_FINISH = "rare-40th"
RARE_NAME = "Ultimate 3-mode Controller — Rare 40th Anniversary Edition"
RARE_URL = "https://www.8bitdo.com/ultimate-3-mode-controller-rare-40th/"

# Keep edition names separate from their saved keys, which must survive renames.
# Ordinary color names use the title-cased key. See assets/controllers/README.md.
_EDITION_NAMES = {
    RARE_FINISH: "Rare 40th Anniversary Edition",
    "tomb-raider-30th": "Tomb Raider 30th Anniversary Edition",
    "clear-blue": "Clear Blue (N64 30th Collection)",
    "wuchang": "WUCHANG: Fallen Feathers",
    "evernight": "Honkai: Star Rail – Evernight",
    "nes-40th": "NES 40th Limited Edition",
    "sn-edition": "SN Edition",
    "black-myth-wukong": "Black Myth: Wukong",
    "chinese-style": "Chinese Style (10th Anniversary)",
    "retro-celebrations": "Retro Celebrations (10th Anniversary)",
    "chongyun": "Genshin Impact – Chongyun",
    "earthion": "Earthion Edition",
}
_FINISHES = {
    ULTIMATE_3: ("black", "white", "jade", RARE_FINISH),
    "pro-3": ("orange", "purple", "g-classic", "gray", "tomb-raider-30th"),
    "ultimate-2-wireless": ("black", "white", "purple", "green", "clear-blue", "wuchang", "evernight"),
    "ultimate-2-bluetooth": ("black", "white", "yellow", "nes-40th"),
    "pro-2": ("black", "gray", "g-classic", "transparent-blue", "jade-green", "translucent-purple",
              "transparent-black"),
    "sn30-pro": ("gray", "g-classic", "crystal-purple", "jade-green", "sn-edition"),
    "micro": ("blue", "green"),
    "ultimate-2c-wireless": ("mint", "peach", "green", "purple", "transparent-black", "blueberry",
                             "brownie", "black-myth-wukong"),
    "ultimate-2c-bluetooth": ("blue", "pink", "dark-blue", "transparent-black"),
    "ultimate-2c-wired": ("mint", "peach", "green", "purple", "black-myth-wukong"),
    "ultimate-bluetooth": ("black", "white", "red", "blue", "chinese-style", "retro-celebrations"),
    "ultimate-2-4g": ("white", "black", "purple", "pink", "chongyun"),
    "ultimate-c-2-4g": ("lilac-purple", "field-green"),
    "ultimate-c-bluetooth": ("pink", "blue", "orange"),
    "ultimate-c-wired": ("green", "purple"),
    "ultimate-c-wired-xbox": ("dark-gray", "dark-green", "orange"),
    "ultimate-wired": ("white", "black"),
    "ultimate-wired-xbox": ("black", "white"),
    "pro-2-wired": ("g-classic", "gray"),
    "pro-2-wired-xbox": ("black", "white"),
    "sn30-pro-usb": ("gray", "g-classic"),
    "m30": ("black", "white", "earthion"),
    "m30-wired-xbox": ("black",),
    "lite-2": ("turquoise", "pink"),
    "lite-se": ("purple",),
    "zero-2": ("yellow", "pink", "turquoise"),
    "arcade-stick": ("g-classic", "purple"),
    "64-2-4g": ("classic-grey",),
    "neogeo": ("black", "kyo-kusanagi", "terry-bogard", "iori-yagami", "mai-shiranui"),
}
_PHOTOS = {(ULTIMATE_3, RARE_FINISH): "assets/controllers/ultimate-3-mode-rare.png"}
_VERIFIED = {
    ULTIMATE_3: "Tested on CachyOS with the Rare 40th Anniversary Edition in XInput over 2.4 GHz.",
    "pro-3": "Tested on CachyOS with XInput and a direct 2.4 GHz receiver in S/X mode.",
}


def _colorways(identifier):
    return tuple({"id": key, "name": _EDITION_NAMES.get(key, key.replace("-", " ").title()),
                  "image": _PHOTOS.get((identifier, key))} for key in _FINISHES[identifier])


def _model(identifier, name, family, connections, note, *, aliases, url, image=None):
    return {
        "id": identifier,
        "name": name,
        "family": family,
        "image": image,
        "product_url": url,
        "connections": tuple(connections),
        "connection_note": note,
        "aliases": tuple(aliases),
        "colorways": _colorways(identifier) if identifier in _FINISHES else (),
        "verified": identifier in _VERIFIED,
        "evidence": _VERIFIED.get(identifier, "Not personally tested"),
        "evidence_path": "docs/hardware-notes.md" if identifier in _VERIFIED else "docs/configurations.md",
    }


def _controller(identifier, name, family, connections, note, *, aliases=(), url=None):
    return _model(identifier, "8BitDo " + name, family, connections, note, aliases=aliases,
                  url=url or "https://support.8bitdo.com/", image="assets/controllers/" + identifier + ".png")


_WIRELESS = ("2.4 GHz receiver", "Bluetooth", "USB cable")
_BLUETOOTH = ("Bluetooth", "USB cable")
_WIRED = ("USB cable",)
_NSO = "Nintendo Switch Online"
_ADAPTER = ("Bluetooth", "8BitDo USB Wireless Adapter")
_START = ("Try Start to reconnect. Pair with the 8BitDo adapter or with this PC’s Bluetooth. "
          "Test wake separately.")
_NINTENDO_SUPPORT = "https://en-americas-support.nintendo.com/app/answers/detail/a_id/"

# Only models with sourced photos have an image. Others use the picker icon.
# Keep the six common choices first so the first page stays useful offline.
CONTROLLERS = (
    _controller(ULTIMATE_3, "Ultimate 3-mode Controller for Xbox", "Ultimate", _WIRELESS,
                "Use its 2.4 GHz receiver or USB cable on PC. If yours is the Rare edition, select it under Colorway.",
                aliases=("3 mode", "ultimate 3", "ultimate3", "3mode", "xbox", "standard"),
                url="https://support.8bitdo.com/faq/ultimate-3-mode-controller-xbox.html"),
    _controller("ultimate-2-wireless", "Ultimate 2 Wireless Controller", "Ultimate", _WIRELESS,
                "Includes a USB receiver. Bluetooth is marketed for Android and Apple; "
                "select the actual connection found on this PC.",
                aliases=("ultimate 2", "u2", "wireless"),
                url="https://www.8bitdo.com/ultimate-2-wireless-controller/"),
    _controller("pro-3", "Pro 3 Bluetooth Gamepad", "Pro", _WIRELESS,
                "Includes a 2.4 GHz receiver as well as Bluetooth and wired modes. "
                "The selected mode changes which device the PC detects.",
                aliases=("pro3", "pro 3", "receiver"), url="https://www.8bitdo.com/pro3/"),
    _controller("pro-2", "Pro 2 Bluetooth Gamepad", "Pro", _BLUETOOTH,
                "Use Bluetooth or a data-capable USB cable. The mode switch selects the input mode.",
                aliases=("pro2", "pro 2", "hall"), url="https://support.8bitdo.com/faq/pro2.html"),
    _controller("sn30-pro", "SN30 Pro Bluetooth Gamepad", "SN30", _BLUETOOTH,
                "This is the Bluetooth model, which also supports wired USB. The USB-only model has its own entry.",
                aliases=("sn30pro", "sn30 pro", "sf30 pro", "g classic"),
                url="https://support.8bitdo.com/faq/sn30-pro.html"),
    _controller("micro", "Micro Bluetooth Gamepad", "Small controllers", _BLUETOOTH,
                "S, D and keyboard modes have different uses. Windows is listed for keyboard mode; "
                "Linux gamepad support has not been verified here.",
                aliases=("micro", "tiny", "small"), url="https://www.8bitdo.com/micro/"),
    _controller("ultimate-2-bluetooth", "Ultimate 2 Bluetooth Controller", "Ultimate", _WIRELESS,
                "Switch-layout model with a receiver. The manufacturer lists PC use through 2.4 GHz or USB.",
                aliases=("ultimate 2 bt", "switch"),
                url="https://www.8bitdo.com/ultimate-2-bluetooth-controller/"),
    _controller("ultimate-2c-wireless", "Ultimate 2C Wireless Controller", "Ultimate", _WIRELESS,
                "Use its USB receiver or USB cable for PC setup. Bluetooth is marketed for Android.",
                aliases=("2c wireless", "ultimate2c"),
                url="https://www.8bitdo.com/ultimate-2c-wireless-controller/"),
    _controller("ultimate-2c-bluetooth", "Ultimate 2C Bluetooth Controller", "Ultimate", _BLUETOOTH,
                "Switch-layout Bluetooth model. It is different from the 2C Wireless model with a receiver.",
                aliases=("2c bt", "switch"),
                url="https://support.8bitdo.com/faq/ultimate-2c-bluetooth-controller.html"),
    _controller("ultimate-2c-wired", "Ultimate 2C Wired Controller", "Ultimate", _WIRED,
                "Connect its USB cable to the PC. This model does not use a wireless receiver.",
                aliases=("2c usb", "2c wired"),
                url="https://www.8bitdo.com/ultimate-2c-wired-controller/"),
    _controller("ultimate-bluetooth", "Ultimate Bluetooth Controller", "Ultimate", _WIRELESS,
                "Original Switch-layout Ultimate. The manufacturer lists PC use through its receiver or USB cable.",
                aliases=("ultimate bt", "original", "switch"),
                url="https://support.8bitdo.com/faq/ultimate-bluetooth-controller.html"),
    _controller("ultimate-2-4g", "Ultimate 2.4G Wireless Controller", "Ultimate", _WIRELESS,
                "Original Xbox-layout Ultimate. Bluetooth availability depends on firmware; "
                "use the detected receiver or USB connection for this setup.",
                aliases=("ultimate 2.4g", "ultimate 2.4 ghz", "original"),
                url="https://support.8bitdo.com/faq/ultimate-2-4g-controller.html"),
    _controller("ultimate-c-2-4g", "Ultimate C 2.4G Wireless Controller", "Ultimate",
                ("2.4 GHz receiver", "USB cable"),
                "Use the supplied receiver or USB cable. This is not the Ultimate C Bluetooth model.",
                aliases=("ultimate c wireless", "ultimate c 2.4g"),
                url="https://support.8bitdo.com/faq/ultimate-c-2.4g-wireless-controller.html"),
    _controller("ultimate-c-bluetooth", "Ultimate C Bluetooth Controller", "Ultimate", _BLUETOOTH,
                "Switch-layout Bluetooth model with a wired option. No dedicated 2.4 GHz receiver is included.",
                aliases=("ultimate c bt", "switch"),
                url="https://support.8bitdo.com/faq/ultimate-c-bluetooth-controller.html"),
    _controller("ultimate-c-wired", "Ultimate C Wired Controller", "Ultimate", _WIRED,
                "USB-only model for Windows, Android and Raspberry Pi. The Xbox version has a separate entry.",
                aliases=("ultimate c usb", "wired pc"),
                url="https://support.8bitdo.com/faq/ultimate-c-wired-controller.html"),
    _controller("ultimate-wired", "Ultimate Wired Controller", "Ultimate", _WIRED,
                "USB-only model. Check the front buttons and label to distinguish it from the Xbox version.",
                aliases=("ultimate usb", "wired pc"),
                url="https://support.8bitdo.com/faq/ultimate-wired-controller.html"),
    _controller("ultimate-wired-xbox", "Ultimate Wired Controller for Xbox", "Ultimate", _WIRED,
                "Connect the USB cable. Bluetooth used by configuration software is not a wireless gameplay mode.",
                aliases=("ultimate xbox", "hall", "wired xbox"),
                url="https://support.8bitdo.com/faq/ultimate-wired-controller-for-xbox.html"),
    _controller("ultimate-c-wired-xbox", "Ultimate C Wired Controller for Xbox", "Ultimate", _WIRED,
                "Xbox-branded USB model. It is different from the standard Ultimate C Wired Controller.",
                aliases=("ultimate c xbox", "c wired xbox"),
                url="https://support.8bitdo.com/faq/ultimate-c-wired-controller-xbox.html"),
    _controller("pro-2-wired", "Pro 2 Wired Controller", "Pro", _WIRED,
                "USB-only Pro 2. It is separate from both the Bluetooth Pro 2 and the Xbox-branded wired model.",
                aliases=("pro2 wired", "pro 2 usb"),
                url="https://support.8bitdo.com/faq/pro2-wired-controller.html"),
    _controller("pro-2-wired-xbox", "Pro 2 Wired Controller for Xbox", "Pro", _WIRED,
                "Xbox-branded wired Pro 2. Use its USB cable; do not choose the Bluetooth Pro 2 entry.",
                aliases=("pro2 xbox", "pro 2 xbox", "hall"),
                url="https://support.8bitdo.com/faq/pro2-wired-controller-xbox.html"),
    _controller("sn30-pro-usb", "SN30 Pro USB Gamepad", "SN30", _WIRED,
                "Wired USB model. The Bluetooth SN30 Pro has a separate entry.",
                aliases=("sn30pro usb", "sn30 pro wired"),
                url="https://support.8bitdo.com/faq/sn30-pro-usb-controller.html"),
    _controller("m30", "M30 Bluetooth Gamepad", "M30", _BLUETOOTH,
                "Bluetooth M30 with six face buttons. M30 receiver editions and the Xbox wired model are different devices.",
                aliases=("m30 bluetooth", "m30 bt", "six button"),
                url="https://support.8bitdo.com/faq/m30-bluetooth-controller.html"),
    _controller("m30-wired-xbox", "M30 Wired Controller for Xbox", "M30", _WIRED,
                "Xbox-branded six-button wired model. Connect its USB cable to the PC.",
                aliases=("m30 xbox", "m30 usb"),
                url="https://support.8bitdo.com/faq/m30-wired-controller-xbox.html"),
    _controller("lite-2", "Lite 2 Bluetooth Gamepad", "Small controllers", _BLUETOOTH,
                "Compact model with two sticks, Bluetooth and wired USB. Match its input mode to your system.",
                aliases=("lite2", "lite 2"), url="https://www.8bitdo.com/lite2/"),
    _controller("lite-se", "Lite SE Bluetooth Gamepad", "Small controllers", _BLUETOOTH,
                "Accessible Bluetooth model with all controls on the face. It is different from Lite SE for Xbox.",
                aliases=("lite se", "accessible"), url="https://www.8bitdo.com/lite-se/"),
    _controller("zero-2", "Zero 2 Bluetooth Gamepad", "Small controllers", ("Bluetooth",),
                "Bluetooth gameplay only. USB is for charging and firmware updates, not wired gameplay.",
                aliases=("zero2", "zero 2", "tiny", "small"),
                url="https://support.8bitdo.com/faq/zero2.html"),
    _controller("arcade-stick", "Arcade Stick", "Arcade", _WIRELESS,
                "Switch/Windows Arcade Stick with Bluetooth, a dedicated 2.4 GHz receiver and wired USB. "
                "The Xbox Arcade Stick is a different model.",
                aliases=("arcade", "fight stick"), url="https://support.8bitdo.com/faq/arcade-stick.html"),
    _controller("64-2-4g", "64 2.4G Wireless Controller", "Retro", ("USB cable", "Console receiver"),
                "Its dedicated receiver is for N64 or Analogue 3D consoles. The manufacturer lists PC use through "
                "wired USB, not that console receiver.",
                aliases=("64", "n64", "analogue 3d"),
                url="https://support.8bitdo.com/faq/64-Wireless-Controller.html"),
    _controller("neogeo", "NEOGEO Wireless Controller", "Retro", _WIRELESS,
                "Use its receiver or USB cable for PC setup. The manufacturer lists Bluetooth gameplay for Android.",
                aliases=("neo geo", "snk", "neogeo cd"),
                url="https://www.8bitdo.com/neogeo-wireless-controller/"),
    # 8BitDo's USB adapter firmware notes list NSO N64 and Mega Drive support
    # and pairing fixes for NES, FC, SNES and SFC. None establish Linux wake.
    _model("nso-nes", "NSO NES Controller", _NSO, _ADAPTER, _START,
           aliases=("Nintendo Entertainment System",), url=_NINTENDO_SUPPORT + "41192/"),
    _model("nso-famicom", "NSO Famicom Controller", _NSO, _ADAPTER,
           "Try Start to reconnect, or A if your pad has no Start button. Test wake separately.",
           aliases=("FC", "Family Computer"), url="https://support.nintendo.com/jp/switch/controller/familycomputer.html"),
    _model("nso-snes", "NSO SNES Controller", _NSO, _ADAPTER, _START,
           aliases=("Super Nintendo Entertainment System", "Super NES"), url=_NINTENDO_SUPPORT + "47357/"),
    _model("nso-sfc", "NSO Super Famicom Controller", _NSO, _ADAPTER, _START,
           aliases=("SFC",), url="https://support.nintendo.com/jp/switch/controller/superfamicom.html"),
    _model("nso-n64", "NSO Nintendo 64 Controller", _NSO, _ADAPTER,
           "Try Home to reconnect. Check the C buttons in Steam and test wake separately.",
           aliases=("N64", "Nintendo64"), url=_NINTENDO_SUPPORT + "56381/"),
    _model("nso-genesis", "NSO SEGA Genesis (Mega Drive)", _NSO, _ADAPTER,
           "Try Home to reconnect. Check the button layout for your region before testing wake.",
           aliases=("MD", "MegaDrive", "Control Pad"), url=_NINTENDO_SUPPORT + "56658/"),
    _model("nso-gamecube", "NSO GameCube Controller", _NSO, ("Switch 2 wireless",),
           "Switch 2 model. Pairing with either 8BitDo USB Wireless Adapter is unconfirmed. "
           "Check for working input before testing wake.",
           aliases=("GC", "NGC", "Game Cube", "Switch 2"), url=_NINTENDO_SUPPORT + "68609/"),
    _model("xbox-one-bluetooth", "Xbox One Wireless Controller (Bluetooth)", "Xbox", _BLUETOOTH,
           "Check that your Xbox One controller supports Bluetooth. For Bluetooth LE firmware, use "
           "USB Wireless Adapter 2 or pair with the PC.",
           aliases=("Microsoft", "Xbox One S", "Xbox One X"),
           url="https://news.xbox.com/en-us/2021/09/08/xbox-controller-firmware-update-rolling-out-to-insiders-starting-today/"),
    _model("xbox-series", "Xbox Wireless Controller (Series X and S)", "Xbox", _BLUETOOTH,
           "Use USB Wireless Adapter 2 or pair with the PC over Bluetooth. Try the Xbox button to reconnect.",
           aliases=("Microsoft", "Series X", "Series S"),
           url="https://www.xbox.com/en-US/accessories/controllers/xbox-wireless-controller"),
    _model("dualshock-4", "PlayStation DualShock 4", "PlayStation", _BLUETOOTH,
           "Hold Share and PS to pair. Try the PS button to reconnect.",
           aliases=("Sony", "PS4", "DS4", "DualShock4"),
           url="https://www.playstation.com/en-us/support/hardware/ps4-pair-dualshock-4-wireless-with-pc-or-mac/"),
    _model("dualsense", "PlayStation DualSense", "PlayStation", _BLUETOOTH,
           "Hold Create and PS to pair. Try the PS button to reconnect.",
           aliases=("Sony", "PS5", "Dual Sense"),
           url="https://www.playstation.com/en-us/support/hardware/pair-dualsense-controller-bluetooth/"),
    _model("switch-pro", "Nintendo Switch Pro Controller", "Nintendo Switch", _BLUETOOTH,
           "Original Switch model. Hold SYNC to pair and try Home to reconnect.",
           aliases=("Switch Pro", "Switch 1"), url=_NINTENDO_SUPPORT + "22417/"),
)

UNKNOWN = {
    "id": "unknown",
    "name": "My controller is not listed / I’m not sure",
    "family": "Other",
    "image": None,
    "product_url": "https://support.8bitdo.com/",
    "connections": (),
    "connection_note": "You can still choose a detected connection. The picture and model name never determine hardware settings.",
    "aliases": (),
    "colorways": (),
    "verified": False,
    "evidence": "Not personally tested",
    "evidence_path": "docs/configurations.md",
}


def get(identifier):
    """Return an independent model record, falling back safely for old IDs."""
    if isinstance(identifier, str):
        if identifier == LEGACY_RARE:
            identifier = ULTIMATE_3
        for controller in CONTROLLERS:
            if controller["id"] == identifier:
                return deepcopy(controller)
    return deepcopy(UNKNOWN)


def _words(value):
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).split()


def search(query="", verified=None):
    """Filter on recorded model evidence, independent of local hardware tests."""
    words = _words(query) if isinstance(query, str) else []
    matches = []
    for controller in CONTROLLERS:
        if verified is not None and controller["verified"] is not verified:
            continue
        tokens = _words(" ".join((controller["id"], controller["name"],
                                  controller["family"], *controller["aliases"])))
        extra = [word for word in words if not any(token.startswith(word) for token in tokens)]
        # A color query must describe a single finish, even when a model has many.
        if not extra or any(all(any(token.startswith(word) for token in _words(option["name"]))
                                for word in extra) for option in controller["colorways"]):
            matches.append(deepcopy(controller))
    return matches
