import argparse
import hashlib
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parents[2]
PACKAGES = {
    "ffmpeg": (
        "https://github.com/GyanD/codexffmpeg/releases/download/9.1/ffmpeg-9.1-full_build.zip",
        "f9a83be8f97b8989a223a15e4af234accd0842bacf7c126af5a3aae759785e48",
    ),
    "blender": (
        "https://download.blender.org/release/Blender5.3/blender-5.3.0-windows-x64.msi",
        "3ff4ec8a488be1148aa2bdb2cb229be21b8050e75931da617934cac254dd726c",
    ),
    "libreoffice": (
        "https://download.documentfoundation.org/libreoffice/stable/26.8.3/win/x86_64/LibreOffice_26.8.3_Win_x86-64.msi",
        "0e6918c273eabbdbbd800ee0dacbbf130a14c13c2e4cec861b06dd59e015bf94",
    ),
    "7zip": (
        "https://github.com/ip7z/7zip/releases/download/26.06/7z2606-x64.exe",
        "9b697f65ecc2d9b0152f5ee96d72dde522a7827690349d9307935dacf40f42ec",
    ),
    "imagemagick": (
        "https://github.com/ImageMagick/ImageMagick/releases/download/7.1.2-36/ImageMagick-7.1.2-36-Q16-HDRI-x64-dll.exe",
        "cf116682e4af5634781f8418bbe304e4399a3303d8bd0322e56bbb2025501cea",
    ),
    "fontforge": (
        "https://github.com/fontforge/fontforge/releases/download/20251009/FontForge-2025-10-09-Windows-x64.exe",
        "548523f08834e344bda69abb759e30c0f84a1a5ef9a5e965eb946d86a11118a3",
    ),
    "poppler": (
        "https://github.com/oschwartz10612/poppler-windows/releases/download/v26.09.0-0/Release-26.09.0-0.zip",
        "7a6f256a0ddf7536182246a5733331bf4677cbcc34f4663774947ad34556c8d0",
    ),
}

def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as fichier:
        for bloc in iter(lambda: fichier.read(1024 * 1024), b""):
            digest.update(bloc)
    return digest.hexdigest()


def download_package(name, cache):
    url, expected_hash = PACKAGES[name]
    target = cache / f"{name}{Path(url).suffix}"
    if target.is_file() and sha256_file(target) == expected_hash:
        print(f"Réutilisation vérifiée : {target.name}")
        return target

    cache.mkdir(parents=True, exist_ok=True)
    temporaire = target.with_name(target.name + ".download")
    temporaire.unlink(missing_ok=True)
    print(f"Téléchargement : {url}")
    with urllib.request.urlopen(url) as response, temporaire.open("wb") as sortie:
        shutil.copyfileobj(response, sortie, length=1024 * 1024)

    actual_hash = sha256_file(temporaire)
    if actual_hash != expected_hash:
        temporaire.unlink(missing_ok=True)
        raise RuntimeError(
            f"SHA-256 incorrect pour {name} : {actual_hash} "
            f"(attendu {expected_hash})"
        )
    temporaire.replace(target)
    return target


def extraire_membres_zip(archive, fichiers, destination):
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as paquet:
        for membre, relatif in fichiers.items():
            cible = destination / relatif
            cible.parent.mkdir(parents=True, exist_ok=True)
            with paquet.open(membre) as source, cible.open("wb") as sortie:
                shutil.copyfileobj(source, sortie, length=1024 * 1024)


def extraire_zip_poppler(archive, destination):
    racine_attendue = "poppler-26.09.0"
    with zipfile.ZipFile(archive) as paquet:
        for membre in paquet.infolist():
            chemin = PurePosixPath(membre.filename)
            if membre.is_dir():
                continue
            if (
                not chemin.parts
                or chemin.parts[0] != racine_attendue
                or any(part in {".", ".."} for part in chemin.parts)
            ):
                raise RuntimeError(f"Chemin inattendu dans l'archive Poppler : {membre.filename}")
            relatif = Path(*chemin.parts[1:])
            cible = destination / relatif
            cible.parent.mkdir(parents=True, exist_ok=True)
            with paquet.open(membre) as source, cible.open("wb") as sortie:
                shutil.copyfileobj(source, sortie, length=1024 * 1024)


