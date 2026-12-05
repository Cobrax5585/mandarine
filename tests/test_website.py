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
        self.assertEqual(application["softwareVersion"], "1.0.6")
        self.assertEqual(application["offers"]["priceCurrency"], "EUR")
        self.assertEqual(application["offers"]["price"], "0")

    def test_portable_download_points_to_the_complete_release_asset(self):
        self.assertIn(
            "https://github.com/Cobrax5585/mandarine/releases/latest/download/"
            "Mandarine-Portable.zip",
            self.source,
        )
        self.assertIn("Tous les moteurs de conversion sont inclus", self.source)
        self.assertIn("Alternative : ouvrir les releases", self.source)
        self.assertIn("Extraire tout…", self.source)

    def test_format_gallery_has_specific_preview_cards(self):
        self.assertGreaterEqual(self.source.count('class="preview-card '), 8)
        for extension in ("CR3", "PRORES", "PAGES", "STEP", "MIDI", "APK", "GCODE", "AUP3"):
            self.assertIn(f'data-format="{extension}"', self.source)

    def test_browser_converter_is_explicitly_local(self):
        self.assertIn('id="convertisseur"', self.source)
        self.assertIn('id="converter-file"', self.source)
        self.assertIn('id="converter-submit"', self.source)
        self.assertIn("aucun fichier n’est téléversé", self.source.lower())
        for output in ('value="image/svg+xml"', 'value="image/x-icon"'):
            self.assertIn(output, self.source)
        script = Path(__file__).resolve().parents[1].joinpath("docs", "script.js").read_text(encoding="utf-8")
        self.assertIn("createImageBitmap", script)
        self.assertIn("createIcoBlob", script)
        self.assertIn("createSvgBlob", script)

    def test_showcase_uses_real_application_capture_assets(self):
        assets = Path(__file__).resolve().parents[1] / "docs" / "assets"
        for screenshot in (
            "mandarine-multiformat-screen.webp",
            "mandarine-pdf-preview-screen.webp",
            "mandarine-video-preview-screen.webp",
            "mandarine-data-preview-screen.webp",
        ):
            with self.subTest(screenshot=screenshot):
                self.assertIn(screenshot, self.source)
                self.assertTrue((assets / screenshot).is_file())

    def test_page_adds_audio_archive_and_code_previews(self):
        for extension in (".WAV", ".ZIP", ".PY"):
            self.assertIn(f'<span class="preview-extension">{extension}</span>', self.source)
        self.assertIn("PCM s16le", self.source)
        self.assertIn("3 fichiers dans cette archive", self.source)
        self.assertIn('class="code-preview"', self.source)

    def test_page_scrollbar_uses_a_rounded_orange_thumb(self):
        stylesheet = Path(__file__).resolve().parents[1] / "docs" / "styles.css"
        css = stylesheet.read_text(encoding="utf-8")

        self.assertIn("scrollbar-color: var(--orange)", css)
        self.assertIn("html::-webkit-scrollbar-thumb", css)
        self.assertIn("border-radius: 999px", css)


if __name__ == "__main__":
    unittest.main()
