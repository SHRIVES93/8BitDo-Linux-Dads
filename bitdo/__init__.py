"""Linux controller and desktop utilities."""
from pathlib import Path

APP_NAME = "Button Buddy ’95"
PROJECT = "8BitDo Linux Dads"
ROOT = Path(__file__).resolve().parent.parent
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
