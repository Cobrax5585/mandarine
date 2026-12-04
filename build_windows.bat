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
if exist "tools\" (
    xcopy "tools" "dist\Mandarine-Portable\tools\" /E /I /Y >nul
    if errorlevel 1 (
        echo Echec de copie des outils portables.
        exit /b 1
    )
)
if exist "dist\Mandarine-Portable.zip" del /Q "dist\Mandarine-Portable.zip"
powershell -NoProfile -NonInteractive -Command "Compress-Archive -Path 'dist\Mandarine-Portable\*' -DestinationPath 'dist\Mandarine-Portable.zip' -Force"
if errorlevel 1 (
    echo Echec de creation de l'archive portable.
    exit /b 1
)
if not exist "downloads" mkdir "downloads"
copy /Y "dist\Mandarine-Portable.zip" "downloads\Mandarine-Portable.zip" >nul
if errorlevel 1 (
    echo Echec de copie de l'archive portable dans downloads.
    exit /b 1
)

echo.
echo EXE: dist\Mandarine.exe
echo MSI: dist\Mandarine-Setup.msi
echo Portable: dist\Mandarine-Portable.zip
