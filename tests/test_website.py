import json
import unittest
from html.parser import HTMLParser
from pathlib import Path

from main import FORMATS


SITE = Path(__file__).resolve().parents[1] / "docs" / "index.html"


class WebsiteParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.extensions = []
        self.images = []
        self.headings = 0
        self.canonical = None
        self.structured_data = []
        self.in_extension_list = False
        self.in_extension = False
        self.in_structured_data = False
        self.current_extension = []
        self.current_structured_data = []

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "h1":
            self.headings += 1
        elif tag == "img":
            self.images.append(attrs)
        elif tag == "link" and attrs.get("rel") == "canonical":
            self.canonical = attrs.get("href")
        elif tag == "ul" and "extension-list" in attrs.get("class", "").split():
            self.in_extension_list = True
        elif tag == "li" and self.in_extension_list:
            self.in_extension = True
            self.current_extension = []
        elif tag == "script" and attrs.get("type") == "application/ld+json":
            self.in_structured_data = True
            self.current_structured_data = []

    def handle_endtag(self, tag):
        if tag == "li" and self.in_extension:
            self.extensions.append("".join(self.current_extension).strip().lower().lstrip("."))
            self.in_extension = False
        elif tag == "ul" and self.in_extension_list:
            self.in_extension_list = False
        elif tag == "script" and self.in_structured_data:
            self.structured_data.append(json.loads("".join(self.current_structured_data)))
            self.in_structured_data = False

    def handle_data(self, data):
        if self.in_extension:
            self.current_extension.append(data)
        if self.in_structured_data:
            self.current_structured_data.append(data)


class WebsiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SITE.read_text(encoding="utf-8")
        cls.page = WebsiteParser()
        cls.page.feed(cls.source)

    def test_static_html_lists_every_supported_extension_once(self):
        expected = {extension for extensions in FORMATS.values() for extension in extensions}

        self.assertEqual(len(self.page.extensions), len(expected))
        self.assertEqual(set(self.page.extensions), expected)

    def test_page_has_one_heading_canonical_and_descriptive_image_alts(self):
        self.assertEqual(self.page.headings, 1)
        self.assertEqual(self.page.canonical, "https://mandarine.unviper.org/")
        self.assertTrue(all(image.get("alt", "").strip() for image in self.page.images))

    def test_software_application_structured_data_describes_mandarine(self):
        application = next(
            item for item in self.page.structured_data
            if item.get("@type") == "SoftwareApplication"
        )

        self.assertEqual(application["name"], "Mandarine")
        self.assertEqual(application["softwareVersion"], "1.0.5")
        self.assertEqual(application["offers"]["priceCurrency"], "EUR")
        self.assertEqual(application["offers"]["price"], "0")

    def test_portable_download_points_to_the_complete_release_asset(self):
        self.assertIn(
            "https://github.com/Cobrax5585/mandarine/releases/latest/download/"
            "Mandarine-Portable.zip",
            self.source,
        )
        self.assertIn("Tous les moteurs de conversion sont inclus", self.source)


if __name__ == "__main__":
    unittest.main()