def lancer_installateur(arguments):
    resultat = subprocess.run(arguments, check=False)
    if resultat.returncode not in {0, 3010}:
        raise RuntimeError(
            f"Échec du programme d'installation ({resultat.returncode}) : {arguments[0]}"
        )


def verifier_outils(tools):
    requis = (
        ("ffmpeg", tools / "ffmpeg" / "bin" / "ffmpeg.exe"),
        ("ffprobe", tools / "ffmpeg" / "bin" / "ffprobe.exe"),
        ("Blender", next((tools / "Blender Foundation").glob("Blender */blender.exe"), None)),
        ("LibreOffice", tools / "LibreOffice" / "program" / "soffice.com"),
        ("7-Zip", tools / "7-Zip" / "7z.exe"),
        ("ImageMagick", next(tools.glob("ImageMagick*/magick.exe"), None)),
        ("FontForge", tools / "FontForgeBuilds" / "bin" / "fontforge.exe"),
        ("Poppler pdfinfo", tools / "poppler" / "Library" / "bin" / "pdfinfo.exe"),
        ("Poppler pdftoppm", tools / "poppler" / "Library" / "bin" / "pdftoppm.exe"),
    )
    absents = [nom for nom, chemin in requis if chemin is None or not chemin.is_file()]
    if absents:
        raise RuntimeError("Outils absents du paquet : " + ", ".join(absents))


def preparer(tools):
    if sys.platform != "win32":
        raise RuntimeError("La préparation des outils portables doit être lancée sous Windows.")
    if tools.exists() and any(tools.iterdir()):
        raise RuntimeError(f"Le dossier de sortie doit être vide : {tools}")

    tools.mkdir(parents=True, exist_ok=True)
    cache = ROOT / "build" / "portable-tool-cache"
    ffmpeg = download_package("ffmpeg", cache)
    blender = download_package("blender", cache)
    libreoffice = download_package("libreoffice", cache)
    seven_zip = download_package("7zip", cache)
    imagemagick = download_package("imagemagick", cache)
    fontforge = download_package("fontforge", cache)
    poppler = download_package("poppler", cache)

    extraire_membres_zip(
        ffmpeg,
        {
            "ffmpeg-9.1-full_build/bin/ffmpeg.exe": Path("bin/ffmpeg.exe"),
            "ffmpeg-9.1-full_build/bin/ffprobe.exe": Path("bin/ffprobe.exe"),
            "ffmpeg-9.1-full_build/LICENSE": Path("LICENSE"),
            "ffmpeg-9.1-full_build/README.txt": Path("README.txt"),
        },
        tools / "ffmpeg",
    )
    extraire_zip_poppler(poppler, tools / "poppler")

    lancer_installateur(
        ["msiexec.exe", "/a", str(blender), "/qn", f"TARGETDIR={tools}"]
    )
    lancer_installateur(
        ["msiexec.exe", "/a", str(libreoffice), "/qn", f"TARGETDIR={tools}"]
    )
    for nom in ("blender.msi", "libreoffice.msi"):
        (tools / nom).unlink(missing_ok=True)

    lancer_installateur(
        [str(seven_zip), "/S", f"/D={tools / '7-Zip'}"]
    )
    lancer_installateur(
        [
            str(imagemagick),
            "/VERYSILENT",
            "/SUPPRESSMSGBOXES",
            "/NORESTART",
            f"/DIR={tools / 'ImageMagick'}",
            f"/LOG={cache / 'imagemagick-install.log'}",
        ]
    )
    lancer_installateur(
        [
            str(fontforge),
            "/VERYSILENT",
            "/SUPPRESSMSGBOXES",
            "/NORESTART",
            f"/DIR={tools / 'FontForgeBuilds'}",
            f"/LOG={cache / 'fontforge-install.log'}",
        ]
    )

    verifier_outils(tools)
    shutil.copy2(
        Path(__file__).with_name("THIRD-PARTY-NOTICES.txt"),
        tools.parent / "THIRD-PARTY-NOTICES.txt",
    )
    print(f"Outils portables préparés : {tools}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("tools_dir", type=Path)
    arguments = parser.parse_args()
    preparer(arguments.tools_dir.resolve())


if __name__ == "__main__":
    main()
