$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller
python scripts\make_icons.py
python -m PyInstaller packaging\VideosDownloaderBT2.spec --noconfirm --clean

$isccCandidates = @(
    "$env:ProgramFiles\Inno Setup 7\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
)
$iscc = $isccCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($iscc) {
    & $iscc "VideosDownloaderBT2.iss"
    Write-Host ""
    Write-Host "Built: dist\VideosDownloaderBT2_Setup.exe"
} else {
    Write-Warning "Inno Setup not found - skipped the Windows installer."
}

Write-Host ""
Write-Host "Built: dist\VideosDownloaderBT2.exe"
