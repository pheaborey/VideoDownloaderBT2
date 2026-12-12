"""Application metadata, paths and small persisted settings."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

APP_NAME = "Videos Downloader BT2"
APP_SLUG = "VideosDownloaderBT2"
APP_VERSION = "1.1.0"
AUTHOR = "BT2 Studio"
DEVELOPER_NAME = "Mr.PHEA BOREY"
DEVELOPER_PHONE = "069563236"


def resource_path(*parts: str) -> Path:
    """Return a bundled asset path in source and PyInstaller builds."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base.joinpath(*parts)


def app_data_dir() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / APP_SLUG


def default_download_dir() -> Path:
    downloads = Path.home() / "Downloads"
    return downloads if downloads.exists() else Path.home()


SETTINGS_FILE = app_data_dir() / "settings.json"


@dataclass
class AppSettings:
    download_dir: str = field(default_factory=lambda: str(default_download_dir()))
    last_quality: str = "best"
    window_width: int = 1180
    window_height: int = 840

    def save(self) -> None:
        try:
            SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
            SETTINGS_FILE.write_text(
                json.dumps(asdict(self), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError:
            pass

    @classmethod
    def load(cls) -> "AppSettings":
        if SETTINGS_FILE.exists():
            try:
                raw = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
                known = set(cls.__dataclass_fields__)
                return cls(**{key: value for key, value in raw.items() if key in known})
            except (OSError, ValueError, TypeError):
                pass
        return cls()
