"""Keep generated hardware summaries current without rewriting their context."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import hardware_docs


class HardwareDocumentationTests(unittest.TestCase):
    def test_check_reports_drift_without_writing_and_update_preserves_prose(self):
        with TemporaryDirectory() as tmp:
            page = Path(tmp) / "README.md"
            before = "# Controller evidence\n\nOnly reviewed reports.\n\n"
            after = "\n\n## Report a test\n\nKeep contradictory observations.\n"
            original = before + hardware_docs.BEGIN + "\n\nstale table\n\n" + hardware_docs.END + after
            page.write_text(original, encoding="utf-8")
            with patch.object(hardware_docs, "PAGE", page), redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                self.assertEqual(hardware_docs.main(["check"]), 1)
                self.assertEqual(page.read_text(encoding="utf-8"), original)
                self.assertEqual(hardware_docs.main(["update"]), 0)
                self.assertEqual(hardware_docs.main(["check"]), 0)
            generated = page.read_text(encoding="utf-8")
            self.assertTrue(generated.startswith(before + hardware_docs.BEGIN))
            self.assertTrue(generated.endswith(hardware_docs.END + after))
            self.assertIn(hardware_docs.matrix(), generated)

    def test_malformed_boundaries_fail_before_writing(self):
        begin, end = hardware_docs.BEGIN, hardware_docs.END
        for text in ("no markers", begin, end, f"{end}\n{begin}\n",
                     f"{begin}\n{begin}\n{end}\n", f"{begin}\n{end}\n{end}\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                hardware_docs.render(text)


if __name__ == "__main__":
    unittest.main()
