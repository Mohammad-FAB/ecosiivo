"""Protect the homepage against reintroducing temporary image mounts."""
from html.parser import HTMLParser
from pathlib import Path
import json
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "website"


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.images = []
        self.scripts = []
        self.body = {}
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "img":
            self.images.append(attrs)
        elif tag == "script":
            self.scripts.append(attrs)
        elif tag == "body":
            self.body = attrs


class HomepageLoadingTests(unittest.TestCase):
    def test_initial_html_uses_final_hero_and_lazy_team_photo(self):
        page = Page((SITE / "index.html").read_text())
        self.assertEqual(page.body["data-page"], "home")
        self.assertEqual([image["src"] for image in page.images], ["home.jpg", "team.jpg"])
        self.assertEqual(page.images[0]["fetchpriority"], "high")
        self.assertEqual(page.images[1]["loading"], "lazy")
        self.assertEqual([script["src"] for script in page.scripts],
                         ["page-fragments.js", "content.js"])
        self.assertTrue(all("defer" in script for script in page.scripts))

    def test_service_fragment_uses_only_final_lazy_images(self):
        raw = (SITE / "page-fragments.js").read_text()
        match = re.search(r'^const serviceCardsHTML=(".*");$', raw, re.MULTILINE)
        self.assertIsNotNone(match)
        fragment = Page(json.loads(match.group(1)))
        self.assertEqual(len(fragment.images), 8)
        self.assertEqual(len({image["src"] for image in fragment.images}), 8)
        self.assertTrue(all(image["loading"] == "lazy" for image in fragment.images))
        self.assertIn("airbnb-bedroom.jpg", [image["src"] for image in fragment.images])

    def test_homepage_preserves_original_photo_rules(self):
        original = (SITE / "photos.js").read_text()
        css = re.search(r"photoStyles.textContent=`(.*?)`;", original, re.DOTALL).group(1)
        self.assertIn(css, (SITE / "index.html").read_text())

    def test_javascript_mounts_once_and_preserves_quote_behavior(self):
        subprocess.run(["node", str(ROOT / "tests" / "homepage_loading.js")], check=True)


if __name__ == "__main__":
    unittest.main()
