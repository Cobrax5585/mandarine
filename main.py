import base64
import bz2
import gzip
import json
import lzma
import math
import os
import queue
import re
import shutil
import sqlite3
import struct
import subprocess
import sys
import tarfile
import tempfile
import threading
import tkinter as tk
import zipfile
from io import BytesIO
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
except ImportError:
    raise SystemExit("Installez tkinterdnd2 : pip install tkinterdnd2")

try:
    from PIL import Image, ImageDraw, ImageTk
except ImportError:
    Image = ImageDraw = ImageTk = None


FORMATS = {
    "Images": (
        "png jpg jpeg webp gif bmp tiff tif ico cur avif heic heif psd "
        "tga dds svg svgz jp2 j2k jxl exr hdr rgb rgba rgbo pnm ppm pgm pbm "
        "pam jbg pict pcx ras xpm xbm wbmp fax sun fts picon webp "
        "cr2 cr3 nef arw dng raf orf rw2 sr2 psb procreate sketch xcf "
        "kra afphoto crw pef srw x3f rwl jfif jfi jif qoi ktx ktx2 "
        "bpg apng dib avifs heifs wp2 flif".split()
    ),
    "Vidéos": (
        "mp4 mov mkv avi webm wmv mpeg mpg m4v 3gp flv ogv ts mts m2ts "
        "mxf vob gif prores mpeg2 mpeg4 rmvb swf wtv mpegts dvr-ms "
        "mkv3d".split()
    ),
    "Audio": (
        "mp3 wav m4a ogg opus aac flac wma aiff aif au amr ac3 alac "
        "ape caf ra rm rmi wv mid midi prores mka dts dtsc dtshd spx "
        "sf2 sf3 au mid rmi".split()
    ),
    "Documents": (
        "pdf doc docx dot dotx dotm docm odt ott rtf txt text md html htm "
        "xhtml xml fodt epub mobi azw azw3 fb2 djvu ps eps xps sxw"
        " odp otp ppt pptx pot potx potm pps ppsx odp fodp pptm odg otg "
        "fodg sxi xls xlsx xlsm xlsb ods ots csv tsv fods sxc numbers "
        "dbf wks wk1 pages keynote one tex prproj aup3 flp rmd typ indt "
        "indd idml pub pubmmd keynote texi csl".split()
    ),
    "Modèles 3D": (
        "obj fbx dae stl ply gltf glb 3ds 3mf blend max c4d amf off "
        "x3d x3db wrl vrml usd usda usdc usdz abc ase bvh dxf dwg "
        "igs iges step stp sat scad unitypackage uasset gcode pak vtf "
        "b3d lwo lws pmx pmd vox nif x ma mtl mdd".split()
    ),
    "Archives": (
        "7z zip rar tar tgz tbz2 txz tlz tzst zst gz bz2 xz lz lzma "
        "lz4 lzo arj cab chm cpio deb rpm dmg iso img squashfs udf xar "
        "hfs hfsx wim swm vhd vhdx vmdk qcow qcow2 ape ra ris "
        "apk aab msi exe pkg ace sit sea sea2 arc sqx ha lha lzh "
        "zpaq z".split()
    ),
    "Polices": "ttf otf woff woff2 pfb pfm fon dfont".split(),
    "Code": "py js ts json yaml yml toml ini cfg conf css html xml sql".split(),
    "Données": (
        "csv tsv txt json jsonl ndjson xml yaml yml toml ini cfg conf "
        "sqlite sqlite3 db mdb accdb parquet avro orc feather h5 hdf5 "
        "npy npz msgpack protobuf".split()
    ),
    "Sous-titres": "srt ass ssa vtt sub sbv lrc mpl mps smi stl ttml".split(),
    "CAO": (
        "dwg dxf dgn dwf skp rvt ifc step stp iges igs sat brep brep "
        "prt sldprt sldasm asm solid par psm x_t x_b jt catpart catproduct "
        "cgr 3dxml scad".split()
    ),
    "Vecteurs": (
        "svg svgz eps ai pdf ps emf wmf cdr cmx fh11 dxf plt hpgl "
        "wmf odg otg fodg sxd".split()
    ),
    "E-mail": "eml msg pst ost mbox mht mhtml".split(),
    "Bases de données": "sql sqlite sqlite3 db db3 mdb accdb odb".split(),
    "Certificats": "crt cer pem der p12 pfx p7b p7c csr key pub jks keystore".split(),
    "Disques": "iso img bin cue mds nrg ccd daa dmg vhd vhdx vmdk qcow qcow2".split(),
    "Web": "html htm xhtml css js ts jsx tsx json xml rss atom wasm".split(),
    "Encodage": "base64 hex bin txt".split(),
}

IMAGE_EXTS = set(FORMATS["Images"])
RAW_IMAGE_EXTS = {"bin", "raw"}
VIDEO_EXTS = set(FORMATS["Vidéos"])
AUDIO_EXTS = set(FORMATS["Audio"])
DOCUMENT_EXTS = set(FORMATS["Documents"])
ARCHIVE_EXTS = set(FORMATS["Archives"])
MODEL_3D_EXTS = set(FORMATS["Modèles 3D"])
FONT_EXTS = set(FORMATS["Polices"])
CODE_EXTS = set(FORMATS["Code"])
DATA_EXTS = set(FORMATS["Données"])
SUBTITLE_EXTS = set(FORMATS["Sous-titres"])
CAD_EXTS = set(FORMATS["CAO"])
VECTOR_EXTS = set(FORMATS["Vecteurs"])
EMAIL_EXTS = set(FORMATS["E-mail"])
DATABASE_EXTS = set(FORMATS["Bases de données"])
CERT_EXTS = set(FORMATS["Certificats"])
DISK_EXTS = set(FORMATS["Disques"])
WEB_EXTS = set(FORMATS["Web"])
ENCODING_EXTS = set(FORMATS["Encodage"])

OFFICE_WRITER_EXTS = {
    "pdf", "doc", "docx", "dot", "dotx", "dotm", "docm", "odt", "ott",
    "rtf", "txt", "html", "htm", "xhtml", "fodt",
}
OFFICE_CALC_EXTS = {
    "xls", "xlsx", "xlsm", "xlsb", "ods", "ots", "csv", "tsv", "fods",
}
OFFICE_IMPRESS_EXTS = {
    "odp", "otp", "ppt", "pptx", "pot", "potx", "potm", "pps", "ppsx",
    "pptm", "fodp",
}
OFFICE_WRITER_INPUT_EXTS = OFFICE_WRITER_EXTS | {"sxw"}
OFFICE_INPUT_EXTS = (
    OFFICE_WRITER_INPUT_EXTS | OFFICE_CALC_EXTS | OFFICE_IMPRESS_EXTS
)
ARCHIVE_CREATE_EXTS = {"7z", "zip", "tar", "gz", "bz2", "xz", "tgz", "tbz2", "txz"}
ENCODING_CONVERT_EXTS = {"base64", "hex"}
BLENDER_IMPORT_EXTS = {
    "obj", "fbx", "gltf", "glb", "ply", "stl", "blend", "abc",
    "usd", "usda", "usdc", "usdz",
}
BLENDER_EXPORT_EXTS = {
    "obj", "fbx", "gltf", "glb", "ply", "stl", "blend", "abc",
    "usd", "usda", "usdc", "usdz",
}
OPTIONAL_TOOLS = (
    ("ffmpeg", "FFmpeg (audio et vidéo)", "Gyan.FFmpeg", ("ffmpeg", "ffprobe")),
    ("blender", "Blender (modèles 3D)", "BlenderFoundation.Blender", ("blender",)),
    ("libreoffice", "LibreOffice (documents)", "TheDocumentFoundation.LibreOffice", ("libreoffice",)),
    ("7zip", "7-Zip (archives)", "7zip.7zip", ("7z",)),
    ("imagemagick", "ImageMagick (images et vecteurs)", "ImageMagick.ImageMagick", ("magick",)),
    ("fontforge", "FontForge (polices)", "FontForge.FontForge", ("fontforge",)),
    ("poppler", "Poppler (aperçu PDF)", "oschwartz10612.Poppler", ("pdfinfo", "pdftoppm")),
)

WINDOWS_TOOL_FILES = {
    "ffmpeg": ("ffmpeg.exe",),
    "ffprobe": ("ffprobe.exe",),
    "blender": ("blender.exe",),
    "soffice": ("soffice.com", "soffice.exe"),
    "libreoffice": ("soffice.com", "soffice.exe", "libreoffice.exe"),
    "7z": ("7z.exe", "7zz.exe"),
    "7zz": ("7zz.exe", "7z.exe"),
    "magick": ("magick.exe",),
    "convert": ("magick.exe",),
    "fontforge": ("fontforge.exe",),
    "pdfinfo": ("pdfinfo.exe",),
    "pdftoppm": ("pdftoppm.exe",),
    "winget": ("winget.exe",),
}

PORTABLE_WINDOWS_TOOL_PATHS = {
    "ffmpeg.exe": ("ffmpeg/bin/ffmpeg.exe",),
    "ffprobe.exe": ("ffmpeg/bin/ffprobe.exe",),
    "blender.exe": ("Blender Foundation/Blender */blender.exe",),
    "soffice.com": ("LibreOffice/program/soffice.com",),
    "soffice.exe": ("LibreOffice/program/soffice.exe",),
    "libreoffice.exe": ("LibreOffice/program/soffice.exe",),
    "7z.exe": ("7-Zip/7z.exe",),
    "7zz.exe": ("7-Zip/7zz.exe", "7-Zip/7z.exe"),
    "magick.exe": ("ImageMagick*/magick.exe",),
    "fontforge.exe": ("FontForgeBuilds/bin/fontforge.exe",),
    "pdfinfo.exe": ("poppler/Library/bin/pdfinfo.exe",),
    "pdftoppm.exe": ("poppler/Library/bin/pdftoppm.exe",),
}


def formats_convertibles(extension_source):
    extension_source = extension_source.lower().lstrip(".")
    formats = set(ARCHIVE_CREATE_EXTS | ENCODING_CONVERT_EXTS)
    if extension_source in IMAGE_EXTS | VECTOR_EXTS:
        formats.update(IMAGE_EXTS | VECTOR_EXTS | RAW_IMAGE_EXTS)
    if extension_source in VIDEO_EXTS | AUDIO_EXTS:
        formats.update(VIDEO_EXTS | AUDIO_EXTS)
    if extension_source in OFFICE_INPUT_EXTS:
        formats.add("pdf")
        if extension_source in OFFICE_WRITER_INPUT_EXTS:
            formats.update(OFFICE_WRITER_EXTS)
        elif extension_source in OFFICE_CALC_EXTS:
            formats.update(OFFICE_CALC_EXTS)
        elif extension_source in OFFICE_IMPRESS_EXTS:
            formats.update(OFFICE_IMPRESS_EXTS)
    if extension_source in BLENDER_IMPORT_EXTS:
        formats.update(BLENDER_EXPORT_EXTS)
    if extension_source in FONT_EXTS:
        formats.update(FONT_EXTS)
    formats.discard(extension_source)
    return formats


def dossier_preferences():
    if getattr(sys, "frozen", False):
        executable_dir = Path(sys.executable).resolve().parent
        if (executable_dir / "portable.txt").is_file():
            return executable_dir / "mandarine-settings.json"

    if sys.platform == "win32":
        racine = Path(os.environ.get("APPDATA", Path.home() / "AppData/Roaming"))
    elif sys.platform == "darwin":
        racine = Path.home() / "Library/Application Support"
    else:
        racine = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return racine / "Mandarine" / "settings.json"


