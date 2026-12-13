"""Check active documentation's local paths, without network or anchor checks."""
from html.parser import HTMLParser
from pathlib import Path
import re
import unittest
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]


def destinations(markdown):
    # The project uses inline Markdown links and HTML images/anchors. Ignore
    # fenced examples and inline code; this is deliberately not a full parser.
    markdown = re.sub(r"(?ms)^(```|~~~)[^\n]*\n.*?^\1[^\n]*$", "", markdown)
    markdown = re.sub(r"`[^`\n]*`", "", markdown)
    links = re.findall(r"!?\[[^\]\n]*\]\(<?([^\s<>)]*?)>?(?:\s+\"[^\"]*\")?\)", markdown)

    class HTMLLinks(HTMLParser):
        def handle_starttag(self, tag, attrs):
            key = {"a": "href", "img": "src"}.get(tag)
            links.extend(value for name, value in attrs if name == key and value)

    HTMLLinks().feed(markdown)
    return links


class DocumentationTests(unittest.TestCase):
    def test_active_document_and_image_paths_exist(self):
        pages = [ROOT / "README.md", ROOT / "CONTRIBUTING.md", ROOT / "packaging/README.md",
                 *(ROOT / "docs").rglob("*.md")]
        checked = 0
        for page in pages:
            if any(directory in page.parents for directory in (ROOT / "docs/commits", ROOT / "docs/history")):
                continue
            for target in destinations(page.read_text(encoding="utf-8")):
                url = urlsplit(target)
                if url.scheme or url.netloc or not url.path:
                    continue
                with self.subTest(page=str(page.relative_to(ROOT)), target=target):
                    path = (page.parent / unquote(url.path)).resolve()
                    self.assertIn(ROOT, (path, *path.parents), "Link leaves the checkout")
                    self.assertTrue(path.exists(), "Missing local document or image")
                checked += 1
        self.assertGreater(checked, 0)

    def test_links_in_examples_are_ignored_and_html_images_are_checked(self):
        text = ('[Guide](guide.md#setup) ![Picture](images/controller.png)\n'
                '<a href="../README.md"><img src="images/help.png"></a>\n'
                '`[Example](not-a-file.md)`\n```md\n[Example](also-not-a-file.md)\n```\n')
        self.assertEqual(destinations(text),
                         ["guide.md#setup", "images/controller.png", "../README.md", "images/help.png"])


if __name__ == "__main__":
    unittest.main()
