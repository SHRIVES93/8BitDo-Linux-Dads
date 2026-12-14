"""Manufacturer evidence for USB power-on from S5, never receiver test results.

Keep exact model/revision scope and source links with each record. A missing
BIOS constraint means the source does not specify one, not that every BIOS
release was tested. See docs/power-on.md before extending this catalog.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Source:
    title: str
    url: str
    reviewed: str = "2026-12-14"


@dataclass(frozen=True)
class Match:
    field: str
    vendors: tuple
    models: tuple


@dataclass(frozen=True)
class Profile:
    key: str
    status: str
    matches: tuple
    settings: tuple
    limitations: tuple
    sources: tuple
    # Only exact, manufacturer-documented versions belong in these lists.
    # BIOS version strings have no vendor-independent ordering.
    bios_versions: tuple = ()
    board_versions: tuple = ()


MSI = ("MSI", "Micro-Star International Co., Ltd.", "Micro-Star International Co., Ltd")
INTEL = ("Intel Corporation", "Intel(R) Client Systems")

CATALOG = (
    Profile(
        "msi-z390-usb-s5", "documented",
        (Match("board_name", MSI, (
            "MPG Z390 GAMING PRO CARBON", "MPG Z390 GAMING PRO CARBON AC",
            "MPG Z390 GAMING EDGE AC", "MAG Z390 TOMAHAWK", "MPG Z390I GAMING EDGE AC",
            "MEG Z390 ACE", "MPG Z390M GAMING EDGE AC", "Z390-A PRO",
            "MPG Z390 GAMING PLUS", "MEG Z390 GODLIKE", "MAG Z390M MORTAR",
        )),),
        ("In BIOS, open Settings > Advanced > Wake Up Event Setup and enable Resume By USB Device.",),
        ("MSI documents this for the listed models. It does not certify every USB controller receiver.",),
        (Source("MSI: USB wake from S3, S4 and S5 on listed Z390 models",
                "https://us.msi.com/faq/mb-3483"),),
    ),
    Profile(
        "msi-listed-amd-no-usb-s5", "unsupported",
        (Match("board_name", MSI, (
            "B550M PRO-VDH WIFI", "MEG B550 UNIFY", "B550M PRO-DASH", "MEG B550 UNIFY-X",
            "X570-A PRO", "A520M PRO", "A520M PRO-C DASH", "B550M PRO", "MAG B550M VECTOR WIFI",
            "MEG X570 ACE", "MAG B550 TOMAHAWK", "B550-A PRO", "A520M-A PRO",
            "MPG B550 GAMING PLUS", "B550M-A PRO", "MAG B550M BAZOOKA",
            "MPG B550 GAMING EDGE WIFI", "A520M PRO-VH", "MPG B550I GAMING EDGE WIFI",
            "B550M PRO-VDH", "MAG B550 TORPEDO", "MPG B550I GAMING EDGE MAX WIFI",
            "MAG B550M MORTAR", "MPG X570 GAMING PLUS", "MAG B550M MORTAR WIFI",
            "MPG X570 GAMING EDGE WIFI", "MPG X570 GAMING PRO CARBON WIFI",
            "MAG A520M VECTOR WIFI", "MEG X570 GODLIKE", "PRESTIGE X570 CREATION",
            "MPG B550 GAMING CARBON WIFI",
        )),),
        (),
        ("This manufacturer statement concerns shutdown (S5). It does not rule out wake from sleep.",
         "Use the separate suspend test, or consider Wake-on-LAN if your PC supports it."),
        (Source("MSI: listed models do not support USB wake from S5",
                "https://www.msi.com/faq/8596"),),
    ),
    Profile(
        "intel-nuc12-extreme-pro-x", "documented",
        (Match("product_name", INTEL, ("NUC12DCMi9", "NUC12DCMi7", "NUC12DCMv9", "NUC12DCMv7")),
         Match("board_name", INTEL, ("NUC12EDBi9", "NUC12EDBi7", "NUC12EDBv9", "NUC12EDBv7"))),
        ("In BIOS, open Advanced > Power and enable USB S4/S5 Power and Wake on USB from S5.",
         "Disable Deep S4/S5 for USB shutdown wake."),
        ("Intel requires compatible operating system, drivers and peripherals; USB wake is not available after loss of mains power (G3).",),
        (Source("Intel NUC 12 Extreme / Pro X: wake events and required power settings",
                "https://edc.intel.com/content/www/pl/pl/publications/specification-nuc12dcm-nuc12edb/acpi/"),
         Source("Intel NUC 12 Extreme / Pro X: kit and compute-element models",
                "https://edc.intel.com/content/www/us/en/publications/specification-nuc12dcm-nuc12edb/intel-nuc-12-extreme-pro-x-kit-identification-information/"),
         Source("ASUS NUC: USB standby power and S5 wake BIOS options",
                "https://www.asus.com/global/support/faq/1052559/")),
    ),
    Profile(
        "asrock-970-pro3-r2", "documented",
        (Match("board_name", ("ASRock", "ASRock Inc."), ("970 Pro3 R2.0",)),),
        ("In BIOS, open Advanced > ACPI Configuration. USB Keyboard/Remote Power On and USB Mouse Power On control their respective S5 wake sources.",),
        ("The manual documents keyboards, mice and remotes, not game-controller receivers. Keep your receiver result unverified until tested.",),
        (Source("ASRock 970 Pro3 R2.0 manual: ACPI Configuration, page 55",
                "https://download.asrock.com/Manual/970%20Pro3%20R2.0.pdf#page=55"),),
    ),
    Profile(
        "dell-optiplex-5050-smart-power-on", "documented",
        (Match("product_name", ("Dell Inc.",), ("OptiPlex 5050",)),),
        ("In BIOS, open Power Management. Enable USB Wake Support and disable Deep Sleep Control.",
         "Use the rear Smart Power On USB port designated for your case. This does not apply to every rear USB port."),
        ("Dell documents keyboard/mouse wake, including their wireless USB dongles, on Micro, Small Form Factor and Tower models. Game-controller receiver power-on remains unverified.",),
        (Source("Dell OptiPlex 5050 Micro: Smart Power On, page 40",
                "https://dl.dell.com/topicspdf/optiplex-5050-desktop_owners-manual2_en-us.pdf#page=40"),
         Source("Dell OptiPlex 5050 Small Form Factor: Smart Power On, page 55",
                "https://dl.dell.com/topicspdf/optiplex-5050-desktop_owners-manual_en-us.pdf#page=55"),
         Source("Dell OptiPlex 5050 Tower: Smart Power On, page 65",
                "https://dl.dell.com/topicspdf/optiplex-5050-desktop_owners-manual5_en-us.pdf#page=65")),
    ),
)
