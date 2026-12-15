"""Keep the copyable WOL guide and its runnable generator in sync."""
from pathlib import Path
import subprocess
import sys
import unittest

from src.button_buddy import wol_prompt


ROOT = Path(__file__).resolve().parents[1]


class WakeOnLanPromptTests(unittest.TestCase):
    def test_generated_guide_matches_the_shared_prompt_exactly(self):
        document = (ROOT / "docs/wake-on-lan-ai-prompt.md").read_text(encoding="utf-8")
        self.assertEqual(document, wol_prompt.render_document())
        self.assertEqual(document.split("```text\n", 1)[1].split("\n```", 1)[0],
                         wol_prompt.PROMPT)

    def test_module_prints_only_the_complete_document(self):
        result = subprocess.run(
            [sys.executable, "-B", "-m", "src.button_buddy.wol_prompt"],
            cwd=ROOT, capture_output=True, text=True, check=True,
        )
        self.assertEqual(result.stdout, wol_prompt.render_document())
        self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
