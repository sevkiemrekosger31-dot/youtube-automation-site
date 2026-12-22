"""Check the static pages without visiting Google or a live site."""
from html.parser import HTMLParser
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Page(HTMLParser):
    def __init__(self, filename):
        super().__init__()
        self.tags = []
        self.text = []
        self.feed((ROOT / filename).read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def handle_data(self, data):
        self.text.append(data)

    def attrs(self, tag):
        return [attrs for name, attrs in self.tags if name == tag]


class SiteTests(unittest.TestCase):
    def test_local_navigation_and_shared_stylesheet(self):
        for current, other in (("index.html", "privacy.html"), ("privacy.html", "index.html")):
            page = Page(current)
            self.assertEqual([a["href"] for a in page.attrs("link")], ["style.css"])
            self.assertEqual(len(page.attrs("h1")), 1)
            self.assertFalse(page.attrs("script") or page.attrs("style"))
            links = page.attrs("a")
            self.assertIn(other, [a["href"] for a in links])
            self.assertEqual([a["href"] for a in links if a.get("aria-current") == "page"], [current])

    def test_mobile_layout(self):
        for source in ("index.html", "privacy.html"):
            self.assertTrue(any("width=device-width" in a.get("content", "")
                                for a in Page(source).attrs("meta") if a.get("name") == "viewport"))
        css = (ROOT / "style.css").read_text()
        self.assertIn("grid-template-columns: 1fr", css.split("@media (max-width: 760px)")[1])
        self.assertEqual(css.count("{"), css.count("}"))

    def test_consent_and_revocation(self):
        page = Page("privacy.html")
        text = " ".join(page.text)
        self.assertIn("youtube.upload", text)
        self.assertIn("youtube.readonly", text)
        self.assertIn("Some channels", text)
        links = [a["href"] for a in page.attrs("a")]
        self.assertIn("https://myaccount.google.com/connections", links)
        self.assertTrue(any(link.startswith("mailto:") for link in links))