def charger_dossier_sortie(chemin, defaut):
    try:
        preferences = json.loads(Path(chemin).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return str(defaut)
    except (OSError, json.JSONDecodeError) as erreur:
        raise ValueError(f"Impossible de lire les préférences : {erreur}") from erreur

    dossier = preferences.get("dossier_sortie") if isinstance(preferences, dict) else None
    if not isinstance(dossier, str) or not dossier.strip():
        raise ValueError("Le dossier de sortie enregistré est invalide.")
    return dossier


def sauvegarder_dossier_sortie(chemin, dossier):
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(
        json.dumps({"dossier_sortie": dossier}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def calculer_progressions_octets(tailles):
    progressions = [0]
    for taille in tailles:
        progressions.append(progressions[-1] + taille)
    return progressions


def trouver_programme(*noms):
    candidats = []
    for nom in noms:
        if sys.platform == "win32":
            candidats.extend(WINDOWS_TOOL_FILES.get(nom.lower(), (nom,)))
        else:
            candidats.append(nom)

    dossier_execution = (
        Path(sys.executable).resolve().parent
        if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parent
    )
    for dossier_outils in (dossier_execution / "tools", dossier_execution / "tools" / "bin"):
        for candidat in candidats:
            noms_fichiers = (
                WINDOWS_TOOL_FILES.get(candidat.lower(), (candidat,))
                if sys.platform == "win32"
                else (candidat,)
            )
            for nom_fichier in noms_fichiers:
                chemin = dossier_outils / nom_fichier
                if chemin.is_file():
                    return str(chemin)

    if sys.platform == "win32":
        dossier_outils = dossier_execution / "tools"
        for candidat in candidats:
            for nom_fichier in WINDOWS_TOOL_FILES.get(candidat.lower(), (candidat,)):
                for relatif in PORTABLE_WINDOWS_TOOL_PATHS.get(nom_fichier.lower(), ()):
                    for chemin in dossier_outils.glob(relatif):
                        if chemin.is_file():
                            return str(chemin)

    for candidat in candidats:
        chemin = shutil.which(candidat)
        if chemin:
            return chemin

    if sys.platform != "win32":
        return None

    racines = [
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")),
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")),
        Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local")) / "Programs",
    ]
    appdata = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
    liens_winget = appdata / "Microsoft/WinGet/Links"
    alias_windows = appdata / "Microsoft/WindowsApps"
    for candidat in candidats:
        for racine in (liens_winget, alias_windows):
            for nom in WINDOWS_TOOL_FILES.get(candidat.removesuffix(".exe").lower(), (candidat,)):
                chemin = racine / nom
                if chemin.is_file():
                    return str(chemin)

    emplacements = {
        "ffmpeg.exe": ("FFmpeg/bin/ffmpeg.exe", "ffmpeg/bin/ffmpeg.exe"),
        "ffprobe.exe": ("FFmpeg/bin/ffprobe.exe", "ffmpeg/bin/ffprobe.exe"),
        "blender.exe": ("Blender Foundation/Blender*/blender.exe",),
        "soffice.com": ("LibreOffice/program/soffice.com",),
        "soffice.exe": ("LibreOffice/program/soffice.exe",),
        "libreoffice.exe": ("LibreOffice/program/soffice.exe",),
        "7z.exe": ("7-Zip/7z.exe",),
        "7zz.exe": ("7-Zip/7zz.exe", "7-Zip/7z.exe"),
        "magick.exe": ("ImageMagick*/magick.exe",),
        "fontforge.exe": (
            "FontForgeBuilds/bin/fontforge.exe",
            "FontForge/bin/fontforge.exe",
        ),
        "pdfinfo.exe": ("poppler/Library/bin/pdfinfo.exe", "Poppler/Library/bin/pdfinfo.exe"),
        "pdftoppm.exe": ("poppler/Library/bin/pdftoppm.exe", "Poppler/Library/bin/pdftoppm.exe"),
    }

    for candidat in candidats:
        for relative in emplacements.get(candidat.lower(), ()):
            for racine in racines:
                chemin_pattern = racine / relative
                correspondances = list(racine.glob(relative))
                for chemin in correspondances:
                    if chemin.is_file():
                        return str(chemin)
                if chemin_pattern.is_file():
                    return str(chemin_pattern)

    packages_winget = appdata / "Microsoft/WinGet/Packages"
    package_ids = {
        "ffmpeg.exe": "Gyan.FFmpeg",
        "ffprobe.exe": "Gyan.FFmpeg",
        "blender.exe": "BlenderFoundation.Blender",
        "soffice.com": "TheDocumentFoundation.LibreOffice",
        "soffice.exe": "TheDocumentFoundation.LibreOffice",
        "libreoffice.exe": "TheDocumentFoundation.LibreOffice",
        "7z.exe": "7zip.7zip",
        "7zz.exe": "7zip.7zip",
        "magick.exe": "ImageMagick.ImageMagick",
        "fontforge.exe": "FontForge.FontForge",
        "pdfinfo.exe": "oschwartz10612.Poppler",
        "pdftoppm.exe": "oschwartz10612.Poppler",
    }
    for candidat in candidats:
        package_id = package_ids.get(candidat.lower())
        if not package_id:
            continue
        for package in packages_winget.glob(f"{package_id}_*"):
            for pattern in (
                candidat,
                f"*/{candidat}",
                f"*/bin/{candidat}",
                f"*/Library/bin/{candidat}",
                f"*/*/{candidat}",
                f"*/*/bin/{candidat}",
            ):
                for chemin in package.glob(pattern):
                    if chemin.is_file():
                        return str(chemin)
    return None


def outils_optionnels_manquants():
    return [
        outil
        for outil in OPTIONAL_TOOLS
        if not all(trouver_programme(nom) for nom in outil[3])
    ]


def message_outil_absent(nom, commande_linux):
    if sys.platform == "win32":
        return f"{nom} est absent. Cliquez sur « Outils » en haut de la fenêtre pour l’installer."
    return f"Installez {nom} : {commande_linux}"


def creer_svg_depuis_image(source, cible):
    if not Image:
        raise RuntimeError("Pillow est nécessaire pour créer un SVG avec image intégrée.")
    with Image.open(source) as original:
        image = original.convert("RGBA")
        if image.width <= 0 or image.height <= 0:
            raise RuntimeError("L’image source est vide ou invalide.")
        image_png = BytesIO()
        image.save(image_png, format="PNG")
    encoded = base64.b64encode(image_png.getvalue()).decode("ascii")
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{image.width}" height="{image.height}" '
        f'viewBox="0 0 {image.width} {image.height}">'
        f'<image width="{image.width}" height="{image.height}" '
        f'href="data:image/png;base64,{encoded}"/>'
        "</svg>"
    )
    Path(cible).write_text(svg, encoding="utf-8")


def convertir_image_rgb565(source, cible):
    if not Image:
        raise RuntimeError("Pillow est nécessaire pour convertir une image en BIN/RAW.")

    with Image.open(source) as original:
        image = original.convert("RGB").resize((80, 160), Image.Resampling.LANCZOS)
        pixels = image.tobytes()

    rgb565 = bytearray(80 * 160 * 2)
    for index in range(0, len(pixels), 3):
        red, green, blue = pixels[index:index + 3]
        valeur = ((red & 0xF8) << 8) | ((green & 0xFC) << 3) | (blue >> 3)
        struct.pack_into(">H", rgb565, index // 3 * 2, valeur)
    Path(cible).write_bytes(rgb565)


def noms_membres_archive(lignes):
    return [ligne.split(maxsplit=5)[-1] for ligne in lignes if ligne.strip()]


def creer_apercu_cr3(chemin):
    if Image:
        try:
            with Image.open(chemin) as image:
                image.thumbnail((230, 230))
                sortie = BytesIO()
                image.convert("RGBA").save(sortie, format="PNG")
            return "Photo RAW Canon CR3", sortie.getvalue()
        except (OSError, ValueError, Image.DecompressionBombError):
            pass

    programme = trouver_programme("magick", "convert")
    if programme and Image:
        try:
            resultat = subprocess.run(
                [
                    programme, f"{chemin}[0]", "-thumbnail", "230x230", "png:-",
                ],
                capture_output=True,
                timeout=20,
                check=True,
            )
            with Image.open(BytesIO(resultat.stdout)) as image:
                image.thumbnail((230, 230))
                sortie = BytesIO()
                image.convert("RGBA").save(sortie, format="PNG")
            return "Photo RAW Canon CR3", sortie.getvalue()
        except (
            OSError, ValueError, Image.DecompressionBombError,
            subprocess.CalledProcessError, subprocess.TimeoutExpired,
        ):
            pass
    return "Photo RAW Canon CR3\nAperçu RAW indisponible (ImageMagick/libraw requis).", None


def creer_apercu_paquet(chemin, ext):
    nom_format = "Document Apple Pages" if ext == "pages" else "Paquet Android APK"
    texte = f"{nom_format}\nAperçu du contenu indisponible"
    image_data = None
    try:
        if Path(chemin).stat().st_size > 256 * 1024 * 1024:
            return f"{nom_format}\nFichier volumineux · aperçu limité", None
        with zipfile.ZipFile(chemin) as archive:
            membres = [membre for membre in archive.infolist() if not membre.is_dir()]
            lignes = [membre.filename for membre in membres[:14]]
            texte = (
                f"{nom_format}\n{len(membres)} élément(s)\n\n"
                + "\n".join(lignes)
            )
            if ext == "pages":
                candidats = [
                    membre for membre in membres
                    if Path(membre.filename).name.lower() in {
                        "preview.jpg", "preview.jpeg", "thumbnail.jpg", "thumbnail.jpeg",
                    }
                ]
            else:
                candidats = [
                    membre for membre in membres
                    if membre.filename.lower().startswith("res/")
                    and Path(membre.filename).suffix.lower() in {".png", ".webp", ".jpg", ".jpeg"}
                    and any(
                        mot in Path(membre.filename).name.lower()
                        for mot in ("ic_launcher", "launcher", "icon")
                    )
                ]
            if Image and candidats:
                try:
                    membre = min(candidats, key=lambda element: element.file_size)
                    if membre.file_size <= 10 * 1024 * 1024:
                        with archive.open(membre) as fichier, Image.open(fichier) as image:
                            image.thumbnail((230, 230))
                            sortie = BytesIO()
                            image.convert("RGBA").save(sortie, format="PNG")
                            image_data = sortie.getvalue()
                except (OSError, ValueError, Image.DecompressionBombError):
                    image_data = None
    except (OSError, zipfile.BadZipFile, RuntimeError):
        pass
    return texte, image_data


def apercu_step(chemin):
    chemin = Path(chemin)
    try:
        if chemin.stat().st_size > 16 * 1024 * 1024:
            return "Modèle CAO STEP\nFichier volumineux · aperçu limité"
        contenu = chemin.read_text(encoding="latin-1", errors="replace")
    except OSError:
        return "Modèle CAO STEP\nFichier illisible"
    schema = re.search(r"FILE_SCHEMA\s*\(\s*\(\s*'([^']+)", contenu, re.IGNORECASE)
    nom = re.search(r"FILE_NAME\s*\(\s*'((?:''|[^'])*)'", contenu, re.IGNORECASE)
    entites = re.findall(r"=\s*([A-Z][A-Z0-9_]*)\s*\(", contenu)
    comptes = {}
    for entite in entites:
        comptes[entite] = comptes.get(entite, 0) + 1
    nom_fichier = nom.group(1).replace("''", "'") if nom else chemin.name
    lignes = [
        "Modèle CAO STEP",
        f"Schéma : {schema.group(1) if schema else 'non indiqué'}",
        f"Nom : {nom_fichier}",
        f"Entités géométriques : {len(entites)}",
        "Aperçu géométrique non disponible dans ce format.",
    ]
    principales = [
        f"{label} : {comptes[label]}"
        for label in ("MANIFOLD_SOLID_BREP", "ADVANCED_FACE", "CLOSED_SHELL")
        if comptes.get(label)
    ]
    if principales:
        lignes.insert(4, " · ".join(principales))
    return "\n".join(lignes)


def creer_apercu_gcode(chemin):
    chemin = Path(chemin)
    segments = []
    x = y = 0.0
    z = 0.0
    absolu = True
    mouvements = 0
    couches = set()
    lignes_lues = 0
    try:
        fichier = chemin.open("r", encoding="utf-8", errors="replace")
    except OSError:
        return "Parcours G-code\nFichier illisible", None
    with fichier:
        for ligne in fichier:
            lignes_lues += 1
            if lignes_lues > 200_000:
                break
            ligne = ligne.split(";", 1)[0].split("(", 1)[0].strip().upper()
            if not ligne:
                continue
            if re.search(r"\bG90\b", ligne):
                absolu = True
            elif re.search(r"\bG91\b", ligne):
                absolu = False
            commande = re.match(r"^G0?([01])(?:\s|$)", ligne)
            if not commande:
                continue
            valeurs = {}
            for axe, valeur in re.findall(r"\b([XYZEF])\s*(-?\d+(?:\.\d+)?)", ligne):
                valeur = float(valeur)
                if math.isfinite(valeur) and abs(valeur) <= 1_000_000:
                    valeurs[axe] = valeur
            if "Z" in valeurs:
                z = valeurs["Z"] if absolu else z + valeurs["Z"]
                couches.add(z)
            nouveau_x = valeurs.get("X", x) if absolu else x + valeurs.get("X", 0.0)
            nouveau_y = valeurs.get("Y", y) if absolu else y + valeurs.get("Y", 0.0)
            if "X" in valeurs or "Y" in valeurs:
                segments.append((x, y, nouveau_x, nouveau_y, commande.group(1) == "1"))
                mouvements += 1
                x, y = nouveau_x, nouveau_y
    image_data = None
    if segments and Image and ImageDraw:
        image = Image.new("RGB", (460, 460), "#fffdf9")
        dessin = ImageDraw.Draw(image)
        minimum_x = min(min(segment[0], segment[2]) for segment in segments)
        maximum_x = max(max(segment[0], segment[2]) for segment in segments)
        minimum_y = min(min(segment[1], segment[3]) for segment in segments)
        maximum_y = max(max(segment[1], segment[3]) for segment in segments)
        largeur = max(maximum_x - minimum_x, 1e-9)
        hauteur = max(maximum_y - minimum_y, 1e-9)
        echelle = min(390 / largeur, 390 / hauteur)
        decalage_x = (460 - largeur * echelle) / 2
        decalage_y = (460 - hauteur * echelle) / 2

        def projeter(px, py):
            return (
                round(decalage_x + (px - minimum_x) * echelle),
                round(460 - decalage_y - (py - minimum_y) * echelle),
            )

        for debut_x, debut_y, fin_x, fin_y, extrusion in segments:
            dessin.line(
                (projeter(debut_x, debut_y), projeter(fin_x, fin_y)),
                fill="#d8792b" if extrusion else "#d7d0c8",
                width=3 if extrusion else 1,
            )
        sortie = BytesIO()
        image.resize((230, 230), Image.Resampling.LANCZOS).save(sortie, format="PNG")
        image_data = sortie.getvalue()
    texte = (
        f"Parcours G-code · {chemin.name}\n"
        f"Déplacements G0/G1 XY : {mouvements}\n"
        f"Coordonnées Z distinctes : {len(couches)}\n"
        f"Lignes analysées : {min(lignes_lues, 200_000)}"
    )
    if lignes_lues > 200_000:
        texte += "\nAperçu limité aux 200 000 premières lignes."
    return texte, image_data


def creer_apercu_midi(chemin):
    chemin = Path(chemin)
    try:
        if chemin.stat().st_size > 16 * 1024 * 1024:
            return "Partition MIDI\nFichier volumineux · aperçu limité", None
        donnees = chemin.read_bytes()
    except OSError:
        return "Partition MIDI\nFichier illisible", None
    if len(donnees) < 14 or donnees[:4] != b"MThd":
        return "Fichier MIDI invalide ou non reconnu", None
    longueur_entete = struct.unpack_from(">I", donnees, 4)[0]
    if longueur_entete < 6 or 8 + longueur_entete > len(donnees):
        return "En-tête MIDI invalide", None
    format_midi, nombre_pistes, division = struct.unpack_from(">HHH", donnees, 8)
    if division & 0x8000:
        fps = struct.unpack("b", bytes([(division >> 8) & 0xFF]))[0]
        ticks = f"SMPTE ({fps} fps)"
    else:
        ticks = f"{division} ticks/noire"
    curseur = 8 + longueur_entete
    notes = []
    derniere_tique = 0
    pistes_lues = 0

    def lire_varlen(contenu, position):
        valeur = 0
        for _ in range(4):
            if position >= len(contenu):
                raise ValueError("Événement MIDI tronqué")
            octet = contenu[position]
            position += 1
            valeur = (valeur << 7) | (octet & 0x7F)
            if not octet & 0x80:
                return valeur, position
        raise ValueError("Valeur MIDI invalide")

    try:
        for _ in range(min(nombre_pistes, 64)):
            if donnees[curseur:curseur + 4] != b"MTrk":
                break
            longueur = struct.unpack_from(">I", donnees, curseur + 4)[0]
            debut = curseur + 8
            fin = debut + longueur
            if fin > len(donnees):
                break
            contenu = donnees[debut:fin]
            position = 0
            tique = 0
            statut_courant = None
            notes_ouvertes = {}
            evenements = 0
            while position < len(contenu) and evenements < 100_000:
                delta, position = lire_varlen(contenu, position)
                tique += delta
                if position >= len(contenu):
                    break
                octet = contenu[position]
                if octet & 0x80:
                    position += 1
                    statut = octet
                elif statut_courant is not None:
                    statut = statut_courant
                else:
                    break
                evenements += 1
                if statut == 0xFF:
                    if position >= len(contenu):
                        break
                    position += 1
                    taille, position = lire_varlen(contenu, position)
                    position = min(position + taille, len(contenu))
                    statut_courant = None
                    continue
                if statut in (0xF0, 0xF7):
                    taille, position = lire_varlen(contenu, position)
                    position = min(position + taille, len(contenu))
                    statut_courant = None
                    continue
                if statut < 0xF0:
                    statut_courant = statut
                type_message = statut & 0xF0
                taille_donnees = 1 if type_message in (0xC0, 0xD0) else 2
                if position + taille_donnees > len(contenu):
                    break
                note = contenu[position]
                velocite = contenu[position + 1] if taille_donnees == 2 else 0
                position += taille_donnees
                canal = statut & 0x0F
                cle = (canal, note)
                if type_message == 0x90 and velocite:
                    notes_ouvertes.setdefault(cle, []).append(tique)
                elif type_message == 0x80 or (type_message == 0x90 and not velocite):
                    ouvertes = notes_ouvertes.get(cle)
                    if ouvertes:
                        notes.append((ouvertes.pop(), max(tique, 1), note))
                if len(notes) >= 5000:
                    break
            derniere_tique = max(derniere_tique, tique)
            pistes_lues += 1
            curseur = fin
    except (ValueError, struct.error):
        return "Partition MIDI\nDonnées d’événements illisibles", None

    image_data = None
    if notes and Image and ImageDraw:
        largeur, hauteur = 460, 260
        image = Image.new("RGB", (largeur, hauteur), "#fffdf9")
        dessin = ImageDraw.Draw(image)
        plus_basse = min(note[2] for note in notes)
        plus_haute = max(note[2] for note in notes)
        plage = max(plus_haute - plus_basse + 1, 1)
        fin_temps = max(derniere_tique, max(note[1] for note in notes), 1)
        for numero in range(plage + 1):
            y = hauteur - 12 - round(numero * (hauteur - 24) / plage)
            dessin.line((12, y, largeur - 12, y), fill="#eee7df", width=1)
        for debut, fin, hauteur_note in notes:
            x1 = 12 + round(debut * (largeur - 24) / fin_temps)
            x2 = max(x1 + 2, 12 + round(fin * (largeur - 24) / fin_temps))
            y1 = hauteur - 12 - round((hauteur_note - plus_basse + 1) * (hauteur - 24) / plage)
            y2 = y1 + max(3, (hauteur - 24) // plage)
            dessin.rectangle((x1, y1, min(x2, largeur - 12), y2), fill="#dd7a2c")
        sortie = BytesIO()
        image.save(sortie, format="PNG")
        image_data = sortie.getvalue()
    texte = (
        f"Partition MIDI · format {format_midi}\n"
        f"Pistes analysées : {pistes_lues}/{nombre_pistes}\n"
        f"Notes : {len(notes)} · {ticks}"
    )
    return texte, image_data


def apercu_aup3(chemin):
    nom = Path(chemin).name
    try:
        uri = f"{Path(chemin).resolve().as_uri()}?mode=ro"
        with sqlite3.connect(uri, uri=True, timeout=2) as base:
            base.execute("PRAGMA query_only=ON")
            tables = [
                ligne[0] for ligne in base.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name LIMIT 30"
                )
            ]
    except (OSError, sqlite3.Error):
        return f"Projet Audacity AUP3 · {nom}\nBase de projet illisible"
    contenu = "\n".join(tables[:12]) if tables else "Aucune table détectée"
    return (
        f"Projet Audacity AUP3 · {nom}\n"
        f"Base SQLite valide · {len(tables)} table(s)\n\n{contenu}"
    )


def creer_apercu_stl(chemin):
    if not Image or not ImageDraw:
        return None

    chemin = Path(chemin)
    try:
        if chemin.stat().st_size > 32 * 1024 * 1024:
            return None
        donnees = chemin.read_bytes()
    except OSError:
        return None

    triangles = []
    if len(donnees) >= 84:
        nombre = struct.unpack_from("<I", donnees, 80)[0]
        if nombre and 84 + nombre * 50 == len(donnees):
            nombre = min(nombre, 100_000)
            for index in range(nombre):
                valeurs = struct.unpack_from("<12fH", donnees, 84 + index * 50)
                triangle = (valeurs[3:6], valeurs[6:9], valeurs[9:12])
                if all(math.isfinite(valeur) for point in triangle for valeur in point):
                    triangles.append(triangle)

    if not triangles:
        texte = donnees.decode("utf-8", errors="replace")
        sommets = []
        for ligne in texte.splitlines():
            correspondance = re.match(r"\s*vertex\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)", ligne, re.IGNORECASE)
            if correspondance:
                try:
                    sommet = tuple(float(valeur) for valeur in correspondance.groups())
                except ValueError:
                    continue
                if all(math.isfinite(valeur) for valeur in sommet):
                    sommets.append(sommet)
                    if len(sommets) >= 300_000:
                        break
        triangles = [
            tuple(sommets[index:index + 3])
            for index in range(0, len(sommets) - 2, 3)
        ]

    if not triangles:
        return None

    points = [point for triangle in triangles for point in triangle]
    projetes = [
        ((x - y) * 0.8660254, (x + y) * 0.5 - z * 0.8660254)
        for x, y, z in points
    ]
    minimum_x = min(point[0] for point in projetes)
    maximum_x = max(point[0] for point in projetes)
    minimum_y = min(point[1] for point in projetes)
    maximum_y = max(point[1] for point in projetes)
    largeur = maximum_x - minimum_x
    hauteur = maximum_y - minimum_y
    if largeur <= 0 or hauteur <= 0:
        return None

    cote = 690
    marge = 55
    echelle = min((cote - 2 * marge) / largeur, (cote - 2 * marge) / hauteur)
    image = Image.new("RGBA", (cote, cote), "#FFFDF9")
    dessin = ImageDraw.Draw(image)
    centre_x = cote / 2
    centre_y = cote / 2

    def projeter(point):
        x, y = (point[0] - point[1]) * 0.8660254, (point[0] + point[1]) * 0.5 - point[2] * 0.8660254
        return (
            centre_x + (x - (minimum_x + maximum_x) / 2) * echelle,
            centre_y + (y - (minimum_y + maximum_y) / 2) * echelle,
        )

    faces = []
    for triangle in triangles:
        a, b, c = triangle
        u = tuple(b[index] - a[index] for index in range(3))
        v = tuple(c[index] - a[index] for index in range(3))
        normale = (
            u[1] * v[2] - u[2] * v[1],
            u[2] * v[0] - u[0] * v[2],
            u[0] * v[1] - u[1] * v[0],
        )
        longueur = math.sqrt(sum(valeur * valeur for valeur in normale))
        if longueur == 0:
            continue
        lumiere = abs((normale[0] * 0.35 + normale[1] * -0.45 + normale[2] * 0.82) / longueur)
        intensite = 0.58 + 0.42 * lumiere
        couleur = (int(225 * intensite), int(111 * intensite), int(24 * intensite), 255)
        faces.append((sum(point[2] for point in triangle) / 3, triangle, couleur))

    for _profondeur, triangle, couleur in sorted(faces, key=lambda face: face[0]):
        dessin.polygon([projeter(point) for point in triangle], fill=couleur, outline="#8C430B")

    image = image.resize((230, 230), Image.Resampling.LANCZOS)
    sortie = BytesIO()
    image.save(sortie, format="PNG")
    return sortie.getvalue()


def creer_archive(source, cible, fmt, executer_processus, programme_7z=None):
    source = Path(source)
    cible = Path(cible)
    if fmt == "zip":
        with zipfile.ZipFile(cible, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.write(source, arcname=source.name)
    elif fmt == "tar":
        with tarfile.open(cible, "w") as archive:
            archive.add(source, arcname=source.name)
    elif fmt in {"tgz", "tbz2", "txz"}:
        compression, mode = {
            "tgz": (gzip, "w:gz"),
            "tbz2": (bz2, "w:bz2"),
            "txz": (lzma, "w:xz"),
        }[fmt]
        if source.suffix.lower() == ".tar" and tarfile.is_tarfile(source):
            with compression.open(cible, "wb") as sortie, source.open("rb") as entree:
                shutil.copyfileobj(entree, sortie)
        else:
            with tarfile.open(cible, mode) as archive:
                archive.add(source, arcname=source.name)
    elif fmt in {"gz", "bz2", "xz"}:
        compression = {"gz": gzip, "bz2": bz2, "xz": lzma}[fmt]
        with compression.open(cible, "wb") as sortie, source.open("rb") as entree:
            shutil.copyfileobj(entree, sortie)
    elif fmt == "7z":
        if not programme_7z:
            raise RuntimeError("7-Zip est nécessaire pour créer une archive .7z.")
        executer_processus(
            [programme_7z, "a", "-t7z", str(cible), str(source)]
        )
    else:
        raise RuntimeError(f"Création d’archives .{fmt} non prise en charge.")


ORANGE = "#F58220"
ORANGE_DARK = "#D96B12"
CREAM = "#FFF8F1"
INK = "#33251C"
MUTED = "#806F63"
LINE = "#E7D9CC"


class BarreDefilement(tk.Canvas):
    def __init__(self, master, command):
        super().__init__(
            master,
            width=14,
            bg=CREAM,
            highlightthickness=0,
            bd=0,
            takefocus=True,
        )
        self.command = command
        self.first = 0.0
        self.last = 1.0
        self._decalage_glissement = None
        self.bind("<Configure>", lambda _event: self._dessiner())
        self.bind("<Button-1>", self._cliquer)
        self.bind("<B1-Motion>", self._glisser)
        self.bind("<MouseWheel>", self._molette)
        self.bind("<Button-4>", lambda _event: self._defiler(-3))
        self.bind("<Button-5>", lambda _event: self._defiler(3))
        self.bind("<Up>", lambda _event: self._defiler(-1))
        self.bind("<Down>", lambda _event: self._defiler(1))
        self.bind("<Prior>", lambda _event: self._defiler(-1, "pages"))
        self.bind("<Next>", lambda _event: self._defiler(1, "pages"))
        self.bind("<Home>", lambda _event: self._aller(0))
        self.bind("<End>", lambda _event: self._aller(1))

    def set(self, first, last):
        self.first = float(first)
        self.last = float(last)
        self._dessiner()

    def _geometrie_pouce(self):
        hauteur = self.winfo_height()
        debut_piste = min(7, hauteur / 2)
        fin_piste = max(debut_piste, hauteur - debut_piste)
        hauteur_piste = fin_piste - debut_piste
        fraction_visible = max(0.0, min(1.0, self.last - self.first))
        hauteur_pouce = min(
            hauteur_piste,
            max(30, hauteur_piste * fraction_visible),
        )
        deplacement = hauteur_piste - hauteur_pouce
        part_defilee = max(0.0, 1.0 - fraction_visible)
        position = debut_piste
        if deplacement and part_defilee:
            position += min(1.0, max(0.0, self.first / part_defilee)) * deplacement
        return (
            debut_piste,
            fin_piste,
            position,
            position + hauteur_pouce,
            deplacement,
            part_defilee,
        )

    def _dessiner(self):
        self.delete("all")
        debut, fin, haut, bas, _deplacement, _part_defilee = self._geometrie_pouce()
        if self.last - self.first >= 1.0:
            return
        x = self.winfo_width() / 2
        self.create_line(
            x, debut, x, fin,
            fill="#F2E4D7",
            width=12,
            capstyle=tk.ROUND,
        )
        self.create_line(
            x, haut + 4, x, bas - 4,
            fill=ORANGE,
            width=8,
            capstyle=tk.ROUND,
            tags="thumb",
        )

    def _cliquer(self, event):
        self.focus_set()
        _debut, _fin, haut, bas, deplacement, part_defilee = self._geometrie_pouce()
        if part_defilee <= 0 or deplacement <= 0:
            return "break"
        if haut <= event.y <= bas:
            self._decalage_glissement = event.y - haut
        else:
            self._decalage_glissement = None
            self._defiler(-1 if event.y < haut else 1, "pages")
        return "break"

    def _glisser(self, event):
        if self._decalage_glissement is None:
            return "break"
        debut, _fin, _haut, _bas, deplacement, part_defilee = self._geometrie_pouce()
        if deplacement > 0:
            position = min(
                1.0,
                max(0.0, (event.y - self._decalage_glissement - debut) / deplacement),
            )
            self._aller(position * part_defilee)
        return "break"

    def _molette(self, event):
        if event.delta:
            nombre = -int(event.delta / 120)
            self._defiler(nombre or (-1 if event.delta > 0 else 1))
        return "break"

    def _defiler(self, nombre, unite="units"):
        self.command("scroll", nombre, unite)
        return "break"

    def _aller(self, fraction):
        self.command("moveto", fraction)
        return "break"


class ConversionStopped(RuntimeError):
    pass


def main():
    fenetre = TkinterDnD.Tk()
    fenetre.title("Mandarine — Convertisseur")
    fenetre.geometry("1050x720")
    fenetre.minsize(720, 480)
    fenetre.configure(bg=CREAM)

    dossier_app = (
        Path(sys._MEIPASS)
        if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS")
        else Path(__file__).resolve().parent
    )
    logo_png = dossier_app / "logo.png"

    fichiers = []
    fichiers_connus = set()
    cases = {}
    apercus = []
    format_choisi = tk.StringVar(value="png")
    documents = Path.home() / "Documents"
    if not documents.is_dir():
        documents = Path.home()
    dossier_sortie_defaut = documents / "Mandarine" / "convertis"
    try:
        dossier_sortie_initial = charger_dossier_sortie(
            dossier_preferences(),
            dossier_sortie_defaut,
        )
    except ValueError as erreur:
        messagebox.showwarning("Préférences", str(erreur))
        dossier_sortie_initial = str(dossier_sortie_defaut)
    dossier_sortie = tk.StringVar(value=dossier_sortie_initial)
    conversion_en_cours = tk.BooleanVar(value=False)
    conversion_annulee = threading.Event()
    processus_actuel = {"process": None}
    outils_installation_en_cours = tk.BooleanVar(value=False)
    extraction_en_cours = tk.BooleanVar(value=False)
    affichage_en_cours = tk.BooleanVar(value=False)
    boutons_fichiers = []
    cases_extensions = []
    variables_extensions = []
    fermeture_demandee = False
    messages_interface = queue.Queue()
    generation_apercu = 0
    generation_affichage = 0
    page_affichage = 0
    fichiers_par_page = 100

    def traiter_messages_interface():
        fenetre.after(100, traiter_messages_interface)
        while True:
            try:
                message = messages_interface.get_nowait()
            except queue.Empty:
                break
            message()

    def demander_fermeture():
        nonlocal fermeture_demandee
        if outils_installation_en_cours.get() or extraction_en_cours.get():
            messagebox.showinfo(
                "Opération en cours",
                "Attendez la fin de l’opération avant de fermer Mandarine.",
            )
            return
        if conversion_en_cours.get():
            if not messagebox.askyesno(
                "Conversion en cours",
                "Une conversion est en cours. Quitter maintenant peut interrompre les fichiers restants.",
            ):
                return
            fermeture_demandee = True
            conversion_annulee.set()
            processus = processus_actuel["process"]
            if processus and processus.poll() is None:
                processus.terminate()
            statut.configure(text="Arrêt de la conversion avant fermeture…")
            return
        try:
            sauvegarder_dossier_sortie(dossier_preferences(), dossier_sortie.get())
        except OSError as erreur:
            messagebox.showerror(
                "Préférences non enregistrées",
                f"Impossible d’enregistrer le dossier de sortie : {erreur}",
            )
        fenetre.destroy()

    fenetre.protocol("WM_DELETE_WINDOW", demander_fermeture)

    def installer_outils_optionnels():
        if conversion_en_cours.get() or extraction_en_cours.get():
            messagebox.showinfo(
                "Opération en cours",
                "Attendez la fin de l’opération avant d’installer les outils.",
            )
            return
        manquants = outils_optionnels_manquants()
        if not manquants:
            messagebox.showinfo(
                "Outils à jour",
                "Tous les outils optionnels sont déjà installés.",
            )
            return

        winget = trouver_programme("winget")
        if not winget:
            messagebox.showerror(
                "winget indisponible",
                "Windows Package Manager (winget) est nécessaire.\n"
                "Installez ou mettez à jour « App Installer » depuis le Microsoft Store, "
                "puis relancez Mandarine.",
            )
            return

        liste = "\n".join(f"• {nom}" for _id, nom, _paquet, _commandes in manquants)
        if not messagebox.askyesno(
            "Installer les outils manquants",
            "Mandarine va télécharger et installer ces outils avec winget :\n\n"
            f"{liste}\n\n"
            "Une connexion Internet est nécessaire. Windows peut demander une "
            "autorisation administrateur. Certains outils sont volumineux.\n\n"
            "Continuer ?",
        ):
            return

        outils_installation_en_cours.set(True)
        bouton_outils.configure(state="disabled", text="Installation…")
        barre_progression.configure(mode="determinate", value=0, maximum=len(manquants))
        statut.configure(text="Préparation de l’installation des outils…")

        def travail_installation():
            echecs = []
            for index, (_id, nom, package_id, _commandes) in enumerate(manquants, start=1):
                messages_interface.put(
                    lambda n=nom: statut.configure(text=f"Installation : {n}")
                )
                try:
                    resultat = subprocess.run(
                        [
                            winget,
                            "install",
                            "--id",
                            package_id,
                            "--exact",
                            "--silent",
                            "--accept-source-agreements",
                            "--accept-package-agreements",
                        ],
                        capture_output=True,
                        text=True,
                        timeout=1800,
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                    )
                    if resultat.returncode != 0:
                        detail = (resultat.stderr or resultat.stdout).strip()
                        echecs.append(f"{nom} : {detail[-700:] or f'code {resultat.returncode}'}")
                except (OSError, subprocess.TimeoutExpired) as erreur:
                    echecs.append(f"{nom} : {erreur}")
                messages_interface.put(
                    lambda i=index: barre_progression.configure(value=i)
                )

            encore_manquants = outils_optionnels_manquants()

            def terminer_installation(echecs, encore_manquants):
                outils_installation_en_cours.set(False)
                bouton_outils.configure(state="normal", text="Outils")
                barre_progression.configure(value=0)
                if echecs or encore_manquants:
                    non_installes = ", ".join(outil[1] for outil in encore_manquants)
                    details = "\n\n".join(echecs)
                    if non_installes:
                        details += ("\n\nEncore introuvables : " if details else "Encore introuvables : ") + non_installes
                    statut.configure(text="Installation partielle : certains outils sont indisponibles")
                    messagebox.showwarning(
                        "Installation incomplète",
                        details or "Certains outils ne sont pas encore détectés. "
                        "Redémarrez Mandarine et vérifiez leur installation.",
                    )
                else:
                    statut.configure(text="Outils optionnels prêts")
                    messagebox.showinfo(
                        "Installation terminée",
                        "Tous les outils optionnels sont installés et détectés.",
                    )

            messages_interface.put(
                lambda e=echecs, m=encore_manquants: terminer_installation(e, m)
            )

        threading.Thread(target=travail_installation, daemon=True).start()

    style = ttk.Style(fenetre)
    if "clam" in style.theme_names():
        style.theme_use("clam")
    style.configure(".", background=CREAM, foreground=INK, font=("Segoe UI", 10))
    style.configure("TFrame", background=CREAM)
    style.configure("TLabelframe", background=CREAM)
    style.configure("TLabel", background=CREAM, foreground=INK)
    style.configure("Muted.TLabel", foreground=MUTED)
    style.configure(
        "TButton",
        padding=(10, 7),
        relief="flat",
        background="#FFFDF9",
        foreground=INK,
    )
    style.map(
        "TButton",
        background=[("active", "#FBE4CC"), ("pressed", "#F4CAA6"), ("disabled", "#EDE7E1")],
        foreground=[("disabled", "#A79A91")],
    )
    style.configure(
        "Primary.TButton",
        padding=(12, 9),
        background=ORANGE,
        foreground="white",
        font=("Segoe UI", 11, "bold"),
    )
    style.map(
        "Primary.TButton",
        background=[("active", ORANGE_DARK), ("pressed", "#BA570C"), ("disabled", "#CDBEB1")],
    )
    style.configure("TCheckbutton", background=CREAM)
    style.configure("Horizontal.TProgressbar", troughcolor="#EDE4DA", background=ORANGE)

    fenetre.columnconfigure(0, weight=1)
    fenetre.rowconfigure(2, weight=1)

    en_tete = ttk.Frame(fenetre)
    en_tete.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 8))
    en_tete.columnconfigure(1, weight=1)

    if logo_png.exists() and Image:
        try:
            with Image.open(logo_png) as source_logo:
                logo = source_logo.convert("RGBA")
                logo.thumbnail((68, 68))
                if logo.width > 0 and logo.height > 0:
                    logo_tk = ImageTk.PhotoImage(logo)
                    logo_label = ttk.Label(en_tete, image=logo_tk)
                    logo_label.image = logo_tk
                    logo_label.grid(row=0, column=0, rowspan=2, padx=(0, 12))
        except (OSError, ValueError, tk.TclError):
            pass

    ttk.Label(
        en_tete,
        text="Mandarine",
        font=("Segoe UI", 20, "bold"),
    ).grid(row=0, column=1, sticky="sw")
    ttk.Label(
        en_tete,
        text="Glissez vos fichiers ici pour les convertir",
        style="Muted.TLabel",
    ).grid(row=1, column=1, sticky="nw")
    if sys.platform == "win32":
        bouton_outils = ttk.Button(
            en_tete,
            text="Outils",
            command=installer_outils_optionnels,
        )
        bouton_outils.grid(row=0, column=2, rowspan=2, sticky="ne", padx=(8, 0))

    depot = tk.Frame(
        fenetre,
        bg="#FFFDF9",
        highlightbackground=ORANGE,
        highlightcolor=ORANGE,
        highlightthickness=2,
        height=76,
    )
    depot.grid(row=1, column=0, sticky="ew", padx=14, pady=(2, 8))
    depot.pack_propagate(False)
    depot_label = tk.Label(
        depot,
        text="＋  Déposez vos fichiers ou dossiers",
        bg="#FFFDF9",
        fg=ORANGE_DARK,
        font=("Segoe UI", 12, "bold"),
    )
    depot_label.place(relx=0.5, rely=0.5, anchor="center")

    panneau = ttk.Panedwindow(fenetre, orient="horizontal")
    panneau.grid(row=2, column=0, sticky="nsew", padx=14, pady=4)

    gauche = ttk.Frame(panneau)
    droite = ttk.Frame(panneau, padding=10)
    panneau.add(gauche, weight=4)
    panneau.add(droite, weight=1)
    gauche.columnconfigure(0, weight=1)
    gauche.rowconfigure(2, weight=1)
    droite.columnconfigure(0, weight=1)
    droite.rowconfigure(1, weight=1)

    ttk.Label(
        gauche,
        text="Fichiers",
        font=("Segoe UI", 11, "bold"),
    ).grid(row=0, column=0, sticky="w", pady=(0, 5))

    filtres_conteneur = ttk.Frame(gauche, height=1)
    filtres_conteneur.grid(row=1, column=0, sticky="ew")
    filtres_conteneur.grid_propagate(False)
    filtres_conteneur.columnconfigure(0, weight=1)
    filtres_conteneur.rowconfigure(0, weight=1)
    filtres_canvas = tk.Canvas(
        filtres_conteneur,
        height=1,
        highlightthickness=0,
        bg=CREAM,
    )
    barre_filtres = BarreDefilement(
        filtres_conteneur,
        command=filtres_canvas.yview,
    )
    filtres = ttk.Frame(filtres_canvas)
    filtres.columnconfigure(0, weight=1)
    fenetre_filtres = filtres_canvas.create_window(
        (0, 0), window=filtres, anchor="nw"
    )
    hauteur_filtres = {"value": None}

    def ajuster_filtres(_event=None):
        zone = filtres_canvas.bbox("all")
        if not zone:
            return
        filtres_canvas.configure(scrollregion=zone)
        hauteur = min(84, max(1, zone[3] - zone[1]))
        if hauteur != hauteur_filtres["value"]:
            filtres_canvas.configure(height=hauteur)
            filtres_conteneur.configure(height=hauteur)
            hauteur_filtres["value"] = hauteur

    filtres.bind("<Configure>", ajuster_filtres)
    filtres_canvas.bind(
        "<Configure>",
        lambda event: filtres_canvas.itemconfigure(fenetre_filtres, width=event.width),
    )
    filtres_canvas.configure(yscrollcommand=barre_filtres.set)
    filtres_canvas.grid(row=0, column=0, sticky="ew")
    barre_filtres.grid(row=0, column=1, sticky="ns")
    filtres_conteneur.grid_remove()

    liste_conteneur = ttk.Frame(gauche)
    liste_conteneur.grid(row=2, column=0, sticky="nsew")
    liste_conteneur.columnconfigure(0, weight=1)
    liste_conteneur.rowconfigure(0, weight=1)

    canvas = tk.Canvas(liste_conteneur, highlightthickness=0, bg=CREAM)
    barre = BarreDefilement(liste_conteneur, command=canvas.yview)
    liste = ttk.Frame(canvas)
    fenetre_liste = canvas.create_window((0, 0), window=liste, anchor="nw")

    liste.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>", lambda e: canvas.itemconfigure(fenetre_liste, width=e.width))
    canvas.configure(yscrollcommand=barre.set)
    canvas.grid(row=0, column=0, sticky="nsew")
    barre.grid(row=0, column=1, sticky="ns")

    pagination = ttk.Frame(liste_conteneur)
    pagination.grid(row=1, column=0, sticky="ew", pady=(4, 0))
    pagination.columnconfigure(1, weight=1)
    bouton_page_precedente = ttk.Button(
        pagination,
        text="‹ Précédent",
        command=lambda: afficher_fichiers(page_affichage - 1),
    )
    bouton_page_precedente.grid(row=0, column=0, sticky="w")
    etiquette_page = ttk.Label(pagination, text="", anchor="center")
    etiquette_page.grid(row=0, column=1, sticky="ew", padx=8)
    bouton_page_suivante = ttk.Button(
        pagination,
        text="Suivant ›",
        command=lambda: afficher_fichiers(page_affichage + 1),
    )
    bouton_page_suivante.grid(row=0, column=2, sticky="e")
    boutons_fichiers.extend((bouton_page_precedente, bouton_page_suivante))
    pagination.grid_remove()

    def defilement_pour(widget):
        while widget is not None:
            if widget == filtres_conteneur:
                return filtres_canvas
            if widget == liste_conteneur:
                return canvas
            widget = getattr(widget, "master", None)
        return None

    def defiler(event):
        cible = defilement_pour(event.widget)
        if cible is None:
            return
        if event.delta:
            nombre = -int(event.delta / 120)
            cible.yview_scroll(
                nombre or (-1 if event.delta > 0 else 1),
                "units",
            )
        return "break"

    def defiler_linux(event, nombre):
        cible = defilement_pour(event.widget)
        if cible is None:
            return
        cible.yview_scroll(nombre, "units")
        return "break"

    fenetre.bind_all("<MouseWheel>", defiler, add="+")
    fenetre.bind_all("<Button-4>", lambda event: defiler_linux(event, -3), add="+")
    fenetre.bind_all("<Button-5>", lambda event: defiler_linux(event, 3), add="+")

    ttk.Label(droite, text="Aperçu", font=("Segoe UI", 11, "bold")).grid(
        row=0, column=0, sticky="w"
    )
    apercu = tk.Label(
        droite,
        text="Aucun fichier sélectionné",
        anchor="center",
        justify="center",
        bg="#FFFDF9",
        fg=MUTED,
        relief="solid",
        bd=1,
    )
    apercu.grid(row=1, column=0, sticky="nsew", pady=7)
    details = ttk.Label(droite, text="", wraplength=220, justify="left")
    details.grid(row=2, column=0, sticky="ew")

    def extension(chemin):
        suffixe = Path(chemin).suffix.lower().lstrip(".")
        return suffixe or "(sans extension)"

    def appliquer_apercu_lourd(generation, texte, image_data=None, police=("Segoe UI", 9), justification="left"):
        if generation != generation_apercu:
            return
        photo = None
        if image_data and Image and ImageTk:
            try:
                with Image.open(BytesIO(image_data)) as image:
                    image.thumbnail((230, 230))
                    photo = ImageTk.PhotoImage(image.convert("RGBA"))
            except (OSError, ValueError):
                texte = "Aperçu indisponible"
        if photo:
            apercu.configure(image=photo, text="")
            apercu.image = photo
        else:
            apercu.configure(
                image="",
                text=texte,
                font=police,
                justify=justification,
            )
            apercu.image = None

    def charger_apercu_lourd(chemin_path, ext, generation):
        def travail():
            texte = f"Fichier .{ext}\nAperçu indisponible"
            image_data = None
            police = ("Segoe UI", 9)
            justification = "left"

            if ext == "cr3":
                texte, image_data = creer_apercu_cr3(chemin_path)

            elif ext in {"pages", "apk"}:
                texte, image_data = creer_apercu_paquet(chemin_path, ext)
                police = ("DejaVu Sans Mono", 8)

            elif ext == "step":
                texte = apercu_step(chemin_path)
                police = ("DejaVu Sans Mono", 8)

            elif ext in {"mid", "midi"}:
                texte, image_data = creer_apercu_midi(chemin_path)

            elif ext == "gcode":
                texte, image_data = creer_apercu_gcode(chemin_path)

            elif ext == "aup3":
                texte = apercu_aup3(chemin_path)
                police = ("DejaVu Sans Mono", 8)

            elif ext in IMAGE_EXTS:
                if Image:
                    try:
                        with Image.open(chemin_path) as image:
                            image.thumbnail((230, 230))
                            sortie = BytesIO()
                            image.convert("RGBA").save(sortie, format="PNG")
                        image_data = sortie.getvalue()
                    except (OSError, ValueError, Image.DecompressionBombError):
                        texte = f"Image\n.{ext}\naperçu indisponible"
                else:
                    texte = f"Image\n.{ext}\nPillow indisponible"

            elif ext in VIDEO_EXTS or ext in AUDIO_EXTS:
                texte = f"Média .{ext}\nMétadonnées indisponibles"
                ffprobe = trouver_programme("ffprobe")
                if ffprobe:
                    try:
                        resultat = subprocess.run(
                            [
                                ffprobe, "-v", "error", "-show_entries",
                                "format=duration,size,format_name:stream=codec_name,width,height,"
                                "channels,sample_rate", "-of", "default=noprint_wrappers=1",
                                str(chemin_path),
                            ],
                            capture_output=True,
                            text=True,
                            timeout=8,
                            check=True,
                        )
                        texte = f"Média .{ext}\n\n{resultat.stdout.strip()[:700]}"
                    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
                        pass

                if ext in VIDEO_EXTS and Image and ImageTk:
                    ffmpeg = trouver_programme("ffmpeg")
                    if ffmpeg:
                        try:
                            with tempfile.TemporaryDirectory() as temporaire:
                                image_path = Path(temporaire) / "apercu.png"
                                subprocess.run(
                                    [
                                        ffmpeg, "-y", "-ss", "00:00:01",
                                        "-i", str(chemin_path), "-frames:v", "1",
                                        str(image_path),
                                    ],
                                    capture_output=True,
                                    timeout=12,
                                    check=True,
                                )
                                if image_path.is_file():
                                    image_data = image_path.read_bytes()
                        except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
                            pass

            elif ext == "pdf":
                texte = "PDF\nAperçu indisponible"
                pdfinfo = trouver_programme("pdfinfo")
                pdftoppm = trouver_programme("pdftoppm")
                if pdfinfo and pdftoppm and Image and ImageTk:
                    try:
                        infos = subprocess.run(
                            [pdfinfo, str(chemin_path)],
                            capture_output=True,
                            text=True,
                            timeout=10,
                            check=True,
                        )
                        texte = f"PDF\n\n{infos.stdout[:700]}"
                        with tempfile.TemporaryDirectory() as temporaire:
                            subprocess.run(
                                [
                                    pdftoppm, "-f", "1", "-singlefile", "-scale-to",
                                    "230", "-png", str(chemin_path),
                                    str(Path(temporaire) / "page"),
                                ],
                                capture_output=True,
                                timeout=15,
                                check=True,
                            )
                            page = Path(temporaire) / "page.png"
                            if page.is_file():
                                image_data = page.read_bytes()
                    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
                        texte = "PDF\nAperçu indisponible"
                elif not Image or not ImageTk:
                    texte = "PDF\nAperçu nécessite Pillow"

            elif ext == "stl":
                texte = "Modèle 3D STL\nAperçu géométrique indisponible"
                image_data = creer_apercu_stl(chemin_path)

            elif ext in ARCHIVE_EXTS:
                texte = f"Archive .{ext}\nContenu indisponible"
                programme = trouver_programme("7z")
                if programme:
                    try:
                        resultat = subprocess.run(
                            [programme, "l", "-ba", str(chemin_path)],
                            capture_output=True,
                            text=True,
                            timeout=12,
                            check=True,
                        )
                        noms = noms_membres_archive(resultat.stdout.splitlines())
                        texte = (
                            f"Archive .{ext}\n{len(noms)} fichier(s)\n\n"
                            + "\n".join(noms[:18])
                        )
                        police = ("DejaVu Sans Mono", 8)
                    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
                        pass

            messages_interface.put(
                lambda g=generation, t=texte, d=image_data, p=police, j=justification:
                    appliquer_apercu_lourd(g, t, d, p, j)
            )

        threading.Thread(target=travail, daemon=True).start()

    def afficher_apercu(chemin):
        nonlocal generation_apercu
        generation_apercu += 1
        generation = generation_apercu
        apercu.configure(image="", text="Aperçu indisponible")
        apercu.image = None
        chemin_path = Path(chemin)
        try:
            taille = chemin_path.stat().st_size
            if taille < 1024:
                taille_texte = f"{taille} o"
            elif taille < 1024 * 1024:
                taille_texte = f"{taille / 1024:.1f} Ko"
            else:
                taille_texte = f"{taille / 1024 / 1024:.1f} Mo"
            texte = f"{chemin_path.name}\n{taille_texte}\n.{extension(chemin)}"
        except OSError:
            texte = chemin_path.name
        details.configure(text=texte)

        ext = chemin_path.suffix.lower().lstrip(".")
        if ext in IMAGE_EXTS | VIDEO_EXTS | AUDIO_EXTS | ARCHIVE_EXTS | {
            "pdf", "stl", "step", "pages", "gcode", "aup3",
        }:
            apercu.configure(text="Chargement de l’aperçu…")
            charger_apercu_lourd(chemin_path, ext, generation)
            return

        if ext in {"txt", "text", "md", "csv", "tsv", "json", "jsonl",
                     "ndjson", "xml", "yaml", "yml", "toml", "ini", "cfg",
                     "conf", "html", "htm", "css", "js", "ts", "tsx", "jsx",
                     "py", "sql", "log", "srt", "vtt", "ass", "ssa", "lrc"}:
            try:
                if chemin_path.stat().st_size > 2 * 1024 * 1024:
                    apercu.configure(text=f"Texte volumineux\n.{ext}\naperçu limité")
                    return
                with chemin_path.open("r", encoding="utf-8", errors="replace") as fichier:
                    contenu = fichier.read(5000).strip()
                apercu.configure(
                    text=contenu[:900] if contenu else "(Fichier texte vide)",
                    font=("DejaVu Sans Mono", 8),
                    justify="left",
                )
            except OSError:
                apercu.configure(text="Impossible de lire le texte")

        elif ext in MODEL_3D_EXTS:
            apercu.configure(
                text=f"Modèle 3D .{ext}\n\nNom : {chemin_path.name}\n"
                     "Aperçu géométrique indisponible pour ce format.",
                font=("Segoe UI", 9),
                justify="left",
            )

    def creer_vignette(chemin):
        ext = extension(chemin)
        if Image and len(fichiers) <= 100 and ext in IMAGE_EXTS:
            try:
                if Path(chemin).stat().st_size > 16 * 1024 * 1024:
                    return None
                with Image.open(chemin) as image:
                    image.thumbnail((64, 48))
                    image = image.convert("RGBA")
                    if image.width <= 0 or image.height <= 0:
                        return None
                    photo = ImageTk.PhotoImage(image)
                apercus.append(photo)
                return photo
            except (OSError, ValueError, Image.DecompressionBombError):
                return None
        return None

    def creer_ligne_fichier(chemin):
        variable = cases[chemin]
        ligne = tk.Frame(liste, bg="#FFFDF9", highlightthickness=1, highlightbackground=LINE)
        ligne.pack(fill="x", padx=4, pady=3, ipady=4)

        ttk.Checkbutton(ligne, variable=variable).pack(side="left", padx=(6, 4))
        etiquette = tk.Label(
            ligne,
            text=chemin,
            anchor="w",
            bg="#FFFDF9",
            fg=INK,
            font=("Segoe UI", 9),
        )
        etiquette.pack(side="left", fill="x", expand=True)

        photo = creer_vignette(chemin)
        if photo:
            vignette = tk.Label(ligne, image=photo, bg="#FFFDF9")
            vignette.image = photo
        else:
            ext = extension(chemin)
            if ext in VIDEO_EXTS:
                badge = "▶ VIDÉO"
            elif ext in AUDIO_EXTS:
                badge = "♪ AUDIO"
            elif ext in MODEL_3D_EXTS:
                badge = "◆ 3D"
            elif ext in ARCHIVE_EXTS:
                badge = "▣ ARCHIVE"
            elif ext in DOCUMENT_EXTS:
                badge = "≡ DOC"
            elif ext == "pdf":
                badge = "PDF"
            elif ext in CODE_EXTS or ext in DATA_EXTS:
                badge = "{} CODE"
            elif ext in FONT_EXTS:
                badge = "Aa POLICE"
            else:
                badge = f".{ext.upper()}"
            vignette = tk.Label(
                ligne,
                text=badge,
                bg="#F8ECDC",
                fg=ORANGE_DARK,
                width=max(8, min(12, len(badge))),
                font=("Segoe UI", 8, "bold"),
            )
        vignette.pack(side="right", padx=8)

        def selectionner(_event=None, chemin=chemin, ligne=ligne):
            afficher_apercu(chemin)
            for autre_ligne in liste.winfo_children():
                if isinstance(autre_ligne, tk.Frame):
                    autre_ligne.configure(highlightbackground=LINE)
            ligne.configure(highlightbackground=ORANGE)

        for widget in (ligne, etiquette, vignette):
            widget.bind("<Button-1>", selectionner)

    def afficher_fichiers(page=0):
        nonlocal generation_affichage, page_affichage
        generation_affichage += 1
        generation = generation_affichage
        nombre_pages = max(1, (len(fichiers) + fichiers_par_page - 1) // fichiers_par_page)
        page_affichage = min(max(page, 0), nombre_pages - 1)
        debut_page = page_affichage * fichiers_par_page
        fichiers_page = fichiers[debut_page:debut_page + fichiers_par_page]

        for widget in liste.winfo_children():
            widget.destroy()
        for widget in filtres.winfo_children():
            widget.destroy()
        for chemin in tuple(cases):
            if chemin not in fichiers_connus:
                del cases[chemin]
        for chemin in fichiers:
            if chemin not in cases:
                cases[chemin] = tk.BooleanVar(value=True)
        cases_extensions.clear()
        variables_extensions.clear()
        apercus.clear()
        filtres_canvas.yview_moveto(0)
        canvas.yview_moveto(0)

        extensions = sorted({extension(f) for f in fichiers})
        if extensions:
            filtres_conteneur.grid()
        else:
            filtres_conteneur.grid_remove()

        if extensions:
            extension_frame = ttk.Frame(filtres)
            extension_frame.grid(row=0, column=0, sticky="ew")
            for colonne in range(5):
                extension_frame.columnconfigure(colonne, weight=1, uniform="extension-filter")

        for index, ext in enumerate(extensions):
            fichiers_extension = [chemin for chemin in fichiers if extension(chemin) == ext]
            variable = tk.BooleanVar(value=all(cases[chemin].get() for chemin in fichiers_extension))

            def changer_extension(ext=ext, variable=variable):
                for chemin, case in cases.items():
                    if extension(chemin) == ext:
                        case.set(variable.get())

            case_extension = ttk.Checkbutton(
                extension_frame,
                text=f".{ext}",
                variable=variable,
                command=changer_extension,
            )
            case_extension.grid(row=index // 5, column=index % 5, sticky="w", padx=8, pady=3)
            cases_extensions.append(case_extension)
            variables_extensions.append(variable)

        if extensions:
            ttk.Separator(filtres, orient="horizontal").grid(
                row=1,
                column=0,
                sticky="ew",
                padx=4,
                pady=4,
            )
        if nombre_pages > 1:
            pagination.grid()
            etiquette_page.configure(
                text=f"{debut_page + 1}–{debut_page + len(fichiers_page)} / {len(fichiers)} fichiers"
            )
        else:
            pagination.grid_remove()
            etiquette_page.configure(text="")
        compteur.configure(text=f"{len(fichiers)} fichier(s)")
        affichage_en_cours.set(bool(fichiers_page))
        for bouton in boutons_fichiers:
            bouton.configure(state="disabled" if fichiers else "normal")
        for case_extension in cases_extensions:
            case_extension.configure(state="disabled" if fichiers else "normal")
        bouton_convertir.configure(state="disabled" if fichiers else "normal")
        bouton_page_precedente.configure(
            state="disabled" if page_affichage == 0 else "normal"
        )
        bouton_page_suivante.configure(
            state="disabled" if page_affichage >= nombre_pages - 1 else "normal"
        )

        def afficher_lot(debut=0):
            if generation != generation_affichage:
                return
            fin = min(debut + 40, len(fichiers_page))
            for chemin in fichiers_page[debut:fin]:
                creer_ligne_fichier(chemin)
            if fin < len(fichiers_page):
                fenetre.after(1, lambda suite=fin: afficher_lot(suite))
            else:
                affichage_en_cours.set(False)
                for bouton in boutons_fichiers:
                    bouton.configure(state="normal")
                bouton_page_precedente.configure(
                    state="disabled" if page_affichage == 0 else "normal"
                )
                bouton_page_suivante.configure(
                    state="disabled" if page_affichage >= nombre_pages - 1 else "normal"
                )
                for case_extension in cases_extensions:
                    case_extension.configure(state="normal")
                bouton_convertir.configure(state="normal")

        if fichiers_page:
            fenetre.after_idle(afficher_lot)

    def ajouter_chemins(texte):
        if not texte:
            return
        if extraction_en_cours.get():
            messagebox.showinfo(
                "Extraction en cours",
                "Attendez la fin de l’extraction avant d’ajouter des fichiers.",
            )
            return
        elements = texte if isinstance(texte, (tuple, list)) else fenetre.tk.splitlist(texte)
        statut.configure(text=f"Analyse de {len(elements)} chemin(s)…")

        def travail():
            nouveaux = []
            erreurs = []

            def signaler_erreur(erreur):
                erreurs.append(str(erreur))

            for element in elements:
                chemin = Path(element).expanduser()
                try:
                    if chemin.is_dir():
                        for dossier, sous_dossiers, noms_fichiers in os.walk(
                            chemin,
                            onerror=signaler_erreur,
                        ):
                            sous_dossiers.sort()
                            for nom in sorted(noms_fichiers):
                                fichier = Path(dossier) / nom
                                if fichier.is_file():
                                    nouveaux.append(str(fichier))
                    elif chemin.is_file():
                        nouveaux.append(str(chemin))
                    else:
                        erreurs.append(f"Chemin introuvable : {chemin}")
                except OSError as erreur:
                    erreurs.append(f"{chemin} : {erreur}")

            def appliquer_resultat():
                ajoutes = 0
                for fichier in nouveaux:
                    if fichier not in fichiers_connus:
                        fichiers.append(fichier)
                        fichiers_connus.add(fichier)
                        ajoutes += 1
                if ajoutes:
                    afficher_fichiers()
                    statut.configure(text=f"{ajoutes} fichier(s) ajouté(s)")
                elif not erreurs:
                    statut.configure(text="Aucun fichier trouvé")
                if erreurs:
                    messagebox.showwarning(
                        "Ajout partiel",
                        "\n".join(erreurs[:8]),
                    )

            messages_interface.put(appliquer_resultat)

        threading.Thread(target=travail, daemon=True).start()

    def deposer(evenement):
        depot.configure(highlightbackground=ORANGE)
        depot_label.configure(text="＋  Déposez vos fichiers ou dossiers")
        ajouter_chemins(evenement.data)

    for cible in (fenetre, depot, depot_label):
        cible.drop_target_register(DND_FILES)
        cible.dnd_bind("<<Drop>>", deposer)
    depot.bind(
        "<<DragEnter>>",
        lambda _e: (
            depot.configure(highlightbackground=ORANGE_DARK),
            depot_label.configure(text="Lâchez pour ajouter"),
        ),
    )
    depot.bind(
        "<<DragLeave>>",
        lambda _e: (
            depot.configure(highlightbackground=ORANGE),
            depot_label.configure(text="＋  Déposez vos fichiers ou dossiers"),
        ),
    )

    compteur = ttk.Label(gauche, text="Aucun fichier ajouté", style="Muted.TLabel")
    compteur.grid(row=3, column=0, sticky="w", pady=5)

    def retirer_fichiers_selectionnes():
        nonlocal generation_apercu
        selection = [chemin for chemin, case in cases.items() if case.get()]
        if not selection:
            messagebox.showinfo("Aucun fichier", "Cochez les fichiers à retirer.")
            return
        fichiers[:] = [chemin for chemin in fichiers if chemin not in selection]
        fichiers_connus.intersection_update(fichiers)
        afficher_fichiers()
        generation_apercu += 1
        apercu.configure(image="", text="Aucun fichier sélectionné")
        apercu.image = None
        details.configure(text="")

    def tout_cocher():
        for case in cases.values():
            case.set(True)
        for variable in variables_extensions:
            variable.set(True)
        statut.configure(text=f"{len(cases)} fichier(s) sélectionné(s)")

    def tout_decocher():
        for case in cases.values():
            case.set(False)
        for variable in variables_extensions:
            variable.set(False)
        statut.configure(text="Aucun fichier sélectionné")

    def extraire_archives():
        if (
            extraction_en_cours.get()
            or conversion_en_cours.get()
            or outils_installation_en_cours.get()
            or affichage_en_cours.get()
        ):
            return
        selection = [chemin for chemin, case in cases.items()
                     if case.get() and extension(chemin) in ARCHIVE_EXTS]
        if not selection:
            messagebox.showwarning("Aucune archive", "Cochez une archive prise en charge.")
            return
        destination = filedialog.askdirectory(title="Dossier d’extraction")
        if not destination:
            return
        programme = trouver_programme("7z", "7zz") or shutil.which("unar")
        if not programme:
            messagebox.showerror(
                "Outil manquant",
                message_outil_absent("7-Zip ou The Unarchiver", "sudo apt install p7zip-full"),
            )
            return

        extraction_en_cours.set(True)
        bouton_extraire.configure(state="disabled")
        bouton_convertir.configure(state="disabled")
        for bouton in boutons_fichiers:
            bouton.configure(state="disabled")
        for case_extension in cases_extensions:
            case_extension.configure(state="disabled")
        destination_path = Path(destination)
        barre_progression.configure(mode="determinate", value=0, maximum=len(selection))
        statut.configure(text="Préparation de l’extraction…")

        def travail_extraction():
            reussites = 0
            erreurs = []
            for index, archive_str in enumerate(selection, start=1):
                archive = Path(archive_str)
                dossier_archive = destination_path / archive.stem
                suffixe = 1
                while dossier_archive.exists():
                    dossier_archive = destination_path / f"{archive.stem}_{suffixe}"
                    suffixe += 1
                cree = False
                try:
                    dossier_archive.mkdir(parents=True, exist_ok=False)
                    cree = True
                    commande = (
                        [programme, "x", "-y", f"-o{dossier_archive}", str(archive)]
                        if Path(programme).stem.lower() in {"7z", "7zz"}
                        else [programme, "-o", str(dossier_archive), "-f", str(archive)]
                    )
                    subprocess.run(
                        commande,
                        capture_output=True,
                        text=True,
                        timeout=1800,
                        check=True,
                    )
                    reussites += 1
                except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as erreur:
                    detail = getattr(erreur, "stderr", "") or str(erreur)
                    if cree:
                        try:
                            shutil.rmtree(dossier_archive)
                        except OSError as nettoyage:
                            detail = f"{detail}\nImpossible de supprimer le dossier partiel : {nettoyage}"
                    erreurs.append(f"{archive.name} : {detail.strip()}")
                messages_interface.put(
                    lambda i=index, n=archive.name:
                        (statut.configure(text=f"Extraction : {n}"),
                         barre_progression.configure(value=i))
                )

            def terminer():
                extraction_en_cours.set(False)
                bouton_extraire.configure(state="normal")
                bouton_convertir.configure(state="normal")
                for bouton in boutons_fichiers:
                    bouton.configure(state="normal")
                for case_extension in cases_extensions:
                    case_extension.configure(state="normal")
                barre_progression.configure(value=0)
                statut.configure(text=f"{reussites} archive(s) extraite(s)")
                texte = f"{reussites} archive(s) extraite(s)."
                if erreurs:
                    messagebox.showwarning(
                        "Extraction terminée",
                        texte + "\n\n" + "\n".join(erreurs[:8]),
                    )
                else:
                    messagebox.showinfo("Extraction terminée", texte)

            messages_interface.put(terminer)

        threading.Thread(target=travail_extraction, daemon=True).start()

    commandes = ttk.Frame(fenetre)
    commandes.grid(row=3, column=0, sticky="ew", padx=14, pady=5)

    ttk.Button(
        commandes,
        text="Ajouter",
        command=lambda: ajouter_chemins(filedialog.askopenfilenames()),
    ).pack(side="left", padx=(0, 5))
    bouton_retirer = ttk.Button(
        commandes,
        text="Retirer",
        command=retirer_fichiers_selectionnes,
    )
    bouton_retirer.pack(side="left", padx=5)
    boutons_fichiers.append(bouton_retirer)
    bouton_tout_cocher = ttk.Button(
        commandes,
        text="Tout cocher",
        command=tout_cocher,
    )
    bouton_tout_cocher.pack(side="left", padx=5)
    boutons_fichiers.append(bouton_tout_cocher)
    bouton_tout_decocher = ttk.Button(
        commandes,
        text="Tout décocher",
        command=tout_decocher,
    )
    bouton_tout_decocher.pack(side="left", padx=5)
    boutons_fichiers.append(bouton_tout_decocher)
    bouton_extraire = ttk.Button(
        commandes,
        text="Extraire",
        command=extraire_archives,
    )
    bouton_extraire.pack(side="left", padx=5)
    boutons_fichiers.append(bouton_extraire)

    ttk.Label(commandes, text="Format :").pack(side="left", padx=(14, 5))
    bouton_format = ttk.Button(commandes, textvariable=format_choisi)
    bouton_format.pack(side="left")
    boutons_fichiers.append(bouton_format)

    def ouvrir_formats():
        fen = tk.Toplevel(fenetre)
        fen.title("Choisir un format")
        fen.geometry("390x460")
        fen.minsize(330, 380)
        fen.configure(bg=CREAM)
        fen.transient(fenetre)
        fen.grab_set()
        fen.bind("<Escape>", lambda _e: fen.destroy())

        recherche = ttk.Entry(fen)
        recherche.pack(fill="x", padx=12, pady=12)
        resultats = tk.Listbox(
            fen,
            activestyle="none",
            bg="#FFFDF9",
            fg=INK,
            selectbackground="#F6C894",
            selectforeground=INK,
            highlightthickness=1,
            highlightbackground=LINE,
            borderwidth=0,
        )
        resultats.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        selection = [f for f, case in cases.items() if case.get()]
        compatibles = (
            set.intersection(*(formats_convertibles(extension(f)) for f in selection))
            if selection
            else None
        )
        formats = [
            (categorie, fmt)
            for categorie, extensions in FORMATS.items()
            for fmt in extensions
            if compatibles is None or fmt in compatibles
        ]

        def rafraichir(_event=None):
            terme = recherche.get().strip().lower()
            resultats.delete(0, tk.END)
            for categorie, fmt in formats:
                ligne = f"{fmt.upper()}  —  {categorie}"
                if terme in ligne.lower():
                    resultats.insert(tk.END, ligne)

        def choisir(_event=None):
            choix = resultats.curselection()
            if choix:
                format_choisi.set(resultats.get(choix[0]).split("  —  ")[0].lower())
                fen.destroy()

        recherche.bind("<KeyRelease>", rafraichir)
        resultats.bind("<Double-Button-1>", choisir)
        resultats.bind("<Return>", choisir)
        rafraichir()
        recherche.focus_set()

    bouton_format.configure(command=ouvrir_formats)

    sortie = ttk.Frame(fenetre)
    sortie.grid(row=4, column=0, sticky="ew", padx=14, pady=4)
    sortie.columnconfigure(1, weight=1)
    ttk.Label(sortie, text="Dossier de sortie :").grid(row=0, column=0)
    ttk.Entry(sortie, textvariable=dossier_sortie).grid(row=0, column=1, sticky="ew", padx=7)
    ttk.Button(
        sortie,
        text="Parcourir",
        command=lambda: dossier_sortie.set(
            filedialog.askdirectory() or dossier_sortie.get()
        ),
    ).grid(row=0, column=2)

    barre_progression = ttk.Progressbar(
        fenetre,
        orient="horizontal",
        mode="determinate",
        style="Horizontal.TProgressbar",
    )
    barre_progression.grid(row=5, column=0, sticky="ew", padx=14, pady=(3, 0))

    statut = ttk.Label(fenetre, text="Prêt", anchor="w", style="Muted.TLabel")
    statut.grid(row=6, column=0, sticky="ew", padx=14, pady=(2, 3))

    bouton_convertir = ttk.Button(
        fenetre,
        text="LANCER LA CONVERSION",
        style="Primary.TButton",
    )
    bouton_convertir.grid(row=7, column=0, sticky="ew", padx=14, pady=(3, 12), ipady=3)

    def cible_unique(destination, source, fmt):
        cible = destination / f"{source.stem}.{fmt}"
        numero = 1
        while cible.exists():
            cible = destination / f"{source.stem}_{numero}.{fmt}"
            numero += 1
        return cible

    def executer_processus(commande, **options):
        if conversion_annulee.is_set():
            raise ConversionStopped()
        processus = subprocess.Popen(
            commande,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        processus_actuel["process"] = processus
        while True:
            if conversion_annulee.is_set():
                try:
                    processus.terminate()
                except OSError:
                    pass
                try:
                    processus.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    processus.kill()
                    processus.wait()
                processus_actuel["process"] = None
                raise ConversionStopped()
            try:
                stdout, stderr = processus.communicate(timeout=0.1)
                break
            except subprocess.TimeoutExpired:
                continue
        processus_actuel["process"] = None
        if processus.returncode != 0:
            erreur = subprocess.CalledProcessError(
                processus.returncode,
                commande,
                output=stdout,
                stderr=stderr,
            )
            raise erreur
        return subprocess.CompletedProcess(commande, processus.returncode, stdout, stderr)

    def convertir_pil(source, cible, fmt):
        if fmt in RAW_IMAGE_EXTS:
            convertir_image_rgb565(source, cible)
            return

        if fmt == "svg":
            try:
                creer_svg_depuis_image(source, cible)
            except (OSError, ValueError):
                if extension(source) not in VECTOR_EXTS:
                    raise
                programme = trouver_programme("magick", "convert")
                if not programme:
                    raise RuntimeError(message_outil_absent(
                        "ImageMagick pour rasteriser le vecteur source",
                        "sudo apt install imagemagick",
                    ))
                with tempfile.TemporaryDirectory() as temporaire:
                    raster = Path(temporaire) / "source.png"
                    executer_processus([programme, str(source), str(raster)])
                    creer_svg_depuis_image(raster, cible)
            return

        formats_pillow = {
            "jpg": "JPEG",
            "jpeg": "JPEG",
            "tif": "TIFF",
            "tiff": "TIFF",
            "ico": "ICO",
            "avif": "AVIF",
            "heif": "HEIF",
            "heic": "HEIF",
            "j2k": "JPEG2000",
            "jp2": "JPEG2000",
        }
        format_pillow = formats_pillow.get(fmt, fmt.upper())
        try:
            with Image.open(source) as original:
                image = original.convert("RGBA" if fmt in {"png", "webp", "avif"} else "RGB")
                if image.width <= 0 or image.height <= 0:
                    raise RuntimeError("L’image source est vide ou invalide.")
                options = {"quality": 92} if fmt in {"jpg", "jpeg", "webp"} else {}
                image.save(cible, format=format_pillow, **options)
        except (OSError, KeyError, ValueError):
            programme = trouver_programme("magick", "convert")
            if not programme:
                raise RuntimeError(message_outil_absent(
                    f"ImageMagick pour convertir le format .{fmt}",
                    "sudo apt install imagemagick",
                ))
            executer_processus([programme, str(source), f"{fmt}:{cible}"])

    def convertir_modele_3d(source, cible, fmt):
        programme = trouver_programme("blender")
        if not programme:
            raise RuntimeError(message_outil_absent("Blender", "sudo apt install blender"))

        src_ext = source.suffix.lower().lstrip(".")
        dst_ext = fmt.lower().lstrip(".")

        if src_ext == dst_ext:
            shutil.copy2(source, cible)
            return

        imports = {
            "obj": "bpy.ops.wm.obj_import(filepath=src)",
            "3ds": "bpy.ops.import_scene.autodesk_3ds(filepath=src)",
            "dae": "bpy.ops.wm.collada_import(filepath=src)",
            "fbx": "bpy.ops.import_scene.fbx(filepath=src)",
            "glb": "bpy.ops.import_scene.gltf(filepath=src)",
            "gltf": "bpy.ops.import_scene.gltf(filepath=src)",
            "ply": "bpy.ops.wm.ply_import(filepath=src)",
            "stl": "bpy.ops.wm.stl_import(filepath=src)",
            "wrl": "bpy.ops.import_scene.x3d(filepath=src)",
            "x3d": "bpy.ops.import_scene.x3d(filepath=src)",
            "x3db": "bpy.ops.import_scene.x3d(filepath=src)",
            "abc": "bpy.ops.wm.alembic_import(filepath=src)",
            "usd": "bpy.ops.wm.usd_import(filepath=src)",
            "usda": "bpy.ops.wm.usd_import(filepath=src)",
            "usdc": "bpy.ops.wm.usd_import(filepath=src)",
            "usdz": "bpy.ops.wm.usd_import(filepath=src)",
        }
        import_call = imports.get(src_ext)
        if src_ext == "blend":
            import_call = "bpy.ops.wm.open_mainfile(filepath=src)"
        if not import_call:
            raise RuntimeError(
                f"Import 3D .{src_ext} indisponible dans Blender. "
                "Formats supportés : OBJ, FBX, GLB, GLTF, STL, PLY, 3DS, DAE, "
                "X3D, WRL, ABC, USD et BLEND."
            )

        exports = {
            "obj": "bpy.ops.wm.obj_export(filepath=dst)",
            "3ds": "bpy.ops.export_scene.autodesk_3ds(filepath=dst)",
            "dae": "bpy.ops.wm.collada_export(filepath=dst)",
            "fbx": "bpy.ops.export_scene.fbx(filepath=dst)",
            "glb": "bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB')",
            "gltf": "bpy.ops.export_scene.gltf(filepath=dst, export_format='GLTF_SEPARATE')",
            "ply": "bpy.ops.wm.ply_export(filepath=dst)",
            "stl": "bpy.ops.wm.stl_export(filepath=dst)",
            "wrl": "bpy.ops.export_scene.x3d(filepath=dst)",
            "x3d": "bpy.ops.export_scene.x3d(filepath=dst)",
            "x3db": "bpy.ops.export_scene.x3d(filepath=dst)",
            "abc": "bpy.ops.wm.alembic_export(filepath=dst)",
            "usd": "bpy.ops.wm.usd_export(filepath=dst)",
            "usda": "bpy.ops.wm.usd_export(filepath=dst)",
            "usdc": "bpy.ops.wm.usd_export(filepath=dst)",
            "usdz": "bpy.ops.wm.usd_export(filepath=dst)",
        }
        export_call = exports.get(dst_ext)
        if dst_ext == "blend":
            export_call = "bpy.ops.wm.save_as_mainfile(filepath=dst)"
        if not export_call:
            raise RuntimeError(
                f"Export 3D .{dst_ext} indisponible dans Blender."
            )

        script = (
            "import sys, bpy\n"
            "src=sys.argv[-2]\n"
            "dst=sys.argv[-1]\n"
            "bpy.ops.wm.read_factory_settings(use_empty=True)\n"
            f"{import_call}\n"
            f"{export_call}\n"
        )
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".py",
            encoding="utf-8",
            delete=False,
        ) as fichier_script:
            fichier_script.write(script)
            chemin_script = fichier_script.name

        try:
            resultat = executer_processus(
                [programme, "--background", "--python", chemin_script,
                 "--", str(source), str(cible)],
            )
            if resultat.returncode != 0:
                details = (resultat.stderr or resultat.stdout).strip()
                raise RuntimeError(
                    f"Erreur Blender 3D : {details[-1800:] or 'conversion impossible'}"
                )
            if not cible.exists() or cible.stat().st_size == 0:
                raise RuntimeError("Blender n’a pas créé le fichier 3D attendu.")
        finally:
            try:
                Path(chemin_script).unlink()
            except OSError:
                pass

    def convertir():
        if affichage_en_cours.get():
            messagebox.showinfo(
                "Chargement en cours",
                "Attendez la fin du chargement de la liste des fichiers.",
            )
            return
        if extraction_en_cours.get():
            messagebox.showinfo(
                "Extraction en cours",
                "Attendez la fin de l’extraction avant de lancer une conversion.",
            )
            return
        if outils_installation_en_cours.get():
            messagebox.showinfo(
                "Installation en cours",
                "Attendez la fin de l’installation des outils avant de convertir.",
            )
            return
        if conversion_en_cours.get():
            conversion_annulee.set()
            bouton_convertir.configure(text="ARRÊT EN COURS…", state="disabled")
            statut.configure(text="Arrêt demandé...")
            return
        selection = [f for f, case in cases.items() if case.get()]
        if not selection:
            messagebox.showwarning("Aucun fichier", "Cochez au moins un fichier.")
            return

        fmt = format_choisi.get().lower()
        incompatibles = [
            f"{Path(source).name} (.{extension(source)} → .{fmt})"
            for source in selection
            if fmt not in formats_convertibles(extension(source))
        ]
        if incompatibles:
            messagebox.showwarning(
                "Conversion incompatible",
                "Ce format de sortie ne convient pas aux fichiers cochés :\n\n"
                + "\n".join(incompatibles[:8])
                + "\n\nChoisissez un format proposé pour ces fichiers.",
            )
            return

        destination = Path(dossier_sortie.get()).expanduser()
        try:
            destination.mkdir(parents=True, exist_ok=True)
        except OSError as erreur:
            messagebox.showerror("Dossier invalide", str(erreur))
            return

        try:
            tailles_fichiers = [Path(source).stat().st_size for source in selection]
        except OSError as erreur:
            messagebox.showerror("Fichier inaccessible", str(erreur))
            return
        progression_octets = calculer_progressions_octets(tailles_fichiers)
        total_octets = progression_octets[-1]
        progression_maximum = total_octets or len(selection)

        conversion_annulee.clear()
        conversion_en_cours.set(True)
        bouton_convertir.configure(
            text="■  STOP",
            state="normal",
        )
        barre_progression.configure(value=0, maximum=progression_maximum)

        def afficher_progression(octets):
            barre_progression.configure(value=octets)
            statut.configure(
                text=(
                    "Progression par fichier (fichiers vides)"
                    if total_octets == 0
                    else f"{octets:,} / {total_octets:,} octets traités".replace(",", " ")
                )
            )

        afficher_progression(0)

        def travail():
            reussites = 0
            erreurs = []
            for index, source_str in enumerate(selection, start=1):
                if conversion_annulee.is_set():
                    break
                source = Path(source_str)
                cible = cible_unique(destination, source, fmt)
                messages_interface.put(
                    lambda s=source: statut.configure(text=f"Conversion : {s.name}")
                )

                try:
                    if fmt in IMAGE_EXTS | RAW_IMAGE_EXTS:
                        if fmt == "svg" and not Image:
                            raise RuntimeError("Pillow est nécessaire pour créer un SVG avec image intégrée.")
                        if fmt in RAW_IMAGE_EXTS and not Image:
                            raise RuntimeError("Pillow est nécessaire pour convertir une image en BIN/RAW.")
                        if Image:
                            convertir_pil(source, cible, fmt)
                        else:
                            programme = trouver_programme("magick", "convert")
                            if not programme:
                                raise RuntimeError(message_outil_absent(
                                    "Pillow ou ImageMagick",
                                    "sudo apt install imagemagick",
                                ))
                            executer_processus(
                                [programme, str(source), f"{fmt}:{cible}"],
                            )
                    elif fmt in VIDEO_EXTS or fmt in AUDIO_EXTS:
                        programme = trouver_programme("ffmpeg")
                        if not programme:
                            raise RuntimeError(message_outil_absent("FFmpeg", "sudo apt install ffmpeg"))
                        executer_processus(
                            [programme, "-y", "-i", str(source), str(cible)],
                        )
                    elif fmt in DOCUMENT_EXTS:
                        programme = trouver_programme("libreoffice")
                        if not programme:
                            raise RuntimeError(message_outil_absent(
                                "LibreOffice",
                                "sudo apt install libreoffice",
                            ))
                        with tempfile.TemporaryDirectory() as temporaire:
                            executer_processus(
                                [programme, "--headless", "--convert-to", fmt,
                                 "--outdir", temporaire, str(source)],
                            )
                            produit = Path(temporaire) / f"{source.stem}.{fmt}"
                            if not produit.exists():
                                raise RuntimeError("LibreOffice n’a pas créé le fichier attendu.")
                            shutil.move(str(produit), str(cible))
                    elif fmt in ARCHIVE_EXTS:
                        creer_archive(
                            source,
                            cible,
                            fmt,
                            executer_processus,
                            trouver_programme("7z"),
                        )
                    elif fmt in MODEL_3D_EXTS:
                        convertir_modele_3d(source, cible, fmt)
                    elif fmt in FONT_EXTS:
                        programme = trouver_programme("fontforge")
                        if not programme:
                            raise RuntimeError(message_outil_absent(
                                "FontForge",
                                "sudo apt install fontforge",
                            ))
                        executer_processus(
                            [programme, "-lang=ff", "-c",
                             f'Open($1); Generate($2)', str(source), str(cible)],
                        )
                    elif fmt in CODE_EXTS:
                        contenu = source.read_text(encoding="utf-8", errors="replace")
                        cible.write_text(contenu, encoding="utf-8")
                    elif fmt in SUBTITLE_EXTS:
                        contenu = source.read_text(encoding="utf-8", errors="replace")
                        cible.write_text(contenu, encoding="utf-8")
                    elif fmt in DATA_EXTS:
                        if source.suffix.lower().lstrip(".") in DATA_EXTS and fmt in {"csv", "tsv", "json", "jsonl", "ndjson", "xml", "yaml", "yml"}:
                            programme = trouver_programme("libreoffice")
                            if programme:
                                executer_processus(
                                    [programme, "--headless", "--convert-to", fmt,
                                     "--outdir", str(destination), str(source)],
                                )
                                produit = destination / f"{source.stem}.{fmt}"
                                if produit.exists() and produit != cible:
                                    if cible.exists():
                                        cible.unlink()
                                    produit.rename(cible)
                            else:
                                contenu = source.read_text(encoding="utf-8", errors="replace")
                                cible.write_text(contenu, encoding="utf-8")
                        else:
                            shutil.copy2(source, cible)
                    elif fmt in ENCODING_EXTS:
                        donnees = source.read_bytes()
                        if fmt == "base64":
                            import base64
                            cible.write_text(base64.b64encode(donnees).decode("ascii"), encoding="ascii")
                        elif fmt == "hex":
                            cible.write_text(donnees.hex(), encoding="ascii")
                        else:
                            shutil.copy2(source, cible)
                    elif fmt in VECTOR_EXTS:
                        programme = trouver_programme("magick", "convert")
                        if not programme:
                            raise RuntimeError(message_outil_absent(
                                "ImageMagick pour convertir les fichiers vectoriels",
                                "sudo apt install imagemagick",
                            ))
                        executer_processus(
                            [programme, str(source), f"{fmt}:{cible}"],
                        )
                    elif fmt in DATABASE_EXTS or fmt in CERT_EXTS or fmt in EMAIL_EXTS or fmt in DISK_EXTS or fmt in CAD_EXTS or fmt in WEB_EXTS:
                        shutil.copy2(source, cible)
                    else:
                        raise RuntimeError(f"Format .{fmt} non pris en charge.")
                    if not cible.is_file() or cible.stat().st_size == 0:
                        raise RuntimeError("Le convertisseur n’a pas produit de fichier valide.")
                    reussites += 1
                except ConversionStopped:
                    if cible.exists():
                        try:
                            cible.unlink()
                        except OSError as erreur:
                            erreurs.append(f"{source.name} : fichier temporaire non supprimé ({erreur})")
                    break
                except (OSError, RuntimeError, subprocess.CalledProcessError) as erreur:
                    detail = getattr(erreur, "stderr", "") or str(erreur)
                    if cible.exists():
                        try:
                            cible.unlink()
                        except OSError as nettoyage:
                            detail = f"{detail}\nImpossible de supprimer la sortie partielle : {nettoyage}"
                    erreurs.append(f"{source.name} : {detail.strip()}")
                progression = progression_octets[index] if total_octets else index
                messages_interface.put(lambda p=progression: afficher_progression(p))

            def terminer():
                a_ete_annulee = conversion_annulee.is_set()
                conversion_en_cours.set(False)
                bouton_convertir.configure(
                    text="LANCER LA CONVERSION",
                    state="normal",
                )
                conversion_annulee.clear()
                if a_ete_annulee:
                    statut.configure(text="Conversion arrêtée")
                else:
                    statut.configure(text=f"{reussites} fichier(s) converti(s)")
                if a_ete_annulee and not fermeture_demandee:
                    messagebox.showinfo(
                        "Conversion arrêtée",
                        f"{reussites} fichier(s) converti(s) avant l’arrêt.",
                    )
                elif erreurs and not fermeture_demandee:
                    messagebox.showwarning(
                        "Conversions terminées",
                        f"{reussites} réussite(s).\n\n" + "\n\n".join(erreurs[:8]),
                    )
                elif reussites and not fermeture_demandee:
                    messagebox.showinfo("Terminé", f"Fichiers enregistrés dans :\n{destination}")
                if fermeture_demandee:
                    try:
                        sauvegarder_dossier_sortie(
                            dossier_preferences(),
                            dossier_sortie.get(),
                        )
                    except OSError as erreur:
                        messagebox.showerror(
                            "Préférences non enregistrées",
                            f"Impossible d’enregistrer le dossier de sortie : {erreur}",
                        )
                    fenetre.destroy()

            messages_interface.put(terminer)

        threading.Thread(target=travail, daemon=True).start()

    bouton_convertir.configure(command=convertir)
    fenetre.after(100, traiter_messages_interface)
    fenetre.mainloop()


if __name__ == "__main__":
    main()
