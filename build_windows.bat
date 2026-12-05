@echo off
setlocal

cd /d "%~dp0"
python -m pip install --upgrade pip
python -m pip install -r requirements-windows.txt
python -m unittest discover -s tests -v
if errorlevel 1 exit /b 1

python -m PyInstaller --noconfirm --clean Mandarine.spec

if not exist "dist\Mandarine.exe" (
    echo.
    echo Echec de creation de l'EXE.
    exit /b 1
)

where dotnet >nul 2>nul
if errorlevel 1 (
    echo Installez le SDK .NET pour generer le MSI.
    exit /b 1
)

dotnet build installer\Mandarine.wixproj -c Release
if errorlevel 1 (
    echo Echec de creation du MSI.
    exit /b 1
)

if not exist "installer\bin\Release\fr-FR\Mandarine-Setup.msi" (
    echo.
    echo Le MSI n'a pas ete trouve apres la compilation.
    exit /b 1
)

copy /Y "installer\bin\Release\fr-FR\Mandarine-Setup.msi" "dist\Mandarine-Setup.msi" >nul
if errorlevel 1 (
    echo Echec de copie du MSI dans dist.
    exit /b 1
)

if exist "dist\Mandarine-Portable" rmdir /S /Q "dist\Mandarine-Portable"
mkdir "dist\Mandarine-Portable"
copy /Y "dist\Mandarine.exe" "dist\Mandarine-Portable\Mandarine.exe" >nul
if errorlevel 1 (
    echo Echec de preparation de la version portable.
    exit /b 1
)
> "dist\Mandarine-Portable\portable.txt" echo Portable
copy /Y "packaging\windows\README-PORTABLE.txt" "dist\Mandarine-Portable\README.txt" >nul
if errorlevel 1 (
    echo Echec de copie des instructions portables.
    exit /b 1
)
python packaging\windows\prepare_portable_tools.py "dist\Mandarine-Portable\tools"
if errorlevel 1 (
    echo Echec de preparation des outils portables.
    exit /b 1
)
if exist "dist\Mandarine-Portable.zip" del /Q "dist\Mandarine-Portable.zip"
pushd "dist\Mandarine-Portable"
"tools\7-Zip\7z.exe" a -tzip -mx=5 -y "..\Mandarine-Portable.zip" *
if errorlevel 1 (
    popd
    echo 7-Zip indisponible ; utilisation de Compress-Archive...
    powershell -NoProfile -ExecutionPolicy Bypass -Command "Compress-Archive -Path 'dist\Mandarine-Portable\*' -DestinationPath 'dist\Mandarine-Portable.zip' -Force"
    if errorlevel 1 (
        echo Echec de creation de l'archive portable.
        exit /b 1
    )
)
popd

echo.
echo EXE: dist\Mandarine.exe
echo MSI: dist\Mandarine-Setup.msi
echo Portable: dist\Mandarine-Portable.zip
echo Publiez le ZIP comme asset de release GitHub ; ne l'ajoutez pas au depot Git.
