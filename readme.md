# Mandarine

**Mandarine** est une application de bureau simple et polyvalente pour convertir vos fichiers sans passer par un service en ligne.

Glissez-déposez vos fichiers, choisissez le format de destination et lancez la conversion. Les fichiers restent sur votre ordinateur.

## Fonctionnalités

- Interface locale avec glisser-déposer
- Conversion d'images, vidéos, audio, documents, archives et fichiers 3D
- Prise en charge des polices, sous-titres, données, vecteurs, e-mails et bases de données
- Conversion multiple et dossier de sortie configurable
- Affichage paginé des listes de fichiers volumineuses
- Mémorisation du dernier dossier de sortie entre les sessions
- Barre de progression et annulation des opérations
- Aperçus spécialisés pour les fichiers RAW CR3, ProRes, Pages, STEP, MIDI, APK, G-code et AUP3
- Détection et installation des outils optionnels nécessaires

## Formats pris en charge

Mandarine prend notamment en charge :

- **Images et vecteurs** : PNG, JPG, WebP, GIF, SVG, TIFF, AVIF, ICO et autres formats courants
- **Afficheurs embarqués** : BIN/RAW RGB565 big-endian (80×160)
- **Audio et vidéo** : MP3, WAV, FLAC, AAC, MP4, MKV, AVI, MOV, WebM
- **Documents** : PDF, DOCX, ODT, XLSX, ODS, PPTX, ODP, TXT, HTML
- **Archives** : ZIP, 7Z, TAR, GZ, BZ2, XZ
- **Modèles 3D** : OBJ, FBX, GLB, GLTF, STL, PLY, BLEND
- **Encodage** : Base64 et HEX

Mandarine reconnaît plus de 400 extensions. Les formats de sortie proposés dépendent
du fichier sélectionné : toutes les extensions ne sont pas convertibles entre elles.
Certaines conversions nécessitent un outil optionnel installé sur votre système.

## Téléchargements

Retrouvez les informations et téléchargements sur le [site officiel de Mandarine](https://mandarine.unviper.org/).

- Windows : installateur MSI pour Windows 10 et 11 (64 bits)
- Windows portable : généré dans `dist/Mandarine-Portable.zip` par `build_windows.bat`.
  Le paquet inclut FFmpeg, Blender, LibreOffice, 7-Zip, ImageMagick, FontForge
  et Poppler ; ni Mandarine ni ces moteurs n'ont à être installés sur le PC cible.
  Le ZIP complet fait environ 1,3 Go et doit être publié comme asset de release
  GitHub, pas ajouté aux fichiers du dépôt.
- Linux : AppImage x86_64
- macOS : scripts de construction du DMG pour Intel et Apple Silicon dans `packaging/macos/`

Les paquets MSI et AppImage sont aussi conservés dans le dossier [`downloads/`](downloads/).
Les sources du site et ses fichiers d’indexation sont dans [`docs/`](docs/).

Les conversions sont effectuées localement. Aucun fichier n'est envoyé vers un serveur.

## Outils optionnels

Selon les conversions demandées, Mandarine peut utiliser :

- [FFmpeg](https://ffmpeg.org/) pour l'audio et la vidéo
- [Blender](https://www.blender.org/) pour les modèles 3D
- [LibreOffice](https://www.libreoffice.org/) pour les documents bureautiques
- [7-Zip](https://www.7-zip.org/) pour les archives
- [ImageMagick](https://imagemagick.org/) pour certaines images et conversions vectorielles
- [FontForge](https://fontforge.org/) pour les polices
- [Poppler](https://poppler.freedesktop.org/) pour l'aperçu PDF

## Développement

### Prérequis

- Python 3
- Tkinter
- Pillow
- tkinterdnd2

Installez les dépendances Linux :

```bash
python -m pip install -r requirements-linux.txt
```

Installez les dépendances Windows :

```bash
python -m pip install -r requirements-windows.txt
```

### Lancer l'application

```bash
python main.py
```

## Tests

```bash
python -m unittest discover -s tests
```

## Licence

Mandarine est distribué sous la licence [WTFPL 2.0](LICENSE).