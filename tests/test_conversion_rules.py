import base64
import gzip
import sqlite3
import struct
import tarfile
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from main import (
    DOCUMENT_EXTS,
    FORMATS,
    creer_archive,
    apercu_aup3,
    apercu_step,
    creer_apercu_cr3,
    creer_apercu_gcode,
    creer_apercu_midi,
    creer_apercu_paquet,
    creer_svg_depuis_image,
    calculer_progressions_octets,
    charger_dossier_sortie,
    creer_apercu_stl,
    convertir_image_rgb565,
    dossier_preferences,
    formats_convertibles,
    noms_membres_archive,
    sauvegarder_dossier_sortie,
    trouver_programme,
)


class ConversionRulesTests(unittest.TestCase):
    def test_text_file_cannot_be_converted_to_video(self):
        self.assertNotIn("mp4", formats_convertibles("txt"))

    def test_supported_image_targets_include_svg(self):
        self.assertIn("svg", formats_convertibles("png"))

    def test_images_can_be_converted_to_rgb565_bin_and_raw(self):
        formats = formats_convertibles("png")
        self.assertIn("bin", formats)
        self.assertIn("raw", formats)
        self.assertNotIn("png", formats_convertibles("bin"))

    def test_rgb565_conversion_resizes_to_80_by_160_and_writes_big_endian(self):
        with tempfile.TemporaryDirectory() as temporaire:
            source = Path(temporaire) / "source.png"
            for extension in ("bin", "raw"):
                target = Path(temporaire) / f"resultat.{extension}"
                Image.new("RGB", (4, 3), (255, 0, 0)).save(source)

                convertir_image_rgb565(source, target)

                donnees = target.read_bytes()
                self.assertEqual(len(donnees), 80 * 160 * 2)
                self.assertEqual(donnees[:2], b"\xf8\x00")
                self.assertEqual(donnees[-2:], b"\xf8\x00")

    def test_specialized_formats_are_recognized_without_false_output_promises(self):
        recognized = {extension for extensions in FORMATS.values() for extension in extensions}
        for extension in (
            "cr3", "psb", "prores", "mid", "pages", "one", "tex",
            "apk", "msi", "pkg", "ace", "unitypackage", "gcode",
        ):
            self.assertIn(extension, recognized)

    def test_archive_preview_shows_member_names_without_size_columns(self):
        names = noms_membres_archive(
            [
                "2026-12-05 12:23:30 ..... 70 58 assets/fichier de test.txt",
                "2026-12-05 12:23:31 ..... 142 130 image.webp",
            ]
        )

        self.assertEqual(names, ["assets/fichier de test.txt", "image.webp"])

    def test_ascii_stl_preview_renders_a_thumbnail(self):
        stl = """solid triangle
facet normal 0 0 1
outer loop
vertex 0 0 0
vertex 1 0 0
vertex 0 1 0
endloop
endfacet
endsolid triangle
"""
        with tempfile.TemporaryDirectory() as temporaire:
            source = Path(temporaire) / "modele.stl"
            source.write_text(stl, encoding="utf-8")

            apercu = creer_apercu_stl(source)

            self.assertIsNotNone(apercu)
            with Image.open(BytesIO(apercu)) as image:
                self.assertEqual(image.size, (230, 230))
                self.assertGreater(len(image.getcolors(maxcolors=230 * 230)), 1)

    def test_binary_stl_preview_renders_a_thumbnail(self):
        triangle = struct.pack(
            "<12fH",
            0, 0, 1,
            0, 0, 0,
            1, 0, 0,
            0, 1, 0,
            0,
        )
        with tempfile.TemporaryDirectory() as temporaire:
            source = Path(temporaire) / "modele.stl"
            source.write_bytes(b"Binary STL".ljust(80, b"\0") + struct.pack("<I", 1) + triangle)

            apercu = creer_apercu_stl(source)

            self.assertIsNotNone(apercu)
            with Image.open(BytesIO(apercu)) as image:
                self.assertEqual(image.size, (230, 230))

    def test_cr3_preview_uses_an_embedded_decodable_image(self):
        with tempfile.TemporaryDirectory() as temporaire:
            source = Path(temporaire) / "photo.cr3"
            Image.new("RGB", (32, 24), "orange").save(source, format="PNG")

            texte, apercu = creer_apercu_cr3(source)

            self.assertIn("CR3", texte)
            self.assertIsNotNone(apercu)
            with Image.open(BytesIO(apercu)) as image:
                self.assertEqual(image.size, (32, 24))

    def test_pages_and_apk_previews_list_contents_and_use_embedded_images(self):
        with tempfile.TemporaryDirectory() as temporaire:
            miniature = BytesIO()
            Image.new("RGB", (32, 24), "orange").save(miniature, format="JPEG")

            pages = Path(temporaire) / "document.pages"
            with zipfile.ZipFile(pages, "w") as archive:
                archive.writestr("Index/Document.iwa", b"document")
                archive.writestr("QuickLook/Thumbnail.jpg", miniature.getvalue())

            apk = Path(temporaire) / "application.apk"
            with zipfile.ZipFile(apk, "w") as archive:
                archive.writestr("AndroidManifest.xml", b"manifest")
                archive.writestr("res/mipmap-hdpi/ic_launcher.png", miniature.getvalue())

            for chemin, extension, attendu in (
                (pages, "pages", "Index/Document.iwa"),
                (apk, "apk", "AndroidManifest.xml"),
            ):
                with self.subTest(extension=extension):
                    texte, apercu = creer_apercu_paquet(chemin, extension)
                    self.assertIn(attendu, texte)
                    self.assertIsNotNone(apercu)

    def test_step_preview_summarizes_schema_and_geometry(self):
        step = """ISO-10303-21;
HEADER;
FILE_NAME('prototype.step','2026',('Mandarine'),(''),'','','');
FILE_SCHEMA(('AUTOMOTIVE_DESIGN'));
ENDSEC;
DATA;
#1=MANIFOLD_SOLID_BREP('Body',#2);
#2=ADVANCED_FACE('Face',(#3),#4,.T.);
ENDSEC;
END-ISO-10303-21;
"""
        with tempfile.TemporaryDirectory() as temporaire:
            source = Path(temporaire) / "prototype.step"
            source.write_text(step, encoding="utf-8")

            texte = apercu_step(source)

            self.assertIn("AUTOMOTIVE_DESIGN", texte)
            self.assertIn("MANIFOLD_SOLID_BREP : 1", texte)
            self.assertIn("ADVANCED_FACE : 1", texte)
            self.assertIn("Aperçu géométrique non disponible", texte)

    def test_gcode_preview_renders_the_xy_toolpath(self):
        gcode = (
            "G90\nG1 X0 Y0 Z0.2 E1\nG1 X10 Y0 E2\n"
            "G1 X10 Y10 E3\nG91\nG1 X1 Y1 Z0.2 E4\n"
        )
        with tempfile.TemporaryDirectory() as temporaire:
            source = Path(temporaire) / "piece.gcode"
            source.write_text(gcode, encoding="utf-8")

            texte, apercu = creer_apercu_gcode(source)

            self.assertIn("Déplacements G0/G1 XY : 4", texte)
            self.assertIn("Coordonnées Z distinctes : 2", texte)
            self.assertIsNotNone(apercu)
            with Image.open(BytesIO(apercu)) as image:
                self.assertEqual(image.size, (230, 230))

    def test_midi_preview_summarizes_notes_and_renders_a_piano_roll(self):
        evenements = b"\x00\x90\x3c\x64\x60\x80\x3c\x00\x00\xff\x2f\x00"
        fichier = (
            b"MThd" + struct.pack(">IHHH", 6, 0, 1, 96)
            + b"MTrk" + struct.pack(">I", len(evenements)) + evenements
        )
        with tempfile.TemporaryDirectory() as temporaire:
            source = Path(temporaire) / "melodie.mid"
            source.write_bytes(fichier)

            texte, apercu = creer_apercu_midi(source)

            self.assertIn("Notes : 1", texte)
            self.assertIn("96 ticks/noire", texte)
            self.assertIsNotNone(apercu)
            with Image.open(BytesIO(apercu)) as image:
                self.assertEqual(image.size, (460, 260))

    def test_aup3_preview_lists_audacity_project_tables_read_only(self):
        with tempfile.TemporaryDirectory() as temporaire:
            source = Path(temporaire) / "session.aup3"
            with sqlite3.connect(source) as base:
                base.execute("CREATE TABLE sampleblocks (id INTEGER)")
                base.execute("CREATE TABLE autosave (id INTEGER)")

            texte = apercu_aup3(source)

            self.assertIn("Base SQLite valide", texte)
            self.assertIn("autosave", texte)
            self.assertIn("sampleblocks", texte)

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

    def test_program_lookup_finds_bundled_windows_tools_in_their_app_folders(self):
        outils = (
            ("ffmpeg", "ffmpeg/bin/ffmpeg.exe"),
            ("blender", "Blender Foundation/Blender 5.3/blender.exe"),
            ("libreoffice", "LibreOffice/program/soffice.com"),
            ("7z", "7-Zip/7z.exe"),
            ("magick", "ImageMagick/magick.exe"),
            ("fontforge", "FontForgeBuilds/bin/fontforge.exe"),
            ("pdfinfo", "poppler/Library/bin/pdfinfo.exe"),
        )
        with tempfile.TemporaryDirectory() as temporaire:
            racine = Path(temporaire)
            for _, relatif in outils:
                executable = racine / "tools" / relatif
                executable.parent.mkdir(parents=True, exist_ok=True)
                executable.touch()

            with (
                patch("main.__file__", str(racine / "main.py")),
                patch("main.sys.platform", "win32"),
                patch("main.shutil.which", return_value=None),
            ):
                for nom, relatif in outils:
                    with self.subTest(nom=nom):
                        self.assertEqual(
                            trouver_programme(nom),
                            str(racine / "tools" / relatif),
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

    def test_output_directory_is_persisted_between_sessions(self):
        with tempfile.TemporaryDirectory() as temporaire:
            preferences = Path(temporaire) / "config" / "settings.json"
            dossier = Path(temporaire) / "convertis"

            sauvegarder_dossier_sortie(preferences, str(dossier))

            self.assertEqual(charger_dossier_sortie(preferences, "/default"), str(dossier))

    def test_portable_preferences_are_saved_next_to_the_executable(self):
        with tempfile.TemporaryDirectory() as temporaire:
            executable = Path(temporaire) / "Mandarine.exe"
            executable.touch()
            (Path(temporaire) / "portable.txt").touch()

            with patch("main.sys.frozen", True, create=True), patch(
                "main.sys.executable", str(executable)
            ):
                self.assertEqual(
                    dossier_preferences(),
                    Path(temporaire) / "mandarine-settings.json",
                )

    def test_portable_tools_directory_is_searched_before_system_installations(self):
        with tempfile.TemporaryDirectory() as temporaire:
            executable = Path(temporaire) / "Mandarine.exe"
            executable.touch()
            tool = Path(temporaire) / "tools" / "ffmpeg.exe"
            tool.parent.mkdir()
            tool.touch()

            with patch("main.sys.frozen", True, create=True), patch(
                "main.sys.executable", str(executable)
            ), patch("main.sys.platform", "win32"), patch(
                "main.shutil.which", return_value=None
            ):
                self.assertEqual(trouver_programme("ffmpeg"), str(tool))

    def test_missing_preferences_use_the_default_output_directory(self):
        with tempfile.TemporaryDirectory() as temporaire:
            preferences = Path(temporaire) / "settings.json"

            self.assertEqual(charger_dossier_sortie(preferences, "/default"), "/default")

    def test_conversion_progress_is_weighted_by_file_bytes(self):
        self.assertEqual(
            calculer_progressions_octets([128, 4096, 12]),
            [0, 128, 4224, 4236],
        )


if __name__ == "__main__":
    unittest.main()
