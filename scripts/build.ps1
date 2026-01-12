Set-Location (Split-Path -Parent $PSScriptRoot)
if (-not $PSScriptRoot) { Set-Location (Split-Path -Parent $MyInvocation.MyCommand.Path) }

Write-Host "========================================"
Write-Host "Remix Build Script"
Write-Host "========================================"
Write-Host "Working directory: $(Get-Location)"

if (-not (Test-Path "main.py")) {
    Write-Host "ERROR: main.py not found" -ForegroundColor Red
    exit 1
}

$null = & python --version 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Python not found" -ForegroundColor Red
    exit 1
}

& python --version

Write-Host ""
Write-Host "Installing dependencies..."
& pip install pyinstaller opencv-python numpy Pillow tqdm pyinstaller-hooks-contrib -q

Write-Host ""
Write-Host "Cleaning old build..."
if (Test-Path "build") { Remove-Item -Recurse -Force "build" }
if (Test-Path "dist") { Remove-Item -Recurse -Force "dist" }

Write-Host ""
Write-Host "Building executable..."
& python -m PyInstaller --clean --noconfirm remix.spec

Write-Host ""
if (Test-Path "dist\remix.exe") {
    Write-Host "========================================"
    Write-Host "SUCCESS: dist\remix.exe" -ForegroundColor Green
    Write-Host "========================================"
    Copy-Item "dist\remix.exe" "dist\remix-windows-x64.exe"
} else {
    Write-Host "========================================"
    Write-Host "BUILD FAILED" -ForegroundColor Red
    Write-Host "========================================"
}
