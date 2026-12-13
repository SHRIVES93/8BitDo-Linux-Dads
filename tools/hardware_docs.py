"""Render the controller guide's summary from the app's offline catalog."""
import argparse
import importlib.util
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs/controllers/README.md"
BEGIN = "<!-- BEGIN GENERATED HARDWARE TABLE -->"
END = "<!-- END GENERATED HARDWARE TABLE -->"


def matrix():
    # Load only this data module; documentation generation needs no app state.
    spec = importlib.util.spec_from_file_location(
        "compatibility", ROOT / "src/button_buddy/compatibility.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return "\n".join(module.matrix())


def render(text):
    lines = text.splitlines()
    if lines.count(BEGIN) != 1 or lines.count(END) != 1:
        raise ValueError("Expected one pair of hardware table markers on separate lines")
    before, rest = text.split(BEGIN)
    if END not in rest:
        raise ValueError("Hardware table end marker precedes its beginning")
    _, after = rest.split(END)
    return before + BEGIN + "\n\n" + matrix() + "\n\n" + END + after


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("update", "check"))
    args = parser.parse_args(argv)
    try:
        current = PAGE.read_text(encoding="utf-8")
        expected = render(current)
        if args.action == "check" and current != expected:
            print("Hardware table is stale; run python3 tools/hardware_docs.py update", file=sys.stderr)
            return 1
        if args.action == "update" and current != expected:
            PAGE.write_text(expected, encoding="utf-8")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{exc}\n")
    print("Hardware documentation matches the offline catalog")
    return 0


if __name__ == "__main__":
    sys.exit(main())
