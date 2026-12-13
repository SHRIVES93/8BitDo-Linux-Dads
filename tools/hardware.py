"""Run the same field report utility provided by button-buddy hardware."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from button_buddy.hardware import main

if __name__ == "__main__":
    main()
