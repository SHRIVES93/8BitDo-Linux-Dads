"""Offline pictures for identifying controller models, not a support matrix.

Model selection never supplies USB IDs, Bluetooth addresses or wake settings.
The next setup step must discover and verify the actual connection separately.
Product pictures and source records live in assets/controllers/manifest.json.
"""
from copy import deepcopy
import re


def _controller(identifier, name, family, connections, note, *, aliases=(), url=None):
    return {
        "id": identifier,
        "name": "8BitDo " + name,
        "family": family,
        "image": "assets/controllers/" + identifier + ".png",
        "product_url": url or "https://support.8bitdo.com/",
        "connections": tuple(connections),
        "connection_note": note,
        "aliases": tuple(aliases),
        "evidence": "Not personally tested",
        "evidence_path": "docs/configurations.md",
    }


_WIRELESS = ("2.4 GHz receiver", "Bluetooth", "USB cable")
_BLUETOOTH = ("Bluetooth", "USB cable")
_WIRED = ("USB cable",)

# A representative finish is shown for each model. Different colors and
# editions can share a silhouette; read the name printed on the controller.
# Keep the six common choices first so the first page stays useful offline.
CONTROLLERS = (
    _controller("ultimate-3-mode-rare", "Ultimate 3-mode Controller — Rare 40th Anniversary Edition", "Ultimate",
                _WIRELESS,
                "The Rare edition is separate from the standard 3-mode controller. "
                "PC connection uses its 2.4 GHz receiver or USB; Bluetooth is marketed for Apple and Android.",
                aliases=("rare", "40th", "anniversary", "ultimate 3", "xbox"),
                url="https://www.8bitdo.com/ultimate-3-mode-controller-rare-40th/"),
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
    _controller("ultimate-3-mode", "Ultimate 3-mode Controller for Xbox", "Ultimate", _WIRELESS,
                "The standard model has a separate entry from the Rare 40th Anniversary Edition. "
                "Check the model name and detected receiver before continuing.",
                aliases=("3 mode", "ultimate 3", "xbox", "standard"),
                url="https://support.8bitdo.com/faq/ultimate-3-mode-controller-xbox.html"),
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
)

CONTROLLERS[0]["evidence"] = "Maintainer’s recorded controller"
CONTROLLERS[0]["evidence_path"] = "docs/hardware-notes.md"
_pro3 = next(item for item in CONTROLLERS if item["id"] == "pro-3")
_pro3["evidence"] = "Tested on CachyOS with XInput and a direct 2.4 GHz receiver"
_pro3["evidence_path"] = "docs/hardware-notes.md"

UNKNOWN = {
    "id": "unknown",
    "name": "My controller is not listed / I’m not sure",
    "family": "Other",
    "image": None,
    "product_url": "https://support.8bitdo.com/",
    "connections": (),
    "connection_note": "You can still choose a detected connection. The picture and model name never determine hardware settings.",
    "aliases": (),
    "evidence": "Not personally tested",
    "evidence_path": "docs/configurations.md",
}


def get(identifier):
    """Return an independent model record, falling back safely for old IDs."""
    if isinstance(identifier, str):
        for controller in CONTROLLERS:
            if controller["id"] == identifier:
                return deepcopy(controller)
    return deepcopy(UNKNOWN)


def _words(value):
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).split()


def search(query=""):
    """Find model names and aliases locally; preserve the useful catalog order."""
    words = _words(query) if isinstance(query, str) else []
    matches = []
    for controller in CONTROLLERS:
        tokens = _words(" ".join((controller["id"], controller["name"],
                                  controller["family"], *controller["aliases"])))
        if all(any(token.startswith(word) for token in tokens) for word in words):
            matches.append(deepcopy(controller))
    return matches
