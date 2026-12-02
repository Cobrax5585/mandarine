import base64
import gzip
import tarfile
import tempfile
import unittest
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from main import (
    DOCUMENT_EXTS,
    creer_archive,
    creer_svg_depuis_image,
    formats_convertibles,
    trouver_programme,
)


class ConversionRulesTests(unittest.TestCase):
    def test_text_file_cannot_be_converted_to_video(self):
        self.assertNotIn("mp4", formats_convertibles("txt"))

    def test_supported_image_targets_include_svg(self):
        self.assertIn("svg", formats_convertibles("png"))

    def test_document_extensions_are_not_concatenated(self):
        self.assertIn("sxw", DOCUMENT_EXTS)
        self.assertIn("odp", DOCUMENT_EXTS)
        self.assertNotIn("sxwodp", DOCUMENT_EXTS)

    def test_sxw_is_an_input_format_not_an_unsupported_output(self):
        compatibles = formats_convertibles("sxw")
        self.assertIn("docx", compatibles)
        self.assertNotIn("sxw", compatibles)

    def test_office_conversion_targets_stay_within_their_document_family(self):
        writer_targets = formats_convertibles("txt")
        spreadsheet_targets = formats_convertibles("csv")
        self.assertIn("pdf", writer_targets)
        self.assertNotIn("xlsx", writer_targets)
        self.assertIn("xlsx", spreadsheet_targets)
        self.assertNotIn("docx", spreadsheet_targets)

    @patch("main.sys.platform", "linux")
    @patch("main.shutil.which", side_effect=lambda name: "/usr/bin/ffmpeg" if name == "ffmpeg" else None)
    def test_program_lookup_keeps_linux_command_names(self, _which):
        self.assertEqual(trouver_programme("ffmpeg"), "/usr/bin/ffmpeg")

    @patch("main.sys.platform", "win32")
    @patch("main.shutil.which", side_effect=lambda name: r"C:\LibreOffice\program\soffice.exe" if name == "soffice.exe" else None)
    def test_program_lookup_resolves_windows_libreoffice_alias(self, _which):
        self.assertEqual(
            trouver_programme("libreoffice"),
            r"C:\LibreOffice\program\soffice.exe",
        )

    def test_raster_to_svg_embeds_a_valid_image(self):
        with tempfile.TemporaryDirectory() as temporaire:
            source = Path(temporaire) / "source.png"
            target = Path(temporaire) / "resultat.svg"
            Image.new("RGB", (4, 3), (255, 128, 0)).save(source)

            creer_svg_depuis_image(source, target)

            racine = ET.parse(target).getroot()
            self.assertEqual(racine.tag, "{http://www.w3.org/2000/svg}svg")
            lien = racine.find("{http://www.w3.org/2000/svg}image")
            self.assertIsNotNone(lien)
            donnees = base64.b64decode(lien.attrib["href"].split(",", 1)[1])
            with Image.open(BytesIO(donnees)) as image:
                self.assertEqual(image.size, (4, 3))

    def test_compressed_tar_targets_produce_readable_archives(self):
        with tempfile.TemporaryDirectory() as temporaire:
            source = Path(temporaire) / "document.txt"
            source.write_text("mandarine", encoding="utf-8")

            for fmt, mode in (("tgz", "r:gz"), ("tbz2", "r:bz2"), ("txz", "r:xz")):
                with self.subTest(format=fmt):
                    target = Path(temporaire) / f"document.{fmt}"
                    creer_archive(source, target, fmt, lambda _command: None)

                    with tarfile.open(target, mode) as archive:
                        membre = archive.extractfile("document.txt")
                        self.assertIsNotNone(membre)
                        self.assertEqual(membre.read(), b"mandarine")

    def test_gz_creation_compresses_the_source_file(self):
        with tempfile.TemporaryDirectory() as temporaire:
            source = Path(temporaire) / "document.txt"
            target = Path(temporaire) / "document.gz"
            source.write_bytes(b"mandarine")

            creer_archive(source, target, "gz", lambda _command: None)

            with gzip.open(target, "rb") as archive:
                self.assertEqual(archive.read(), b"mandarine")


if __name__ == "__main__":
    unittest.main()
