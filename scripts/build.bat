@echo off
cd /d "%~dp0.."

echo ========================================
echo Remix Build Script
echo ========================================
echo Working directory: %CD%

if not exist "main.py" (
    echo ERROR: main.py not found
    pause
    exit /b 1
)

where python >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found
    pause
    exit /b 1
)

python --version

echo.
echo Installing dependencies...
pip install pyinstaller opencv-python numpy Pillow tqdm pyinstaller-hooks-contrib -q

echo.
echo Cleaning old build...
if exist "build" rd /s /q "build"
if exist "dist" rd /s /q "dist"

echo.
echo Building executable...
python -m PyInstaller --clean --noconfirm remix.spec

echo.
if exist "dist\remix.exe" (
    echo ========================================
    echo SUCCESS: dist\remix.exe
    echo ========================================
    copy "dist\remix.exe" "dist\remix-windows-x64.exe" >nul
) else (
    echo ========================================
    echo BUILD FAILED
    echo ========================================
)

pause
