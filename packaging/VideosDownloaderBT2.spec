# -*- mode: python ; coding: utf-8 -*-

import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all

project_dir = Path(SPECPATH).parent
datas = [(str(project_dir / "assets"), "assets")]
binaries = []
hiddenimports = []

for package in ("yt_dlp",):
    package_datas, package_binaries, package_hidden = collect_all(package)
    datas += package_datas
    binaries += package_binaries
    hiddenimports += package_hidden

try:
    package_datas, package_binaries, package_hidden = collect_all("imageio_ffmpeg")
    datas += package_datas
    binaries += package_binaries
    hiddenimports += package_hidden
except Exception:
    pass

icon = None
if sys.platform == "win32":
    icon = str(project_dir / "assets" / "app_icon.ico")
elif sys.platform == "darwin":
    icon = str(project_dir / "assets" / "app_icon.icns")

a = Analysis(
    [str(project_dir / "main.py")],
    pathex=[str(project_dir)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="VideosDownloaderBT2",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon,
)

if sys.platform == "darwin":
    app = BUNDLE(
        exe,
        name="Videos Downloader BT2.app",
        icon=icon,
        bundle_identifier="com.bt2.videosdownloaderbt2",
        info_plist={
            "CFBundleDisplayName": "Videos Downloader BT2",
            "CFBundleShortVersionString": "1.1.0",
            "NSHighResolutionCapable": True,
        },
    )
