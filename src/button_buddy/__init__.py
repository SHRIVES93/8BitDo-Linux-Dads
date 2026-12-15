"""Linux controller and desktop utilities."""
from pathlib import Path

APP_NAME = "PudgyPad"
PROJECT = APP_NAME
ROOT = Path(__file__).resolve().parents[2]
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
