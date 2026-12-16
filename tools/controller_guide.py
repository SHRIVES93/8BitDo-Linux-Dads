"""Render a review-only controller guide from an issue or validated field report."""
import argparse
import json
from pathlib import Path
import re
from string import Template
import sys
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from button_buddy import controller_catalog, hardware

REPO = "SHRIVES93/pudgypad"
GITHUB = f"https://github.com/{REPO}"
DOCS = GITHUB + "/blob/main/docs"
RAW = f"https://raw.githubusercontent.com/{REPO}/main"
TEMPLATES = ROOT / "tools/templates"
CONNECTIONS = {"receiver": "2.4 GHz receiver", "wired": "USB cable", "bluetooth": "Bluetooth"}
# Only reviewed model/transport pairs can supply device-specific steps.
GUIDES = {("pro-3", "receiver"): "pro3.md"}
STEPS = {
    "receiver": (
        "Plug the controller’s own receiver into a known USB port. Select the manufacturer’s "
        "receiver mode, power on and wait for pairing. Compare `pudgypad devices` before and "
        "after power-on. Record the active USB ID, driver and any hub. A light alone cannot confirm input."
    ),
    "wired": (
        "Choose the manufacturer’s USB mode and use a data cable directly at the PC. "
        "Compare `pudgypad devices` with the cable connected and disconnected. "
        "Check the driver and input node. Charging alone cannot confirm input."
    ),
    "bluetooth": (
        "For an 8BitDo USB Wireless Adapter, pair directly with the adapter and check its USB connection "
        "with `pudgypad devices`. For native Bluetooth, pair in your desktop’s Bluetooth settings and "
        "check the active connection with `pudgypad bluetooth list`. Keep addresses private. "
        "A Bluetooth adapter’s USB wake setting can affect every device using that radio."
    ),
}


def from_issue(issue):
    """Read only the two shared form fields. Never fetch attachments or execute issue text."""
    if not isinstance(issue, dict) or not isinstance(issue.get("body"), str):
        return None
    body = issue["body"].replace("\r\n", "\n")

    def field(label):
        # GitHub renders form answers under headings. The longer field report uses bullets.
        pattern = rf"^(?:### {label}[ \t]*\n(?:[ \t]*\n)*|- {label}:[ \t]*)([^\n]+)"
        matches = re.findall(pattern, body, re.M)
        return matches[0].strip() if len(matches) == 1 else ""

    model = field("Controller model for verification")
    selection = field("Connection to test").casefold()
    if not model or model == "_No response_" or model.startswith("#"):
        return None
    for key, label in CONNECTIONS.items():
        if selection in (key, label.casefold()):
            return model, key
    return None


def catalog_entry(model):
    # Search aliases like “receiver” or “Xbox” are too broad to choose instructions.
    def key(value):
        return re.sub(r"[\s-]", "", value.casefold()).removeprefix("8bitdo")

    # Older reports identified the Rare finish as its own model. Keep the
    # edition photo and product link while using the current model's connections.
    if model in (controller_catalog.LEGACY_RARE, controller_catalog.RARE_NAME,
                 "8BitDo " + controller_catalog.RARE_NAME):
        entry = controller_catalog.get(controller_catalog.ULTIMATE_3)
        finish = next(item for item in entry["colorways"] if item["id"] == controller_catalog.RARE_FINISH)
        return dict(entry, colorway=finish["name"], image=finish["image"], product_url=controller_catalog.RARE_URL,
                    connection_note="For PC, use the 2.4 GHz receiver or USB cable. "
                                    "8BitDo lists Bluetooth for Apple and Android devices.")

    matches = [item for item in controller_catalog.CONTROLLERS
               if key(model) in (key(item["id"]), key(item["name"]))]
    return matches[0] if len(matches) == 1 else None


def curated_guide(filename):
    """Keep one copy of the instructions. Make relative links portable outside the checkout."""
    page = (ROOT / "docs/controllers" / filename).read_text(encoding="utf-8")
    heading, _, body = page.partition("\n")

    def portable(match):
        base = RAW + "/docs/controllers/" if match[1].startswith("!") else DOCS + "/controllers/"
        return match[1] + urljoin(base, match[2]) + ")"

    links = r"(!?\[[^\]\n]*\]\()(\.{1,2}/[^)]+)\)"
    return heading.removeprefix("# "), re.sub(links, portable, body.strip())


def setup(model, connection):
    entry = catalog_entry(model)
    if entry and (entry["id"], connection) in GUIDES:
        return curated_guide(GUIDES[entry["id"], connection])

    label = CONNECTIONS[connection]
    if entry:
        name = entry["name"]
        choice = f"**{name}**"
        if "colorway" in entry:
            name += f" — {entry['colorway']}"
            choice += f", then choose **{entry['colorway']}** under **Colorway**"
        title = f"{name} over {label}"
        info = f"[Manufacturer information]({entry['product_url']})\n\n"
        if entry["image"]:
            info += f"![{name} from the controller picker]({RAW}/{entry['image']})\n\n"
        info += entry["connection_note"]
        if label not in entry["connections"]:
            return title, info + ("\n\n## Confirm the connection first\n\n"
                                  "The catalog does not list this connection for the model. "
                                  "Check the exact edition and manual before testing or changing settings.")
    else:
        # Keep untrusted labels out of URLs, paths, Markdown syntax and HTML.
        safe = hardware.LABEL.fullmatch(model) and not hardware.ADDRESS.search(model)
        name = f"`{model}`" if safe else "Unidentified controller"
        title = f"{name} over {label}"
        info = ("**Model needs review.** Confirm the printed model and supported connection. "
                "Add the official product page, manual and a sourced PNG to the issue for review.")
        choice = "**Another controller / I’m not sure**"

    instructions = Template((TEMPLATES / "controller-setup.md").read_text(encoding="utf-8"))
    return title, instructions.substitute(identity=info, docs=DOCS, connection_step=STEPS[connection],
                                          choice=choice).strip()


def render(model, connection, source):
    title, instructions = setup(model, connection)
    return Template((TEMPLATES / "controller-guide.md").read_text(encoding="utf-8")).substitute(
        title=title, source=source, instructions=instructions, docs=DOCS,
        link_row="| Receiver connection | untested | untested |\n" if connection == "receiver" else "")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--event", type=Path, help="GitHub issues event JSON")
    inputs.add_argument("--report", type=Path, help="completed PudgyPad hardware report (JSON)")
    args = parser.parse_args()
    try:
        if args.report:
            report = hardware.load(args.report)
            fields = report["controller"], report["connection"]
            source = "Local field report"
        else:
            issue = json.loads(args.event.read_text(encoding="utf-8"))["issue"]
            fields = from_issue(issue)
            if fields is None:
                return
            number = int(issue["number"])
            source = f"[Issue #{number}]({GITHUB}/issues/{number})"
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        parser.exit(2, "Cannot read a valid controller report or issue event.\n")
    print(render(*fields, source), end="")


if __name__ == "__main__":
    main()
