"""Check local paths and section links in active guides without network access."""
from html.parser import HTMLParser
from pathlib import Path
import re
import unittest
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]


def without_fences(markdown):
    return re.sub(r"(?ms)^(```|~~~)[^\n]*\n.*?^\1[^\n]*$", "", markdown)


def destinations(markdown):
    # The project uses inline Markdown links and HTML images/anchors. Ignore
    # fenced examples and inline code; this is deliberately not a full parser.
    markdown = re.sub(r"`[^`\n]*`", "", without_fences(markdown))
    links = re.findall(r"!?\[[^\]\n]*\]\(<?([^\s<>)]*?)>?(?:\s+\"[^\"]*\")?\)", markdown)

    class HTMLLinks(HTMLParser):
        def handle_starttag(self, tag, attrs):
            key = {"a": "href", "img": "src"}.get(tag)
            links.extend(value for name, value in attrs if name == key and value)

    HTMLLinks().feed(markdown)
    return links


def section_ids(markdown):
    """Handle the plain hash headings and legacy HTML anchors used in the guides."""
    text = without_fences(markdown)
    ids = set()
    for title in re.findall(r"^#{1,6}[ \t]+(.+)$", text, re.M):
        slug = re.sub(r"[^\w -]", "", title.strip().lower()).replace(" ", "-")
        candidate = slug
        suffix = 0
        while candidate in ids:
            suffix += 1
            candidate = f"{slug}-{suffix}"
        ids.add(candidate)
    ids.update(re.findall(r"""<a\s+(?:id|name)=["']([^"']+)["']""", text))
    return ids


class DocumentationTests(unittest.TestCase):
    def test_active_document_and_image_paths_exist(self):
        pages = [ROOT / "README.md", ROOT / "CONTRIBUTING.md", ROOT / "packaging/README.md",
                 ROOT / "AGENTS.md", ROOT / ".github/PULL_REQUEST_TEMPLATE.md",
                 *(ROOT / "docs").rglob("*.md")]
        checked = 0
        sections = {}
        for page in pages:
            if any(directory in page.parents for directory in (ROOT / "docs/commits", ROOT / "docs/history")):
                continue
            for target in destinations(page.read_text(encoding="utf-8")):
                url = urlsplit(target)
                if url.scheme or url.netloc or not (url.path or url.fragment):
                    continue
                with self.subTest(page=str(page.relative_to(ROOT)), target=target):
                    path = (page.parent / unquote(url.path)).resolve() if url.path else page
                    self.assertIn(ROOT, (path, *path.parents), "Link leaves the checkout")
                    self.assertTrue(path.exists(), "Missing local document or image")
                    if url.fragment and path.suffix == ".md":
                        if path not in sections:
                            sections[path] = section_ids(path.read_text(encoding="utf-8"))
                        self.assertIn(unquote(url.fragment), sections[path], "Missing section")
                checked += 1
        self.assertGreater(checked, 0)

    def test_links_in_examples_are_ignored_and_html_images_are_checked(self):
        text = ('[Guide](guide.md#setup) ![Picture](images/controller.png)\n'
                '<a href="../README.md"><img src="images/help.png"></a>\n'
                '`[Example](not-a-file.md)`\n```md\n[Example](also-not-a-file.md)\n```\n')
        self.assertEqual(destinations(text),
                         ["guide.md#setup", "images/controller.png", "../README.md", "images/help.png"])

    def test_section_links_include_legacy_anchors_and_ignore_examples(self):
        text = ('## Xbox/Guide/Home + X\n## Setup\n## Setup\n<a id="old-link"></a>\n'
                '```md\n## Example\n```\n')
        self.assertEqual(section_ids(text), {"xboxguidehome--x", "setup", "setup-1", "old-link"})


if __name__ == "__main__":
    unittest.main()
