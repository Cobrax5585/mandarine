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

echo.
echo EXE: dist\Mandarine.exe
echo MSI: dist\Mandarine-Setup.msi
